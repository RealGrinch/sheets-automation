# Отчёты Excel и очистка таблиц из выгрузок CSV/XLSX

**Русский** · [English](README.en.md)

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg) [![CI](https://github.com/TonyGrey13/sheets-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/TonyGrey13/sheets-automation/actions/workflows/ci.yml)

Скрипт собирает оформленный Excel-отчёт из сырой выгрузки, чистит таблицу и по желанию записывает данные в Google Sheets.

![Выручка по месяцам](docs/sample_monthly_revenue.png)

Для отделов продаж, операций и финансов, которые регулярно получают CSV или XLSX из CRM, кассы или маркетплейса. На выходе — книга Excel с KPI, транзакциями и сводной таблицей, очищенный CSV и список проблемных строк.

Демонстрационный проект на тестовых данных. Адаптирую под ваши задачи.

## Возможности

- **Отчёт Excel.** Читает CSV, XLSX или XLSM. Пишет листы `Summary` (KPI, выручка по категориям и месяцам, столбчатая диаграмма), `Transactions` (автофильтр, закреплённая шапка, цветовая шкала сумм) и `Pivot` (категория × месяц). В агрегаты попадают строки с разобранной датой и неотрицательными суммой и количеством.
- **Очистка.** Обрезает пробелы, приводит даты к ISO и телефоны к виду `+7…` / `+1…`, проверяет email, обязательные и числовые поля, убирает дубли. Пишет CSV с валидными строками и отчёт: номер строки, поле, исходное значение, причина.
- **Google Sheets.** Через `gspread` и service account заменяет содержимое листа. По умолчанию выключено; тесты сеть не используют.
- **CLI.** Команды `report`, `clean`, `sync`, `version`. Пути и колонки задаются в YAML.

## Быстрый старт

Нужен Python 3.11 или новее.

```bash
git clone https://github.com/TonyGrey13/sheets-automation.git
cd sheets-automation
python3 -m venv .venv
```

На Windows: `python -m venv .venv`.

Linux и macOS:

```bash
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

Установка runtime-зависимостей и запуск на примерах:

```bash
pip install -e .
sheets-automation report --config examples/config.yaml
sheets-automation clean --config examples/config.yaml
```

### Разработка и тесты

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

## Пример использования

```bash
# Отчёт из CSV
sheets-automation report -c examples/config.yaml

# Тот же отчёт из XLSX
sheets-automation report -c config/demo.yaml

# Другой вход и выход
sheets-automation report -c examples/config.yaml -i examples/sales_raw.xlsx -o output/from_xlsx.xlsx

# Очистка и отчёт валидации
sheets-automation clean -c examples/config.yaml

# Google Sheets — после enabled: true и локального ключа
sheets-automation sync -c examples/config.yaml
```

`report` пишет `output/sales_report.xlsx` и PNG `docs/sample_monthly_revenue.png`. `clean` пишет `output/orders_clean.csv` и `output/validation_report.csv`. Команда `sync` срабатывает при `google_sheets.enabled: true` и локальном ключе. Файлы в `examples/` синтетические: вымышленные заказы и адреса `@example.com`.

## Конфигурация

Основной файл — `examples/config.yaml`; вариант с входом XLSX — `config/demo.yaml`.

- `report` — вход, выход, заголовок, колонки даты, категории, суммы и количества, символ валюты, путь к PNG.
- `cleanup` — вход, очищенный CSV, отчёт валидации, ключи дедупликации, колонки дат, телефонов и email, обязательные и числовые поля, `date_dayfirst`, `default_phone_region` (`RU` или `US`).
- `google_sheets` — `enabled`, путь к JSON-ключу, `spreadsheet_id`, имя листа, `source`: `report_data` (лист `Transactions` готового отчёта либо сырой вход) или `clean_data`.

Переменные `GOOGLE_APPLICATION_CREDENTIALS` и `SHEETS_SPREADSHEET_ID` перекрывают YAML; шаблон — `.env.example`. Файл `credentials/service_account.json` в git не попадает.

Чтобы подставить свою выгрузку, укажите колонки в YAML и замените файлы в `examples/`. Запуск по расписанию можно добавить отдельно.

## Контакты

**Антон Рогачев (Grinch)** · Заказать: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Почта](mailto:antoxa.rogachev@gmail.com)
