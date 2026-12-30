"""Phone number normalization for mixed spreadsheet exports."""

from __future__ import annotations

import re

_NON_DIGIT = re.compile(r"\D+")


def normalize_phone(value: str, default_region: str = "RU") -> str | None:
    """Return an E.164-like number, or None if the value cannot be normalized.

    Supported inputs include spaced national numbers, leading 8 for Russia,
    and already-international values that start with ``+``.
    """

    raw = value.strip()
    if not raw:
        return None

    has_plus = raw.startswith("+")
    digits = _NON_DIGIT.sub("", raw)
    if not digits:
        return None

    region = default_region.upper()
    if region == "RU":
        normalized = _normalize_ru(digits, has_plus=has_plus)
        if normalized:
            return normalized
    if region == "US":
        normalized = _normalize_us(digits, has_plus=has_plus)
        if normalized:
            return normalized

    if has_plus and 8 <= len(digits) <= 15:
        return f"+{digits}"
    if 10 <= len(digits) <= 15:
        return f"+{digits}"
    return None


def _normalize_ru(digits: str, *, has_plus: bool) -> str | None:
    if len(digits) == 11 and digits.startswith("8"):
        return f"+7{digits[1:]}"
    if len(digits) == 11 and digits.startswith("7"):
        return f"+{digits}"
    if len(digits) == 10 and digits.startswith("9"):
        return f"+7{digits}"
    if has_plus and digits.startswith("7") and len(digits) == 11:
        return f"+{digits}"
    return None


def _normalize_us(digits: str, *, has_plus: bool) -> str | None:
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    if len(digits) == 10:
        return f"+1{digits}"
    if has_plus and digits.startswith("1") and len(digits) == 11:
        return f"+{digits}"
    return None
