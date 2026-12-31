"""Verify the optional history path on a disposable Home Assistant recorder."""

import asyncio
import tempfile
from datetime import UTC, datetime

from homeassistant import bootstrap, loader
from homeassistant.components import recorder
from homeassistant.core import HomeAssistant

from custom_components.protect_alarm.activity import motion_time, recent_activity


async def run(hass):
    loader.async_setup(hass)
    hass.config.skip_pip = True
    assert await bootstrap.async_from_config_dict(
        {
            "homeassistant": {
                "name": "History lab",
                "country": "IT",
                "time_zone": "Europe/Rome",
                "latitude": 0.0,
                "longitude": 0.0,
                "elevation": 0,
                "unit_system": "metric",
            },
            "recorder": {
                "commit_interval": 0,
                "exclude": {"entities": ["binary_sensor.hidden"]},
            },
        },
        hass,
    )
    await hass.async_start()
    assert "recorder" in hass.config.components
    ids = [
        "binary_sensor.door",
        "binary_sensor.pir",
        "binary_sensor.gap",
        "binary_sensor.hidden",
        "binary_sensor.restored",
    ]
    expected = {}
    for eid, states in zip(
        ids,
        [
            ["off", "on", "off", "on", "off"],
            ["off", "on", "off", "unavailable", "on", "off"],
            ["on", "off", "unknown", "on"],
            ["off", "on"],
            # HA restores registry entries as unavailable. Recorder strips the restored attribute.
            ["off", "unavailable", "on"],
        ],
        strict=True,
    ):
        previous = None
        for state in states:
            attrs = (
                {"restored": True}
                if eid.endswith(".restored") and state == "unavailable"
                else {}
            )
            hass.states.async_set(eid, state, attrs)
            if state == "on" and previous == "off" and eid in ids[:2]:
                expected[eid] = int(hass.states.get(eid).last_changed.timestamp())
            previous = state
    await hass.async_block_till_done()
    await recorder.get_instance(hass).async_block_till_done()
    actual = await recent_activity(hass, ids)
    assert actual == expected, (actual, expected)
    print("Recorder history, exclusions, startup and connection gaps OK")


if __name__ == "__main__":
    now = int(datetime.now(UTC).timestamp())
    for bad in [
        "unknown",
        "unavailable",
        None,
        "2026-01-01",
        "2099-12-01T10:00:00+00:00",
        "bad",
    ]:
        assert motion_time(bad, now) is None
    assert motion_time("2024-01-01T01:00:00+01:00", now) == 1704067200
    with tempfile.TemporaryDirectory() as folder:

        async def main():
            hass = HomeAssistant(folder)
            try:
                await run(hass)
            finally:
                await hass.async_stop(force=True)

        asyncio.run(main())
