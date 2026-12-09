"""Shared layout constants and cell helpers for the Paycheck Budget Planner.

Every row/column position used by more than one sheet lives here, so formulas on one sheet and the tests
agree on where the data is.
"""
from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

# ---------------------------------------------------------------- sheet names
S_START, S_SET, S_DASH, S_PAY, S_MB, S_BILL, S_TX, S_SAV, S_DEBT, S_SUB, S_ANN = (
    "START HERE", "SETTINGS", "DASHBOARD", "PAYCHECK PLANNER", "MONTHLY BUDGET", "BILL TRACKER", "EXPENSE TRACKER",
    "SAVINGS TRACKER", "DEBT TRACKER", "SUBSCRIPTION TRACKER", "ANNUAL OVERVIEW")
S_CALC, S_CB, S_SNOW, S_AVAL = "CALC", "CALC_BILLS", "CALC_SNOWBALL", "CALC_AVALANCHE"
VISIBLE = [S_START, S_SET, S_DASH, S_PAY, S_MB, S_BILL, S_TX, S_SAV, S_DEBT, S_SUB, S_ANN]
HIDDEN = [S_CALC, S_CB, S_SNOW, S_AVAL]

# ---------------------------------------------------------------- sizes
TX_FIRST, TX_N = 6, 1500                     # transactions: rows 6..1505
TX_LAST = TX_FIRST + TX_N - 1
PAY_FIRST, PAY_N = 9, 60                     # paychecks: rows 9..68
PAY_LAST = PAY_FIRST + PAY_N - 1
BILL_FIRST, BILL_N = 8, 50
BILL_LAST = BILL_FIRST + BILL_N - 1
SAV_FIRST, SAV_N = 8, 20
SAV_LAST = SAV_FIRST + SAV_N - 1
DEBT_FIRST, DEBT_N = 8, 15
DEBT_LAST = DEBT_FIRST + DEBT_N - 1
DEBT_SUM = DEBT_LAST + 7                     # first row of the debt summary block under the table
SUB_FIRST, SUB_N = 8, 30
SUB_LAST = SUB_FIRST + SUB_N - 1
LIST_HDR = 30                                # SETTINGS list tables: header row 30, data from 31
INC_N, EXP_N, SCAT_N, DCAT_N, PM_N = 10, 40, 15, 15, 15
OCC_FIRST = 5                                # CALC_BILLS: one row per bill per budget month
OCC_N = BILL_N * 12
OCC_LAST = OCC_FIRST + OCC_N - 1
PLAN_MONTHS = 360                            # debt payoff simulation horizon (30 years)
PLAN_FIRST = 25                              # first month row on the debt plan sheets (rows 5-19 hold the debt order)
DETAIL_N = 15                                # bills listed for one paycheck
UPCOMING_N = 10

FREQS = ["Weekly", "Biweekly", "Semi-monthly", "Monthly", "Custom"]
WEEKEND = ["No change", "Friday before", "Monday after"]
TX_TYPES = ["Income", "Expense", "Bill", "Subscription", "Savings", "Savings withdrawal", "Debt payment"]
INCOME_TYPES = ["Paycheck", "Monthly", "Irregular"]
RECUR = [("Monthly", 1), ("Every 2 months", 2), ("Quarterly", 3), ("Every 6 months", 6), ("Annually", 12), ("One-time", 0)]
PAY_FROM = ["Auto (last paycheck before due date)", "1st paycheck of the month", "2nd paycheck of the month",
            "Last paycheck of the month"]
SUB_FREQ = [("Weekly", 0), ("Monthly", 1), ("Quarterly", 3), ("Every 6 months", 6), ("Annually", 12)]
SUB_STATUS = ["Active", "Paused", "Cancelled"]
GOAL_STATUS_DONE = "Complete"
CURRENCIES = ["$", "€", "£", "C$", "A$", "¥", "₹", "CHF", "R", "kr"]
STRATEGIES = ["Snowball (smallest balance first)", "Avalanche (highest interest first)"]
YESNO = ["Yes", "No"]

# ---------------------------------------------------------------- formats
MONEY = '#,##0.00;[Red]-#,##0.00'
MONEY0 = '#,##0;[Red]-#,##0'
DATE = "mm/dd/yyyy"
PCT = "0.0%"
INT0 = "0"

# Brass Ledger palette
GREEN, GREEN2, BRASS, PAPER, INK, INK2 = "1F3D36", "2B5148", "D29A3A", "FAF7F2", "222222", "444444"
BORDER, WHITE, POS, NEG, AMBER_C = "E6E1D8", "FFFFFF", "2E7D4F", "B3261E", "C77A1A"
CALC_C, BRASS_TINT, POS_TINT, NEG_TINT, MUTED = "F1ECE2", "F6EBD3", "E4EFE8", "F8E1DE", "C9D3CF"
BODY, TITLE_FONT = "Inter", "Georgia"

