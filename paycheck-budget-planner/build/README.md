# Paycheck Budget Planner: build scripts

| File | What it does |
|---|---|
| `pbp_engine.py` | Builds `Paycheck_Budget_Planner.xlsx` (blank) and `Paycheck_Budget_Planner_Demo.xlsx`: `python pbp_engine.py [OUT_DIR]` |
| `pbp_base.py` | Sheet names, sizes, lists, formats, cell and validation helpers |
| `pbp_core.py` | SETTINGS, hidden CALC sheet (months, pay-date generator, dropdown lists), EXPENSE TRACKER, PAYCHECK PLANNER |
| `pbp_track.py` | BILL TRACKER and the CALC_BILLS occurrence engine, SAVINGS, DEBT (+ snowball / avalanche simulations), SUBSCRIPTIONS |
| `pbp_views.py` | MONTHLY BUDGET, ANNUAL OVERVIEW, DASHBOARD, START HERE |
| `pbp_data.py` | Blank-file starting lists and the demo household (fixed random seed) |
| `test_pbp.py` | 15 scenarios + the demo, recalculated in LibreOffice and compared with an independent Python model |
| `pbp_research.py` | Etsy competitor data used in the research report |
| `pbp_docs.py` | User guide, quick start, technical documentation, research report (PDF), listing copy and SEO text |

Requires Python 3.10+, openpyxl, reportlab; tests need LibreOffice and the `recalc.py` helper.
