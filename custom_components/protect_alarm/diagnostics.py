"""An allowlist prevents device names, sensor states and code material entering diagnostics."""

from .logic import BOTH, PROFILES


async def async_get_config_entry_diagnostics(hass, entry):
    rows = entry.data["sensors"]
    return {
        "config_version": entry.version,
        "sensor_count": len(rows),
        "visible_count": sum(bool(row["visible"]) for row in rows),
        "contacts": {
            p: sum(
                row["kind"] == "contact" and row["profile"] in (p, BOTH) for row in rows
            )
            for p in PROFILES
        },
    }
