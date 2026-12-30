from collections.abc import Sequence

import pandas as pd
import pytest

from sheets_automation.config import AppConfig
from sheets_automation.exceptions import SyncError
from sheets_automation.sheets import frame_to_rows, sync_to_sheets


class FakeGateway:
    def __init__(self) -> None:
        self.headers: list[str] = []
        self.rows: list[list[object]] = []

    def replace_table(self, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
        self.headers = list(headers)
        self.rows = [list(row) for row in rows]


def test_frame_to_rows_converts_timestamps() -> None:
    frame = pd.DataFrame({"order_date": [pd.Timestamp("2026-01-06")], "amount": [10]})
    headers, rows = frame_to_rows(frame)
    assert headers == ["order_date", "amount"]
    assert rows == [["2026-01-06", 10]]


def test_sync_disabled_raises(demo_config: AppConfig) -> None:
    with pytest.raises(SyncError, match="disabled"):
        sync_to_sheets(demo_config, gateway=FakeGateway())


def test_sync_uses_gateway_without_network(demo_config: AppConfig, tmp_path) -> None:
    clean_path = tmp_path / "clean.csv"
    pd.DataFrame({"order_id": ["SO-1"], "amount": ["10"]}).to_csv(clean_path, index=False)
    enabled = demo_config.model_copy(
        update={
            "google_sheets": demo_config.google_sheets.model_copy(
                update={"enabled": True, "source": "clean_data"}
            ),
            "cleanup": demo_config.cleanup.model_copy(update={"output_path": clean_path}),
        }
    )
    gateway = FakeGateway()
    rows = sync_to_sheets(enabled, gateway=gateway)
    assert rows == 1
    assert gateway.headers == ["order_id", "amount"]
    assert gateway.rows == [["SO-1", "10"]]
