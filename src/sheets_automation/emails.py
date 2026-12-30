"""Lightweight email checks for spreadsheet validation."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def is_valid_email(value: str) -> bool:
    """Return True if the value looks like a simple email address."""

    return bool(_EMAIL.fullmatch(value.strip()))
