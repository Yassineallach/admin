"""MONTHLY BUDGET, ANNUAL OVERVIEW, DASHBOARD, START HERE."""
from __future__ import annotations

from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter as gl

from pbp_base import *  # noqa: F401,F403
from pbp_core import AMBER, GREEN, RED
from pbp_brand import BP
from openpyxl.styles import Border, PatternFill, Side


def style_chart(ch, title, colors, legend=True, fmt="#,##0"):
    BP.clean_chart(ch, legend=legend)
    for s, c in zip(ch.series, colors):
        s.graphicalProperties.solidFill = c
        s.graphicalProperties.line.solidFill = c
    ch.title = title
    ch.y_axis.numFmt = fmt
    ch.gapWidth = 60


def brand_tiles(ws, label_row, value_row, first_col, last_col):
    """Green tiles with a small label and a brass figure (Brass Ledger dashboards)."""
    g = PatternFill("solid", start_color="1F3D36", end_color="1F3D36")
    edge = Side(style="medium", color="FAF7F2")
    for col in range(first_col, last_col + 1):
        lab, val = ws.cell(row=label_row, column=col), ws.cell(row=value_row, column=col)
        for c in (lab, val):
            c.fill = g
            c.border = Border(left=edge, right=edge)
        lab.font = Font(name="Inter", size=8, bold=True, color="C9D3CF")
        lab.alignment = Alignment(horizontal="left", vertical="bottom", indent=1, wrap_text=True)
        val.font = Font(name="Inter", size=15, bold=True, color="D29A3A")
        val.alignment = Alignment(horizontal="left", vertical="center", indent=1, shrink_to_fit=True)
    ws.row_dimensions[label_row].height = 30
    ws.row_dimensions[value_row].height = 34

MB_INC, MB_EXP, MB_SAV, MB_DEBT, MB_GRID = 15, 29, 73, 92, 112      # first data rows of each section


def month_default():
    return ('=IFERROR(INDEX(MonthLabels,MATCH(DATE(YEAR(TODAY()),MONTH(TODAY()),1),MonthStarts,0)),INDEX(MonthLabels,1))')


