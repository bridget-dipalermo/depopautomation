"""
Peak time scheduler — determines whether now is a good time to post on Depop.

Depop traffic peaks on weekday evenings (6–10pm) and all day on weekends.
When PEAK_POSTING_ENABLED=true, listings are only posted during configured peak hours.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def is_peak_time(peak_hours: list[int], timezone_str: str) -> bool:
    """Return True if the current hour is within peak posting hours."""
    tz = ZoneInfo(timezone_str)
    now = datetime.now(tz)
    return now.hour in peak_hours


def next_peak_window(peak_hours: list[int], timezone_str: str) -> datetime:
    """Return the datetime of the next peak window start."""
    tz = ZoneInfo(timezone_str)
    now = datetime.now(tz)
    sorted_hours = sorted(peak_hours)

    # Look for the next peak hour today
    for hour in sorted_hours:
        if hour > now.hour:
            return now.replace(hour=hour, minute=0, second=0, microsecond=0)

    # No peak window left today — find first peak hour tomorrow
    tomorrow = now + timedelta(days=1)
    return tomorrow.replace(hour=sorted_hours[0], minute=0, second=0, microsecond=0)


def seconds_until_next_peak(peak_hours: list[int], timezone_str: str) -> int:
    """Return seconds until the next peak window starts."""
    nxt = next_peak_window(peak_hours, timezone_str)
    tz = ZoneInfo(timezone_str)
    now = datetime.now(tz)
    return max(0, int((nxt - now).total_seconds()))


def format_next_window(peak_hours: list[int], timezone_str: str) -> str:
    """Human-readable description of the next peak window."""
    nxt = next_peak_window(peak_hours, timezone_str)
    tz = ZoneInfo(timezone_str)
    now = datetime.now(tz)
    delta = nxt - now

    hours_away = int(delta.total_seconds() // 3600)
    time_str = nxt.strftime("%-I:%M %p %Z")

    if hours_away == 0:
        return f"starting now ({time_str})"
    elif hours_away < 24:
        return f"{time_str} (~{hours_away}h from now)"
    else:
        return f"{nxt.strftime('%A')} at {time_str}"
