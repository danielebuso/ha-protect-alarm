"""Home Assistant bridge for the Protect alarm cards."""

from pathlib import Path

import probatio as vol
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import service
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

DOMAIN = "protect_alarm"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.ALARM_CONTROL_PANEL]


async def async_setup(hass, config):
    card = "protect-alarm-card.js"
    url = f"/protect_alarm/{card}"
    version = (await async_get_integration(hass, DOMAIN)).version
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(Path(__file__).parent / card), False)]
    )
    hass.data[DOMAIN] = {"url": f"{url}?v={version}", "entries": set(), "attempts": {}}
    # Entity services restrict targets to entities owned by this integration.
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        "arm",
        entity_domain=Platform.ALARM_CONTROL_PANEL,
        func="async_arm_reviewed",
        schema={
            vol.Required("profile"): vol.In(["Night", "Away"]),
            vol.Required("generation"): str,
            vol.Required("opened"): [cv.entity_id],
            vol.Optional("tampered", default=[]): [cv.entity_id],
            vol.Optional("tamper_unknown", default=[]): [cv.entity_id],
            vol.Optional("reviewed_at"): vol.Coerce(int),
        },
    )
    service.async_register_platform_entity_service(
        hass,
        DOMAIN,
        "disarm",
        entity_domain=Platform.ALARM_CONTROL_PANEL,
        func="async_disarm_reviewed",
        schema={
            vol.Required("profile"): vol.In(["Night", "Away"]),
            vol.Required("generation"): str,
            vol.Required("code"): str,
            vol.Optional("reviewed_at"): vol.Coerce(int),
        },
    )
    return True


def attempt_store(hass, entry_id):
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.attempts", private=True)


async def async_remove_entry(hass, entry):
    hass.data[DOMAIN]["attempts"].pop(entry.entry_id, None)
    await attempt_store(hass, entry.entry_id).async_remove()


async def async_setup_entry(hass, entry):
    attempts = hass.data[DOMAIN]["attempts"]
    if entry.entry_id not in attempts:
        stored = await attempt_store(hass, entry.entry_id).async_load()
        attempts[entry.entry_id] = stored or {"errors": 0, "until": 0}
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    data = hass.data[DOMAIN]
    if not data["entries"]:
        frontend.add_extra_js_url(hass, data["url"])
    data["entries"].add(entry.entry_id)
    return True


async def async_unload_entry(hass, entry):
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    data = hass.data[DOMAIN]
    data["entries"].discard(entry.entry_id)
    if not data["entries"]:
        frontend.remove_extra_js_url(hass, data["url"])
    return True
