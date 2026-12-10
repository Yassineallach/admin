"""Brass Ledger look for the Paycheck Budget Planner: title bars, paper background, Inter / Georgia, brass section
labels, and the icon sidebar shared with the other Brass Ledger workbooks.

Styling only: no formula is changed here.
"""
from __future__ import annotations

import sys
from copy import copy
from pathlib import Path

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.hyperlink import Hyperlink

from pbp_base import *  # noqa: F401,F403

HERE = Path(__file__).resolve().parent
for p in (HERE / "vendor", HERE.parents[1] / "productivity-bundle" / "build"):
    if p.exists():
        sys.path.insert(0, str(p))
import bl_polish as BP  # noqa: E402

PRODUCT = "Paycheck Budget Planner"
NAV = [(S_DASH, "bar_chart", "Home"), (S_START, "question", "Start"), (S_SET, "gear", "Setup"),
       (S_PAY, "wallet", "Pay"), (S_MB, "pie", "Budget"), (S_BILL, "receipt", "Bills"), (S_TX, "clipboard", "Spend"),
       (S_SAV, "piggy", "Save"), (S_DEBT, "card", "Debt"), (S_SUB, "repeat", "Subs"), (S_ANN, "calendar", "Year")]
SIDEBAR_ROWS = {S_START: 60, S_SET: 60, S_DASH: 75, S_PAY: 75, S_MB: 155, S_BILL: 60, S_TX: 120, S_SAV: 60,
                S_DEBT: 60, S_SUB: 60, S_ANN: 60}


def _is_plain(c):
    f = c.fill
    no_fill = f is None or f.fill_type is None or (f.start_color and f.start_color.rgb in ("00000000", None))
    b = c.border
    no_border = b is None or not (b.left.style or b.right.style or b.top.style or b.bottom.style)
    return no_fill and no_border


def brand_sheet(ws, last_col=None):
    last = last_col or max(ws.max_column, 8)
    last_row = ws.max_row
    title, sub = ws["A1"].value, ws["A2"].value
    if ws.title == S_START:
        title, sub = ws["B1"].value, ws["B2"].value
        ws["B1"].value = ws["B2"].value = None
    ws["A1"].value = ws["A2"].value = None
    note3 = ws["A3"].value
    if note3 and not ws["B3"].value:
        ws["A3"].value = None
        ws["B3"].value = note3
        ws["B3"].font = Font(name=BODY, size=9, italic=True, color=INK2)
        ws["B3"].alignment = Alignment(vertical="center")
    # fonts and section labels
    for row in ws.iter_rows(min_row=3, max_row=last_row, max_col=last + 1):
        for c in row:
            fo = c.font
            if fo is None:
                continue
            name = fo.name if fo.name == TITLE_FONT else BODY
            dark = fo.color is None or fo.color.rgb in ("FF000000", "00000000", "FF" + INK, INK)
            if fo.b and dark and isinstance(c.value, str) and _is_plain(c) and c.row > 3 and not fo.i and (fo.sz or 11) <= 12:
                c.value = c.value if c.value.startswith("=") else c.value.upper()
                c.font = Font(name=BODY, size=9, bold=True, color=BRASS)
                c.border = Border(bottom=Side(style="medium", color=BRASS))
                continue
            if fo.i and _is_plain(c):
                c.font = Font(name=BODY, size=9, italic=True, color=INK2)
                continue
            nf = copy(fo)
            nf.name = name
            if nf.sz in (None, 11):
                nf.sz = 10
            if nf.color is None or (nf.color.rgb in ("FF000000", "00000000")):
                nf.color = INK
            c.font = nf
    # paper background
    paper = PatternFill("solid", start_color=PAPER, end_color=PAPER)
    for row in ws.iter_rows(min_row=1, max_row=max(last_row, 40), max_col=last + 1):
        for c in row:
            f = c.fill
            if f is None or f.fill_type is None:
                c.fill = paper
    # title bar
    green = PatternFill("solid", start_color=GREEN, end_color=GREEN)
    for r in (1, 2):
        for col in range(1, last + 2):
            ws.cell(row=r, column=col).fill = green
            ws.cell(row=r, column=col).border = Border()
    ws.merge_cells(start_row=1, start_column=2, end_row=1, end_column=last - 1)
    t = ws["B1"]
    t.value = f"{str(title).upper()}  ·  {PRODUCT}" if ws.title != S_START else f"START HERE  ·  {PRODUCT}"
    t.font = Font(name=TITLE_FONT, size=16, bold=True, color=PAPER)
    t.alignment = Alignment(vertical="center")
    b = ws.cell(row=1, column=last, value="BRASS LEDGER")
    b.font = Font(name=BODY, size=9, bold=True, color=BRASS)
    b.alignment = Alignment(horizontal="right", vertical="center")
    ws.merge_cells(start_row=2, start_column=2, end_row=2, end_column=last - 1)
    s = ws["B2"]
    s.value = sub
    s.font = Font(name=BODY, size=9, bold=True, color=MUTED)
    s.alignment = Alignment(vertical="center")
    h = ws.cell(row=2, column=last)
    target, lab = (S_START, "Start here  →") if ws.title == S_DASH else (S_DASH, "←  Dashboard")
    h.value = lab
    h.hyperlink = Hyperlink(ref=h.coordinate, location=f"'{target}'!A1")
    h.font = Font(name=BODY, size=9, bold=True, color=BRASS)
    h.alignment = Alignment(horizontal="right", vertical="center")
    if ws.column_dimensions[L(last)].width is None or ws.column_dimensions[L(last)].width < 16:
        ws.column_dimensions[L(last)].width = 16
    ws.row_dimensions[1].height = 36
    ws.row_dimensions[2].height = 22
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = GREEN
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def brand(wb):
    for nm in VISIBLE:
        brand_sheet(wb[nm])


def add_sidebars(wb):
    return BP.add_sidebars(wb, NAV, SIDEBAR_ROWS, skip=tuple(HIDDEN), max_last=160)


def finish(path, layers):
    BP.finish(path, layers)
