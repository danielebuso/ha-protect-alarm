"""Observed activations, independent of the alarm and arming estimate."""

import logging
from datetime import timedelta

from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)


def activated(before, after):
    """Ignore startup, reconnections, attribute updates and the return to idle."""
    return (
        before is not None
        and after is not None
        and before.state == "off"
        and after.state == "on"
        and not before.attributes.get("restored")
        and not after.attributes.get("restored")
    )


def motion_time(value, now):
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        when = dt_util.parse_datetime(value)
        if when and when.tzinfo and 0 < (stamp := int(when.timestamp())) <= now:
            return stamp
    except (ValueError, OverflowError, OSError):
        pass
    return None


def last_activations(history):
    result = {}
    for eid, states in history.items():
        for i in range(len(states) - 1, 0, -1):
            if activated(states[i - 1], states[i]):
                result[eid] = int(states[i].last_changed.timestamp())
                break
    return result


def _read(hass, ids):
    # Recorder is optional. Do not import its dependencies in a minimal HA install.
    from homeassistant.components.recorder.history import get_significant_states

    end = dt_util.utcnow()
    found = {}
    # Bound memory on busy motion sensors. Stop querying a sensor once found.
    for _ in range(7):
        start = end - timedelta(days=1)
        history = get_significant_states(
            hass, start, end, entity_ids=ids, no_attributes=True
        )
        found.update(last_activations(history))
        ids = [eid for eid in ids if eid not in found]
        if not ids:
            break
        end = start
    return found


async def recent_activity(hass, ids):
    if not ids or "recorder" not in hass.config.components:
        return {}
    try:
        from homeassistant.components import recorder

        ids = [eid for eid in ids if recorder.is_entity_recorded(hass, eid)]
        if ids:
            return await recorder.get_instance(hass).async_add_executor_job(
                _read, hass, ids
            )
    except Exception:  # Recorder must never block monitoring or alarm controls.
        _LOGGER.warning(
            "Unable to read sensor history, using live events", exc_info=True
        )
    return {}
