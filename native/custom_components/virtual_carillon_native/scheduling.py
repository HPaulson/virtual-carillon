"""Evaluate local-time schedules without a server."""
from datetime import datetime

DAYS = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")


def matches(trigger: dict, now: datetime) -> bool:
    current = now.strftime("%H:%M")
    day = (now.weekday() + 1) % 7
    start, end = trigger.get("notBefore"), trigger.get("notAfter")
    overnight = bool(start and end and start > end)
    allowed = trigger.get("weekdays", list(DAYS))
    weekday_ok = DAYS[day] in allowed
    if overnight and current <= end:
        weekday_ok = DAYS[(day - 1) % 7] in allowed
    if not weekday_ok or current in trigger.get("excludedTimes", []):
        return False
    if overnight:
        if not (current >= start or current <= end):
            return False
    elif (start and current < start) or (end and current > end):
        return False
    frequency = trigger.get("frequency", "exact")
    if frequency == "hourly":
        return now.minute == 0
    if frequency == "every_15":
        return now.minute % 15 == 0
    if frequency == "every_30":
        return now.minute % 30 == 0
    return current in trigger.get("times", [trigger.get("time")])


def westminster_asset(config: dict, now: datetime) -> str | None:
    if not config.get("enabled"):
        return None
    cadence = config.get("cadence", "every_15")
    trigger = {**config, "frequency": cadence}
    if not matches(trigger, now):
        return None
    if now.minute == 0:
        return f"westminster-hour-{now.hour % 12 or 12}"
    return {15: "westminster-quarter", 30: "westminster-half",
            45: "westminster-three-quarter"}.get(now.minute)
