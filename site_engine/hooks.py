"""Named helpers for values a selector + regex + date format can't produce on their own.

A settings file uses them by name, e.g.  AuctionDate = { find = "...", hook = "countdown_to_date" }.
Only functions registered here can be used: settings files never run arbitrary code.

Each hook takes the text found so far and returns the new text ("" = no value).
To add one: write a small function below, register it in HOOKS, and add a test.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Callable

_UNIT_SECONDS = {"d": 86400, "day": 86400, "days": 86400,
                 "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
                 "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
                 "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1}
_COUNTDOWN_RE = re.compile(r"(\d+)\s*([a-zA-Z]+)")
_CLOCK_RE = re.compile(r"^\s*(\d{1,3}):(\d{2}):(\d{2})\s*$")  # "02:45:28" = hours:minutes:seconds left


def countdown_to_date(text: str, now: datetime | None = None) -> str:
    """'1D, 3H, 34M' / '2 days 5 hours' / '02:45:28' (time left) -> end date as MM/DD/YYYY ('' if not a countdown)."""
    clock = _CLOCK_RE.match(text or "")
    if clock:
        hours, minutes, seconds = (int(g) for g in clock.groups())
        left = timedelta(hours=hours, minutes=minutes, seconds=seconds)
        return ((now or datetime.now()) + left).strftime("%m/%d/%Y")
    total = 0
    found = False
    for amount, unit in _COUNTDOWN_RE.findall(text or ""):
        seconds = _UNIT_SECONDS.get(unit.lower())
        if seconds is None:
            continue
        total += int(amount) * seconds
        found = True
    if not found:
        return ""
    return ((now or datetime.now()) + timedelta(seconds=total)).strftime("%m/%d/%Y")


_MONTH_DAY_RE = re.compile(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2})\b")   # "December 30", "Jan 5"
_DAY_MONTH_RE = re.compile(r"\b(\d{1,2})\s+([A-Za-z]{3,9})\b")      # "19 Jan" (UK sites)
_NUM_MONTH_DAY_RE = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])")  # "12/29" (US, no year)


def month_day_to_date(text: str, now: datetime | None = None) -> str:
    """'December 30' / 'Jan 5' / '19 Jan' / '12/29' (no year) -> MM/DD/YYYY. A date past by more than a week is next year."""
    text = text or ""
    candidates = [(m.group(1), m.group(2)) for m in _MONTH_DAY_RE.finditer(text)]
    candidates += [(m.group(2), m.group(1)) for m in _DAY_MONTH_RE.finditer(text)]
    candidates += [(m.group(1), m.group(2)) for m in _NUM_MONTH_DAY_RE.finditer(text)]
    now = now or datetime.now()
    for month, day in candidates:
        for fmt in ("%B %d %Y", "%b %d %Y", "%m %d %Y"):
            try:
                value = datetime.strptime(f"{month} {day} {now.year}", fmt)
            except ValueError:
                continue
            if value < now - timedelta(days=7):
                value = value.replace(year=now.year + 1)
            return value.strftime("%m/%d/%Y")
    return ""


_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_WEEKDAY_RE = re.compile(r"\b(" + "|".join(_WEEKDAYS) + r"|today|tomorrow)\b", re.IGNORECASE)


def weekday_to_date(text: str, now: datetime | None = None) -> str:
    """'Monday at 13:00' / 'Today' / 'Tomorrow' (within the coming week) -> MM/DD/YYYY.

    A weekday is the next one to come; today's weekday name means today.
    """
    match = _WEEKDAY_RE.search(text or "")
    if not match:
        return ""
    now = now or datetime.now()
    word = match.group(1).lower()
    if word == "today":
        days = 0
    elif word == "tomorrow":
        days = 1
    else:
        days = (_WEEKDAYS.index(word) - now.weekday()) % 7
    return (now + timedelta(days=days)).strftime("%m/%d/%Y")


def unix_time_to_date(text: str) -> str:
    """'1800364320' (seconds since 1970, UTC; milliseconds also accepted) -> MM/DD/YYYY."""
    match = re.search(r"\d{9,13}", text or "")
    if not match:
        return ""
    seconds = int(match.group(0))
    if seconds > 10**11:  # milliseconds
        seconds //= 1000
    return datetime.fromtimestamp(seconds, tz=timezone.utc).strftime("%m/%d/%Y")


def first_line(text: str) -> str:
    """Keep only the first non-empty line."""
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def digits(text: str) -> str:
    """Keep only the digits ('Lot # 0012' -> '0012')."""
    return re.sub(r"\D", "", text or "")


HOOKS: dict[str, Callable[[str], str]] = {
    "countdown_to_date": countdown_to_date,
    "month_day_to_date": month_day_to_date,
    "unix_time_to_date": unix_time_to_date,
    "weekday_to_date": weekday_to_date,
    "first_line": first_line,
    "digits": digits,
}
