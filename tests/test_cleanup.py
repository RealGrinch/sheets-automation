from pathlib import Path

import pandas as pd
import pytest

from sheets_automation.cleanup import clean_table, run_cleanup
from sheets_automation.config import AppConfig, CleanupConfig
from sheets_automation.exceptions import DataError


def test_clean_table_trims_normalizes_and_flags_bad_rows(
    messy_frame: pd.DataFrame, demo_config: AppConfig
) -> None:
    result = clean_table(messy_frame, demo_config.cleanup)

    assert result.input_rows == 5
    assert result.dropped_duplicates == 1
    assert "SO-3" not in set(result.clean["order_id"])
    assert "SO-4" not in set(result.clean["order_id"])
    assert list(result.clean["order_id"]) == ["SO-1", "SO-2"]
    assert result.clean.loc[0, "customer_name"] == "Buyer A"
    assert result.clean.loc[0, "phone"] == "+79165550101"
    assert result.clean.loc[0, "order_date"] == "2026-01-06"

    errors = set(result.issues["error"])
    assert "invalid email" in errors
    assert "unrecognized phone" in errors
    assert "unrecognized date" in errors
    assert "duplicate row" in set(result.issues["error"])


def test_run_cleanup_writes_outputs(demo_config: AppConfig) -> None:
    result = run_cleanup(demo_config.cleanup)
    clean_path = Path(demo_config.cleanup.output_path)
    report_path = Path(demo_config.cleanup.validation_report_path)
    assert clean_path.is_file()
    assert report_path.is_file()
    written = pd.read_csv(clean_path)
    assert len(written) == result.output_rows
    issues = pd.read_csv(report_path)
    assert not issues.empty


def test_missing_required_column_raises(messy_frame: pd.DataFrame) -> None:
    config = CleanupConfig(input_path=Path("missing.csv"))
    broken = messy_frame.drop(columns=["email"])
    with pytest.raises(DataError, match="missing columns"):
        clean_table(broken, config)
