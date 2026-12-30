from sheets_automation.phones import normalize_phone


def test_normalize_russian_numbers() -> None:
    assert normalize_phone("8 (916) 555-01-01") == "+79165550101"
    assert normalize_phone("+7 916 555-01-02") == "+79165550102"
    assert normalize_phone("9165550103") == "+79165550103"
    assert normalize_phone("89165550104") == "+79165550104"


def test_normalize_rejects_short_values() -> None:
    assert normalize_phone("123") is None
    assert normalize_phone("") is None
    assert normalize_phone("   ") is None
