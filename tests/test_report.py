from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from sheets_automation.config import AppConfig
from sheets_automation.report import build_tables, run_report


def test_build_tables_aggregates_revenue(sales_frame: pd.DataFrame, demo_config: AppConfig) -> None:
    tables = build_tables(sales_frame, demo_config.report)
    assert tables.summary["order_count"] == 4
    assert tables.summary["total_revenue"] == 341.5
    assert tables.summary["top_category"] == "Furniture"
    assert list(tables.by_month["month"]) == ["2026-01", "2026-02"]
    assert "Total" in tables.pivot.index
    assert "Total" in tables.pivot.columns


def test_run_report_writes_formatted_workbook(demo_config: AppConfig) -> None:
    result = run_report(demo_config.report)
    path = Path(result.output_path)
    assert path.is_file()
    assert result.preview_path is not None
    assert result.preview_path.is_file()

    workbook = load_workbook(path)
    assert workbook.sheetnames == ["Summary", "Transactions", "Pivot"]

    transactions = workbook["Transactions"]
    assert transactions.freeze_panes == "A2"
    assert transactions.auto_filter.ref is not None
    assert transactions.conditional_formatting._cf_rules

    summary = workbook["Summary"]
    assert summary["B2"].value == "Test Report"
    assert len(summary._charts) == 1

    pivot = workbook["Pivot"]
    assert pivot.freeze_panes == "B4"
    assert pivot["A3"].value == "category"
