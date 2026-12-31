"""Black-box scenarios for Protect Alarm, using a local HA registry and a fake recorder.

Pass PROTECT_ALARM_SRC=/path/to/ha-protect-alarm to test another working tree.
Requires the same dependencies as tests/lab.py and tests/installation.py.
"""

import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

ROOT = Path(
    os.environ.get(
        "PROTECT_ALARM_SRC",
        Path(__file__).resolve().parents[1],
    )
)
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from installation import fixtures  # noqa: E402
from lab import entry  # noqa: E402

from custom_components import protect_alarm as pa  # noqa: E402
from custom_components.protect_alarm import config_flow as cf  # noqa: E402

ALARM = "alarm_control_panel"


class Review(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        h = self.hass = HomeAssistant(directory.name)
        self.addAsyncCleanup(h.async_stop, force=True)
        loader.async_setup(h)
        h.config.skip_pip = True
        h.config_entries = config_entries.ConfigEntries(h, {})
        self.assertTrue(await bootstrap.async_load_base_functionality(h))
        self.registry = er.async_get(h)
        add = self.add_sensor = fixtures(h)
        self.night = add("test_night")
        self.away = add("test_away")
        self.door = add("test_contact", "door")
        self.pir = add("test_motion", "motion")
        source = self.registry.async_get(self.night).config_entry_id
        self.source = source
        rows = cf.normalize(
            h,
            source,
            [
                {
                    "sensor": self.door,
                    "profile": "Night + Away",
                    "visible": False,
                    "name": "Finestra",
                },
                {"sensor": self.pir, "profile": "Away", "visible": True},
            ],
        )
        self.config = entry(
            pa.DOMAIN,
            {
                "name": "Test",
                "night": self.registry.async_get(self.night).id,
                "away": self.registry.async_get(self.away).id,
                "source": source,
                "enabled": True,
                "verifier": await h.async_add_executor_job(cf.protect_pin, "0185"),
                "sensors": rows,
            },
            source,
        )
        h.config_entries._entries[self.config.entry_id] = self.config
        h.http = SimpleNamespace(async_register_static_paths=AsyncMock())
        await async_setup_component(h, ALARM, {})
        with patch.object(
            pa,
            "async_get_integration",
            AsyncMock(return_value=SimpleNamespace(version="test")),
        ):
            await pa.async_setup(h, {})
        h.config.components.add(pa.DOMAIN)
        with patch.object(frontend, "add_extra_js_url"):
            async with self.config.setup_lock:
                await pa.async_setup_entry(h, self.config)
        await h.async_block_till_done()
        self.panel = next(iter(h.data[ALARM].entities))
        self.addAsyncCleanup(h.data[ALARM].async_unload_entry, self.config)
        self.original = h.services.async_call
        self.forward = AsyncMock(return_value=None)

        async def route(domain, service, service_data=None, **kwargs):
            if domain == ALARM:
                self.assertIn(kwargs["target"]["entity_id"], {self.night, self.away})
                self.assertFalse(service_data)
                return await self.forward(service, kwargs["target"]["entity_id"])
            return await self.original(domain, service, service_data, **kwargs)

        self.enterContext(
            patch.object(type(h.services), "async_call", side_effect=route)
        )
        self.assertEqual(self.data()["status"], "disarmed")

    def data(self):
        return self.hass.states.get(self.panel.entity_id).attributes[pa.DOMAIN]

    async def update(self, eid, state, **attrs):
        prev = self.hass.states.get(eid)
        self.hass.states.async_set(eid, state, {**prev.attributes, **attrs})
        await self.hass.async_block_till_done()

    async def command(self, action="arm", profile="Night", generation=None):
        args = {
            "profile": profile,
            "generation": generation or self.data()["generation"],
        }
        if action == "arm":
            args["opened"] = []
        else:
            args["code"] = "0185"
        await self.original(
            pa.DOMAIN,
            action,
            args,
            target={"entity_id": self.panel.entity_id},
            blocking=True,
        )

    async def test_diagnostics_allowlist(self):
        from custom_components.protect_alarm.diagnostics import (
            async_get_config_entry_diagnostics,
        )

        diagnostics = await async_get_config_entry_diagnostics(self.hass, self.config)
        self.assertEqual(
            diagnostics,
            {
                "config_version": 1,
                "sensor_count": 2,
                "visible_count": 1,
                "contacts": {"Night": 1, "Away": 1},
            },
        )

    async def test_sensor_activity(self):
        from datetime import UTC, datetime, timedelta

        def row(eid):
            return next(r for r in self.data()["rows"] if r["id"] == eid)

        await self.update(self.door, "on")
        self.assertNotIn("event_at", row(self.door))  # hidden
        await self.update(self.door, "off")
        self.panel._settings = {
            **self.panel._settings,
            "sensors": [
                {**r, "visible": True} for r in self.panel._settings["sensors"]
            ],
        }
        self.panel._activations.clear()
        # The same entity ID may have belonged to a different device previously.
        created = int(self.registry.async_get(self.door).created_at.timestamp())
        with patch(
            "custom_components.protect_alarm.alarm_control_panel.recent_activity",
            return_value={self.door: created - 60},
        ):
            await self.panel._restore_activity(dict(self.panel._activity_ids))
        self.assertNotIn("event_at", row(self.door))
        await self.update(self.door, "unavailable")
        await self.update(self.door, "on")
        self.assertNotIn("event_at", row(self.door))
        await self.update(self.door, "off")
        await self.update(self.door, "on", restored=True)
        self.assertNotIn("event_at", row(self.door))
        await self.update(self.door, "off", restored=False)
        await self.update(self.door, "on")
        opened = row(self.door)["event_at"]
        self.assertEqual(
            opened, int(self.hass.states.get(self.door).last_changed.timestamp())
        )
        await self.update(self.door, "off")
        self.assertEqual(row(self.door)["event_at"], opened)
        self.assertEqual(row(self.door)["event_source"], "ha")
        self.panel._activations.clear()
        with patch(
            "custom_components.protect_alarm.alarm_control_panel.recent_activity",
            return_value={self.door: opened},
        ):
            await self.panel._restore_activity(dict(self.panel._activity_ids))
        self.assertEqual(row(self.door)["event_at"], opened)
        # A late recorder response must not overwrite live observations.
        with patch(
            "custom_components.protect_alarm.alarm_control_panel.recent_activity",
            return_value={self.door: opened - 100},
        ):
            await self.panel._restore_activity(dict(self.panel._activity_ids))
        self.assertEqual(row(self.door)["event_at"], opened)

        def timestamp(sensor, key):
            device_id = self.registry.async_get(sensor).device_id
            return self.registry.async_get_or_create(
                "sensor",
                "unifiprotect",
                "lab_" + key,
                config_entry=self.hass.config_entries.async_get_entry(self.source),
                device_id=device_id,
                original_device_class="timestamp",
                suggested_object_id="renamed_" + key,
            ).entity_id

        contact = timestamp(self.door, "door_last_trip_time")
        native = timestamp(self.pir, "motion_last_trip_time")
        when = datetime.now(UTC) - timedelta(minutes=6)
        for eid in (contact, native):
            self.hass.states.async_set(
                eid, when.isoformat(), {"device_class": "timestamp"}
            )
        await self.hass.async_block_till_done()
        self.assertEqual(row(self.door)["event_at"], opened)
        self.assertEqual(row(self.pir)["event_source"], "protect")
        self.assertEqual(row(self.pir)["event_at"], int(when.timestamp()))
        await self.update(native, "unavailable")
        self.assertNotIn("event_at", row(self.pir))
        await self.update(self.pir, "on")
        await self.update(self.pir, "off")
        self.assertEqual(row(self.pir)["event_source"], "ha")
        await self.update(native, (datetime.now(UTC) + timedelta(days=1)).isoformat())
        self.assertEqual(row(self.pir)["event_source"], "ha")
        self.forward.assert_not_awaited()

    async def test_full_panel(self):
        import json
        from time import perf_counter

        add_sensor = self.add_sensor
        contacts = [add_sensor(f"perimeter_{i}", "door") for i in range(32)]
        self.panel._settings = {
            **self.config.data,
            "sensors": cf.normalize(
                self.hass,
                self.source,
                [
                    {
                        "sensor": eid,
                        "profile": "Night + Away",
                        "zone": f"Zona {i % 5}",
                        "name": f"Finestra {i}",
                    }
                    for i, eid in enumerate(contacts)
                ],
            ),
        }
        self.panel._bind()
        await self.hass.async_block_till_done()
        start = perf_counter()
        for i, eid in enumerate(contacts):
            await self.update(eid, "on")
        duration = perf_counter() - start
        result = self.data()
        payload = len(json.dumps(["disarmed", result], ensure_ascii=False).encode())
        self.assertEqual(len(result["rows"]), 32)
        self.assertEqual(len(result["checks"]["Away"]["open"]), 32)
        self.assertLess(payload, 30000)
        print(
            f"32 sensor updates on the local HA loop: {duration * 1000:.1f} ms, payload {payload} bytes"
        )
        with self.assertRaises(ServiceValidationError):
            await self.command()
        self.forward.assert_not_awaited()

    async def test_disarm_after_rename_and_sensor_tracking(self):
        generation = self.data()["generation"]
        self.registry.async_update_entity(
            self.panel.entity_id, new_entity_id="alarm_control_panel.entrance"
        )
        await self.hass.async_block_till_done()
        self.assertNotEqual(generation, self.data()["generation"])
        with self.assertRaises(ServiceValidationError):
            await self.command(generation=generation)
        self.registry.async_update_entity(
            self.door, new_entity_id="binary_sensor.renamed_door"
        )
        await self.hass.async_block_till_done()
        self.hass.states.async_set(
            "binary_sensor.renamed_door", "on", {"device_class": "door"}
        )
        await self.hass.async_block_till_done()
        self.assertEqual(self.data()["checks"]["Night"]["open"], [0])
        await self.update(self.night, "triggered")
        await self.command("disarm")
        self.forward.assert_awaited_once_with("alarm_disarm", self.night)

    async def test_indeterminate_result_keeps_interlock(self):
        from homeassistant.exceptions import HomeAssistantError

        self.forward.side_effect = TimeoutError()
        with self.assertRaisesRegex(HomeAssistantError, "PA_UNCONFIRMED"):
            await self.command()
        with self.assertRaisesRegex(ServiceValidationError, "PA_WAIT_"):
            await self.command()
        self.assertEqual(self.forward.await_count, 1)

    async def test_removed_source_preserves_pending(self):
        await self.update(self.away, "pending")
        self.registry.async_remove(self.night)
        await self.hass.async_block_till_done()
        self.assertEqual(self.data()["status"], "pending")
        self.assertFalse(self.data()["consistent"])
        with self.assertRaises(ServiceValidationError):
            await self.command("disarm", "Away")
        self.forward.assert_not_awaited()

    async def test_stale_review_expired(self):
        await self.update(self.night, "armed_away")
        with self.assertRaisesRegex(ServiceValidationError, "PA_EXPIRED"):
            await self.original(
                pa.DOMAIN,
                "disarm",
                {
                    "profile": "Night",
                    "code": "0185",
                    "reviewed_at": 1,
                    "generation": self.data()["generation"],
                },
                target={"entity_id": self.panel.entity_id},
                blocking=True,
            )
        self.forward.assert_not_awaited()

    async def test_tamper_confirmation_must_match(self):
        dev = self.registry.async_get(self.door).device_id
        button = self.registry.async_get_or_create(
            "binary_sensor",
            "unifiprotect",
            "tamper_case",
            device_id=dev,
            config_entry=self.hass.config_entries.async_get_entry(self.source),
            original_device_class="tamper",
        )
        self.hass.states.async_set(button.entity_id, "on", {"device_class": "tamper"})
        await self.hass.async_block_till_done()
        self.assertEqual(self.data()["checks"]["Night"]["tamper"], [0])
        with self.assertRaises(ServiceValidationError):
            await self.command()
        payload = {
            "profile": "Night",
            "generation": self.data()["generation"],
            "opened": [],
            "tampered": [self.door],
        }
        await self.update(button.entity_id, "unavailable")
        self.assertEqual(self.data()["checks"]["Night"]["tamper_unknown"], [0])
        with self.assertRaises(ServiceValidationError):
            await self.original(
                pa.DOMAIN,
                "arm",
                payload,
                target={"entity_id": self.panel.entity_id},
                blocking=True,
            )
        self.forward.assert_not_awaited()
        await self.update(button.entity_id, "on")
        await self.original(
            pa.DOMAIN,
            "arm",
            payload,
            target={"entity_id": self.panel.entity_id},
            blocking=True,
        )
        self.forward.assert_awaited_once()
        await self.update(button.entity_id, "unavailable")
        await self.update(self.night, "armed_away")
        self.assertEqual(self.data()["rows"][0]["badge"], "check")

    async def test_lockout_saved_without_digits(self):
        await self.update(self.away, "armed_away")
        for _ in range(5):
            with self.assertRaises(ServiceValidationError):
                await self.original(
                    pa.DOMAIN,
                    "disarm",
                    {
                        "profile": "Away",
                        "code": "1234",
                        "generation": self.data()["generation"],
                    },
                    target={"entity_id": self.panel.entity_id},
                    blocking=True,
                )
        record = await pa.attempt_store(self.hass, self.config.entry_id).async_load()
        self.assertEqual(set(record), {"errors", "until"})
        self.assertGreater(record["until"], 0)
        with self.assertRaisesRegex(ServiceValidationError, "PA_LOCKED"):
            await self.command("disarm", "Away")
        self.forward.assert_not_awaited()

    async def test_triggered_even_when_peer_disabled(self):
        await self.update(self.night, "triggered")
        self.registry.async_update_entity(
            self.away, disabled_by=er.RegistryEntryDisabler.USER
        )
        await self.hass.async_block_till_done()
        self.assertFalse(self.data()["consistent"])
        self.assertEqual(self.data()["status"], "triggered")
        self.assertEqual(self.hass.states.get(self.panel.entity_id).state, "triggered")

    async def test_rename_unified_panel(self):
        new = "alarm_control_panel.renamed_panel"
        self.registry.async_update_entity(self.panel.entity_id, new_entity_id=new)
        await self.hass.async_block_till_done()
        self.assertEqual(self.panel.entity_id, new)
        try:
            await self.command()
        except ServiceValidationError as exc:
            self.fail(f"Valid command refused after rename: {exc}")
        self.forward.assert_awaited_once_with("alarm_arm_away", self.night)

    async def test_motion_reclassified_as_open_door(self):
        await self.update(self.pir, "on", device_class="door")
        try:
            await self.command(profile="Away")
        except ServiceValidationError:
            pass
        self.forward.assert_not_awaited()

    async def test_different_sensor_with_reused_id_needs_consent(self):
        registry = self.registry
        old = registry.async_get(self.door)
        registry.async_remove(self.door)
        self.hass.states.async_remove(self.door)
        replacement = registry.async_get_or_create(
            "binary_sensor",
            "unifiprotect",
            "replacement_unique",
            suggested_object_id="test_contact",
            config_entry=self.hass.config_entries.async_get_entry(self.source),
            original_device_class="door",
        )
        self.assertNotEqual(old.id, replacement.id)
        self.assertEqual(old.entity_id, replacement.entity_id)
        self.hass.states.async_set(
            replacement.entity_id, "off", {"device_class": "door"}
        )
        await self.hass.async_block_till_done()
        self.assertEqual(self.data()["rows"][0]["state"], "unknown")
        flow = cf.ProtectAlarmFlow()
        flow.hass = self.hass
        flow.current = self.config
        flow.settings = self.config.data
        flow.additions = []
        result = await flow.async_step_sensors()
        if result.get("errors") or result.get("step_id") != "sensors":
            return
        defaults = result["data_schema"]({"reviewed": True})["sensors"]
        candidate = cf.normalize(self.hass, self.source, defaults)
        self.assertFalse(
            any(
                row["key"] == replacement.id and row["profile"] != "None"
                for row in candidate or []
            ),
            "An unselected replacement inherited the original profile",
        )

    async def test_retry_after_definite_pre_dispatch_rejection(self):
        await self.update(self.night, "triggered")
        self.forward.side_effect = [
            ServiceValidationError("Test validation rejected before dispatch"),
            None,
        ]
        with self.assertRaises(ServiceValidationError):
            await self.command("disarm")
        try:
            await self.command("disarm")
        except ServiceValidationError as exc:
            self.fail(f"Retry blocked after pre-dispatch failure: {exc}")
        self.assertEqual(self.forward.await_count, 2)

    async def test_hidden_open_door_is_checked(self):
        await self.update(self.door, "on")
        with self.assertRaises(ServiceValidationError):
            await self.command()
        self.forward.assert_not_awaited()

    async def test_previous_cycle_is_rejected(self):
        await self.update(self.night, "armed_away")
        old = self.data()["generation"]
        await self.update(self.night, "disarmed")
        await self.update(self.night, "armed_away")
        with self.assertRaises(ServiceValidationError):
            await self.command("disarm", generation=old)
        self.forward.assert_not_awaited()


if __name__ == "__main__":
    unittest.main(verbosity=2)
