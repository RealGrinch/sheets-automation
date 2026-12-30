"""Read and write tabular files used by the pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from sheets_automation.exceptions import DataError

SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xlsm"}


def read_table(path: Path | str) -> pd.DataFrame:
    """Load a CSV or Excel table as strings so cleanup can normalize values."""

    file_path = Path(path)
    if not file_path.is_file():
        raise DataError(f"Input file not found: {file_path}")
    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise DataError(f"Unsupported input format '{suffix}'. Use CSV or XLSX: {file_path}")
    try:
        if suffix == ".csv":
            frame = pd.read_csv(file_path, dtype=str, keep_default_na=False)
        else:
            frame = pd.read_excel(file_path, dtype=str, keep_default_na=False)
    except Exception as exc:  # pandas raises a variety of parser errors
        raise DataError(f"Failed to read {file_path}: {exc}") from exc
    frame.columns = [str(column).strip() for column in frame.columns]
    if frame.empty:
        raise DataError(f"Input table is empty: {file_path}")
    return frame


def write_csv(frame: pd.DataFrame, path: Path | str) -> Path:
    """Write a UTF-8 CSV, creating parent directories as needed."""

    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(file_path, index=False)
    return file_path


def ensure_columns(frame: pd.DataFrame, columns: list[str], *, context: str) -> None:
    """Raise DataError if required columns are missing."""

    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise DataError(f"{context}: missing columns {missing}")
