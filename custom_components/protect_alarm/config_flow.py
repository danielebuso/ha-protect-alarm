"""Discover Protect panels and collect sensor assignments once per recorder."""

import json
from functools import lru_cache
from pathlib import Path

import probatio as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector as sel

from . import DOMAIN
from .logic import AWAY, BOTH, CONTACT, MOTION, NIGHT, protect_pin, valid_pin


def panels(hass):
    return {
        entry.entity_id: entry
        for entry in er.async_get(hass).entities.values()
        if entry.platform == "unifiprotect"
        and entry.domain == "alarm_control_panel"
        and entry.config_entry_id
        and entry.device_id
        and not entry.disabled
    }


def device(hass, registry_entry):
    if registry_entry and registry_entry.device_id:
        return dr.async_get(hass).async_get(registry_entry.device_id)
    return None


def device_class(hass, entry):
    state = hass.states.get(entry.entity_id)
    return (
        (state.attributes.get("device_class") if state else None)
        or entry.device_class
        or entry.original_device_class
    )


def discover(hass, source):
    suggestions = []
    for entry in er.async_entries_for_config_entry(er.async_get(hass), source):
        if (
            entry.domain != "binary_sensor"
            or entry.disabled
            or entry.platform != "unifiprotect"
        ):
            continue
        dev = device(hass, entry)
        model = (
            (dev.model_id or dev.model or "").lower().replace(" ", "-") if dev else ""
        )
        if (
            model.startswith(("usl-entry", "usl-motion", "up-sense"))
            and device_class(hass, entry) in CONTACT | MOTION
        ):
            suggestions.append(
                {"sensor": entry.entity_id, "profile": "None", "visible": True}
            )
    return sorted(suggestions, key=lambda r: r["sensor"])


def has_tamper(hass, entry):
    if not entry.device_id:
        return False
    return any(
        other.domain == "binary_sensor" and device_class(hass, other) == "tamper"
        for other in er.async_entries_for_device(er.async_get(hass), entry.device_id)
    )


def normalize(hass, source, rows):
    if not isinstance(rows, list) or len(rows) > 32:
        return None
    ids = set()
    clean = []
    for row in rows:
        if not isinstance(row, dict):
            return None
        sensor = row.get("sensor", "")
        entry = er.async_get(hass).async_get(sensor)
        if (
            not entry
            or entry.disabled
            or entry.domain != "binary_sensor"
            or entry.id in ids
        ):
            return None
        if entry.platform == "unifiprotect" and entry.config_entry_id != source:
            return None
        kind = device_class(hass, entry)
        if kind not in CONTACT | MOTION:
            return None
        ids.add(entry.id)
        name = (row.get("name") or "").strip()
        zone = (row.get("zone") or "").strip()
        if (
            len(name) > 80
            or len(zone) > 60
            or row.get("profile") not in (NIGHT, AWAY, BOTH, "None")
        ):
            return None
        clean.append(
            {
                "key": entry.id,
                "expects_tamper": has_tamper(hass, entry),
                "sensor": entry.entity_id,
                "profile": row["profile"],
                "name": name,
                "zone": zone,
                "visible": row.get("visible", True),
                "kind": "motion" if kind in MOTION else "contact",
            }
        )
    return clean


@lru_cache(maxsize=8)
def ui_strings(language):
    folder = Path(__file__).parent / "ui"
    code = language.lower().replace("_", "-").split("-")[0]
    path = folder / f"{code}.json"
    if not code.isalpha() or not path.is_file():
        path = folder / "en.json"
    return json.loads(path.read_bytes())


def selector(strings):

    return sel.ObjectSelector(
        sel.ObjectSelectorConfig(
            multiple=True,
            label_field="sensor",
            description_field="profile",
            fields={
                "sensor": {
                    "label": strings["sensor"],
                    "required": True,
                    "selector": sel.EntitySelector({"domain": "binary_sensor"}),
                },
                "profile": {
                    "label": strings["estimatedProfile"],
                    "required": True,
                    "default": "None",
                    "selector": sel.SelectSelector(
                        {
                            "options": [
                                {
                                    "value": "None",
                                    "label": strings["displayOnly"],
                                },
                                *[
                                    {"value": v, "label": v}
                                    for v in (NIGHT, AWAY, BOTH)
                                ],
                            ]
                        }
                    ),
                },
                "name": {
                    "label": strings["optionalName"],
                    "selector": sel.TextSelector(),
                },
                "zone": {
                    "label": strings["optionalArea"],
                    "selector": sel.TextSelector(),
                },
                "visible": {
                    "label": strings["showInOverview"],
                    "default": True,
                    "selector": sel.BooleanSelector(),
                },
            },
        )
    )


class ProtectAlarmFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1
    current = None
    _offered_profiles = None
    _offered_sensors = None
    _repaired = None

    async def async_step_reconfigure(self, user_input=None):
        self.current = self._get_reconfigure_entry()
        return await self.async_step_user(user_input)

    def _available(self, old):
        if not old:
            return {}
        registry = er.async_get(self.hass)
        configured = {row["key"] for row in old["sensors"]}
        return {
            row["sensor"]: row
            for row in discover(self.hass, old["source"])
            if registry.async_get(row["sensor"]).id not in configured
        }

    async def async_step_user(self, user_input=None):
        candidates = panels(self.hass)
        if len(candidates) < 2:
            return self.async_abort(reason="no_profiles")
        old = self.current.data if self.current else {}
        available = self._available(old)
        errors = {}
        if user_input is not None:
            n, a = (candidates.get(user_input.get(key)) for key in ("night", "away"))
            code = user_input.get("pin", "")
            again = user_input.get("confirm", "")
            additions = user_input.get("add_sensors", [])
            if (
                not n
                or not a
                or n.id == a.id
                or n.device_id != a.device_id
                or n.config_entry_id != a.config_entry_id
            ):
                errors["base"] = "bad_pair"
            elif self._offered_profiles is not None and any(
                self._offered_profiles.get(e.entity_id) != e.id for e in (n, a)
            ):
                errors["base"] = "changed"
            elif old and old["source"] != n.config_entry_id:
                errors["base"] = "wrong_recorder"
            elif any(eid not in available for eid in additions) or len(
                set(additions)
            ) != len(additions):
                errors["base"] = "invalid_sensors"
            elif not user_input["name"].strip() or len(user_input["name"].strip()) > 70:
                errors["name"] = "bad_name"
            elif (not old or code or again) and (not valid_pin(code) or code != again):
                errors["pin"] = "invalid_pin"
            else:
                await self.async_set_unique_id(n.config_entry_id)
                if self.current:
                    self._abort_if_unique_id_mismatch()
                else:
                    self._abort_if_unique_id_configured()
                verifier = (
                    await self.hass.async_add_executor_job(protect_pin, code)
                    if code
                    else old["verifier"]
                )
                self.settings = {
                    "name": user_input["name"].strip(),
                    "night": n.id,
                    "away": a.id,
                    "source": n.config_entry_id,
                    "enabled": user_input.get("enabled", False),
                    "verifier": verifier,
                }
                self.additions = [available[eid] for eid in additions]
                return await self.async_step_sensors()
        self._offered_profiles = {eid: e.id for eid, e in candidates.items()}
        form = {
            vol.Required(
                "name",
                default=old.get(
                    "name",
                    (
                        await self.hass.async_add_executor_job(
                            ui_strings, self.hass.config.language
                        )
                    )["homeAlarm"],
                ),
            ): sel.TextSelector()
        }
        possible = {
            key: [eid for eid in candidates if eid.endswith("_" + key)]
            for key in ("night", "away")
        }
        single_pair = (
            all(len(ids) == 1 for ids in possible.values())
            and len(
                {
                    (candidates[ids[0]].device_id, candidates[ids[0]].config_entry_id)
                    for ids in possible.values()
                }
            )
            == 1
        )
        for key in ("night", "away"):
            suggested = next(
                (eid for eid, e in candidates.items() if old.get(key) == e.id), None
            )
            if not old and single_pair:
                suggested = possible[key][0]
            field = (
                vol.Required(key, default=suggested) if suggested else vol.Required(key)
            )
            form[field] = sel.EntitySelector(
                {"include_entities": list(candidates), "domain": "alarm_control_panel"}
            )
        if available:
            form[vol.Optional("add_sensors")] = sel.EntitySelector(
                {
                    "multiple": True,
                    "include_entities": list(available),
                    "domain": "binary_sensor",
                }
            )
        for key in ("pin", "confirm"):
            field = vol.Optional(key) if old else vol.Required(key)
            form[field] = sel.TextSelector({"type": sel.TextSelectorType.PASSWORD})
        form[vol.Required("enabled", default=old.get("enabled", False))] = (
            sel.BooleanSelector()
        )
        return self.async_show_form(
            step_id="reconfigure" if old else "user",
            data_schema=vol.Schema(form),
            errors=errors,
        )

    def _identity(self):
        # Never substitute a different registry entry just because its entity_id matches.
        return {
            e.entity_id: (e.id, device_class(self.hass, e))
            for e in er.async_get(self.hass).entities.values()
            if e.domain == "binary_sensor" and not e.disabled
        }

    def _still_valid(self, rows):
        registry = er.async_get(self.hass)
        night, away = (registry.async_get(self.settings[k]) for k in ("night", "away"))
        if any(
            not e
            or e.disabled
            or e.platform != "unifiprotect"
            or e.config_entry_id != self.settings["source"]
            or e.domain != "alarm_control_panel"
            for e in (night, away)
        ):
            return False
        return bool(
            night.device_id
            and night.device_id == away.device_id
            and night.id != away.id
            and normalize(self.hass, self.settings["source"], rows) == rows
        )

    async def async_step_repair(self, user_input=None):
        """Show one missing/changed entry at a time. Never preselect a replacement."""
        row = self._missing[0]
        if self._offered_sensors is None:
            self._offered_sensors = self._identity()
        errors = {}
        if user_input is not None:
            action = user_input.get("decision")
            eid = user_input.get("replacement")
            if action == "remove" and not eid:
                self._missing.pop(0)
            elif (
                action == "replace"
                and eid
                and self._offered_sensors.get(eid)
                and self._offered_sensors[eid] == self._identity().get(eid)
            ):
                # Retain presentation preferences only. Reassign profiles explicitly.
                self._repaired.append(
                    {
                        "sensor": eid,
                        "profile": "None",
                        "name": row["name"],
                        "zone": row["zone"],
                        "visible": row["visible"],
                    }
                )
                self._missing.pop(0)
            else:
                errors["base"] = "choose_replacement"
            if not self._missing:
                return await self.async_step_sensors()
            row = self._missing[0]
        return self.async_show_form(
            step_id="repair",
            errors=errors,
            description_placeholders={
                "name": row["name"] or row["sensor"],
                "entity": row["sensor"],
            },
            data_schema=vol.Schema(
                {
                    vol.Required("decision"): sel.SelectSelector(
                        {
                            "options": ["replace", "remove"],
                            "translation_key": "decision",
                        }
                    ),
                    vol.Optional("replacement"): sel.EntitySelector(
                        {"domain": "binary_sensor"}
                    ),
                }
            ),
        )

    async def async_step_sensors(self, user_input=None):
        errors = {}
        source = self.settings["source"]
        if user_input is not None:
            initial = user_input.get("sensors", [])
            rows = normalize(self.hass, source, initial)
            live = self._identity()
            if rows is None:
                errors["base"] = "invalid_sensors"
            elif self._offered_sensors is None or any(
                self._offered_sensors.get(r["sensor"]) != live.get(r["sensor"])
                for r in rows
            ):
                return self.async_abort(reason="changed")
            elif self.settings["enabled"] and not user_input.get("reviewed", False):
                errors["reviewed"] = "review"
            else:
                self._rows = rows
                return await self.async_step_summary()
        elif self.current:
            if self._repaired is None:
                self._missing = []
                self._repaired = []
                for row in self.current.data["sensors"]:
                    entry = er.async_get(self.hass).async_get(row["key"])
                    expected = CONTACT if row["kind"] == "contact" else MOTION
                    if (
                        not entry
                        or entry.disabled
                        or device_class(self.hass, entry) not in expected
                    ):
                        self._missing.append(row)
                        continue
                    self._repaired.append(
                        {k: row[k] for k in ("name", "zone", "profile", "visible")}
                        | {"sensor": entry.entity_id}
                    )
            if self._missing:
                return await self.async_step_repair()
            chosen = {row["sensor"] for row in self._repaired}
            initial = self._repaired + [
                row for row in self.additions if row["sensor"] not in chosen
            ]
        else:
            suggestions = discover(self.hass, source)
            initial = suggestions[:32]
            if len(suggestions) > 32:
                errors["base"] = "too_many"
        if self._offered_sensors is None:
            self._offered_sensors = self._identity()
        return await self._sensor_form(initial, errors)

    async def _sensor_form(self, initial, errors):
        form = {
            vol.Required("sensors", default=initial): selector(
                await self.hass.async_add_executor_job(
                    ui_strings, self.hass.config.language
                )
            )
        }
        if self.settings["enabled"]:
            form[vol.Required("reviewed", default=False)] = sel.BooleanSelector()
        return self.async_show_form(
            step_id="sensors",
            data_schema=vol.Schema(form),
            errors=errors,
            last_step=False,
        )

    async def async_step_summary(self, user_input=None):
        counts = {
            p: sum(
                r["kind"] == "contact" and r["profile"] in (profile, BOTH)
                for r in self._rows
            )
            for p, profile in (("night", NIGHT), ("away", AWAY))
        }
        empty = self.settings["enabled"] and not all(counts.values())
        errors = {}
        if user_input is not None:
            if user_input.get("edit"):
                return await self._edit_rows()
            if not empty or user_input.get("allow_empty"):
                return self._finish()
            errors["allow_empty"] = "confirm_empty"
        form = {vol.Optional("edit", default=False): sel.BooleanSelector()}
        if empty:
            form[vol.Required("allow_empty", default=False)] = sel.BooleanSelector()
        return self.async_show_form(
            step_id="summary",
            data_schema=vol.Schema(form),
            description_placeholders={k: str(v) for k, v in counts.items()},
            errors=errors,
            last_step=True,
        )

    async def _edit_rows(self):
        initial = [
            {k: r[k] for k in ("sensor", "name", "zone", "visible", "profile")}
            for r in self._rows
        ]
        return await self._sensor_form(initial, {})

    def _finish(self):
        if not self._still_valid(self._rows):
            return self.async_abort(reason="changed")
        data = {**self.settings, "sensors": self._rows}
        if self.current:
            return self.async_update_reload_and_abort(
                self.current, data=data, title=data["name"]
            )
        return self.async_create_entry(title=data["name"], data=data)
