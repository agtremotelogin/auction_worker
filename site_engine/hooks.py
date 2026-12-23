"""Named helpers for values a selector + regex + date format can't produce on their own.

A settings file uses them by name, e.g.  AuctionDate = { find = "...", hook = "countdown_to_date" }.
Only functions registered here can be used: settings files never run arbitrary code.

Each hook takes the text found so far and returns the new text ("" = no value).
To add one: write a small function below, register it in HOOKS, and add a test.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Callable

_UNIT_SECONDS = {"d": 86400, "day": 86400, "days": 86400,
                 "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
                 "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
                 "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1}
_COUNTDOWN_RE = re.compile(r"(\d+)\s*([a-zA-Z]+)")


def countdown_to_date(text: str, now: datetime | None = None) -> str:
    """'1D, 3H, 34M' / '2 days 5 hours' (time left) -> end date as MM/DD/YYYY ('' if not a countdown)."""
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


_MONTH_DAY_RE = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})\b")


def month_day_to_date(text: str, now: datetime | None = None) -> str:
    """'December 30' / 'Jan 5' (no year) -> MM/DD/YYYY. A date already past by more than a week is next year."""
    match = _MONTH_DAY_RE.search(text or "")
    if not match:
        return ""
    now = now or datetime.now()
    month, day = match.group(1), match.group(2)
    for fmt in ("%B %d %Y", "%b %d %Y"):
        try:
            value = datetime.strptime(f"{month} {day} {now.year}", fmt)
            break
        except ValueError:
            continue
    else:
        return ""
    if value < now - timedelta(days=7):
        value = value.replace(year=now.year + 1)
    return value.strftime("%m/%d/%Y")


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
    "first_line": first_line,
    "digits": digits,
}
