"""One standard HA alarm panel per recorder, also shared by the two cards."""

import asyncio
import logging
from time import monotonic, time
from uuid import uuid4

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    CodeFormat,
)
from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntityFeature as Feature,
)
from homeassistant.components.alarm_control_panel import AlarmControlPanelState as State
from homeassistant.core import callback
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceNotFound,
    ServiceValidationError,
)
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import DOMAIN, attempt_store
from .activity import activated, motion_time, recent_activity
from .config_flow import device, device_class
from .logic import (
    AWAY,
    CONTACT,
    IDLE,
    MOTION,
    NIGHT,
    PROFILES,
    Estimate,
    checks,
    combined,
    verify_pin,
)

PARALLEL_UPDATES = 0
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ProtectAlarm(entry)])


class ProtectAlarm(AlarmControlPanelEntity):
    _attr_should_poll = False
    _attr_code_arm_required = False
    _attr_code_format = CodeFormat.NUMBER
    _attr_supported_features = Feature.ARM_AWAY | Feature.ARM_NIGHT
    _unrecorded_attributes = frozenset({DOMAIN})

    def __init__(self, entry):
        self._settings = entry.data
        self._attr_unique_id = entry.entry_id
        self._attr_name = entry.title
        self._generation = uuid4().hex
        self._previous_pair = None
        self._unsub_states = None
        self._estimate = Estimate()
        self._guard = asyncio.Lock()
        self._tamper_seen = set()
        self._sent_at = 0
        self._sent_state = None
        self._events = []
        self._activations = {}
        self._last = None
        self._removed = False

    def _value(self, entity_id):
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else "unknown"

    def _entry(self, key):
        return er.async_get(self.hass).async_get(key)

    def _sources(self):
        # Keep urgent events from the surviving profile when its peer disappears.
        sources = {}
        devices = set()
        for profile in PROFILES:
            entity = self._entry(self._settings[profile.lower()])
            if (
                not entity
                or entity.disabled
                or entity.platform != "unifiprotect"
                or entity.config_entry_id != self._settings["source"]
                or not entity.device_id
                or entity.domain != "alarm_control_panel"
            ):
                continue
            sources[profile] = entity.entity_id
            devices.add(entity.device_id)
        valid = (
            len(sources) == 2 and len(set(sources.values())) == 2 and len(devices) == 1
        )
        return sources, valid

    def _links(self, entity):
        if not entity or not entity.device_id:
            return {}
        found = {}
        for other in er.async_entries_for_device(
            er.async_get(self.hass), entity.device_id
        ):
            if (
                entity.platform == other.platform == "unifiprotect"
                and entity.config_entry_id
                == other.config_entry_id
                == self._settings["source"]
                and other.domain == "sensor"
                and (
                    other.translation_key == "last_motion_detected"
                    or other.unique_id.endswith("_motion_last_trip_time")
                )
            ):
                found.setdefault("last_motion", []).append(other.entity_id)
            kind = device_class(self.hass, other)
            if (other.domain, kind) in {
                ("sensor", "battery"),
                ("binary_sensor", "tamper"),
            }:
                found.setdefault(kind, []).append(other.entity_id)
        return {k: v[0] for k, v in found.items() if len(v) == 1}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._removed = False
        self._generation = uuid4().hex
        # A reload of the entry must not erase a running PIN lockout.
        self._attempts = self.hass.data[DOMAIN]["attempts"].setdefault(
            self.unique_id, {"errors": 0, "until": 0}
        )
        for registry_event in (
            er.EVENT_ENTITY_REGISTRY_UPDATED,
            dr.EVENT_DEVICE_REGISTRY_UPDATED,
            ar.EVENT_AREA_REGISTRY_UPDATED,
        ):
            self.async_on_remove(
                self.hass.bus.async_listen(registry_event, self._registry_changed)
            )
        self.async_on_remove(self._unwatch)
        self._bind()
        self._refresh()
        ids = {
            row["id"]: self._activity_ids[row["id"]]
            for row in self._attr_extra_state_attributes[DOMAIN]["rows"]
            if row["visible"] and not row["invalid"] and not row.get("event_at")
        }
        if ids and "recorder" in self.hass.config.components:
            task = self.hass.async_create_task(self._restore_activity(ids))
            self.async_on_remove(task.cancel)

    async def _restore_activity(self, ids):
        found = await recent_activity(self.hass, list(ids))
        if self._removed or not found:
            return
        for eid, stamp in found.items():
            key = ids[eid]
            entity = self._entry(key)
            # A replacement may reuse an entity ID and inherit the old history.
            if (
                not entity
                or entity.entity_id != eid
                or stamp < int(entity.created_at.timestamp())
            ):
                continue
            if stamp > self._activations.get(key, 0):
                self._activations[key] = stamp
        self._refresh()
        self.async_write_ha_state()

    @callback
    def _unwatch(self):
        if self._unsub_states is not None:
            self._unsub_states()
            self._unsub_states = None

    @callback
    def _bind(self):
        self._unwatch()
        self._links_by_key = {}
        self._activity_ids = {}
        self._devices = set()
        self._areas = set()
        self._keys = {self._settings[p.lower()] for p in PROFILES}
        ids = {e.entity_id for key in self._keys if (e := self._entry(key))}
        for row in self._settings["sensors"]:
            self._keys.add(row["key"])
            entity = self._entry(row["key"])
            if entity:
                ids.add(entity.entity_id)
                self._activity_ids[entity.entity_id] = row["key"]
                dev = device(self.hass, entity)
                if entity.device_id:
                    self._devices.add(entity.device_id)
                area = entity.area_id or (dev.area_id if dev else None)
                if area:
                    self._areas.add(area)
            related = self._links(entity)
            if "tamper" in related:
                self._tamper_seen.add(row["key"])
            self._links_by_key[row["key"]] = related
            ids.update(related.values())
        self._watched = ids
        if ids:
            self._unsub_states = async_track_state_change_event(
                self.hass, ids, self._changed
            )

    @callback
    def _registry_changed(self, event):
        if self._removed:
            return
        change = event.data
        if event.event_type == er.EVENT_ENTITY_REGISTRY_UPDATED:
            eid = change["entity_id"]
            entity = self._entry(eid)
            if not (
                eid in self._watched
                or change.get("old_entity_id") in self._watched
                or entity
                and (entity.id in self._keys or entity.device_id in self._devices)
                or change.get("changes", {}).get("device_id") in self._devices
            ):
                return
        elif event.event_type == dr.EVENT_DEVICE_REGISTRY_UPDATED:
            if change["device_id"] not in self._devices:
                return
        elif change["area_id"] not in self._areas:
            return
        self._bind()
        self._changed(event)

    @callback
    def _changed(self, event):
        change = event.data
        key = self._activity_ids.get(change.get("entity_id"))
        new = change.get("new_state")
        if key and activated(change.get("old_state"), new):
            self._activations[key] = int(new.last_changed.timestamp())
        self._refresh()
        self.async_write_ha_state()

    @callback
    def async_entity_id_changed(self, old_entity_id):
        super().async_entity_id_changed(old_entity_id)
        self._generation = uuid4().hex
        self._refresh()

    async def async_will_remove_from_hass(self):
        self._removed = True
        await super().async_will_remove_from_hass()

    def _sensor(self, row):
        entity = self._entry(row["key"])
        dev = device(self.hass, entity)
        eid = entity.entity_id if entity else row["sensor"]
        state = self.hass.states.get(eid) if entity and not entity.disabled else None
        area = (entity.area_id if entity else None) or (dev.area_id if dev else None)
        area_entry = ar.async_get(self.hass).async_get_area(area) if area else None
        name = (
            row["name"]
            or (entity.name if entity else None)
            or (
                dev.name_by_user or dev.name
                if dev and entity.platform == "unifiprotect"
                else None
            )
            or (state.name if state else eid)
        )
        zone = row["zone"] or (area_entry.name if area_entry else "")
        related = self._links_by_key[row["key"]]
        charge = self._value(related.get("battery"))
        kind = device_class(self.hass, entity) if entity else None
        value = state.state if state else "unknown"
        expected = CONTACT if row["kind"] == "contact" else MOTION
        invalid = (
            not entity
            or entity.disabled
            or entity.domain != "binary_sensor"
            or kind not in expected
            or (
                entity.platform == "unifiprotect"
                and entity.config_entry_id != self._settings["source"]
            )
        )
        if invalid:
            value = "unknown"
        tamper = "none"
        if row["key"] in self._tamper_seen or row.get("expects_tamper"):
            value_tamper = self._value(related.get("tamper"))
            tamper = value_tamper if value_tamper in ("on", "off") else "unknown"
        result = {
            "id": eid,
            "_key": row["key"],
            "name": name[:80],
            "zone": zone[:60],
            "profile": row["profile"],
            "visible": int(row["visible"]),
            "kind": "garage" if kind == "garage_door" else row["kind"],
            "state": value if value in ("on", "off") else "unknown",
            "changed": dt_util.as_local(state.last_changed).strftime("%d/%m %H:%M")
            if state
            else "",
            "tamper": tamper,
            "invalid": int(invalid),
            "battery": charge[:12] if charge not in ("unknown", "unavailable") else "",
        }
        if not invalid and row["visible"]:
            # Protect's last_open represents a change of state, possibly a closure.
            stamp = None
            if row["kind"] == "motion":
                stamp = motion_time(
                    self._value(related.get("last_motion")), int(time())
                )
            if stamp:
                result.update(event_at=stamp, event_source="protect")
            elif observed := self._activations.get(row["key"]):
                result.update(event_at=observed, event_source="ha")
        return result

    def _refresh(self):
        sources, valid = self._sources()
        pair = tuple(self._value(sources.get(p)) for p in PROFILES)
        # A confirmation is valid for one cycle, even if a later cycle uses the same profile.
        signature = (pair, tuple(sources.items()), valid)
        if self._previous_pair != signature:
            self._previous_pair = signature
            self._generation = uuid4().hex
        status, active, consistent = combined(*pair)
        if not valid:
            status = status if status in ("pending", "triggered") else "inconsistent"
            active, consistent = "", False
        rows = [self._sensor(row) for row in self._settings["sensors"]]
        self._estimate.observe(status, active, rows)
        for row in rows:
            del row["_key"]
        if self._sent_state != pair:
            self._sent_state = None
        if self._last != (status, active):
            if self._last is not None:
                self._events.insert(
                    0, [dt_util.now().strftime("%H:%M"), status, active]
                )
                del self._events[5:]
            self._last = (status, active)
        data = {
            "version": 3,
            "time_zone": self.hass.config.time_zone,
            "name": (self.registry_entry.name if self.registry_entry else None)
            or self.name
            or self._settings["name"],
            "checks": {profile: checks(rows, profile) for profile in PROFILES},
            "generation": self._generation,
            "status": status,
            "active": active,
            "consistent": int(consistent),
            "enabled": int(self._settings["enabled"]),
            "estimate_known": int(self._estimate.snapshot is not None),
            "rows": rows,
            "events": self._events.copy(),
        }
        self._attr_alarm_state = (
            State(status) if status not in ("conflict", "inconsistent") else None
        )
        self._attr_extra_state_attributes = {DOMAIN: data}
        return sources, pair, data

    async def async_alarm_arm_night(self, code=None):
        await self._execute(NIGHT)

    async def async_alarm_arm_away(self, code=None):
        await self._execute(AWAY)

    async def async_arm_reviewed(
        self,
        profile,
        generation,
        opened,
        tampered=(),
        tamper_unknown=(),
        reviewed_at=None,
    ):
        await self._execute(
            profile,
            opened=opened,
            generation=generation,
            tampered=tampered,
            tamper_unknown=tamper_unknown,
            reviewed_at=reviewed_at,
        )

    async def async_disarm_reviewed(self, profile, generation, code, reviewed_at=None):
        await self._execute(
            "Disarm",
            code=code,
            generation=generation,
            expected=profile,
            reviewed_at=reviewed_at,
        )

    async def async_alarm_disarm(self, code=None):
        await self._execute("Disarm", code=code)

    async def _authenticate(self, code):
        attempts = self._attempts
        if time() < attempts["until"]:
            raise ServiceValidationError("PA_LOCKED: Please wait before retrying")
        if not await self.hass.async_add_executor_job(
            verify_pin, code, self._settings["verifier"]
        ):
            attempts["errors"] += 1
            if attempts["errors"] >= 5:
                attempts["until"] = time() + 60
                attempts["errors"] = 0
                await self._save_attempts()
                raise ServiceValidationError("PA_LOCKED: Please wait before retrying")
            await self._save_attempts()
            raise ServiceValidationError("PA_PIN: Invalid code")
        if attempts["errors"] or attempts["until"]:
            attempts.update(errors=0, until=0)
            await self._save_attempts()

    async def _save_attempts(self):
        # Never persist submitted digits, service data or per-user identifiers.
        try:
            await attempt_store(self.hass, self.unique_id).async_save(
                dict(self._attempts)
            )
        except (OSError, HomeAssistantError):
            # A disk problem must not prevent a valid disarm. Keep the in-memory limit.
            _LOGGER.warning("Unable to persist the Protect Alarm attempt counter")

    @staticmethod
    def _check_age(reviewed_at):
        # The two UIs timestamp their review. Native HA services have no dialog.
        if reviewed_at is not None and not -5 <= time() - reviewed_at <= 35:
            raise ServiceValidationError("PA_EXPIRED: Review expired or clock differs")

    async def _execute(
        self,
        action,
        *,
        opened=(),
        tampered=(),
        tamper_unknown=(),
        code=None,
        generation=None,
        expected=None,
        reviewed_at=None,
    ):
        if self._removed or not self._settings["enabled"]:
            raise ServiceValidationError("PA_DISABLED: Control disabled")
        if self._guard.locked():
            raise ServiceValidationError("PA_BUSY: Command in progress")
        async with self._guard:
            context = self._context
            sources, pair, data = self._refresh()
            self._check_age(reviewed_at)
            if (generation is not None and generation != self._generation) or not data[
                "consistent"
            ]:
                raise ServiceValidationError(
                    "PA_CHANGED: Review the current panel state"
                )
            remaining = 12 - (monotonic() - self._sent_at)
            if self._sent_state == pair and remaining > 0:
                raise ServiceValidationError(
                    f"PA_WAIT_{int(remaining) + 1}: Previous command unconfirmed"
                )
            if action == "Disarm":
                profile = data["active"]
                if (
                    not profile
                    or data["status"] == "disarming"
                    or expected
                    and expected != profile
                ):
                    raise ServiceValidationError(
                        "PA_CHANGED: No unambiguous active profile"
                    )
                cycle = self._generation
                await self._authenticate(code)
                # The event loop continues to process Protect events during PIN verification.
                current, now, _ = self._refresh()
                if (
                    current != sources
                    or now != pair
                    or cycle != self._generation
                    or self._removed
                ):
                    raise ServiceValidationError(
                        "PA_CHANGED: The active profile changed"
                    )
                self._check_age(reviewed_at)
                service = "alarm_disarm"
            else:
                if action not in PROFILES or data["status"] != IDLE:
                    raise ServiceValidationError("PA_CHANGED: The panel is not ready")
                profile = action
                snapshot = data["checks"][profile]
                if snapshot["invalid"] or snapshot["unknown"]:
                    raise ServiceValidationError(
                        "PA_BLOCKED: Review unavailable or changed sensors"
                    )
                for field, confirmed in (
                    ("open", opened),
                    ("tamper", tampered),
                    ("tamper_unknown", tamper_unknown),
                ):
                    current_ids = [data["rows"][i]["id"] for i in snapshot[field]]
                    if sorted(current_ids) != sorted(confirmed):
                        raise ServiceValidationError(
                            "PA_CHANGED: Review sensor warnings"
                        )
                service = "alarm_arm_away"
            # Forward the original user context. Never forward the PIN to the raw profiles.
            self._sent_state = pair
            self._sent_at = monotonic()
            try:
                await self.hass.services.async_call(
                    "alarm_control_panel",
                    service,
                    {},
                    target={"entity_id": sources[profile]},
                    blocking=True,
                    context=context,
                )
            except (ServiceValidationError, ServiceNotFound) as error:
                self._sent_state = None
                raise ServiceValidationError("PA_REJECTED: Request refused") from error
            except (HomeAssistantError, TimeoutError, OSError) as error:
                # Transport failures can arrive after the NVR has accepted the command.
                raise HomeAssistantError("PA_UNCONFIRMED: Check Protect") from error
