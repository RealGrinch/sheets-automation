"""Optional Google Sheets sync via gspread and a service account."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import pandas as pd

from sheets_automation.config import AppConfig, GoogleSheetsConfig
from sheets_automation.exceptions import SyncError
from sheets_automation.io import read_table


class WorksheetGateway(Protocol):
    """Minimal worksheet API so tests can stub Google Sheets."""

    def replace_table(self, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
        """Replace worksheet contents with a header row and data rows."""


class GspreadGateway:
    """gspread-backed worksheet writer."""

    def __init__(self, credentials_path: Path, spreadsheet_id: str, worksheet_name: str) -> None:
        self._credentials_path = credentials_path
        self._spreadsheet_id = spreadsheet_id
        self._worksheet_name = worksheet_name

    def replace_table(self, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
        try:
            import gspread
            from google.oauth2.service_account import Credentials
        except ImportError as exc:  # pragma: no cover - dependency is declared
            raise SyncError("gspread and google-auth are required for sync") from exc

        if not self._credentials_path.is_file():
            raise SyncError(
                f"Service account file not found: {self._credentials_path}. "
                "Set google_sheets.credentials_path or GOOGLE_APPLICATION_CREDENTIALS."
            )
        if not self._spreadsheet_id:
            raise SyncError(
                "spreadsheet_id is empty. Set google_sheets.spreadsheet_id "
                "or SHEETS_SPREADSHEET_ID."
            )

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        credentials = Credentials.from_service_account_file(
            str(self._credentials_path),
            scopes=scopes,
        )
        client = gspread.authorize(credentials)
        spreadsheet = client.open_by_key(self._spreadsheet_id)
        try:
            worksheet = spreadsheet.worksheet(self._worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=self._worksheet_name,
                rows=max(len(rows) + 1, 2),
                cols=max(len(headers), 1),
            )
        payload = [list(headers), *[list(row) for row in rows]]
        worksheet.clear()
        worksheet.update(payload, value_input_option="USER_ENTERED")


def frame_to_rows(frame: pd.DataFrame) -> tuple[list[str], list[list[object]]]:
    """Convert a DataFrame into Google Sheets payload rows."""

    headers = [str(column) for column in frame.columns]
    rows: list[list[object]] = []
    for record in frame.itertuples(index=False):
        converted: list[object] = []
        for value in record:
            if isinstance(value, pd.Timestamp):
                converted.append(value.date().isoformat())
            elif pd.isna(value):
                converted.append("")
            else:
                converted.append(value.item() if hasattr(value, "item") else value)
        rows.append(converted)
    return headers, rows


def load_sync_frame(config: AppConfig) -> pd.DataFrame:
    """Load the table selected by google_sheets.source."""

    source = config.google_sheets.source
    if source == "clean_data":
        path = Path(config.cleanup.output_path)
        if not path.is_file():
            raise SyncError(f"Clean data not found at {path}. Run `sheets-automation clean` first.")
        return read_table(path)

    report_path = Path(config.report.output_path)
    if report_path.is_file():
        frame = pd.read_excel(report_path, sheet_name="Transactions")
        return frame
    raw = read_table(config.report.input_path)
    return raw


def sync_to_sheets(
    config: AppConfig,
    gateway: WorksheetGateway | None = None,
) -> int:
    """Upload the selected table to Google Sheets. Returns the number of data rows."""

    sheets: GoogleSheetsConfig = config.google_sheets
    if not sheets.enabled:
        raise SyncError(
            "Google Sheets sync is disabled. Set google_sheets.enabled: true in the YAML config."
        )

    frame = load_sync_frame(config)
    headers, rows = frame_to_rows(frame)
    writer = gateway or GspreadGateway(
        credentials_path=Path(sheets.credentials_path),
        spreadsheet_id=sheets.spreadsheet_id,
        worksheet_name=sheets.worksheet_name,
    )
    writer.replace_table(headers, rows)
    return len(rows)
