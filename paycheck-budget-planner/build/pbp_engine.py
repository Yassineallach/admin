"""Paycheck Budget Planner: assembles the workbook.

Usage: python pbp_engine.py [OUT_DIR]   -> Paycheck_Budget_Planner.xlsx and Paycheck_Budget_Planner_Demo.xlsx
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook

import pbp_data
from pbp_base import *  # noqa: F401,F403
from pbp_core import Core
from pbp_track import Track
from pbp_views import Views
import pbp_brand

ORDER = VISIBLE + HIDDEN


class Planner(Core, Track, Views):
    def __init__(self, data, edition="excel"):
        self.data = data
        self.edition = edition
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.ws = {n: self.wb.create_sheet(n) for n in ORDER}
        self.rows = {}

    def build(self):
        self.build_settings()
        self.build_calc()
        self.build_lookups()
        self.build_tx()
        self.build_planner()
        self.build_bills()
        self.build_savings()
        self.build_debts()
        self.build_subs()
        self.build_monthly()
        self.build_annual()
        self.build_dashboard()
        self.build_start()
        pbp_brand.brand(self.wb)
        for n in HIDDEN:
            self.ws[n].sheet_state = "hidden"
            self.protect(self.ws[n])
        self.wb.active = 0
        for ws in self.wb.worksheets:
            ws.sheet_view.tabSelected = ws.title == S_START
        self.wb.calculation.fullCalcOnLoad = True
        self.wb.properties.title = "Paycheck Budget Planner"
        self.wb.properties.creator = "Brassledger"
        return self.wb


def build(data, path, edition="excel"):
    """Excel edition: drawn icon sidebar, Excel tables, data bars. Google Sheets edition: same formulas, text sidebar
    links only (Sheets can't show drawn shapes), no tables or data bars."""
    wb = Planner(data, edition).build()
    layers = pbp_brand.add_sidebars(wb)
    wb.save(path)
    if edition == "excel":
        pbp_brand.finish(path, layers)
    return path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "dist"
    out.mkdir(parents=True, exist_ok=True)
    print(build(pbp_data.blank(), out / "Paycheck_Budget_Planner.xlsx"))
    print(build(pbp_data.demo(), out / "Paycheck_Budget_Planner_Demo.xlsx"))
    print(build(pbp_data.blank(), out / "Paycheck_Budget_Planner_GoogleSheets.xlsx", "gsheets"))
    print(build(pbp_data.demo(), out / "Paycheck_Budget_Planner_Demo_GoogleSheets.xlsx", "gsheets"))
