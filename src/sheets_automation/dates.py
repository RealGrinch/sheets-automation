"""Date parsing for mixed spreadsheet exports."""

from __future__ import annotations

from datetime import date, datetime

_FORMATS_DAYFIRST = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d.%m.%Y",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%d.%m.%Y %H:%M",
    "%d.%m.%Y %H:%M:%S",
    "%m/%d/%Y",
)

_FORMATS_MONTHFIRST = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%d.%m.%Y",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%d.%m.%Y %H:%M",
    "%d.%m.%Y %H:%M:%S",
)


def parse_date(value: str, *, dayfirst: bool = True) -> date | None:
    """Parse a spreadsheet date string into a ``date``, or return None."""

    raw = value.strip()
    if not raw:
        return None
    formats = _FORMATS_DAYFIRST if dayfirst else _FORMATS_MONTHFIRST
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def format_iso(value: date) -> str:
    """Format a date as ISO-8601 calendar date."""

    return value.isoformat()
