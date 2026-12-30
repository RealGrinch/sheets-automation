"""Shared fixtures. Tests never touch the network."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from sheets_automation.config import AppConfig, load_config


@pytest.fixture
def sales_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_id": ["SO-1", "SO-2", "SO-3", "SO-4"],
            "order_date": ["2026-01-06", "2026-01-20", "2026-02-03", "2026-02-18"],
            "category": ["Electronics", "Office", "Electronics", "Furniture"],
            "product": ["Hub", "Paper", "Mouse", "Chair"],
            "region": ["North", "South", "East", "West"],
            "channel": ["web", "retail", "partner", "web"],
            "quantity": ["2", "3", "1", "1"],
            "unit_price": ["49.00", "8.50", "29.00", "189.00"],
            "amount": ["98.00", "25.50", "29.00", "189.00"],
        }
    )


@pytest.fixture
def messy_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_id": ["SO-1", "SO-2", "SO-3", "SO-2", "SO-4"],
            "customer_name": ["  Buyer A ", "Buyer B", "Buyer C", "Buyer B", "Buyer D"],
            "email": [
                "a@example.com",
                "b@example.com",
                "bad-email",
                "b@example.com",
                "d@example.com",
            ],
            "phone": [
                "8 (916) 555-01-01",
                "+7 916 555-01-02",
                "123",
                "+7 916 555-01-02",
                "89165550104",
            ],
            "order_date": ["06.01.2026", "2026-01-08", "08/01/2026", "2026-01-08", "31.02.2026"],
            "category": ["Electronics", "Office", "Furniture", "Office", "Software"],
            "quantity": ["2", "3", "1", "3", "1"],
            "amount": ["98.00", "25.50", "189.00", "25.50", "79.00"],
        }
    )


@pytest.fixture
def demo_config_path(tmp_path: Path, sales_frame: pd.DataFrame, messy_frame: pd.DataFrame) -> Path:
    sales_path = tmp_path / "sales.csv"
    messy_path = tmp_path / "messy.csv"
    sales_frame.to_csv(sales_path, index=False)
    messy_frame.to_csv(messy_path, index=False)
    config = {
        "report": {
            "input_path": str(sales_path),
            "output_path": str(tmp_path / "report.xlsx"),
            "title": "Test Report",
            "preview_image_path": str(tmp_path / "chart.png"),
        },
        "cleanup": {
            "input_path": str(messy_path),
            "output_path": str(tmp_path / "clean.csv"),
            "validation_report_path": str(tmp_path / "validation.csv"),
        },
        "google_sheets": {
            "enabled": False,
            "credentials_path": str(tmp_path / "missing.json"),
            "spreadsheet_id": "",
            "worksheet_name": "Report",
            "source": "clean_data",
        },
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


@pytest.fixture
def demo_config(demo_config_path: Path) -> AppConfig:
    return load_config(demo_config_path)
