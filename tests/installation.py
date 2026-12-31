"""Exercise the actual HA flow, frontend resources and WS template transport on loopback."""

import argparse
import asyncio
import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch
from zipfile import ZipFile

from aiohttp import ClientSession
from aiohttp.test_utils import unused_port
from homeassistant import bootstrap, loader
from homeassistant import config_entries as ce
from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations

DOMAIN = "protect_alarm"


def fixtures(hass):
    raw = ce.ConfigEntry(
        domain="unifiprotect",
        title="Offline recorder",
        version=1,
        minor_version=1,
        data={},
        options={},
        unique_id="offline",
        source="user",
        subentries_data=[],
        discovery_keys=MappingProxyType({}),
    )
    # Only use the entity registry. There is deliberately no real recorder or account.
    hass.config_entries._entries[raw.entry_id] = raw

    def add(name, kind=None):
        dev = dr.async_get(hass).async_get_or_create(
            config_entry_id=raw.entry_id,
            identifiers={("unifiprotect", name if kind else "recorder")},
            name=name if kind else "Lab",
            model_id={"door": "USL-Entry-EU", "motion": "USL-Motion-EU", None: "UNVR"}[
                kind
            ],
        )
        entity = er.async_get(hass).async_get_or_create(
            "binary_sensor" if kind else "alarm_control_panel",
            "unifiprotect",
            name,
            config_entry=raw,
            suggested_object_id=name,
            device_id=dev.id,
            original_device_class=kind,
        )
        hass.states.async_set(
            entity.entity_id,
            "off" if kind else "disarmed",
            {"friendly_name": name, "device_class": kind},
        )
        return entity.entity_id

    return add


async def websocket(hass, session, base, entity, catalog, *, active_test=None):
    user = await hass.auth.async_create_user(
        "Local client", group_ids=[GROUP_ID_USER], local_only=True
    )
    assert not user.is_admin
    refresh = await hass.auth.async_create_refresh_token(user, client_id=base + "/")
    async with session.ws_connect(base + "/api/websocket") as ws:
        assert (await ws.receive_json())["type"] == "auth_required"
        await ws.send_json(
            {
                "type": "auth",
                "access_token": hass.auth.async_create_access_token(refresh),
            }
        )
        assert (await ws.receive_json())["type"] == "auth_ok"

        async def render(index, template):
            await ws.send_json(
                {
                    "id": index,
                    "type": "render_template",
                    "template": template,
                    "report_errors": True,
                }
            )
            ack = await ws.receive_json()
            assert ack.get("success"), ack
            message = await ws.receive_json()
            assert message["type"] == "event" and message["id"] == index, message
            return message["event"]["result"]

        choices = await render(1, catalog)
        assert choices == [[entity, "Allarme casa"]], choices
        current = await render(
            2,
            "{% set p='"
            + entity
            + "' %}{{ [states(p),state_attr(p,'protect_alarm')|to_json|from_json] if p in integration_entities('protect_alarm') else [] }}",
        )
        assert current[0] == "disarmed" and current[1]["version"] == 3

        async def command(index, action, **fields):
            await ws.send_json(
                {
                    "id": index,
                    "type": "call_service",
                    "domain": DOMAIN,
                    "service": action,
                    "target": {"entity_id": entity},
                    "service_data": {
                        "profile": "Away",
                        "reviewed_at": int(time.time()),
                        **fields,
                    },
                }
            )
            reply = await ws.receive_json()
            assert reply["type"] == "result" and reply["id"] == index, reply
            return reply["success"]

        generation = current[1]["generation"]
        if active_test is None:
            assert current[1]["enabled"] == 0 and len(current[1]["rows"]) == 1
            assert not await command(3, "arm", generation=generation, opened=[])
            print("Kiosk discovery, panel and read-only mode over HA WebSocket OK")
            return
        away, door = active_test
        sent = []
        original = hass.services.async_call

        async def route(domain, service, service_data=None, **kwargs):
            if domain == "alarm_control_panel":
                assert kwargs["target"] == {"entity_id": away} and not service_data
                assert kwargs["context"].user_id == user.id
                sent.append(service)
                return
            return await original(domain, service, service_data, **kwargs)

        with patch.object(type(hass.services), "async_call", side_effect=route):
            assert not await command(3, "arm", generation=generation, opened=[])
            assert not sent
            assert await command(
                4,
                "arm",
                generation=generation,
                opened=[door],
                tampered=[],
                tamper_unknown=[],
            )
            assert sent == ["alarm_arm_away"]
            hass.states.async_set(away, "armed_away")
            changed = await ws.receive_json()
            assert changed["id"] == 2 and changed["type"] == "event", changed
            status, panel = changed["event"]["result"]
            assert status == "armed_away" and panel["rows"][0]["initial"] == "on"
            assert not await command(5, "disarm", generation=generation, code="0185")
            assert await command(
                6, "disarm", generation=panel["generation"], code="0185"
            )
            assert sent == ["alarm_arm_away", "alarm_disarm"]
            print(
                "Standard HA user, WS arm and disarm, stale rejection and user context OK"
            )


