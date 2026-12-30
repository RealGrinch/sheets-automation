"""YAML configuration models and loader."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator

from sheets_automation.exceptions import ConfigError


class ReportConfig(BaseModel):
    """Settings for building a formatted Excel report."""

    input_path: Path
    output_path: Path = Path("output/sales_report.xlsx")
    title: str = "Sales Report"
    date_column: str = "order_date"
    category_column: str = "category"
    amount_column: str = "amount"
    quantity_column: str = "quantity"
    currency_symbol: str = "$"
    chart_title: str = "Monthly revenue"
    preview_image_path: Path | None = Path("docs/sample_monthly_revenue.png")


class CleanupConfig(BaseModel):
    """Settings for tabular cleanup and the validation report."""

    input_path: Path
    output_path: Path = Path("output/orders_clean.csv")
    validation_report_path: Path = Path("output/validation_report.csv")
    trim_strings: bool = True
    dedupe_keys: list[str] = Field(default_factory=lambda: ["order_id"])
    keep: Literal["first", "last"] = "first"
    date_columns: list[str] = Field(default_factory=lambda: ["order_date"])
    phone_columns: list[str] = Field(default_factory=lambda: ["phone"])
    email_columns: list[str] = Field(default_factory=lambda: ["email"])
    required_columns: list[str] = Field(
        default_factory=lambda: ["order_id", "customer_name", "email", "order_date", "amount"]
    )
    numeric_columns: list[str] = Field(default_factory=lambda: ["amount", "quantity"])
    date_dayfirst: bool = True
    default_phone_region: str = "RU"


class GoogleSheetsConfig(BaseModel):
    """Optional Google Sheets sync. Disabled by default and unused in tests."""

    enabled: bool = False
    credentials_path: Path = Path("credentials/service_account.json")
    spreadsheet_id: str = ""
    worksheet_name: str = "Report"
    source: Literal["report_data", "clean_data"] = "report_data"

    @field_validator("spreadsheet_id", mode="before")
    @classmethod
    def _empty_none(cls, value: object) -> object:
        return "" if value is None else value


class AppConfig(BaseModel):
    """Root configuration loaded from YAML, with optional environment overrides."""

    report: ReportConfig
    cleanup: CleanupConfig
    google_sheets: GoogleSheetsConfig = Field(default_factory=GoogleSheetsConfig)


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"Config root must be a mapping: {path}")
    return raw


def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    sheets = dict(data.get("google_sheets") or {})
    credentials = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    spreadsheet_id = os.getenv("SHEETS_SPREADSHEET_ID")
    if credentials:
        sheets["credentials_path"] = credentials
    if spreadsheet_id:
        sheets["spreadsheet_id"] = spreadsheet_id
    data = dict(data)
    data["google_sheets"] = sheets
    return data


def load_config(path: Path | str) -> AppConfig:
    """Load and validate application config from a YAML file."""

    config_path = Path(path)
    data = _apply_env_overrides(_read_yaml(config_path))
    try:
        return AppConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(f"Invalid config {config_path}: {exc}") from exc
