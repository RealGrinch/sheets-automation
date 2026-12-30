from datetime import date

from sheets_automation.dates import parse_date


def test_parse_common_formats() -> None:
    assert parse_date("2026-01-06") == date(2026, 1, 6)
    assert parse_date("06.01.2026") == date(2026, 1, 6)
    assert parse_date("06/01/2026", dayfirst=True) == date(2026, 1, 6)
    assert parse_date("01/06/2026", dayfirst=False) == date(2026, 1, 6)


def test_parse_invalid_dates() -> None:
    assert parse_date("31.02.2026") is None
    assert parse_date("not-a-date") is None
    assert parse_date("") is None
