"""Shared openpyxl styles for the Excel report."""

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

NAVY = "1B365D"
TEAL = "1F6F8B"
GOLD = "C5922C"
LIGHT = "F4F7FB"
ZEBRA = "EEF3F8"
WHITE = "FFFFFF"
RED_SOFT = "F4D6D6"
GREEN_SOFT = "D9EEDF"
SLATE = "334155"

THIN = Border(
    left=Side(style="thin", color="D0D7E2"),
    right=Side(style="thin", color="D0D7E2"),
    top=Side(style="thin", color="D0D7E2"),
    bottom=Side(style="thin", color="D0D7E2"),
)

HEADER_FILL = PatternFill("solid", fgColor=NAVY)
HEADER_FONT = Font(name="Calibri", bold=True, color=WHITE, size=11)
TITLE_FONT = Font(name="Calibri", bold=True, color=NAVY, size=20)
SUBTITLE_FONT = Font(name="Calibri", color=SLATE, size=11)
KPI_LABEL_FONT = Font(name="Calibri", bold=True, color=SLATE, size=10)
KPI_VALUE_FONT = Font(name="Calibri", bold=True, color=NAVY, size=16)
SECTION_FONT = Font(name="Calibri", bold=True, color=NAVY, size=13)
BODY_FONT = Font(name="Calibri", size=11)
TOTAL_FONT = Font(name="Calibri", bold=True, size=11)

HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT_ALIGN = Alignment(horizontal="left", vertical="center")
RIGHT_ALIGN = Alignment(horizontal="right", vertical="center")


def apply_header_row(sheet: Worksheet, row: int, start_col: int, end_col: int) -> None:
    """Style a header range."""

    for col in range(start_col, end_col + 1):
        cell = sheet.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        cell.border = THIN


def autosize_columns(sheet: Worksheet, min_width: int = 12, max_width: int = 36) -> None:
    """Set column widths from cell contents."""

    for column_cells in sheet.columns:
        letter = get_column_letter(column_cells[0].column)
        longest = 0
        for cell in column_cells:
            if cell.value is None:
                continue
            longest = max(longest, len(str(cell.value)))
        sheet.column_dimensions[letter].width = min(max(longest + 3, min_width), max_width)


def fill_range(
    sheet: Worksheet,
    start_row: int,
    end_row: int,
    start_col: int,
    end_col: int,
    fill: PatternFill,
) -> None:
    """Apply a fill to a rectangular range."""

    for row in range(start_row, end_row + 1):
        for col in range(start_col, end_col + 1):
            sheet.cell(row=row, column=col).fill = fill
