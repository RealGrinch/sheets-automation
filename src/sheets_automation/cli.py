"""Typer CLI: report, clean, and sync."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from sheets_automation.cleanup import run_cleanup
from sheets_automation.config import load_config
from sheets_automation.exceptions import SheetsAutomationError
from sheets_automation.report import run_report
from sheets_automation.sheets import sync_to_sheets
from sheets_automation.version import __version__

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Demo CLI for Excel reports, data cleanup, and optional Google Sheets sync.",
)

ConfigOption = Annotated[
    Path,
    typer.Option("--config", "-c", exists=True, dir_okay=False, help="Path to YAML config."),
]


def _fail(exc: Exception) -> None:
    typer.secho(str(exc), fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1) from exc


@app.callback()
def main() -> None:
    """Sheets automation demo."""


@app.command()
def version() -> None:
    """Print the package version."""

    typer.echo(__version__)


@app.command()
def report(
    config: ConfigOption = Path("examples/config.yaml"),
    input_path: Annotated[
        Path | None,
        typer.Option("--input", "-i", help="Override report.input_path."),
    ] = None,
    output_path: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Override report.output_path."),
    ] = None,
) -> None:
    """Build a formatted Excel report from CSV or XLSX."""

    try:
        app_config = load_config(config)
        report_config = app_config.report
        updates: dict[str, Path] = {}
        if input_path is not None:
            updates["input_path"] = input_path
        if output_path is not None:
            updates["output_path"] = output_path
        if updates:
            report_config = report_config.model_copy(update=updates)
        result = run_report(report_config)
    except SheetsAutomationError as exc:
        _fail(exc)
        return
    typer.secho(f"Report written to {result.output_path}", fg=typer.colors.GREEN)
    typer.echo(f"Orders: {result.order_count} · Revenue: {result.total_revenue:,.2f}")
    if result.preview_path is not None:
        typer.echo(f"Chart preview: {result.preview_path}")


@app.command()
def clean(
    config: ConfigOption = Path("examples/config.yaml"),
    input_path: Annotated[
        Path | None,
        typer.Option("--input", "-i", help="Override cleanup.input_path."),
    ] = None,
    output_path: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Override cleanup.output_path."),
    ] = None,
) -> None:
    """Trim, normalize, deduplicate, and write a validation report."""

    try:
        app_config = load_config(config)
        cleanup_config = app_config.cleanup
        updates: dict[str, Path] = {}
        if input_path is not None:
            updates["input_path"] = input_path
        if output_path is not None:
            updates["output_path"] = output_path
        if updates:
            cleanup_config = cleanup_config.model_copy(update=updates)
        result = run_cleanup(cleanup_config)
    except SheetsAutomationError as exc:
        _fail(exc)
        return
    typer.secho(f"Clean data written to {cleanup_config.output_path}", fg=typer.colors.GREEN)
    typer.echo(f"Validation report: {cleanup_config.validation_report_path}")
    typer.echo(
        "Rows in/out: "
        f"{result.input_rows}/{result.output_rows} · "
        f"invalid: {result.dropped_invalid} · "
        f"duplicates: {result.dropped_duplicates}"
    )


@app.command()
def sync(
    config: ConfigOption = Path("examples/config.yaml"),
) -> None:
    """Upload a table to Google Sheets. Requires config.google_sheets.enabled."""

    try:
        app_config = load_config(config)
        rows = sync_to_sheets(app_config)
    except SheetsAutomationError as exc:
        _fail(exc)
        return
    typer.secho(
        f"Synced {rows} rows to worksheet '{app_config.google_sheets.worksheet_name}'",
        fg=typer.colors.GREEN,
    )


if __name__ == "__main__":
    app()
