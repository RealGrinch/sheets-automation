from pathlib import Path

import pandas as pd
import pytest

from sheets_automation.exceptions import DataError
from sheets_automation.io import read_table


def test_read_csv_and_xlsx(tmp_path: Path, sales_frame: pd.DataFrame) -> None:
    csv_path = tmp_path / "sales.csv"
    xlsx_path = tmp_path / "sales.xlsx"
    sales_frame.to_csv(csv_path, index=False)
    sales_frame.to_excel(xlsx_path, index=False)
    csv_frame = read_table(csv_path)
    xlsx_frame = read_table(xlsx_path)
    assert list(csv_frame.columns) == list(sales_frame.columns)
    assert len(xlsx_frame) == len(sales_frame)


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="not found"):
        read_table(tmp_path / "absent.csv")
