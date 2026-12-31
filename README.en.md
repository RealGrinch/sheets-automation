# Excel reports and table cleanup from CSV/XLSX exports

[Русский](README.md) · **English**

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg) [![CI](https://github.com/RealGrinch/sheets-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/RealGrinch/sheets-automation/actions/workflows/ci.yml)

A CLI that builds a formatted Excel report from a raw export, cleans the table, and optionally writes the data to Google Sheets.

![Monthly revenue](docs/sample_monthly_revenue.png)

For sales, operations, and finance teams that regularly receive CSV or XLSX files from a CRM, POS, or marketplace. The result is an Excel workbook with KPIs, transactions, and a pivot table, plus a cleaned CSV and a list of problem rows.

Demo project with sample data. I can adapt it to your workflow.

## Features

- **Excel report.** Reads CSV, XLSX, or XLSM. Writes `Summary` (KPIs, revenue by category and month, a column chart), `Transactions` (autofilter, frozen header, amount color scale), and `Pivot` (category × month). Aggregates include rows with a parsed date and non-negative amount and quantity.
- **Cleanup.** Trims whitespace, writes dates as ISO and phones as `+7…` / `+1…`, checks emails, required fields, and numeric fields, and drops duplicates. Writes a CSV of valid rows and a report with source row number, field, original value, and reason.
- **Google Sheets.** Replaces worksheet contents via `gspread` and a service account. Off by default; tests do not use the network.
- **CLI.** Commands `report`, `clean`, `sync`, and `version`. Paths and columns live in YAML.

## Quick start

Requires Python 3.11 or newer.

```bash
git clone https://github.com/RealGrinch/sheets-automation.git
cd sheets-automation
python3 -m venv .venv
```

On Windows: `python -m venv .venv`.

Linux and macOS:

```bash
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

Install runtime dependencies and run the samples:

```bash
pip install -e .
sheets-automation report --config examples/config.yaml
sheets-automation clean --config examples/config.yaml
```

### Development and tests

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

## Usage example

```bash
# Report from CSV
sheets-automation report -c examples/config.yaml

# Same report from XLSX
sheets-automation report -c config/demo.yaml

# Override input and output
sheets-automation report -c examples/config.yaml -i examples/sales_raw.xlsx -o output/from_xlsx.xlsx

# Cleanup and validation report
sheets-automation clean -c examples/config.yaml

# Google Sheets — after enabled: true and a local key
sheets-automation sync -c examples/config.yaml
```

`report` writes `output/sales_report.xlsx` and the PNG `docs/sample_monthly_revenue.png`. `clean` writes `output/orders_clean.csv` and `output/validation_report.csv`. `sync` runs when `google_sheets.enabled: true` and a local key is present. Files in `examples/` are synthetic: fictional orders and `@example.com` addresses.

## Configuration

The main file is `examples/config.yaml`; the XLSX-input variant is `config/demo.yaml`.

- `report` — input, output, title, date/category/amount/quantity columns, currency symbol, PNG path.
- `cleanup` — input, cleaned CSV, validation report, dedupe keys, date/phone/email columns, required and numeric fields, `date_dayfirst`, `default_phone_region` (`RU` or `US`).
- `google_sheets` — `enabled`, path to the JSON key, `spreadsheet_id`, worksheet name, `source`: `report_data` (the `Transactions` sheet of a built report, or the raw input) or `clean_data`.

`GOOGLE_APPLICATION_CREDENTIALS` and `SHEETS_SPREADSHEET_ID` override YAML; the template is `.env.example`. `credentials/service_account.json` is gitignored.

To use your own export, point the YAML columns at it and replace the files in `examples/`. A scheduled run can be added separately.

## Contacts

**Anton Rogachev (Grinch)** · Hire me: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Email](mailto:antoxa.rogachev@gmail.com)
