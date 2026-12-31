"""In-process HA lab. No HTTP listener, no real Protect connection."""

import asyncio
import json
import tempfile
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant import bootstrap, loader
from homeassistant import config_entries as ce
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component

from custom_components import protect_alarm as pa
from custom_components.protect_alarm import config_flow as cf
from custom_components.protect_alarm.logic import Estimate, combined, review


def offline_cases():
    cases = (
        "unknown",
        "unavailable",
        "disarmed",
        "arming",
        "armed_away",
        "pending",
        "triggered",
        "disarming",
    )
    for n in cases:
        for a in cases:
            status, profile, ok = combined(n, a)
            if "triggered" in (n, a):
                assert status == "triggered"
            elif "pending" in (n, a):
                assert status == "pending"
            if ok:
                assert "disarmed" in (n, a) and all(
                    v not in ("unknown", "unavailable") for v in (n, a)
                )
            else:
                assert not profile
    r = {
        "kind": "contact",
        "profile": "Night",
        "id": "binary_sensor.test",
        "state": "off",
        "tamper": "off",
        "visible": 0,
    }
    for value in ("unknown", "on", "off"):
        estimate = Estimate()
        estimate.observe("armed_night", "Night", [r])
        assert r["badge"] == "check"
        estimate.observe("disarmed", "", [r])
        r["state"] = value
        estimate.observe("armed_night", "Night", [r])
        r["state"] = "off"
        estimate.observe("armed_night", "Night", [r])
        assert r["badge"] == ("Night" if value == "off" else "check")
        r["tamper"] = "on"
        estimate.observe("armed_night", "Night", [r])
        assert r["badge"] == "check"
        r["tamper"] = "off"
        estimate.observe("armed_away", "Away", [r])
        assert not r["badge"]
    r["state"] = "on"
    assert review([r], "Night") == ([r["id"]], [])
    assert review([r], "Away") == ([], [])
    print("64 profile pairs, cold start, hidden contacts and tamper OK")


def entry(domain, data, unique_id):
    return ce.ConfigEntry(
        domain=domain,
        version=1,
        minor_version=1,
        title="Lab alarm",
        source="user",
        data=data,
        options={},
        subentries_data=[],
        unique_id=unique_id,
        discovery_keys=MappingProxyType({}),
    )


