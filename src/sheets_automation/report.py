"""Build a formatted Excel workbook from raw sales tables."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from sheets_automation.config import ReportConfig
from sheets_automation.dates import parse_date
from sheets_automation.exceptions import DataError
from sheets_automation.io import ensure_columns, read_table
from sheets_automation.preview import render_monthly_chart
from sheets_automation.styles import (
    BODY_FONT,
    GOLD,
    KPI_LABEL_FONT,
    KPI_VALUE_FONT,
    LEFT_ALIGN,
    LIGHT,
    NAVY,
    RIGHT_ALIGN,
    SECTION_FONT,
    SUBTITLE_FONT,
    THIN,
    TITLE_FONT,
    TOTAL_FONT,
    WHITE,
    ZEBRA,
    apply_header_row,
    autosize_columns,
)


@dataclass(frozen=True)
class ReportTables:
    """Aggregations used by the workbook and the preview chart."""

    transactions: pd.DataFrame
    summary: dict[str, object]
    by_category: pd.DataFrame
    by_month: pd.DataFrame
    pivot: pd.DataFrame


@dataclass(frozen=True)
class ReportResult:
    """Paths and headline numbers produced by a report run."""

    output_path: Path
    preview_path: Path | None
    order_count: int
    total_revenue: float
    tables: ReportTables


def _parse_amount(value: object) -> float:
    text = str(value).strip().replace(" ", "").replace(",", ".")
    if not text:
        raise DataError("Amount value is empty")
    return float(text)


def prepare_transactions(frame: pd.DataFrame, config: ReportConfig) -> pd.DataFrame:
    """Coerce report columns and drop rows that cannot be aggregated."""

    ensure_columns(
        frame,
        [
            config.date_column,
            config.category_column,
            config.amount_column,
            config.quantity_column,
        ],
        context="Report input",
    )
    prepared = frame.copy()
    parsed_dates: list[pd.Timestamp] = []
    amounts: list[float] = []
    quantities: list[float] = []
    keep_mask: list[bool] = []

    for row in prepared.to_dict(orient="records"):
        parsed = parse_date(str(row[config.date_column]), dayfirst=True)
        try:
            amount = _parse_amount(row[config.amount_column])
            quantity = _parse_amount(row[config.quantity_column])
        except (DataError, ValueError):
            keep_mask.append(False)
            parsed_dates.append(pd.NaT)
            amounts.append(0.0)
            quantities.append(0.0)
            continue
        if parsed is None or amount < 0 or quantity < 0:
            keep_mask.append(False)
            parsed_dates.append(pd.NaT)
            amounts.append(0.0)
            quantities.append(0.0)
            continue
        keep_mask.append(True)
        parsed_dates.append(pd.Timestamp(parsed))
        amounts.append(amount)
        quantities.append(quantity)

    prepared[config.date_column] = parsed_dates
    prepared[config.amount_column] = amounts
    prepared[config.quantity_column] = quantities
    prepared = prepared.loc[keep_mask].copy()
    if prepared.empty:
        raise DataError("No valid rows left after parsing dates and amounts")
    prepared["month"] = prepared[config.date_column].dt.strftime("%Y-%m")
    prepared[config.category_column] = prepared[config.category_column].map(
        lambda value: str(value).strip()
    )
    return prepared.reset_index(drop=True)


def build_tables(frame: pd.DataFrame, config: ReportConfig) -> ReportTables:
    """Compute summary, category, month, and pivot tables."""

    transactions = prepare_transactions(frame, config)
    amount = config.amount_column
    quantity = config.quantity_column
    category = config.category_column
    date_column = config.date_column

    total_revenue = float(transactions[amount].sum())
    order_count = len(transactions)
    units = float(transactions[quantity].sum())
    by_category = (
        transactions.groupby(category, as_index=False)
        .agg(orders=(amount, "count"), units=(quantity, "sum"), revenue=(amount, "sum"))
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    by_month = (
        transactions.groupby("month", as_index=False)
        .agg(orders=(amount, "count"), units=(quantity, "sum"), revenue=(amount, "sum"))
        .sort_values("month")
        .reset_index(drop=True)
    )
    pivot = pd.pivot_table(
        transactions,
        index=category,
        columns="month",
        values=amount,
        aggfunc="sum",
        fill_value=0.0,
        margins=True,
        margins_name="Total",
    )
    top_category = str(by_category.iloc[0][category]) if not by_category.empty else ""
    summary = {
        "title": config.title,
        "period_start": transactions[date_column].min().date().isoformat(),
        "period_end": transactions[date_column].max().date().isoformat(),
        "order_count": order_count,
        "units": units,
        "total_revenue": total_revenue,
        "average_order": total_revenue / order_count if order_count else 0.0,
        "top_category": top_category,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
    }
    return ReportTables(
        transactions=transactions,
        summary=summary,
        by_category=by_category,
        by_month=by_month,
        pivot=pivot,
    )


def _currency_format(config: ReportConfig) -> str:
    symbol = config.currency_symbol.replace('"', "")
    return f'"{symbol}"#,##0.00'


def _write_summary(sheet: Worksheet, tables: ReportTables, config: ReportConfig) -> None:
    sheet.sheet_view.showGridLines = False
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToPage = True
    sheet.oddHeader.left.text = config.title
    sheet.merge_cells("B2:G2")
    sheet["B2"] = config.title
    sheet["B2"].font = TITLE_FONT
    sheet.merge_cells("B3:G3")
    sheet["B3"] = (
        f"Period {tables.summary['period_start']} — {tables.summary['period_end']}  ·  "
        f"Generated {tables.summary['generated_at']}"
    )
    sheet["B3"].font = SUBTITLE_FONT

    kpis = [
        ("B5", "C5", "B6", "C6", "Revenue", tables.summary["total_revenue"], True),
        ("D5", "E5", "D6", "E6", "Orders", tables.summary["order_count"], False),
        ("F5", "G5", "F6", "G6", "Average order", tables.summary["average_order"], True),
        ("B8", "C8", "B9", "C9", "Units sold", tables.summary["units"], False),
        ("D8", "E8", "D9", "E9", "Top category", tables.summary["top_category"], False),
        ("F8", "G8", "F9", "G9", "Categories", int(tables.by_category.shape[0]), False),
    ]
    currency = _currency_format(config)
    for label_start, label_end, value_start, value_end, label, value, is_money in kpis:
        sheet.merge_cells(f"{label_start}:{label_end}")
        sheet.merge_cells(f"{value_start}:{value_end}")
        label_cell = sheet[label_start]
        value_cell = sheet[value_start]
        label_cell.value = label
        label_cell.font = KPI_LABEL_FONT
        label_cell.fill = PatternFill("solid", fgColor=LIGHT)
        value_cell.value = value
        value_cell.font = KPI_VALUE_FONT
        value_cell.fill = PatternFill("solid", fgColor=LIGHT)
        if is_money:
            value_cell.number_format = currency
        elif isinstance(value, float):
            value_cell.number_format = "#,##0.00"
        sheet[label_end].fill = PatternFill("solid", fgColor=LIGHT)
        sheet[value_end].fill = PatternFill("solid", fgColor=LIGHT)

    sheet["B11"] = "Revenue by category"
    sheet["B11"].font = SECTION_FONT
    headers = ["Category", "Orders", "Units", "Revenue"]
    for col, header in enumerate(headers, start=2):
        sheet.cell(row=12, column=col, value=header)
    apply_header_row(sheet, 12, 2, 5)
    for offset, row in enumerate(tables.by_category.itertuples(index=False), start=13):
        values = [row[0], int(row[1]), float(row[2]), float(row[3])]
        for col, value in enumerate(values, start=2):
            cell = sheet.cell(row=offset, column=col, value=value)
            cell.font = BODY_FONT
            cell.border = THIN
            cell.alignment = LEFT_ALIGN if col == 2 else RIGHT_ALIGN
            if offset % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=ZEBRA)
        sheet.cell(row=offset, column=4).number_format = "#,##0.00"
        sheet.cell(row=offset, column=5).number_format = currency

    month_header_row = 12
    month_start_col = 7
    sheet.cell(row=11, column=month_start_col, value="Revenue by month").font = SECTION_FONT
    for col, header in enumerate(["Month", "Orders", "Revenue"], start=month_start_col):
        sheet.cell(row=month_header_row, column=col, value=header)
    apply_header_row(sheet, month_header_row, month_start_col, month_start_col + 2)
    for offset, row in enumerate(tables.by_month.itertuples(index=False), start=13):
        values = [row[0], int(row[1]), float(row[3])]
        for col, value in enumerate(values, start=month_start_col):
            cell = sheet.cell(row=offset, column=col, value=value)
            cell.font = BODY_FONT
            cell.border = THIN
        sheet.cell(row=offset, column=month_start_col + 2).number_format = currency

    chart_data_start = 13
    chart_data_end = 12 + len(tables.by_month)
    chart = BarChart()
    chart.type = "col"
    chart.title = config.chart_title
    chart.y_axis.title = f"Revenue, {config.currency_symbol}"
    chart.x_axis.title = None
    data = Reference(
        sheet,
        min_col=month_start_col + 2,
        min_row=month_header_row,
        max_row=chart_data_end,
    )
    cats = Reference(
        sheet,
        min_col=month_start_col,
        min_row=chart_data_start,
        max_row=chart_data_end,
    )
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    chart.legend = None
    chart.dataLabels = DataLabelList()
    chart.dataLabels.showVal = False
    chart.style = 10
    chart.y_axis.numFmt = f'"{config.currency_symbol}"#,##0'
    chart.width = 15
    chart.height = 8
    sheet.add_chart(chart, "B22")

    sheet.row_dimensions[2].height = 28
    sheet.freeze_panes = "B12"
    sheet.column_dimensions["A"].width = 3
    for letter, width in {
        "B": 20,
        "C": 14,
        "D": 14,
        "E": 16,
        "F": 14,
        "G": 14,
        "H": 12,
        "I": 16,
    }.items():
        sheet.column_dimensions[letter].width = width
    sheet.sheet_properties.tabColor = NAVY
    sheet.print_title_rows = "1:3"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.sheet_view.zoomScale = 110


def _write_transactions(sheet: Worksheet, tables: ReportTables, config: ReportConfig) -> None:
    frame = tables.transactions.drop(columns=["month"])
    headers = list(frame.columns)
    for col, header in enumerate(headers, start=1):
        sheet.cell(row=1, column=col, value=header)
    apply_header_row(sheet, 1, 1, len(headers))
    sheet.row_dimensions[1].height = 22
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(frame) + 1}"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(len(frame) + 1, 2)}"

    date_idx = headers.index(config.date_column) + 1
    amount_idx = headers.index(config.amount_column) + 1
    quantity_idx = headers.index(config.quantity_column) + 1
    currency = _currency_format(config)

    for row_idx, record in enumerate(frame.itertuples(index=False), start=2):
        for col_idx, value in enumerate(record, start=1):
            cell = sheet.cell(row=row_idx, column=col_idx, value=_excel_value(value))
            cell.font = BODY_FONT
            cell.border = THIN
            if row_idx % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=ZEBRA)
        sheet.cell(row=row_idx, column=date_idx).number_format = "YYYY-MM-DD"
        sheet.cell(row=row_idx, column=amount_idx).number_format = currency
        sheet.cell(row=row_idx, column=quantity_idx).number_format = "#,##0.00"

    last_row = len(frame) + 1
    amount_letter = get_column_letter(amount_idx)
    sheet.conditional_formatting.add(
        f"{amount_letter}2:{amount_letter}{last_row}",
        ColorScaleRule(
            start_type="min",
            start_color="F4D6D6",
            mid_type="percentile",
            mid_value=50,
            mid_color="FFF4D6",
            end_type="max",
            end_color="B7E1C0",
        ),
    )
    autosize_columns(sheet)
    sheet.sheet_properties.tabColor = "1F6F8B"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{last_row}"


def _excel_value(value: object) -> object:
    if isinstance(value, pd.Timestamp):
        return value.date()
    return value


def _write_pivot(sheet: Worksheet, tables: ReportTables, config: ReportConfig) -> None:
    pivot = tables.pivot.copy()
    pivot.index.name = config.category_column
    columns = [str(column) for column in pivot.columns]
    sheet["A1"] = "Revenue by category and month"
    sheet["A1"].font = SECTION_FONT
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns) + 1)

    sheet.cell(row=3, column=1, value=config.category_column)
    for col, header in enumerate(columns, start=2):
        sheet.cell(row=3, column=col, value=header)
    apply_header_row(sheet, 3, 1, len(columns) + 1)
    sheet.freeze_panes = "B4"
    sheet.auto_filter.ref = f"A3:{get_column_letter(len(columns) + 1)}{3 + len(pivot)}"

    currency = _currency_format(config)
    for row_offset, (index, series) in enumerate(pivot.iterrows(), start=4):
        name_cell = sheet.cell(row=row_offset, column=1, value=str(index))
        name_cell.font = TOTAL_FONT if str(index) == "Total" else BODY_FONT
        name_cell.border = THIN
        name_cell.fill = PatternFill("solid", fgColor=LIGHT if str(index) == "Total" else WHITE)
        for col, column in enumerate(pivot.columns, start=2):
            cell = sheet.cell(row=row_offset, column=col, value=float(series[column]))
            cell.number_format = currency
            cell.font = TOTAL_FONT if str(index) == "Total" or str(column) == "Total" else BODY_FONT
            cell.border = THIN
            cell.alignment = RIGHT_ALIGN
            if str(index) == "Total" or str(column) == "Total":
                cell.fill = PatternFill("solid", fgColor="E7EEF5")

    last_data_row = 3 + len(pivot) - 1
    if last_data_row >= 4:
        last_col = get_column_letter(len(columns))
        sheet.conditional_formatting.add(
            f"B4:{last_col}{last_data_row}",
            ColorScaleRule(
                start_type="min",
                start_color="F7FBFF",
                mid_type="percentile",
                mid_value=50,
                mid_color="9ECAE1",
                end_type="max",
                end_color="1F6F8B",
            ),
        )
    autosize_columns(sheet, min_width=14)
    sheet.sheet_properties.tabColor = GOLD
    sheet.oddFooter.center.text = "Demo report · synthetic data"


def build_workbook(tables: ReportTables, config: ReportConfig) -> Workbook:
    """Create the formatted workbook in memory."""

    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    _write_summary(summary, tables, config)

    transactions = workbook.create_sheet("Transactions")
    _write_transactions(transactions, tables, config)

    pivot = workbook.create_sheet("Pivot")
    _write_pivot(pivot, tables, config)

    workbook.properties.creator = "sheets_automation demo"
    workbook.properties.title = config.title
    return workbook


def run_report(config: ReportConfig) -> ReportResult:
    """Load source data, write the Excel report, and optionally a PNG chart."""

    source = read_table(config.input_path)
    tables = build_tables(source, config)
    workbook = build_workbook(tables, config)
    output_path = Path(config.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)

    preview_path: Path | None = None
    if config.preview_image_path is not None:
        preview_path = render_monthly_chart(
            tables.by_month,
            config.preview_image_path,
            title=config.chart_title,
            currency_symbol=config.currency_symbol,
        )

    return ReportResult(
        output_path=output_path,
        preview_path=preview_path,
        order_count=int(tables.summary["order_count"]),
        total_revenue=float(tables.summary["total_revenue"]),
        tables=tables,
    )
