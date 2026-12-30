"""Tabular cleanup: trim, normalize, validate, and deduplicate."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from sheets_automation.config import CleanupConfig
from sheets_automation.dates import format_iso, parse_date
from sheets_automation.emails import is_valid_email
from sheets_automation.io import ensure_columns, read_table, write_csv
from sheets_automation.phones import normalize_phone


@dataclass(frozen=True)
class ValidationIssue:
    """One problem found on a source row."""

    row_number: int
    field: str
    value: str
    error: str
    severity: str


@dataclass(frozen=True)
class CleanupResult:
    """Outcome of a cleanup run."""

    clean: pd.DataFrame
    issues: pd.DataFrame
    input_rows: int
    output_rows: int
    dropped_duplicates: int
    dropped_invalid: int


def _cell(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value)


def trim_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Strip surrounding whitespace from every string cell."""

    trimmed = frame.copy()
    for column in trimmed.columns:
        trimmed[column] = trimmed[column].map(lambda value: _cell(value).strip())
    return trimmed


def normalize_frame(
    frame: pd.DataFrame, config: CleanupConfig
) -> tuple[pd.DataFrame, list[ValidationIssue]]:
    """Normalize dates and phones; collect parse failures as issues."""

    normalized = frame.copy()
    issues: list[ValidationIssue] = []

    for column in config.date_columns:
        if column not in normalized.columns:
            continue
        parsed_values: list[str] = []
        for index, raw in enumerate(normalized[column].tolist(), start=2):
            text = _cell(raw)
            if not text:
                parsed_values.append("")
                continue
            parsed = parse_date(text, dayfirst=config.date_dayfirst)
            if parsed is None:
                issues.append(ValidationIssue(index, column, text, "unrecognized date", "error"))
                parsed_values.append(text)
            else:
                parsed_values.append(format_iso(parsed))
        normalized[column] = parsed_values

    for column in config.phone_columns:
        if column not in normalized.columns:
            continue
        parsed_values = []
        for index, raw in enumerate(normalized[column].tolist(), start=2):
            text = _cell(raw)
            if not text:
                parsed_values.append("")
                continue
            phone = normalize_phone(text, default_region=config.default_phone_region)
            if phone is None:
                issues.append(ValidationIssue(index, column, text, "unrecognized phone", "error"))
                parsed_values.append(text)
            else:
                parsed_values.append(phone)
        normalized[column] = parsed_values

    return normalized, issues


def validate_frame(frame: pd.DataFrame, config: CleanupConfig) -> list[ValidationIssue]:
    """Collect required-field, email, and numeric issues."""

    issues: list[ValidationIssue] = []
    for index, row in enumerate(frame.to_dict(orient="records"), start=2):
        for column in config.required_columns:
            if column not in frame.columns:
                continue
            if not _cell(row.get(column, "")).strip():
                issues.append(
                    ValidationIssue(index, column, "", "required value is empty", "error")
                )
        for column in config.email_columns:
            if column not in frame.columns:
                continue
            text = _cell(row.get(column, "")).strip()
            if text and not is_valid_email(text):
                issues.append(ValidationIssue(index, column, text, "invalid email", "error"))
        for column in config.numeric_columns:
            if column not in frame.columns:
                continue
            text = _cell(row.get(column, "")).strip().replace(",", ".")
            if not text:
                continue
            try:
                number = float(text)
            except ValueError:
                issues.append(ValidationIssue(index, column, text, "not a number", "error"))
                continue
            if number < 0:
                issues.append(
                    ValidationIssue(index, column, text, "must be zero or positive", "error")
                )
    return issues


def issues_to_frame(issues: list[ValidationIssue]) -> pd.DataFrame:
    """Convert issues to a stable validation-report table."""

    columns = ["row_number", "field", "value", "error", "severity"]
    if not issues:
        return pd.DataFrame(columns=columns)
    records = [
        {
            "row_number": issue.row_number,
            "field": issue.field,
            "value": issue.value,
            "error": issue.error,
            "severity": issue.severity,
        }
        for issue in issues
    ]
    return pd.DataFrame.from_records(records, columns=columns)


def clean_table(frame: pd.DataFrame, config: CleanupConfig) -> CleanupResult:
    """Run the full cleanup pipeline on an in-memory table."""

    ensure_columns(
        frame,
        list(
            dict.fromkeys(
                [
                    *config.required_columns,
                    *config.dedupe_keys,
                    *config.date_columns,
                ]
            )
        ),
        context="Cleanup input",
    )

    working = trim_frame(frame) if config.trim_strings else frame.copy()
    working, parse_issues = normalize_frame(working, config)
    validation_issues = validate_frame(working, config)
    issues = [*parse_issues, *validation_issues]

    error_rows = {issue.row_number for issue in issues if issue.severity == "error"}
    row_numbers = list(range(2, len(working) + 2))
    working = working.copy()
    working["_row_number"] = row_numbers

    valid = working.loc[~working["_row_number"].isin(error_rows)].copy()
    dropped_invalid = int(len(working) - len(valid))

    duplicate_issues: list[ValidationIssue] = []
    dropped_duplicates = 0
    if config.dedupe_keys:
        duplicated_mask = valid.duplicated(subset=config.dedupe_keys, keep=config.keep)
        for _, row in valid.loc[duplicated_mask].iterrows():
            duplicate_issues.append(
                ValidationIssue(
                    int(row["_row_number"]),
                    ",".join(config.dedupe_keys),
                    "|".join(_cell(row[key]) for key in config.dedupe_keys),
                    "duplicate row",
                    "warning",
                )
            )
        dropped_duplicates = int(duplicated_mask.sum())
        valid = valid.loc[~duplicated_mask]

    issues.extend(duplicate_issues)
    clean = valid.drop(columns=["_row_number"]).reset_index(drop=True)
    return CleanupResult(
        clean=clean,
        issues=issues_to_frame(issues),
        input_rows=len(frame),
        output_rows=len(clean),
        dropped_duplicates=dropped_duplicates,
        dropped_invalid=dropped_invalid,
    )


def run_cleanup(config: CleanupConfig) -> CleanupResult:
    """Load, clean, and write the clean table plus validation report."""

    source = read_table(config.input_path)
    result = clean_table(source, config)
    write_csv(result.clean, config.output_path)
    write_csv(result.issues, config.validation_report_path)
    return result


def cleanup_output_paths(config: CleanupConfig) -> tuple[Path, Path]:
    """Return the clean-data and validation-report paths."""

    return Path(config.output_path), Path(config.validation_report_path)