async def lab(directory):
    hass = HomeAssistant(directory)
    loader.async_setup(hass)
    hass.config_entries = ce.ConfigEntries(hass, {})
    hass.config.skip_pip = True
    assert await bootstrap.async_load_base_functionality(hass)
    hass.config.language = "it"
    raw = entry("unifiprotect", {}, "lab")
    hass.config_entries._entries[raw.entry_id] = raw

    def add(domain, name, device, model, state, kind=None):
        dev = dr.async_get(hass).async_get_or_create(
            config_entry_id=raw.entry_id,
            identifiers={("unifiprotect", device)},
            model_id=model,
            name=device,
        )
        row = er.async_get(hass).async_get_or_create(
            domain,
            "unifiprotect",
            name,
            suggested_object_id=name,
            config_entry=raw,
            device_id=dev.id,
            original_device_class=kind,
        )
        hass.states.async_set(
            row.entity_id, state, {"device_class": kind, "friendly_name": name}
        )
        return row.entity_id

    alarm = "alarm_control_panel"
    n, a = [
        add(alarm, "lab_" + name, "lab", "UNVR", "disarmed")
        for name in ("night", "away")
    ]
    door = add("binary_sensor", "entry", "door", "USL-Entry-EU", "off", "door")
    pir = add("binary_sensor", "pir", "pir", "USL-Motion-EU", "off", "motion")
    add("sensor", "battery", "door", "USL-Entry-EU", "94", "battery")
    add("binary_sensor", "tamper", "door", "USL-Entry-EU", "off", "tamper")
    add("binary_sensor", "camera_motion", "camera", "G5", "off", "motion")
    assert set(cf.panels(hass)) == {n, a}
    sensors = cf.discover(hass, raw.entry_id)
    assert [r["sensor"] for r in sensors] == [door, pir]
    assert cf.selector(cf.ui_strings("it"))(sensors) == sensors
    assert all(r["profile"] == "None" for r in sensors)
    sensors[0].update(profile="Night + Away", zone="Piano terra", name="Finestra")
    sensors[1].update(profile="Away")
    assert cf.normalize(hass, raw.entry_id, sensors * 2) is None
    flow = cf.ProtectAlarmFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    flow.flow_id = "lab"
    choices = {
        "name": "Allarme casa",
        "night": n,
        "away": a,
        "pin": "0185",
        "confirm": "0185",
        "enabled": True,
    }
    assert (await flow.async_step_user())["step_id"] == "user"
    assert (await flow.async_step_user(choices | {"away": n}))["errors"]
    assert (await flow.async_step_user(choices | {"pin": "0011"}))["errors"]
    second = await flow.async_step_user(choices)
    assert second["step_id"] == "sensors"
    second["data_schema"]({"sensors": sensors, "reviewed": True})
    assert (await flow.async_step_sensors({"sensors": sensors}))["errors"]
    summary = await flow.async_step_sensors({"sensors": sensors, "reviewed": True})
    assert summary["step_id"] == "summary" and summary["description_placeholders"] == {
        "night": "1",
        "away": "1",
    }
    data = (await flow.async_step_summary({}))["data"]
    assert "pin" not in data and "confirm" not in data
    print("HA config flow and sensor discovery OK")
    panel = entry(pa.DOMAIN, data, raw.entry_id)
    hass.config_entries._entries[panel.entry_id] = panel
    hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
    await async_setup_component(hass, alarm, {})
    mock = SimpleNamespace(version="0.2.0b1")
    with patch.object(pa, "async_get_integration", AsyncMock(return_value=mock)):
        assert await pa.async_setup(hass, {})
    hass.config.components.add(pa.DOMAIN)
    with patch.object(frontend, "add_extra_js_url") as add_js:
        async with panel.setup_lock:
            await pa.async_setup_entry(hass, panel)
        assert add_js.called
    await hass.async_block_till_done()
    bridge = next(iter(hass.data[alarm].entities))

    def sample():
        return hass.states.get(bridge.entity_id).attributes[pa.DOMAIN]

    assert sample()["status"] == "disarmed"
    print("Bridge loaded", bridge.entity_id)
    target = {"entity_id": bridge.entity_id}
    sent = []
    fixtures = {}
    original = hass.services.async_call

    async def route(domain, service, service_data=None, **kwargs):
        destination = kwargs.get("target", {}).get("entity_id")
        if destination in (n, a):
            assert domain == alarm and not service_data
            sent.append((service, destination))
            return
        return await original(domain, service, service_data, **kwargs)

    async def update(eid, state):
        hass.states.async_set(eid, state, dict(hass.states.get(eid).attributes))
        await hass.async_block_till_done()

    async def reject(coro):
        previous = len(sent)
        try:
            await coro
        except ServiceValidationError:
            pass
        else:
            raise AssertionError("Unexpected acceptance")
        assert len(sent) == previous

    def command(service, **kwargs):
        return original(
            pa.DOMAIN if service in ("arm", "disarm") else alarm,
            service,
            kwargs,
            target=target,
            blocking=True,
        )

    def snap(key):
        template = Template(
            "{% set p='"
            + bridge.entity_id
            + "' %}{{ [states(p),state_attr(p,'protect_alarm')|to_json|from_json] if p in integration_entities('protect_alarm') else [] }}",
            hass,
        )
        values = template.async_render()
        assert values and values[1] == sample()
        fixtures[key] = json.loads(json.dumps(values))

    with patch.object(type(hass.services), "async_call", side_effect=route):
        snap("off")
        await update("binary_sensor.tamper", "on")
        snap("tamper")
        await reject(
            command(
                "arm", profile="Night", generation=sample()["generation"], opened=[]
            )
        )
        await update("binary_sensor.tamper", "unavailable")
        snap("noTamperData")
        await reject(
            command(
                "arm",
                profile="Night",
                generation=sample()["generation"],
                opened=[],
                tampered=[door],
            )
        )
        await update("binary_sensor.tamper", "off")
        await reject(
            command(
                "arm",
                profile="Night",
                generation=sample()["generation"],
                opened=[],
                reviewed_at=1,
            )
        )
        await update(door, "on")
        snap("open")
        await reject(command("alarm_arm_night"))
        await reject(command("arm", profile="Night", generation="old", opened=[door]))
        generation = sample()["generation"]
        await reject(command("arm", profile="Night", generation=generation, opened=[]))
        await command("arm", profile="Night", generation=generation, opened=[door])
        assert sent == [("alarm_arm_away", n)]
        await reject(
            command("arm", profile="Night", generation=generation, opened=[door])
        )
        await update(n, "arming")
        assert not sample()["estimate_known"]
        await update(n, "armed_away")
        assert (
            sample()["status"] == "armed_night"
            and sample()["rows"][0]["badge"] == "check"
        )
        await update(door, "off")
        snap("closedLater")
        assert sample()["rows"][0]["initial"] == "on"
        assert sample()["rows"][0]["badge"] == "check"
        await reject(command("alarm_disarm", code="7899"))
        current = sample()["generation"]
        await reject(
            command("disarm", profile="Night", generation=generation, code="0185")
        )
        await reject(command("disarm", profile="Away", generation=current, code="0185"))
        await command("disarm", profile="Night", generation=current, code="0185")
        assert sent[-1] == ("alarm_disarm", n)
        await update(n, "disarmed")
        await update(door, "unavailable")
        snap("unknown")
        await reject(command("alarm_arm_away"))
        await update(door, "off")
        await update(pir, "on")
        await command("alarm_arm_away")
        assert sent[-1] == ("alarm_arm_away", a)
        await update(a, "armed_away")
        snap("away")
        assert [r["badge"] for r in sample()["rows"]] == ["Away", "check"]
        await update(a, "disarmed")
        await update(n, "armed_away")
        snap("night")
        assert sample()["rows"][0]["badge"] == "Night"
        await reject(
            command("disarm", profile="Night", generation=current, code="0185")
        )

        async def change_while_verifying(code):
            await update(n, "disarmed")
            await update(n, "armed_away")

        with patch.object(bridge, "_authenticate", change_while_verifying):
            await reject(
                command(
                    "disarm",
                    profile="Night",
                    generation=sample()["generation"],
                    code="0185",
                )
            )
        await update(n, "triggered")
        snap("triggered")
        await update(a, "armed_away")
        snap("conflict")
        assert sample()["status"] == "triggered" and not sample()["consistent"]
        await reject(command("alarm_disarm", code="0185"))
        await update(a, "disarmed")
        assert not sample()["estimate_known"]
        for _ in range(5):
            await reject(command("alarm_disarm", code="9999"))
        await reject(command("alarm_disarm", code="0185"))
        assert len(sent) == 3
        await update(n, "disarmed")
        await reject(command("arm", profile="Night", generation=generation, opened=[]))
        await command(
            "arm", profile="Night", generation=sample()["generation"], opened=[]
        )
        assert sent[-1] == ("alarm_arm_away", n)
        await update(n, "armed_away")
        await update(n, "disarmed")
        bridge._settings = {**data, "enabled": False}
        await reject(command("arm", profile="Night", generation=generation, opened=[]))
        await reject(command("alarm_arm_night"))
        await update(n, "armed_away")
        await reject(command("alarm_disarm", code="0185"))
    import os

    if destination := os.getenv("PROTECT_FIXTURES"):
        Path(destination).write_text(json.dumps(fixtures, indent=2))
    print(
        "HA services, profile changes, Jinja transport, PIN, estimates and interlocks OK"
    )
    await hass.data[alarm].async_unload_entry(panel)
    await hass.async_block_till_done()
    await hass.async_stop(force=True)


if __name__ == "__main__":
    offline_cases()
    with tempfile.TemporaryDirectory() as directory:
        asyncio.run(lab(directory))
