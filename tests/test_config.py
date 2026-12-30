from pathlib import Path

import pytest

from sheets_automation.config import load_config
from sheets_automation.exceptions import ConfigError


def test_load_demo_config(demo_config_path: Path) -> None:
    config = load_config(demo_config_path)
    assert config.report.title == "Test Report"
    assert config.google_sheets.enabled is False


def test_missing_config_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")


def test_env_overrides_credentials(demo_config_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", "credentials/from-env.json")
    monkeypatch.setenv("SHEETS_SPREADSHEET_ID", "sheet-from-env")
    config = load_config(demo_config_path)
    assert config.google_sheets.credentials_path == Path("credentials/from-env.json")
    assert config.google_sheets.spreadsheet_id == "sheet-from-env"