async def check_labels(hass):
    for language, name in (("en", "Alarm name"), ("it", "Nome allarme")):
        labels = await async_get_translations(hass, language, "config", {DOMAIN})
        prefix = f"component.{DOMAIN}.config"
        assert labels[f"{prefix}.step.reconfigure.data.name"] == name
        for field in ("name", "night", "away", "pin", "confirm", "enabled"):
            assert (
                labels[f"{prefix}.step.reconfigure.data.{field}"]
                == labels[f"{prefix}.step.user.data.{field}"]
            )
        assert labels[f"{prefix}.error.changed"] == labels[f"{prefix}.abort.changed"]
        assert not any("[%key:" in text for text in labels.values())
    print("English and Italian HA configuration labels OK")


async def run(hass, port, catalog):
    loader.async_setup(hass)
    hass.config.skip_pip = True
    config = {
        "homeassistant": {
            "name": "Offline lab",
            "country": "IT",
            "time_zone": "Europe/Rome",
            "latitude": 0.0,
            "longitude": 0.0,
            "elevation": 0,
            "unit_system": "metric",
        },
        "http": {"server_host": "127.0.0.1", "server_port": port},
        "frontend": {},
        "lovelace": {"mode": "storage"},
    }
    assert await bootstrap.async_from_config_dict(config, hass)
    await hass.async_start()
    assert "frontend" in hass.config.components
    await hass.auth.async_create_user("Local owner", local_only=True)
    add = fixtures(hass)
    night = add("lab_night")
    away = add("lab_away")
    door = add("lab_entry", "door")
    flow = hass.config_entries.flow
    res = await flow.async_init(DOMAIN, context={"source": "user"})
    assert res["step_id"] == "user", res.get("errors")
    values = {
        "name": "Allarme casa",
        "night": night,
        "away": away,
        "pin": "0185",
        "confirm": "0185",
        "enabled": False,
    }
    res = await flow.async_configure(res["flow_id"], values)
    assert res["step_id"] == "sensors", res.get("errors")
    rows = [{"sensor": door, "profile": "Night + Away", "visible": True}]
    res = await flow.async_configure(res["flow_id"], {"sensors": rows})
    assert (
        res["step_id"] == "summary" and "allow_empty" not in res["data_schema"].schema
    )
    res = await flow.async_configure(res["flow_id"], {})
    assert res["type"] == "create_entry", res.get("errors")
    entry = res["result"]
    await hass.async_block_till_done()
    assert entry.state == ce.ConfigEntryState.LOADED, entry.state
    await check_labels(hass)
    entity = er.async_get(hass).async_get_entity_id(
        "alarm_control_panel", DOMAIN, entry.entry_id
    )
    assert entity and hass.states.get(entity).state == "disarmed"
    print("HA flow loaded", entity)
    url = hass.data[DOMAIN]["url"]
    manifest = (
        Path(hass.config.config_dir) / "custom_components" / DOMAIN / "manifest.json"
    )
    installed = json.loads(await hass.async_add_executor_job(manifest.read_bytes))
    assert url.endswith(f"?v={installed['version']}")
    assert url in hass.data[frontend.DATA_EXTRA_MODULE_URL].urls
    base = f"http://127.0.0.1:{port}"
    async with ClientSession() as session:
        async with session.get(base + url) as response:
            assert response.status == 200, response.status
            assert (
                await response.read()
                == (
                    Path(hass.config.config_dir)
                    / "custom_components"
                    / DOMAIN
                    / "protect-alarm-card.js"
                ).read_bytes()
            )
            print("HA frontend served the installed JS module", url)
        await websocket(hass, session, base, entity, catalog)
    registry = er.async_get(hass)
    areas = ar.async_get(hass)
    area = areas.async_create("Ingresso")
    dr.async_get(hass).async_update_device(
        registry.async_get(door).device_id, area_id=area.id
    )
    await hass.async_block_till_done()

    def row():
        return hass.states.get(entity).attributes[DOMAIN]["rows"][0]

    assert row()["zone"] == "Ingresso"
    areas.async_update(area.id, name="Entrata")
    hass.states.async_set(away, "armed_away")
    await hass.async_block_till_done()
    assert row()["zone"] == "Entrata" and row()["badge"] == "Away", row()
    newdoor = "binary_sensor.front_door"
    registry.async_update_entity(door, new_entity_id=newdoor)
    await hass.async_block_till_done()
    hass.states.async_set(newdoor, "on", {"device_class": "door"})
    await hass.async_block_till_done()
    assert (
        row()["id"] == newdoor and row()["initial"] == "off" and row()["state"] == "on"
    ), row()
    print("HA area and entity changes preserve the observed estimate")
    newaway = "alarm_control_panel.renamed_away"
    registry.async_update_entity(away, new_entity_id=newaway)
    await hass.async_block_till_done()
    hass.states.async_set(newaway, "disarmed")
    pir = add("corridor", "motion")
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "disarmed"
    previous = entry.data["verifier"]
    res = await flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    assert res["step_id"] == "reconfigure", res.get("errors")
    res = await flow.async_configure(
        res["flow_id"],
        {
            "name": "Allarme casa",
            "away": newaway,
            "night": night,
            "add_sensors": [pir],
            "enabled": True,
        },
    )
    assert res["step_id"] == "sensors", res.get("errors")
    proposed = res["data_schema"]({"reviewed": True})["sensors"]
    assert [r["sensor"] for r in proposed] == [newdoor, pir], proposed
    assert proposed[0]["profile"] == "Night + Away" and proposed[1]["profile"] == "None"
    proposed[1]["zone"] = "Notte"
    res = await flow.async_configure(
        res["flow_id"], {"sensors": proposed, "reviewed": True}
    )
    assert res["step_id"] == "summary"
    res = await flow.async_configure(res["flow_id"], {})
    assert res["type"] == "abort" and res["reason"] == "reconfigure_successful", res
    await hass.async_block_till_done()
    assert (
        entry.state == ce.ConfigEntryState.LOADED and entry.data["verifier"] == previous
    )
    assert hass.states.get(entity).attributes[DOMAIN]["rows"][1]["zone"] == "Notte"
    assert url in hass.data[frontend.DATA_EXTRA_MODULE_URL].urls
    res = await flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    assert "add_sensors" not in res["data_schema"].schema
    flow.async_abort(res["flow_id"])
    print("Reconfigure retained assignments and PIN, added one display-only sensor")
    async with ClientSession() as session:
        await websocket(
            hass, session, base, entity, catalog, active_test=(newaway, newdoor)
        )

    hass.states.async_set(newaway, "triggered")
    await hass.async_block_till_done()
    before = hass.states.get(entity).attributes[DOMAIN]["generation"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    restored = hass.states.get(entity)
    assert restored.state == "triggered"
    assert restored.attributes[DOMAIN]["generation"] != before
    assert restored.attributes[DOMAIN]["estimate_known"] == 0
    assert url in hass.data[frontend.DATA_EXTRA_MODULE_URL].urls
    print("Reload preserved the alarm and invalidated the old review and estimate")

    # Replacing a device is an explicit decision, including when HA reuses its name.
    async def edit():
        first = await flow.async_init(
            DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
        )
        return await flow.async_configure(
            first["flow_id"],
            {"name": "Allarme casa", "away": newaway, "night": night, "enabled": True},
        )

    async def submit(step, values):
        return await flow.async_configure(step["flow_id"], values)

    res = await edit()
    saved = entry.data["sensors"]
    old_key = registry.async_get(newdoor).id
    registry.async_remove(newdoor)
    hass.states.async_remove(newdoor)
    other = add("front_door", "door")
    await hass.async_block_till_done()
    assert other == newdoor and registry.async_get(other).id != old_key
    res = await submit(res, {"sensors": proposed, "reviewed": True})
    assert res["type"] == "abort" and res["reason"] == "changed"
    res = await edit()
    assert res["step_id"] == "repair"
    res = await submit(res, {"decision": "replace", "replacement": other})
    assert res["step_id"] == "sensors"
    assignments = res["data_schema"]({"reviewed": True})["sensors"]
    assert {r["sensor"]: r["profile"] for r in assignments} == {
        other: "None",
        pir: "None",
    }
    res = await submit(res, {"sensors": assignments, "reviewed": True})
    assert res["step_id"] == "summary" and res["description_placeholders"] == {
        "night": "0",
        "away": "0",
    }
    res = await submit(res, {"allow_empty": False})
    assert res["errors"]["allow_empty"] == "confirm_empty"
    res = await submit(res, {"edit": True, "allow_empty": False})
    assert res["step_id"] == "sensors"
    assignments[0]["profile"] = "Away"
    res = await submit(res, {"sensors": assignments, "reviewed": True})
    assert res["step_id"] == "summary"
    flow.async_abort(res["flow_id"])
    assert entry.data["sensors"] == saved
    res = await edit()
    res = await submit(res, {"decision": "remove"})
    assignments = res["data_schema"]({"reviewed": True})["sensors"]
    assert len(assignments) == 1 and assignments[0]["sensor"] == pir
    res = await submit(res, {"sensors": assignments, "reviewed": True})
    res = await submit(res, {"allow_empty": True})
    assert res["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert len(entry.data["sensors"]) == 1
    print("Registry identity, explicit repair, removal and zero-contact review OK")
    # Keep a stale editor from reusing a sensor that was replaced after review.
    res = await edit()
    res = await submit(res, {"sensors": assignments, "reviewed": True})
    assert res["step_id"] == "summary"
    registry.async_remove(pir)
    hass.states.async_remove(pir)
    await hass.async_block_till_done()
    res = await submit(res, {"allow_empty": True})
    assert res["type"] == "abort" and res["reason"] == "changed"
    print("Final registry validation rejected a changed sensor")
    return entity


async def main(use_package):
    # This fixture is also compared with the Java implementation in the paired build.
    catalog = (Path(__file__).parent / "catalog.jinja").read_text().strip()
    plugin = (
        Path(__file__).resolve().parents[2]
        / "kiosk-satellite-protect-alarm"
        / "src/protect/Panel.java"
    )
    if plugin.exists():
        part = plugin.read_text().split("String CATALOG =", 1)[1].split(";", 1)[0]
        assert catalog == "".join(re.findall(r'"([^"]+)"', part))
    with tempfile.TemporaryDirectory() as directory:
        root = Path(__file__).resolve().parents[1]
        if use_package:
            version = os.environ.get("PROTECT_ALARM_VERSION", "0.0.0")
            archive = root / "dist" / f"ha-protect-alarm-{version}.zip"
            with ZipFile(archive) as package:
                package.extractall(directory)
            installed = Path(directory) / "custom_components" / DOMAIN
            assert (
                json.loads((installed / "manifest.json").read_bytes())["version"]
                == version
            )
        else:
            shutil.copytree(
                root / "custom_components", Path(directory) / "custom_components"
            )
        hass = HomeAssistant(directory)
        try:
            async with asyncio.timeout(45):
                await run(hass, unused_port(), catalog)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", action="store_true")
    asyncio.run(main(parser.parse_args().package))