class Views(Cells):
    # ============================================================ MONTHLY BUDGET
    def build_monthly(self):
        ws, wb = self.ws[S_MB], self.wb
        self.title(ws, "MONTHLY BUDGET", "Budget against actual for the month you pick. Budgets come from SETTINGS (change one "
                                         "month in the grid at the bottom); actuals come from EXPENSE TRACKER.")
        for col, w in zip("ABCDEFGHIJKLMNOP", [3, 46, 14, 14, 14, 14, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]):
            ws.column_dimensions[col].width = w
        ws["B4"] = "Budget month"
        ws["B4"].font = Font(bold=True)
        self.inp(ws["C4"], month_default())
        self.dv_list(ws, "C4", "lstMonthLabels")

        self.calc(ws["E4"], "=IFERROR(MATCH(C4,MonthLabels,0),1)", ";;;")
        ws["E4"].fill, ws["E4"].border = PatternFill("solid", start_color="FAF7F2", end_color="FAF7F2"), Border()
        self.name(wb, "MBMonth", ref(S_MB, "$E$4"))
        m = "MBMonth"
        # summary
        for j, h in enumerate(["", "Budgeted", "Actual", "Difference", "Paychecks this month"]):
            if h:
                self.head(ws, 6, 2 + j, h)
        inc_b = f'SUMIFS(PayExpected,PayMonth,{m})+SUMIFS(IncAmount,IncType,"Monthly")+SUMIFS(IncAmount,IncType,"Irregular")'
        exp_b = f"SUM(D{MB_EXP}:D{MB_EXP + EXP_N - 1})"
        rows = [(7, "Income", f"={inc_b}", f'=SUMIFS(TxAmount,TxType,"Income",TxMonth,{m})', "D7-C7"),
                (8, "Expenses (bills, subscriptions, spending)", f"={exp_b}", f'=SUMIFS(TxNet,TxGroup,"Spending",TxMonth,{m})', "C8-D8"),
                (9, "Savings", "=SUM(SavCatBudget)", f'=SUMIFS(TxNet,TxGroup,"Savings",TxMonth,{m})', "D9-C9"),
                (10, "Debt payments", "=SUM(DebtCatBudget)", f'=SUMIFS(TxNet,TxGroup,"Debt",TxMonth,{m})', "C10-D10"),
                (11, "Remaining (income - expenses - savings - debt)", "=C7-C8-C9-C10", "=D7-D8-D9-D10", "D11-C11")]
        for r, text, b, a, v in rows:
            ws[f"B{r}"] = text
            self.calc(ws[f"C{r}"], b, MONEY)
            self.calc(ws[f"D{r}"], a, MONEY)
            self.calc(ws[f"E{r}"], "=" + v, MONEY)
        ws["B11"].font = Font(bold=True)
        self.calc(ws["F7"], f"=COUNTIFS(PayMonth,{m})", INT0, bold=True)
        ws["B12"] = "Difference: positive = better than budget (more income, or less spent)."
        ws["B12"].font = Font(italic=True, size=9)
        ws.conditional_formatting.add("E7:E11", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        ws.conditional_formatting.add("D11", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        # income by source
        r = MB_INC - 1
        for j, h in enumerate(["Income source", "Type", "Budgeted", "Actual", "Difference"]):
            self.head(ws, r, 2 + j, h)
        for i in range(INC_N):
            r = MB_INC + i
            sr = LIST_HDR + 1 + i
            self.calc(ws[f"B{r}"], f"={q(S_SET)}!B{sr}&\"\"")
            self.calc(ws[f"C{r}"], f"={q(S_SET)}!C{sr}&\"\"")
            self.calc(ws[f"D{r}"], f'=IF(B{r}="","",IF(C{r}="Paycheck",N({q(S_SET)}!D{sr})*COUNTIFS(PayMonth,{m}),N({q(S_SET)}!D{sr})))', MONEY)
            self.calc(ws[f"E{r}"], f'=IF(B{r}="","",SUMIFS(TxAmount,TxType,"Income",TxCat,B{r},TxMonth,{m}))', MONEY)
            self.calc(ws[f"F{r}"], f'=IF(B{r}="","",E{r}-D{r})', MONEY)
        r = MB_INC + INC_N
        ws[f"B{r}"] = "Other / uncategorized income"
        self.calc(ws[f"E{r}"], f"=D7-SUM(E{MB_INC}:E{r - 1})", MONEY)
        ws[f"B{r + 1}"] = ("Paycheck budgets here use the amounts on SETTINGS; the Income total above uses PAYCHECK PLANNER, "
                           "including any paycheck you changed there.")
        ws[f"B{r + 1}"].font = Font(italic=True, size=9)

        def cat_section(first, n, names, budget_expr, group, title):
            hr = first - 1
            for j, h in enumerate([title, "Budgeted", "Actual", "Left (budget - actual)", "Used"]):
                self.head(ws, hr, 2 + j, h)
            for i in range(n):
                r = first + i
                self.calc(ws[f"B{r}"], f'=INDEX({names},{i + 1})&""')
                self.calc(ws[f"C{r}"], budget_expr(i, r), MONEY)
                self.calc(ws[f"D{r}"], f'=IF(B{r}="","",SUMIFS(TxNet,TxGroup,"{group}",TxCat,B{r},TxMonth,{m}))', MONEY)
                self.calc(ws[f"E{r}"], f'=IF(B{r}="","",C{r}-D{r})', MONEY)
                self.calc(ws[f"F{r}"], f'=IF(OR(B{r}="",N(C{r})=0),"",D{r}/C{r})', PCT)
            r = first + n
            ws[f"B{r}"] = "Other / uncategorized"
            self.calc(ws[f"D{r}"], f'=SUMIFS(TxNet,TxGroup,"{group}",TxMonth,{m})-SUM(D{first}:D{r - 1})', MONEY)
            ws[f"B{r + 1}"] = "Total"
            ws[f"B{r + 1}"].font = Font(bold=True)
            self.calc(ws[f"C{r + 1}"], f"=SUM(C{first}:C{r - 1})", MONEY, bold=True)
            self.calc(ws[f"D{r + 1}"], f"=SUM(D{first}:D{r})", MONEY, bold=True)
            self.calc(ws[f"E{r + 1}"], f"=C{r + 1}-D{r + 1}", MONEY, bold=True)
            ws.conditional_formatting.add(f"E{first}:E{r + 1}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
            self.databar(ws, f"F{first}:F{r - 1}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="D29A3A"))

        def exp_budget(i, r):
            g = MB_GRID + i
            return f'=IF(B{r}="","",IF(INDEX($D${g}:$O${g},{m})="",N(INDEX(ExpBudget,{i + 1})),INDEX($D${g}:$O${g},{m})))'
        cat_section(MB_EXP, EXP_N, "ExpNames", exp_budget, "Spending", "Expense category")
        cat_section(MB_SAV, SCAT_N, "SavCatNames", lambda i, r: f'=IF(B{r}="","",N(INDEX(SavCatBudget,{i + 1})))', "Savings", "Savings category")
        cat_section(MB_DEBT, DCAT_N, "DebtCatNames", lambda i, r: f'=IF(B{r}="","",N(INDEX(DebtCatBudget,{i + 1})))', "Debt", "Debt category")
        # per-month expense budget grid
        gh = MB_GRID - 1
        ws[f"B{gh - 1}"] = "Change an expense budget for one month (blank = the monthly budget on SETTINGS)"
        ws[f"B{gh - 1}"].font = Font(bold=True)
        self.head(ws, gh, 2, "Expense category")
        self.head(ws, gh, 3, "Usual (SETTINGS)")
        for j in range(12):
            c = self.head(ws, gh, 4 + j, None)
            c.value = f"=INDEX(MonthLabels,{j + 1})"
        for i in range(EXP_N):
            r = MB_GRID + i
            self.calc(ws[f"B{r}"], f'=INDEX(ExpNames,{i + 1})&""')
            self.calc(ws[f"C{r}"], f'=IF(B{r}="","",N(INDEX(ExpBudget,{i + 1})))', MONEY)
            for j in range(12):
                self.inp(ws.cell(row=r, column=4 + j), None, MONEY)
        self.dv_num(ws, f"D{MB_GRID}:O{MB_GRID + EXP_N - 1}")
        for j in range(12):
            col = gl(4 + j)
            self.name(wb, f"GridM{j + 1}", col_rng(S_MB, col, MB_GRID, MB_GRID + EXP_N - 1))
        self.name(wb, "GridDefault", col_rng(S_MB, "C", MB_GRID, MB_GRID + EXP_N - 1))
        for i, (cat, month, amt) in enumerate(self.data.get("grid", [])):
            names = [c[0] for c in self.data["expcats"]]
            ws.cell(row=MB_GRID + names.index(cat), column=3 + month, value=amt)
        ws.freeze_panes = "C5"
        self.protect(ws)

    # ============================================================ ANNUAL OVERVIEW
    def build_annual(self):
        ws, wb = self.ws[S_ANN], self.wb
        self.title(ws, "ANNUAL OVERVIEW", "The 12 months of your budget year side by side. Everything here is calculated.")
        heads = [("B", "Month", 11), ("C", "Paychecks", 11), ("D", "Budgeted income", 13), ("E", "Actual income", 13),
                 ("F", "Budgeted expenses", 13), ("G", "Actual expenses", 13), ("H", "Savings (net)", 12),
                 ("I", "Debt payments", 12), ("J", "Remaining", 13), ("K", "Savings rate", 9),
                 ("L", "Remaining so far (cumulative)", 14), ("M", "Expense budget left", 13)]
        from openpyxl.utils import column_index_from_string as ci
        hr = 5
        for col, h, w in heads:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 45
        f = hr + 1
        for j in range(12):
            r = f + j
            mm = j + 1
            self.calc(ws[f"B{r}"], f"=INDEX(MonthLabels,{mm})")
            self.calc(ws[f"C{r}"], f"=COUNTIFS(PayMonth,{mm})", INT0)
            self.calc(ws[f"D{r}"], f'=SUMIFS(PayExpected,PayMonth,{mm})+SUMIFS(IncAmount,IncType,"Monthly")+SUMIFS(IncAmount,IncType,"Irregular")', MONEY)
            self.calc(ws[f"E{r}"], f'=SUMIFS(TxAmount,TxType,"Income",TxMonth,{mm})', MONEY)
            self.calc(ws[f"F{r}"], f'=SUMPRODUCT((GridM{mm}="")*1,ExpBudget)+SUM(GridM{mm})', MONEY)
            self.calc(ws[f"G{r}"], f'=SUMIFS(TxNet,TxGroup,"Spending",TxMonth,{mm})', MONEY)
            self.calc(ws[f"H{r}"], f'=SUMIFS(TxNet,TxGroup,"Savings",TxMonth,{mm})', MONEY)
            self.calc(ws[f"I{r}"], f'=SUMIFS(TxNet,TxGroup,"Debt",TxMonth,{mm})', MONEY)
            self.calc(ws[f"J{r}"], f"=E{r}-G{r}-H{r}-I{r}", MONEY, bold=True)
            self.calc(ws[f"K{r}"], f'=IF(E{r}=0,"",H{r}/E{r})', PCT)
            self.calc(ws[f"L{r}"], f"=SUM($J${f}:J{r})", MONEY)
            self.calc(ws[f"M{r}"], f"=F{r}-G{r}", MONEY)
        tr = f + 12
        ws[f"B{tr}"] = "Year"
        ws[f"B{tr}"].font = Font(bold=True)
        for c in "CDEFGHIJM":
            self.calc(ws[f"{c}{tr}"], f"=SUM({c}{f}:{c}{tr - 1})", INT0 if c == "C" else MONEY, bold=True)
        self.calc(ws[f"K{tr}"], f'=IF(E{tr}=0,"",H{tr}/E{tr})', PCT, bold=True)
        ws.conditional_formatting.add(f"J{f}:J{tr}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        ws.conditional_formatting.add(f"M{f}:M{tr}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        self.name(wb, "AnnRows", ref(S_ANN, f"$B${f}:$M${tr - 1}"))
        r = tr + 2
        ws[f"B{r}"] = "Debt and savings this budget year"
        ws[f"B{r}"].font = Font(bold=True)
        items = [("Debt payments logged", f"=I{tr}", MONEY), ("Debt reduction (DEBT TRACKER)", "=DebtReduction", MONEY),
                 ("Total saved toward goals (SAVINGS TRACKER)", f"={q(S_SAV)}!$D$5", MONEY),
                 ("Subscriptions, yearly cost (active)", f"={q(S_SUB)}!$H$5", MONEY)]
        for i, (t, fm, fmt) in enumerate(items):
            ws[f"B{r + 1 + i}"] = t
            self.calc(ws[f"F{r + 1 + i}"], fm, fmt, bold=True)
        ch = BarChart()
        ch.type, ch.title = "col", "Income and expenses by month"
        ch.add_data(Reference(ws, min_col=5, min_row=hr, max_row=tr - 1), titles_from_data=True)
        ch.add_data(Reference(ws, min_col=7, min_row=hr, max_row=tr - 1), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=2, min_row=f, max_row=tr - 1))
        style_chart(ch, "Income and expenses by month", ["1F3D36", "D29A3A"])
        ch.height, ch.width = 7.5, 18
        ch.anchor = f"B{r + 7}"
        ws.add_chart(ch)
        self.rows["ann_first"] = f
        ws.freeze_panes = f"C{f}"
        self.protect(ws)

    # ============================================================ DASHBOARD
    def build_dashboard(self):
        ws, wb = self.ws[S_DASH], self.wb
        self.title(ws, "DASHBOARD", "Everything here updates from your entries. Pick a month to see it.")
        for col, w in zip("ABCDEFGHIJKLMNOP", [3, 26, 15, 15, 19, 12, 15, 15, 3, 28, 13, 13, 13, 13, 3, 3]):
            ws.column_dimensions[col].width = w
        ws["B4"] = "Month"
        ws["B4"].font = Font(bold=True)
        self.inp(ws["C4"], month_default())
        self.dv_list(ws, "C4", "lstMonthLabels")
        self.calc(ws["D4"], "=IFERROR(MATCH(C4,MonthLabels,0),1)", ";;;")
        ws["D4"].fill, ws["D4"].border = PatternFill("solid", start_color="FAF7F2", end_color="FAF7F2"), Border()
        ws["E4"] = '="Amounts in "&Currency'
        self.name(wb, "DashMonth", ref(S_DASH, "$D$4"))
        m = "DashMonth"
        a = q(S_ANN)
        fa = self.rows["ann_first"]
        ann = lambda col: f"INDEX({a}!${col}${fa}:${col}${fa + 11},{m})"   # noqa: E731
        ytd = lambda col: f"SUM({a}!${col}${fa}:INDEX({a}!${col}${fa}:${col}${fa + 11},{m}))"   # noqa: E731
        # this month
        ws["B6"] = "This month"
        ws["B6"].font = Font(bold=True)
        tiles = [("Total income", f"={ann('E')}", MONEY), ("Total expenses", f"={ann('G')}", MONEY),
                 ("Total savings", f"={ann('H')}", MONEY), ("Total debt payments", f"={ann('I')}", MONEY),
                 ("Remaining money", f"={ann('J')}", MONEY),
                 ("Monthly budget balance", f"={ann('D')}-{ann('F')}-SUM(SavCatBudget)-SUM(DebtCatBudget)", MONEY)]
        for j, (lab, fm, fmt) in enumerate(tiles):
            c = 2 + j
            self.head(ws, 7, c, lab)
            self.calc(ws.cell(row=8, column=c), fm, fmt, bold=True)
        self.head(ws, 7, 8, "Savings rate")
        for rr in (7, 12, 16):
            ws.row_dimensions[rr].height = 32
        self.calc(ws["H8"], f'=IFERROR({ann("H")}/{ann("E")},0)', PCT, bold=True)
        brand_tiles(ws, 7, 8, 2, 8)
        ws["B9"] = ("Monthly budget balance = budgeted income - budgeted expenses, savings and debt payments "
                    "(what your plan leaves unassigned).")
        ws["B9"].font = Font(italic=True, size=9)
        ws["B11"] = "Budget year to date (up to the month above)"
        ws["B11"].font = Font(bold=True)
        tiles = [("Income", f"={ytd('E')}"), ("Expenses", f"={ytd('G')}"), ("Savings", f"={ytd('H')}"),
                 ("Debt payments", f"={ytd('I')}"), ("Remaining", f"={ytd('J')}")]
        for j, (lab, fm) in enumerate(tiles):
            self.head(ws, 12, 2 + j, lab)
            self.calc(ws.cell(row=13, column=2 + j), fm, MONEY, bold=True)
        self.head(ws, 12, 7, "Savings rate")
        self.calc(ws["G13"], "=IFERROR(D13/B13,0)", PCT, bold=True)
        self.head(ws, 12, 8, "Cash on hand now (est.)")
        self.calc(ws["H13"], '=IFERROR(INDEX(PayCash,MAX(1,COUNTIF(PayDates,"<="&TODAY()))),0)', MONEY, bold=True)
        brand_tiles(ws, 12, 13, 2, 8)
        for rng in ("B8:G8", "B13:F13", "H13"):
            ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0"], fill=RED,
                                                          font=Font(name="Inter", bold=True, color="B3261E")))
        # upcoming bills
        r0 = 15
        ws[f"B{r0}"] = '="Upcoming and overdue bills (next "&UpcomingDays&" days)"'
        ws[f"B{r0}"].font = Font(bold=True)
        for j, h in enumerate(["Due date", "Bill", "Amount", "Status", "Paycheck #", "Paycheck date"]):
            self.head(ws, r0 + 1, 2 + j, h)
        for k in range(1, UPCOMING_N + 1):
            r = r0 + 1 + k
            row = f"MATCH(SMALL(OccUpKey,{k}),OccUpKey,0)"
            self.calc(ws[f"B{r}"], f'=IFERROR(INDEX(OccDue,{row}),"")', DATE)
            self.calc(ws[f"C{r}"], f'=IFERROR(INDEX(OccName,{row}),"")')
            self.calc(ws[f"D{r}"], f'=IFERROR(INDEX(OccAmount,{row})-INDEX(OccPaid,{row}),"")', MONEY)
            self.calc(ws[f"E{r}"], f'=IFERROR(INDEX(OccStatus,{row}),"")')
            self.calc(ws[f"F{r}"], f'=IFERROR(INDEX(OccPaycheck,{row}),"")', INT0)
            self.calc(ws[f"G{r}"], f'=IF(F{r}="","",IFERROR(INDEX(PayDates,F{r}),""))', DATE)
        up_end = r0 + 1 + UPCOMING_N
        ws.conditional_formatting.add(f"E{r0 + 2}:E{up_end}", FormulaRule(formula=[f'E{r0 + 2}="Overdue"'], fill=RED))
        ws.conditional_formatting.add(f"E{r0 + 2}:E{up_end}", FormulaRule(formula=[f'E{r0 + 2}="Due soon"'], fill=AMBER))
        ws[f"B{up_end + 1}"] = '="Overdue bills: "&COUNTIF(OccStatus,"Overdue")&"   ·   Amount shown is what is still unpaid."'
        ws[f"B{up_end + 1}"].font = Font(italic=True, size=9)
        # spending by category (top 10) on the right
        c = self.ws[S_CALC]
        c["AE4"], c["AF4"], c["AH4"], c["AI4"] = "category", "spent (selected month)", "top value", "top category"
        for i in range(EXP_N):
            r = 5 + i
            c[f"AE{r}"] = f'=INDEX(ExpNames,{i + 1})&""'
            c[f"AG{r}"] = f'=IF(AE{r}="",0,SUMIFS(TxNet,TxGroup,"Spending",TxCat,AE{r},TxMonth,DashMonth))'
            c[f"AF{r}"] = f'=IF(AE{r}="",-1,AG{r}-{i + 1}/10000000)'
        ro = 5 + EXP_N
        c[f"AE{ro}"] = "Other / uncategorized"
        c[f"AG{ro}"] = f'=SUMIFS(TxNet,TxGroup,"Spending",TxMonth,DashMonth)-SUM(AG5:AG{ro - 1})'
        c[f"AF{ro}"] = f"=AG{ro}-1/1000000000"
        for k in range(1, 11):
            r = 4 + k
            c[f"AH{r}"] = f"=LARGE($AF$5:$AF${5 + EXP_N},{k})"
            c[f"AI{r}"] = f'=IF(AH{r}<0.005,"",INDEX($AE$5:$AE${5 + EXP_N},MATCH(AH{r},$AF$5:$AF${5 + EXP_N},0)))'
        ws["J15"] = "Spending by category (this month)"
        ws["J15"].font = Font(bold=True)
        self.head(ws, 16, 10, "Category")
        self.head(ws, 16, 11, "Spent")
        self.head(ws, 16, 12, "Budget")
        self.head(ws, 16, 13, "Left")
        for k in range(1, 11):
            r = 16 + k
            self.calc(ws[f"J{r}"], f"={q(S_CALC)}!AI{4 + k}")
            self.calc(ws[f"K{r}"], f'=IF(J{r}="","",ROUND({q(S_CALC)}!AH{4 + k},2))', MONEY)
            self.calc(ws[f"L{r}"], f'=IF(OR(J{r}="",J{r}="Other / uncategorized"),"",IFERROR(INDEX({q(S_MB)}!$C${MB_EXP}:$C${MB_EXP + EXP_N - 1},MATCH(J{r},ExpNames,0)),""))', MONEY)
            self.calc(ws[f"M{r}"], f'=IF(L{r}="","",L{r}-K{r})', MONEY)
        ws.conditional_formatting.add("M17:M26", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        ws["J27"] = '="Budgets shown are for the MONTHLY BUDGET month ("&' + q(S_MB) + '!C4&")."'
        ws["J27"].font = Font(italic=True, size=9)
        # savings progress
        ws["J29"] = "Savings progress"
        ws["J29"].font = Font(bold=True)
        for j, h in enumerate(["Goal", "Saved", "Target", "Complete"]):
            self.head(ws, 30, 10 + j, h)
        for k in range(1, 11):
            r = 30 + k
            self.calc(ws[f"J{r}"], f'=INDEX(GoalNames,{k})&""')
            self.calc(ws[f"K{r}"], f'=IF(J{r}="","",INDEX(GoalCurrent,{k}))', MONEY)
            self.calc(ws[f"L{r}"], f'=IF(J{r}="","",INDEX(GoalTarget,{k}))', MONEY)
            self.calc(ws[f"M{r}"], f'=IF(J{r}="","",INDEX(GoalPct,{k}))', PCT)
        self.databar(ws, "M31:M40", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="2E7D4F"))
        ws["J42"] = "Debt"
        ws["J42"].font = Font(bold=True)
        ws["J43"], ws["J44"], ws["J45"] = "Current balance (est.)", "Debt reduction so far", "Debt-free date (est.)"
        self.calc(ws["L43"], "=DebtTotalCurrent", MONEY, bold=True)
        self.calc(ws["L44"], "=DebtReduction", MONEY, bold=True)
        self.calc(ws["L45"], "=DebtFreeDate", DATE, bold=True)
        # charts
        ch = BarChart()
        ch.type, ch.title = "col", "Monthly income vs expenses"
        ann_ws = self.ws[S_ANN]
        ch.add_data(Reference(ann_ws, min_col=5, min_row=fa - 1, max_row=fa + 11), titles_from_data=True)
        ch.add_data(Reference(ann_ws, min_col=7, min_row=fa - 1, max_row=fa + 11), titles_from_data=True)
        ch.set_categories(Reference(ann_ws, min_col=2, min_row=fa, max_row=fa + 11))
        style_chart(ch, "Monthly income vs expenses", ["1F3D36", "D29A3A"])
        ch.height, ch.width = 7.5, 17
        ch.anchor = f"B{up_end + 3}"
        ws.add_chart(ch)
        ch2 = BarChart()
        ch2.type, ch2.title = "bar", "Spending by category (this month)"
        ch2.add_data(Reference(ws, min_col=11, min_row=16, max_row=26), titles_from_data=True)
        ch2.set_categories(Reference(ws, min_col=10, min_row=17, max_row=26))
        style_chart(ch2, "Spending by category (this month)", ["D29A3A"], legend=False)
        ch2.height, ch2.width = 7.5, 13
        ch2.anchor = "J47"
        ws.add_chart(ch2)
        ch3 = BarChart()
        ch3.type, ch3.title = "bar", "Savings goals (% complete)"
        ch3.add_data(Reference(ws, min_col=13, min_row=30, max_row=40), titles_from_data=True)
        ch3.set_categories(Reference(ws, min_col=10, min_row=31, max_row=40))
        style_chart(ch3, "Savings goals (% complete)", ["2E7D4F"], legend=False, fmt="0%")
        ch3.y_axis.scaling.max = 1
        ch3.height, ch3.width = 7.5, 17
        ch3.anchor = f"B{up_end + 19}"
        ws.add_chart(ch3)
        self.rows["dash_upcoming"] = r0 + 2
        self.protect(ws)

    # ============================================================ START HERE
    def build_start(self):
        ws = self.ws[S_START]
        ws.column_dimensions["A"].width = 3
        ws.column_dimensions["B"].width = 120
        ws["B1"] = "PAYCHECK BUDGET PLANNER"
        ws["B1"].font = Font(bold=True, size=16)
        ws["B2"] = ("Plan every paycheck, pay every bill on time, and see where your money goes."
                    + ("  ·  Google Sheets edition" if self.edition != "excel" else "  ·  Excel edition"))
        ws["B2"].font = Font(italic=True)
        text = [
            ("HOW IT WORKS", None),
            ("Three kinds of sheets:", None),
            ("1. Setup: SETTINGS (once), then BILL TRACKER, SAVINGS TRACKER, DEBT TRACKER and SUBSCRIPTION TRACKER (one row per item).", None),
            ("2. Daily: EXPENSE TRACKER. Every real transaction goes here ONCE: pay received, bills paid, purchases, savings deposits, debt payments.", None),
            ("3. Results: PAYCHECK PLANNER, MONTHLY BUDGET, ANNUAL OVERVIEW and DASHBOARD calculate from the two above. You don't type totals anywhere.", None),
            ("White cells with a border are for you. Shaded cells are formulas and are locked (Excel: Review > Unprotect Sheet; there is no password).", None),
            ("Google Sheets: use the Google Sheets edition (File > Make a copy from the link in the guide). Locked cells show a warning before you change them. "
             "The icon bar on the left appears in Excel only; in Google Sheets use the text links in column A or the tabs at the bottom.", None),
            ("", None),
            ("SETUP (about 20 minutes)", None),
            ("1. SETTINGS: currency, budget start date (any month), pay frequency and pay dates.", None),
            ("   Weekly or Biweekly: enter any recent payday; the schedule counts 7 or 14 days from it (so some months get 3 biweekly paychecks, handled automatically).", None),
            ("   Semi-monthly: enter the two days of the month you are paid (e.g. 15 and 31 = 15th and last day). Monthly: the payday. Choose what happens when it falls on a weekend.", None),
            ("   Custom or irregular pay: choose Custom and type each pay date in 'Custom date' on PAYCHECK PLANNER, and the expected amount in 'Expected income'.", None),
            ("   Cash in your account on the start date: PAYCHECK PLANNER carries it forward, so you can see the cash you'll have after every paycheck.", None),
            ("2. SETTINGS lists: income sources (type Paycheck = take-home pay per paycheck; Monthly or Irregular = other income per month), expense, savings and debt categories with monthly budgets, payment methods.", None),
            ("3. SETTINGS 'Plan per paycheck': how much of each paycheck goes to variable spending, savings and extra debt payments. Change single paychecks on PAYCHECK PLANNER.", None),
            ("4. BILL TRACKER: each bill once, with amount, first due date and how often it repeats. Choose which paycheck pays it (Auto = the last paycheck before the due date).", None),
            ("5. SAVINGS TRACKER (goals), DEBT TRACKER (balances, APR, minimum and extra payments), SUBSCRIPTION TRACKER.", None),
            ("", None),
            ("ENTERING MONEY (EXPENSE TRACKER)", None),
            ("Date, Description, Type, Category, Amount (always positive), Payment method.", None),
            ("Type: Income (pay and other money in) · Expense (everyday spending) · Bill · Subscription · Savings (money into savings) · Savings withdrawal · Debt payment.", None),
            ("For a Bill, Subscription or Debt payment, pick it in 'Bill / goal / debt / subscription'. That marks the bill paid and lowers the debt. For Savings, pick the goal.", None),
            ("Category can be left blank for linked items: the bill's, goal's or debt's category is used.", None),
            ("Paycheck # fills itself from the date (the paycheck whose period the date falls in). Type a number only to move a transaction to another paycheck.", None),
            ("", None),
            ("AUTOMATIC CALCULATIONS", None),
            ("PAYCHECK PLANNER: Remaining balance = Actual income - bills, subscriptions and variable expenses - savings - debt payments, for each paycheck period.", None),
            ("Cash on hand after each paycheck = what was carried in + that paycheck's result (the actual result once you're paid, the plan before). 'Cash short' warns you early.", None),
            ("Planned bills per paycheck come from BILL TRACKER; planned left over = expected income - planned bills - planned spending, savings and debt.", None),
            ("MONTHLY BUDGET: budget against actual by category for the month you pick; change one month's budget in the grid at the bottom.", None),
            ("BILL TRACKER: each bill's due dates for the 12 months, the paycheck that covers it, and Paid / Due soon / Overdue / Autopay scheduled.", None),
            ("A bill payment counts for a due date when it is dated within the matching window (SETTINGS, default 15 days) of that due date, so recurring bills are never double counted.", None),
            ("DEBT TRACKER: current balance, snowball and avalanche payoff months, dates and interest. These are estimates; the assumptions are under the table.", None),
            ("ANNUAL OVERVIEW and DASHBOARD: totals, savings rate, upcoming bills, spending by category, savings progress.", None),
            ("", None),
            ("TROUBLESHOOTING", None),
            ("A transaction is not counted: look at the 'Check' column on EXPENSE TRACKER (missing type, amount, outside the budget year, or a bill not linked).", None),
            ("A bill still shows Overdue after paying: log the payment as Type 'Bill' and pick the bill; check the date is within the matching window.", None),
            ("A dropdown is missing an item: lists on SETTINGS must not have blank rows in the middle. Bill, goal, debt and subscription names must be unique.", None),
            ("Pay dates look wrong: check the pay frequency and the payday fields on SETTINGS. For Custom, dates must be in order.", None),
            ("New budget year: save a copy, change the budget start date, and clear EXPENSE TRACKER. Setup lists carry over.", None),
            ("Totals look 0: Excel calculation may be Manual. Formulas > Calculation Options > Automatic.", None),
            ("Google Sheets feels slow: it recalculates the whole year on every change; give it a second after typing. Desktop Excel is faster.", None),
            ("", None),
            ("Estimates only. Not financial, tax or legal advice.", None),
        ]
        for i, (t, _) in enumerate(text):
            c = ws[f"B{4 + i}"]
            c.value = t
            if t.isupper() and t:
                c.font = Font(bold=True, size=12)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        self.protect(ws)
