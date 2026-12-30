# sheets-automation

[![CI](https://github.com/TonyGrey13/sheets-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/TonyGrey13/sheets-automation/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Demo](https://img.shields.io/badge/status-demo%20project-orange)

**Demo project**, not a production SaaS. This repository shows how I automate Excel and Google Sheets work: a formatted report from raw exports, table cleanup, and optional spreadsheet sync.

**Anton Rogachev, Python developer, available for freelance, contact antoxa.rogachev@gmail.com.**

---

## English

### What this solves for a business

Sales, operations, or finance teams export CSV/XLSX from a CRM, POS, or marketplace every week. Someone then:

- removes duplicates and normalizes phones and dates;
- rolls revenue up by category and month;
- formats a workbook for a manager;
- sometimes copies the result into Google Sheets.

This demo pipeline does the same job with a script: one YAML config, three CLI commands, and a reproducible Excel file.

### Features

1. **Excel report** from CSV or XLSX: a Summary sheet with KPIs, a transactions sheet, a category-by-month pivot, currency formats, autofilter, frozen header, conditional formatting, and a chart.
2. **Data cleanup**: trim whitespace, normalize phones and dates, drop duplicates, and write a validation report of bad rows.
3. **Google Sheets** via `gspread` and a service account. Sync is off by default; tests never use the network.
4. **CLI** built with Typer: `report`, `clean`, `sync`. Settings live in YAML.

### Quick start

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Build the sample report and clean the messy export:

```bash
sheets-automation report --config examples/config.yaml
sheets-automation clean --config examples/config.yaml
```

Quality checks:

```bash
ruff check .
ruff format --check .
pytest
```

### CLI examples

```bash
# Report from CSV
sheets-automation report -c examples/config.yaml

# Same report from XLSX
sheets-automation report -c config/demo.yaml

# Override input and output
sheets-automation report -c examples/config.yaml -i examples/sales_raw.xlsx -o output/from_xlsx.xlsx

# Cleanup plus validation report
sheets-automation clean -c examples/config.yaml

# Google Sheets: only after enabled: true and a local key
sheets-automation sync -c examples/config.yaml
```

Secrets stay out of the repository. The credentials path is set in YAML (`google_sheets.credentials_path`) or through the variables in `.env.example`. `credentials/service_account.json` is gitignored.

### Sample output

After `report`, the pipeline writes `output/sales_report.xlsx` with `Summary`, `Transactions`, and `Pivot` sheets, plus a PNG chart:

![Monthly revenue chart](docs/sample_monthly_revenue.png)

After `clean`:

- `output/orders_clean.csv` — valid unique rows;
- `output/validation_report.csv` — source row number, field, original value, and reason.

Input files in `examples/` are synthetic: fictional orders and `@example.com` addresses.

### Project structure

```text
.
├── src/sheets_automation/   # package: CLI, config, cleanup, report, Sheets
├── tests/                   # pytest, no network
├── examples/                # synthetic CSV/XLSX and demo config
├── config/demo.yaml         # same pipeline with an XLSX input
├── docs/                    # chart used in this README
├── .github/workflows/ci.yml
├── pyproject.toml
└── LICENSE
```

Layers inside the package:

- `config.py` — Pydantic models for YAML;
- `io.py` — CSV/XLSX readers;
- `cleanup.py` — normalization and validation;
- `report.py` — aggregates and openpyxl formatting;
- `sheets.py` — Google Sheets adapter behind a protocol that tests can stub;
- `cli.py` — Typer commands.

### How to adapt this for a client

1. Point the YAML columns at the client's export: date, category, amount, quantity, dedupe key.
2. Replace `examples/` with the real extract.
3. Change the title, currency, and output path.
4. If needed, set `google_sheets.enabled` and share the spreadsheet with the client's service account.
5. Add validation rules that match the contract: required fields, phone region, day-first dates.

Typical follow-up work: column mapping, Excel branding, delivery to a client folder or Google Drive, and a scheduled run.

---

## Русский

**Демонстрационный проект**, не готовый продукт для продакшена. Репозиторий показывает, как я собираю автоматизацию Excel и Google Sheets: отчёт из сырых выгрузок, очистка таблиц и опциональная синхронизация.

**Anton Rogachev, Python developer, available for freelance, contact antoxa.rogachev@gmail.com.**

### Какую задачу бизнеса это закрывает

Отдел продаж, операционисты или финансы каждую неделю получают CSV/XLSX из CRM, кассы или маркетплейса. Дальше вручную:

- чистят дубли, телефоны и даты;
- сводят выручку по категориям и месяцам;
- собирают отчёт для руководителя;
- иногда переносят итог в Google Sheets.

Этот демо-пайплайн делает ту же работу скриптом: один YAML-конфиг, три команды CLI, воспроизводимый Excel-файл.

### Возможности

1. **Отчёт Excel** из CSV или XLSX: лист Summary с KPI, лист транзакций, сводная таблица категория × месяц, денежные форматы, автофильтр, закреплённая шапка, условное форматирование и диаграмма.
2. **Очистка данных**: обрезка пробелов, нормализация телефонов и дат, удаление дублей, отчёт о плохих строках.
3. **Google Sheets** через `gspread` и service account. Синхронизация выключена по умолчанию, тесты сеть не используют.
4. **CLI** на Typer: `report`, `clean`, `sync`. Настройки в YAML.

### Быстрый старт

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Соберите отчёт и очистите пример:

```bash
sheets-automation report --config examples/config.yaml
sheets-automation clean --config examples/config.yaml
```

Проверка качества:

```bash
ruff check .
ruff format --check .
pytest
```

### Примеры CLI

```bash
# Отчёт из CSV
sheets-automation report -c examples/config.yaml

# Тот же отчёт из XLSX
sheets-automation report -c config/demo.yaml

# Переопределить вход и выход
sheets-automation report -c examples/config.yaml -i examples/sales_raw.xlsx -o output/from_xlsx.xlsx

# Очистка и validation report
sheets-automation clean -c examples/config.yaml

# Google Sheets: только после enabled: true и локального ключа
sheets-automation sync -c examples/config.yaml
```

Секреты в репозиторий не кладутся. Путь к ключу задаётся в YAML (`google_sheets.credentials_path`) или в переменных из `.env.example`. Файл `credentials/service_account.json` в git не попадает.

### Пример результата

После `report` появляется `output/sales_report.xlsx` с листами `Summary`, `Transactions` и `Pivot`, плюс PNG-график:

![Monthly revenue chart](docs/sample_monthly_revenue.png)

После `clean`:

- `output/orders_clean.csv` — валидные уникальные строки;
- `output/validation_report.csv` — номер строки, поле, исходное значение и причина.

Входные файлы в `examples/` синтетические: вымышленные заказы и адреса `@example.com`.

### Структура проекта

```text
.
├── src/sheets_automation/   # пакет: CLI, конфиг, очистка, отчёт, Sheets
├── tests/                   # pytest без сети
├── examples/                # синтетические CSV/XLSX и demo config
├── config/demo.yaml         # тот же пайплайн с входом XLSX
├── docs/                    # график для README
├── .github/workflows/ci.yml
├── pyproject.toml
└── LICENSE
```

Слои внутри пакета:

- `config.py` — Pydantic-модели YAML;
- `io.py` — чтение CSV/XLSX;
- `cleanup.py` — нормализация и валидация;
- `report.py` — агрегаты и оформление openpyxl;
- `sheets.py` — адаптер Google Sheets за протоколом, удобным для тестов;
- `cli.py` — команды Typer.

### Как адаптировать под клиента

1. Заменить колонки в YAML: дата, категория, сумма, количество, ключ дедупликации.
2. Подставить реальную выгрузку вместо `examples/`.
3. Поменять заголовок, валюту и путь выходного файла.
4. При необходимости включить `google_sheets.enabled` и выдать доступ service account к таблице клиента.
5. Добавить правила валидации под договорённости заказчика: обязательные поля, регион телефона, day-first даты.

Типовой объём доработки: маппинг колонок, брендирование Excel, выгрузка в папку клиента или Google Drive, запуск по расписанию.

## License

MIT © 2026 Anton Rogachev