thin = Side(style="thin", color=BORDER)
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
F_INPUT = PatternFill("solid", start_color=WHITE, end_color=WHITE)
F_CALC = PatternFill("solid", start_color=CALC_C, end_color=CALC_C)
F_HEAD = PatternFill("solid", start_color=GREEN, end_color=GREEN)
F_PAPER = PatternFill("solid", start_color=PAPER, end_color=PAPER)


def font(size=10, bold=False, color=INK, italic=False, name=BODY):
    return Font(name=name, size=size, bold=bold, color=color, italic=italic)


def q(sheet):
    return f"'{sheet}'"


def ref(sheet, rng):
    return f"{q(sheet)}!{rng}"


def col_rng(sheet, col, first, last):
    return f"{q(sheet)}!${col}${first}:${col}${last}"


class Cells:
    """Brass Ledger cell styles. Inputs: white with a light border, unlocked. Formulas: shaded, locked."""

    def inp(self, c, value=None, fmt=None):
        if value is not None:
            c.value = value
        c.fill = F_INPUT
        c.border = BOX
        c.font = font()
        c.protection = Protection(locked=False)
        if fmt:
            c.number_format = fmt

    def calc(self, c, value=None, fmt=None, bold=False):
        if value is not None:
            c.value = value
        c.fill = F_CALC
        c.border = BOX
        c.font = font(bold=bold)
        c.protection = Protection(locked=True)
        if fmt:
            c.number_format = fmt

    def head(self, ws, row, col, text, width=None):
        c = ws.cell(row=row, column=col, value=text)
        c.font = font(9, True, PAPER)
        c.fill = F_HEAD
        c.border = Border(left=Side(style="thin", color=GREEN), right=Side(style="thin", color=PAPER))
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        if width:
            ws.column_dimensions[c.column_letter].width = width
        return c

    def label(self, ws, cell, text, bold=False, size=None, wrap=False):
        c = ws[cell]
        c.value = text
        c.font = font(size or 10, bold)
        c.alignment = Alignment(wrap_text=wrap, vertical="top" if wrap else "center", indent=1)
        return c

    def kicker(self, ws, cell, text, to_col=None):
        """Brass section label with a brass rule under it (as on the other Brass Ledger products)."""
        c = ws[cell]
        c.value = text.upper() if not str(text).startswith("=") else text
        c.font = font(9, True, BRASS)
        c.alignment = Alignment(vertical="bottom")
        if to_col:
            for col in range(c.column, to_col + 1):
                ws.cell(row=c.row, column=col).border = Border(bottom=Side(style="medium", color=BRASS))
        ws.row_dimensions[c.row].height = 20
        return c

    def note(self, ws, cell, text, size=9):
        c = ws[cell]
        c.value = text
        c.font = font(size, color=INK2, italic=True)
        return c

    def title(self, ws, text, sub):
        """Stored in A1/A2; brand() turns them into the green title bar."""
        ws["A1"].value = text
        ws["A2"].value = sub
        ws.sheet_view.zoomScale = 100

    edition = "excel"           # "excel" or "gsheets"

    def name(self, wb, nm, target):
        wb.defined_names[nm] = DefinedName(nm, attr_text=target)
        self.__dict__.setdefault("_names", {})[nm] = target

    def dv_list(self, ws, rng, source, strict=True, prompt=None):
        source = self.__dict__.get("_names", {}).get(source, source)   # direct range: works the same in Excel and Google Sheets
        v = DataValidation(type="list", formula1=source, allow_blank=True, showErrorMessage=strict,
                           errorTitle="Pick from the list", error="Choose a value from the dropdown list.")
        if prompt:
            v.prompt, v.showInputMessage = prompt, True
        ws.add_data_validation(v)
        v.add(rng)

    def dv_num(self, ws, rng, lo=0, hi=1e12, kind="decimal", msg="Enter a number of 0 or more."):
        v = DataValidation(type=kind, operator="between", formula1=str(lo), formula2=str(hi), allow_blank=True,
                           showErrorMessage=True, errorTitle="Check the number", error=msg)
        ws.add_data_validation(v)
        v.add(rng)

    def dv_date(self, ws, rng):
        v = DataValidation(type="date", operator="between", formula1="36526", formula2="73051", allow_blank=True,
                           showErrorMessage=True, errorTitle="Date", error="Enter a date, for example 1/15/2027.")
        ws.add_data_validation(v)
        v.add(rng)

    def databar(self, ws, rng, rule):
        if self.edition == "excel":             # Google Sheets has no data bars
            ws.conditional_formatting.add(rng, rule)

    def table(self, ws, name, rng):
        if self.edition != "excel":             # Google Sheets converts Excel tables unpredictably: plain ranges there
            return
        t = Table(displayName=name, ref=rng)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
        ws.add_table(t)

    def protect(self, ws):
        p = ws.protection
        p.sheet = True
        for attr in ("formatColumns", "formatRows", "formatCells", "autoFilter", "sort"):
            setattr(p, attr, False)
