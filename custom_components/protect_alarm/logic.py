"""Profile and sensor state machine. No network access or side effects."""

import hashlib
import hmac
import re
import secrets

NIGHT = "Night"
AWAY = "Away"
BOTH = "Night + Away"
PROFILES = (NIGHT, AWAY)
IDLE = "disarmed"
ACTIVE = "armed_away"
TRANSIENT = {"arming", "pending", "triggered", "disarming"}
CONTACT = {"opening", "garage_door", "door", "window"}
MOTION = {"motion", "occupancy", "presence"}


def valid_pin(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9]{4,8}", value) is not None


def protect_pin(value, salt=None):
    if not valid_pin(value):
        raise ValueError("Invalid PIN format")
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode(), bytes.fromhex(salt), 600_000)
    return {"salt": salt, "digest": digest.hex()}


def verify_pin(value, stored):
    return valid_pin(value) and hmac.compare_digest(
        protect_pin(value, stored["salt"])["digest"], stored["digest"]
    )


def combined(night, away):
    """Report a breach even when controls must be suspended."""
    if night == away == IDLE:
        return IDLE, "", True
    states = (night, away)
    known = all(s in (IDLE, ACTIVE) or s in TRANSIENT for s in states)
    unique = known and states.count(IDLE) == 1
    profile = (NIGHT if away == IDLE else AWAY) if unique else ""
    for urgent in ("triggered", "pending"):
        if urgent in states:
            return urgent, profile, unique
    if not unique:
        return "conflict" if known else "inconsistent", "", False
    state = night if profile == NIGHT else away
    if state == ACTIVE and profile == NIGHT:
        state = "armed_night"
    return state, profile, True


def checks(rows, profile):
    """Row indices keep the tablet payload small, even for long entity IDs."""
    result = {
        "total": 0,
        "open": [],
        "unknown": [],
        "invalid": [],
        "tamper": [],
        "tamper_unknown": [],
    }
    for index, row in enumerate(rows):
        if row["profile"] not in (profile, BOTH):
            continue
        if row.get("invalid"):
            result["invalid"].append(index)
        elif row["kind"] != "motion":
            result["total"] += 1
            if row["state"] == "on":
                result["open"].append(index)
            elif row["state"] != "off":
                result["unknown"].append(index)
        if row.get("tamper") == "on":
            result["tamper"].append(index)
        elif row.get("tamper") in ("unknown", "unavailable"):
            result["tamper_unknown"].append(index)
    return result


def review(rows, profile):
    result = checks(rows, profile)
    return (
        [rows[i]["id"] for i in result["open"]],
        [rows[i]["id"] for i in result["unknown"] + result["invalid"]],
    )


def initial_state(row):
    if row["tamper"] == "on":
        return "tamper"
    if row.get("invalid") or row["tamper"] in ("unknown", "unavailable"):
        return "unknown"
    return row["state"]


class Estimate:
    """Only an observed disarmed -> armed cycle can establish an estimate."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.profile = ""
        self.seen_off = False
        self.snapshot = None

    def observe(self, status, profile, rows):
        if not profile or self.profile and self.profile != profile:
            self.reset()
        if status == IDLE:
            self.seen_off = True
        elif status == "disarming":
            self.reset()
        elif profile:
            self.profile = profile
            if status in ("armed_night", ACTIVE) and self.seen_off:
                self.snapshot = {r.get("_key", r["id"]): initial_state(r) for r in rows}
                self.seen_off = False
            elif status in ("pending", "triggered"):
                self.seen_off = False
            elif status == "arming" and self.snapshot is not None:
                self.reset()
        for row in rows:
            row["initial"] = row["badge"] = ""
            if (
                status not in (ACTIVE, "armed_night", "pending", "triggered")
                or not profile
                or row["profile"] not in (profile, BOTH)
            ):
                continue
            row["initial"] = (self.snapshot or {}).get(row.get("_key", row["id"]), "")
            eligible = (
                row["initial"] == "off"
                and row["state"] in ("off", "on")
                and row["tamper"] in ("none", "off")
                and not row.get("invalid")
            )
            row["badge"] = profile if eligible else "check"
