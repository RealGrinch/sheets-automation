from pathlib import Path

from typer.testing import CliRunner

from sheets_automation.cli import app

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.stdout


def test_report_and_clean_commands(demo_config_path: Path) -> None:
    report = runner.invoke(app, ["report", "--config", str(demo_config_path)])
    assert report.exit_code == 0, report.stdout + report.stderr
    assert "Report written" in report.stdout

    clean = runner.invoke(app, ["clean", "--config", str(demo_config_path)])
    assert clean.exit_code == 0, clean.stdout + clean.stderr
    assert "Clean data written" in clean.stdout


def test_sync_disabled_by_default(demo_config_path: Path) -> None:
    result = runner.invoke(app, ["sync", "--config", str(demo_config_path)])
    assert result.exit_code == 1
    combined = result.stdout + result.stderr
    assert "disabled" in combined.lower()
