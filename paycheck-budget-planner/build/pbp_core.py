"""SETTINGS, CALC (months, pay dates, dropdown lists), EXPENSE TRACKER (the ledger) and PAYCHECK PLANNER.

Data flow, in one line: every real money movement is ONE row on EXPENSE TRACKER. Plans (expected pay, bills,
budgets, allocations) live on SETTINGS, BILL TRACKER and PAYCHECK PLANNER. Every 'actual' figure anywhere is a
SUMIFS over the ledger; no actual amount is typed twice.
"""
from __future__ import annotations

from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Font, PatternFill

from pbp_base import *  # noqa: F401,F403

RED = PatternFill("solid", start_color="F8E1DE", end_color="F8E1DE")       # Brass Ledger negative tint
GREEN = PatternFill("solid", start_color="E4EFE8", end_color="E4EFE8")     # positive tint
AMBER = PatternFill("solid", start_color="F6EBD3", end_color="F6EBD3")     # brass tint


def adj(x):
    """Weekend rule applied to a date expression."""
    return (f"({x}-IF(WeekendRule=\"Friday before\",(WEEKDAY({x},2)=6)*1+(WEEKDAY({x},2)=7)*2,0)"
            f"+IF(WeekendRule=\"Monday after\",(WEEKDAY({x},2)=6)*2+(WEEKDAY({x},2)=7)*1,0))")


class Core(Cells):
    # ============================================================ SETTINGS
    def build_settings(self):
        ws, wb, d = self.ws[S_SET], self.wb, self.data
        self.title(ws, "SETTINGS", "Set these once. Yellow cells are yours; everything else calculates. Keep each list "
                                   "without blank rows in the middle.")
        for col, w in zip("ABCDEFGHIJKLMNOPQ", [3, 58, 34, 14, 60, 3, 28, 14, 14, 3, 24, 16, 3, 24, 16, 3, 22]):
            ws.column_dimensions[col].width = w
        rows = [
            (4, "Currency symbol", "Currency", d["currency"], None, "Shown in headings and totals. Pick or type your own."),
            (5, "Budget start date", "BudgetStart", d["start"], DATE, "Any date. The budget runs 12 months from this month."),
            (10, "Pay frequency", "PayFreq", d["freq"], None, "Weekly, Biweekly (every 14 days), Semi-monthly (2 set days a month), Monthly, or Custom (type pay dates on PAYCHECK PLANNER)."),
            (11, "A recent pay date (weekly / biweekly)", "PayAnchor", d.get("anchor"), DATE, "Any real payday. The schedule counts in 7 or 14 day steps from it. Blank = budget start date."),
            (12, "Semi-monthly: first payday (day of month)", "SemiDay1", d.get("semi1", 15), INT0, "For example 1 or 15."),
            (13, "Semi-monthly: second payday (day of month)", "SemiDay2", d.get("semi2", 31), INT0, "31 = the last day of every month."),
            (14, "Monthly: payday (day of month)", "MonthlyDay", d.get("monthday", 1), INT0, "31 = the last day of every month."),
            (15, "If a semi-monthly or monthly payday is a weekend", "WeekendRule", d.get("weekend", "No change"), None, "Many employers pay the Friday before."),
            (19, "Planned variable spending per paycheck", "DefVariable", d.get("defvar"), MONEY, "Groceries, gas, eating out... Starting value for each paycheck; change any paycheck on PAYCHECK PLANNER."),
            (20, "Planned savings per paycheck", "DefSavings", d.get("defsav"), MONEY, "Starting value for each paycheck."),
            (21, "Planned extra debt payments per paycheck", "DefDebt", d.get("defdebt"), MONEY, "Debt payments that are not set up as bills."),
            (23, "Bill payment matching window (days)", "BillGrace", d.get("grace", 15), INT0, "A payment up to this many days before or after a due date counts for that bill."),
            (24, "'Due soon' means due within (days)", "DueSoonDays", d.get("duesoon", 7), INT0, ""),
            (25, "Show upcoming bills for the next (days)", "UpcomingDays", d.get("upcoming", 30), INT0, ""),
            (28, "Cash in your account on the budget start date", "StartCash", d.get("startcash"), MONEY, "Your checking balance that day. PAYCHECK PLANNER carries it forward paycheck by paycheck."),
            (27, "A bill counts as paid when at least this share is paid", "PaidShare", d.get("paidshare", 0.5), PCT, "For bills that vary (electric, water). Less than this = Partly paid."),
            (26, "Debt payoff method", "DebtStrategy", d.get("strategy", STRATEGIES[0]), None, "Used for payoff dates on DEBT TRACKER. Both methods are compared there."),
        ]
        self.label(ws, "B3", "General", bold=True)
        self.label(ws, "B9", "Pay schedule", bold=True)
        self.label(ws, "B18", "Plan per paycheck", bold=True)
        self.label(ws, "B22", "Bills and debts", bold=True)
        for r, text, nm, val, fmt, note in rows:
            ws[f"B{r}"] = text
            self.inp(ws[f"C{r}"], val, fmt)
            ws[f"E{r}"] = note
            ws[f"E{r}"].font = Font(italic=True, color="595959", size=9)
            self.name(wb, nm, ref(S_SET, f"$C${r}"))
        self.dv_list(ws, "C4", '"' + ",".join(CURRENCIES) + '"', strict=False)
        self.dv_date(ws, "C5")
        self.dv_list(ws, "C10", '"' + ",".join(FREQS) + '"')
        self.dv_date(ws, "C11")
        self.dv_num(ws, "C12:C14", 1, 31, "whole", "Enter a day from 1 to 31.")
        self.dv_list(ws, "C15", '"' + ",".join(WEEKEND) + '"')
        self.dv_num(ws, "C19:C21")
        self.dv_num(ws, "C23:C25", 0, 366, "whole", "Enter a number of days.")
        self.dv_list(ws, "C26", '"' + ",".join(STRATEGIES) + '"')
        self.dv_num(ws, "C27", 0.01, 1, msg="Enter a percentage from 1% to 100%.")
        self.dv_num(ws, "C28", -1e9, 1e9, msg="Enter your account balance (negative if overdrawn).")
        calcs = [(6, "Budget year", '=TEXT(BudgetMonth1,"mmm yyyy")&" to "&TEXT(BudgetEnd,"mmm yyyy")', None),
                 (7, "First budget month", "=DATE(YEAR(BudgetStart),MONTH(BudgetStart),1)", DATE),
                 (8, "Last day of the budget year", "=EDATE(BudgetMonth1,12)-1", DATE),
                 (16, "Expected pay per paycheck (from income sources)", f'=SUMIFS(IncAmount,IncType,"Paycheck")', MONEY),
                 (17, "Paychecks in this budget year", f"=COUNT(PayDates)", INT0)]
        for r, text, f, fmt in calcs:
            ws[f"B{r}"] = text
            self.calc(ws[f"C{r}"], f, fmt, bold=True)
        self.name(wb, "BudgetMonth1", ref(S_SET, "$C$7"))
        self.name(wb, "BudgetEnd", ref(S_SET, "$C$8"))
        self.name(wb, "ExpPerPaycheck", ref(S_SET, "$C$16"))
        # setup checks
        ws["E6"] = ('=IF(BudgetStart="","Enter a budget start date.",IF(AND(PayFreq="Semi-monthly",SemiDay1>=SemiDay2),'
                    '"Semi-monthly: the first payday must be earlier in the month than the second.",'
                    'IF(ExpPerPaycheck=0,"Add your take-home pay to Income sources (type Paycheck).","Setup looks complete.")))')
        ws["E6"].font = Font(name="Inter", size=10, bold=True, color="B3261E")
        # ---------------- lists (Excel tables)
        r0 = LIST_HDR
        lists = [("B", ["Income source", "Type", "Expected amount", "Notes"], INC_N, "tblIncome", d["income"]),
                 ("G", ["Expense category", "Group", "Monthly budget"], EXP_N, "tblExpenseCats", d["expcats"]),
                 ("K", ["Savings category", "Monthly budget (sav)"], SCAT_N, "tblSavingsCats", d["savcats"]),
                 ("N", ["Debt category", "Monthly budget (debt)"], DCAT_N, "tblDebtCats", d["debtcats"]),
                 ("Q", ["Payment method"], PM_N, "tblPayMethods", [(x,) for x in d["paymethods"]])]
        from openpyxl.utils import column_index_from_string as ci, get_column_letter as gl
        self.label(ws, f"B{r0 - 1}", "Lists used by the dropdowns", bold=True)
        for col, heads, n, tname, rowsd in lists:
            c0 = ci(col)
            for j, h in enumerate(heads):
                self.head(ws, r0, c0 + j, h)
            for i in range(n):
                vals = rowsd[i] if i < len(rowsd) else ()
                for j in range(len(heads)):
                    v = vals[j] if j < len(vals) else None
                    fmt = MONEY if ("amount" in heads[j].lower() or "budget" in heads[j].lower()) else None
                    self.inp(ws.cell(row=r0 + 1 + i, column=c0 + j), v, fmt)
            self.table(ws, tname, f"{col}{r0}:{gl(c0 + len(heads) - 1)}{r0 + n}")
        f, l = r0 + 1, r0 + INC_N
        self.name(wb, "IncNames", ref(S_SET, f"$B${f}:$B${l}"))
        self.name(wb, "IncType", ref(S_SET, f"$C${f}:$C${l}"))
        self.name(wb, "IncAmount", ref(S_SET, f"$D${f}:$D${l}"))
        self.dv_list(ws, f"C{f}:C{l}", '"' + ",".join(INCOME_TYPES) + '"')
        self.dv_num(ws, f"D{f}:D{l}")
        l = r0 + EXP_N
        self.name(wb, "ExpNames", ref(S_SET, f"$G${f}:$G${l}"))
        self.name(wb, "ExpBudget", ref(S_SET, f"$I${f}:$I${l}"))
        self.dv_list(ws, f"H{f}:H{l}", '"Fixed,Variable"')
        self.dv_num(ws, f"I{f}:I{l}")
        l = r0 + SCAT_N
        self.name(wb, "SavCatNames", ref(S_SET, f"$K${f}:$K${l}"))
        self.name(wb, "SavCatBudget", ref(S_SET, f"$L${f}:$L${l}"))
        self.dv_num(ws, f"L{f}:L{l}")
        l = r0 + DCAT_N
        self.name(wb, "DebtCatNames", ref(S_SET, f"$N${f}:$N${l}"))
        self.name(wb, "DebtCatBudget", ref(S_SET, f"$O${f}:$O${l}"))
        self.dv_num(ws, f"O{f}:O{l}")
        self.name(wb, "lstPayMethod", ref(S_SET, f"$Q${f}:$Q${r0 + PM_N}"))
        for nm in ("IncNames", "ExpNames", "SavCatNames", "DebtCatNames"):
            pass
        # duplicate names in lists
        for col, n in (("B", INC_N), ("G", EXP_N), ("K", SCAT_N), ("N", DCAT_N), ("Q", PM_N)):
            rng = f"{col}{f}:{col}{r0 + n}"
            ws.conditional_formatting.add(rng, FormulaRule(formula=[f'AND({col}{f}<>"",COUNTIF(${col}${f}:${col}${r0 + n},{col}{f})>1)'], fill=RED))
        ws.freeze_panes = "A4"
        self.protect(ws)

    # ============================================================ CALC
    def build_calc(self):
        ws, wb = self.ws[S_CALC], self.wb
        ws["A1"] = "Helper calculations. Do not edit."
        # months of the budget year
        ws["A4"], ws["B4"] = "Month label", "Month start"
        for i in range(12):
            r = 5 + i
            ws[f"B{r}"] = f"=EDATE(BudgetMonth1,{i})"
            ws[f"B{r}"].number_format = DATE
            ws[f"A{r}"] = f'=TEXT(B{r},"mmm yyyy")'
            ws[f"C{r}"] = f"=EOMONTH(B{r},0)"
            ws[f"C{r}"].number_format = DATE
        self.name(wb, "MonthLabels", ref(S_CALC, "$A$5:$A$16"))
        self.name(wb, "MonthStarts", ref(S_CALC, "$B$5:$B$16"))
        self.name(wb, "MonthEnds", ref(S_CALC, "$C$5:$C$16"))
        # pay schedule parameters (row 2)
        ws["F1"], ws["G1"], ws["H1"] = "step", "first weekly/biweekly", "semi shift"
        ws["G2"] = '=IF(PayFreq="Weekly",7,14)'
        ws["H2"] = "=IF(PayAnchor=\"\",BudgetStart,PayAnchor)+G2*(-INT(-(BudgetStart-IF(PayAnchor=\"\",BudgetStart,PayAnchor))/G2))"
        ws["H2"].number_format = DATE
        Y, M = "YEAR(BudgetMonth1)", "MONTH(BudgetMonth1)"
        c1 = f"DATE({Y},{M},MIN(SemiDay1,DAY(EOMONTH(BudgetMonth1,0))))"
        c2 = f"DATE({Y},{M},MIN(SemiDay2,DAY(EOMONTH(BudgetMonth1,0))))"
        c0 = f"DATE({Y},{M},MIN(MonthlyDay,DAY(EOMONTH(BudgetMonth1,0))))"
        ws["J1"], ws["K1"], ws["L1"] = "semi c1 adj", "semi c2 adj", "monthly c0 adj"
        ws["J2"], ws["K2"], ws["L2"] = "=" + adj(c1), "=" + adj(c2), "=" + adj(c0)
        ws["I1"], ws["M1"] = "semi shift", "monthly shift"
        ws["I2"] = "=(J2<BudgetStart)+(K2<BudgetStart)"
        ws["M2"] = "=(L2<BudgetStart)*1"
        for c in ("J2", "K2", "L2"):
            ws[c].number_format = DATE
        # generated pay dates: rows 5..64 in columns E..K
        for j, h in enumerate(["#", "weekly/biweekly", "semi raw", "monthly raw", "semi adj", "monthly adj", "generated", "in budget year"]):
            ws.cell(row=4, column=4 + j, value=h)
        for k in range(1, PAY_N + 1):
            r = 4 + k
            ws[f"D{r}"] = k
            ws[f"E{r}"] = f'=IF(OR(PayFreq="Weekly",PayFreq="Biweekly"),$H$2+$G$2*(D{r}-1),"")'
            mi = f"INT((D{r}-1+$I$2)/2)"
            day = f"IF(MOD(D{r}-1+$I$2,2)=0,SemiDay1,SemiDay2)"
            ws[f"F{r}"] = f"=DATE({Y},{M}+{mi},MIN({day},DAY(EOMONTH(DATE({Y},{M}+{mi},1),0))))"
            mo = f"(D{r}-1+$M$2)"
            ws[f"G{r}"] = f"=DATE({Y},{M}+{mo},MIN(MonthlyDay,DAY(EOMONTH(DATE({Y},{M}+{mo},1),0))))"
            ws[f"H{r}"] = "=" + adj(f"F{r}")
            ws[f"I{r}"] = "=" + adj(f"G{r}")
            ws[f"J{r}"] = f'=IF(PayFreq="Semi-monthly",H{r},IF(PayFreq="Monthly",I{r},IF(PayFreq="Custom","",E{r})))'
            ws[f"K{r}"] = f'=IF(J{r}="","",IF(J{r}>BudgetEnd,"",J{r}))'
            for c in "EFGHIJK":
                ws[f"{c}{r}"].number_format = DATE
        # combined category list and linked-item list (compacted, no gaps)
        ws["N1"], ws["O1"], ws["P1"], ws["Q1"] = "n income", "n expense", "n savings", "n debt"
        ws["N2"], ws["O2"], ws["P2"], ws["Q2"] = "=COUNTA(IncNames)", "=COUNTA(ExpNames)", "=COUNTA(SavCatNames)", "=COUNTA(DebtCatNames)"
        ws["N4"] = "All categories"
        n_all = INC_N + EXP_N + SCAT_N + DCAT_N
        for i in range(1, n_all + 1):
            r = 4 + i
            ws[f"N{r}"] = (f'=IF({i}<=$N$2,INDEX(IncNames,{i}),IF({i}<=$N$2+$O$2,INDEX(ExpNames,{i}-$N$2),'
                           f'IF({i}<=$N$2+$O$2+$P$2,INDEX(SavCatNames,{i}-$N$2-$O$2),IF({i}<=$N$2+$O$2+$P$2+$Q$2,'
                           f'INDEX(DebtCatNames,{i}-$N$2-$O$2-$P$2),""))))')
        self.name(wb, "lstAllCats", ref(S_CALC, f"$N$5:$N${4 + n_all}"))
        ws["R1"], ws["S1"], ws["T1"], ws["U1"] = "n bills", "n goals", "n debts", "n subs"
        ws["R2"], ws["S2"], ws["T2"], ws["U2"] = "=COUNTA(BillNames)", "=COUNTA(GoalNames)", "=COUNTA(DebtNames)", "=COUNTA(SubNames)"
        ws["R4"] = "Linked items"
        n_l = BILL_N + SAV_N + DEBT_N + SUB_N
        for i in range(1, n_l + 1):
            r = 4 + i
            ws[f"R{r}"] = (f'=IF({i}<=$R$2,INDEX(BillNames,{i}),IF({i}<=$R$2+$S$2,INDEX(GoalNames,{i}-$R$2),'
                           f'IF({i}<=$R$2+$S$2+$T$2,INDEX(DebtNames,{i}-$R$2-$S$2),IF({i}<=$R$2+$S$2+$T$2+$U$2,'
                           f'INDEX(SubNames,{i}-$R$2-$S$2-$T$2),""))))')
        self.name(wb, "lstLinked", ref(S_CALC, f"$R$5:$R${4 + n_l}"))
        self.name(wb, "lstMonthLabels", ref(S_CALC, "$A$5:$A$16"))

    # ============================================================ EXPENSE TRACKER (ledger)
    TX_COLS = [("B", "Date", 12, "in", DATE), ("C", "Description", 30, "in", None), ("D", "Type", 18, "in", None),
               ("E", "Category", 27, "in", None), ("F", "Amount", 12, "in", MONEY), ("G", "Payment method", 18, "in", None),
               ("H", "Bill / goal / debt / subscription", 26, "in", None), ("I", "Paycheck # (optional)", 11, "in", INT0),
               ("J", "Notes", 24, "in", None), ("K", "ID", 8, "calc", None), ("L", "Paycheck #", 10, "calc", INT0),
               ("M", "Budget month #", 10, "calc", INT0), ("N", "Category used", 27, "calc", None),
               ("O", "Group", 10, "calc", None), ("P", "Net amount", 12, "calc", MONEY), ("Q", "Check", 30, "calc", None)]

    def build_tx(self):
        ws, wb = self.ws[S_TX], self.wb
        self.title(ws, "EXPENSE TRACKER",
                   "Every real transaction, once: pay you received, bills, purchases, savings deposits and withdrawals, debt payments. "
                   "1,500 rows. Every total in the workbook is calculated from this list.")
        ws["A3"] = ("Type = what kind of money movement. For Bill, Subscription, Debt payment (and Savings, to track a goal), pick "
                    "the item in 'Bill / goal / debt / subscription'. Paycheck # is set from the date; type a number only to move "
                    "a transaction to a different paycheck.")
        ws["A3"].font = Font(italic=True, size=9)
        hr = TX_FIRST - 1
        for col, h, w, kind, fmt in self.TX_COLS:
            from openpyxl.utils import column_index_from_string as ci
            self.head(ws, hr, ci(col), h, w)
        f, l = TX_FIRST, TX_LAST
        for r in range(f, l + 1):
            for col, h, w, kind, fmt in self.TX_COLS:
                c = ws[f"{col}{r}"]
                if kind == "in":
                    self.inp(c, None, fmt)
                else:
                    self.calc(c, None, fmt)
            ws[f"K{r}"] = f'=IF(B{r}="","","T"&TEXT(ROW()-{hr},"0000"))'
            ws[f"L{r}"] = f'=IF(B{r}="","",IF(I{r}<>"",I{r},MAX(1,COUNTIF(PayDates,"<="&B{r}))))'
            ws[f"M{r}"] = (f'=IF(B{r}="","",IF(OR(B{r}<BudgetMonth1,B{r}>BudgetEnd),0,'
                           f'(YEAR(B{r})-YEAR(BudgetMonth1))*12+MONTH(B{r})-MONTH(BudgetMonth1)+1))')
            look = lambda names, cats: f'IFERROR(INDEX({cats},MATCH(H{r},{names},0))&"",""'  # noqa: E731
            ws[f"N{r}"] = (f'=IF(B{r}="","",IF(E{r}<>"",E{r},IF(H{r}="","Uncategorized",'
                           f'IFERROR(INDEX(BillCats,MATCH(H{r},BillNames,0))&"",IFERROR(INDEX(SubCats,MATCH(H{r},SubNames,0))&"",'
                           f'IFERROR(INDEX(GoalCats,MATCH(H{r},GoalNames,0))&"",IFERROR(INDEX(DebtCats,MATCH(H{r},DebtNames,0))&"","Uncategorized")))))))')
            ws[f"O{r}"] = (f'=IF(B{r}="","",IF(D{r}="Income","Income",IF(OR(D{r}="Savings",D{r}="Savings withdrawal"),"Savings",'
                           f'IF(D{r}="Debt payment","Debt","Spending"))))')
            ws[f"P{r}"] = f'=IF(B{r}="","",IF(D{r}="Savings withdrawal",-N(F{r}),N(F{r})))'
            ws[f"Q{r}"] = (f'=IF(B{r}="","",IF(D{r}="","Pick a type",IF(N(F{r})<=0,"Enter a positive amount",'
                           f'IF(M{r}=0,"Outside the budget year: not counted",'
                           f'IF(AND(OR(D{r}="Bill",D{r}="Subscription",D{r}="Debt payment"),H{r}=""),"Pick the "&LOWER(D{r})&" it pays",'
                           f'IF(COUNTIFS($B${f}:$B${l},B{r},$C${f}:$C${l},C{r},$F${f}:$F${l},F{r},$D${f}:$D${l},D{r})>1,'
                           f'"Possible duplicate: same date, description, type and amount",""))))))')
        names = {"TxDate": "B", "TxDesc": "C", "TxType": "D", "TxAmount": "F", "TxLinked": "H", "TxPaycheck": "L",
                 "TxMonth": "M", "TxCat": "N", "TxGroup": "O", "TxNet": "P", "TxCheck": "Q"}
        for nm, col in names.items():
            self.name(wb, nm, col_rng(S_TX, col, f, l))
        self.dv_date(ws, f"B{f}:B{l}")
        self.dv_list(ws, f"D{f}:D{l}", '"' + ",".join(TX_TYPES) + '"')
        self.dv_list(ws, f"E{f}:E{l}", "lstAllCats")
        self.dv_num(ws, f"F{f}:F{l}", 0, 1e9, msg="Enter the amount as a positive number. The Type says which way the money moved.")
        self.dv_list(ws, f"G{f}:G{l}", "lstPayMethod")
        self.dv_list(ws, f"H{f}:H{l}", "lstLinked")
        self.dv_num(ws, f"I{f}:I{l}", 1, PAY_N, "whole", f"Enter a paycheck number from 1 to {PAY_N}, or leave it blank.")
        self.table(ws, "tblTransactions", f"B{hr}:Q{l}")
        ws.conditional_formatting.add(f"Q{f}:Q{l}", FormulaRule(formula=[f'Q{f}<>""'], fill=AMBER))
        ws.freeze_panes = f"C{f}"
        for i, t in enumerate(self.data.get("tx", [])):
            r = f + i
            for col, key in zip("BCDEFGHIJ", ("date", "desc", "type", "cat", "amount", "method", "linked", "paycheck", "notes")):
                v = t.get(key)
                if v not in (None, ""):
                    ws[f"{col}{r}"].value = v
        self.protect(ws)

    # ============================================================ PAYCHECK PLANNER
    PAY_COLS = [("B", "#", 5), ("C", "Pay date", 12), ("D", "Custom date (optional)", 13), ("E", "Period ends", 12),
                ("F", "Budget month #", 8), ("G", "Expected income", 12), ("H", "Planned bills", 12),
                ("I", "Planned variable spending", 12), ("J", "Planned savings", 12), ("K", "Planned debt payments", 12),
                ("L", "Planned left over", 12), ("M", "Actual income", 12), ("N", "Bills and subscriptions paid", 12),
                ("O", "Variable expenses", 12), ("P", "Savings (net)", 12), ("Q", "Debt payments", 12),
                ("R", "Remaining balance", 13), ("S", "Status", 16), ("T", "Carried in from last paycheck", 13),
                ("U", "This paycheck (actual, or plan if not paid yet)", 14), ("V", "Cash on hand after", 13)]

    def build_planner(self):
        ws, wb = self.ws[S_PAY], self.wb
        from openpyxl.utils import column_index_from_string as ci
        self.title(ws, "PAYCHECK PLANNER",
                   "One row per paycheck: the plan, then what actually happened. Dates come from SETTINGS.")
        ws["A3"] = ("Remaining balance = Actual income - bills, subscriptions and variable expenses - savings - debt payments. "
                    "Expected income, planned spending, savings and debt start from SETTINGS; type over any of them for one paycheck.")
        ws["A3"].font = Font(italic=True, size=9)
        ws["B5"] = "Show the bills for paycheck #"
        self.inp(ws["E5"], "=MAX(1,COUNTIF(PayDates,\"<=\"&TODAY()))", INT0)
        self.dv_num(ws, "E5", 1, PAY_N, "whole", f"Enter a paycheck number from 1 to {PAY_N}.")
        self.name(wb, "SelPaycheck", ref(S_PAY, "$E$5"))
        ws["G5"] = "Next paycheck:"
        self.calc(ws["I5"], '=IFERROR(INDEX(PayDates,COUNTIF(PayDates,"<="&TODAY())+1),"")', DATE, bold=True)
        hr = PAY_FIRST - 1
        for col, h, w in self.PAY_COLS:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 45
        f, l = PAY_FIRST, PAY_LAST
        T = "TxPaycheck,$B{r},TxMonth,\">0\""
        for i in range(PAY_N):
            r = f + i
            crow = 5 + i
            self.calc(ws[f"B{r}"], i + 1, INT0)
            self.calc(ws[f"C{r}"], f'=IF(D{r}<>"",D{r},CALC!$K${crow})', DATE, bold=True)
            self.inp(ws[f"D{r}"], None, DATE)
            nxt = f'IF(C{r + 1}="",BudgetEnd,C{r + 1}-1)' if i < PAY_N - 1 else "BudgetEnd"
            self.calc(ws[f"E{r}"], f'=IF(C{r}="","",{nxt})', DATE)
            self.calc(ws[f"F{r}"], f'=IF(C{r}="","",(YEAR(C{r})-YEAR(BudgetMonth1))*12+MONTH(C{r})-MONTH(BudgetMonth1)+1)', INT0)
            self.inp(ws[f"G{r}"], f'=IF($C{r}="","",ExpPerPaycheck)', MONEY)
            self.calc(ws[f"H{r}"], f'=IF(C{r}="","",SUMIFS(OccAmount,OccPaycheck,B{r}))', MONEY)
            self.inp(ws[f"I{r}"], f'=IF($C{r}="","",N(DefVariable))', MONEY)
            self.inp(ws[f"J{r}"], f'=IF($C{r}="","",N(DefSavings))', MONEY)
            self.inp(ws[f"K{r}"], f'=IF($C{r}="","",N(DefDebt))', MONEY)
            self.calc(ws[f"L{r}"], f'=IF(C{r}="","",N(G{r})-H{r}-N(I{r})-N(J{r})-N(K{r}))', MONEY, bold=True)
            t = T.format(r=r)
            self.calc(ws[f"M{r}"], f'=IF(C{r}="","",SUMIFS(TxAmount,{t},TxType,"Income"))', MONEY)
            self.calc(ws[f"N{r}"], f'=IF(C{r}="","",SUMIFS(TxAmount,{t},TxType,"Bill")+SUMIFS(TxAmount,{t},TxType,"Subscription"))', MONEY)
            self.calc(ws[f"O{r}"], f'=IF(C{r}="","",SUMIFS(TxAmount,{t},TxType,"Expense"))', MONEY)
            self.calc(ws[f"P{r}"], f'=IF(C{r}="","",SUMIFS(TxNet,{t},TxGroup,"Savings"))', MONEY)
            self.calc(ws[f"Q{r}"], f'=IF(C{r}="","",SUMIFS(TxAmount,{t},TxType,"Debt payment"))', MONEY)
            self.calc(ws[f"R{r}"], f'=IF(C{r}="","",M{r}-N{r}-O{r}-P{r}-Q{r})', MONEY, bold=True)
            prev = f"C{r - 1}" if i else '""'
            self.calc(ws[f"S{r}"], (f'=IF(C{r}="","",IF(AND({prev}<>"",C{r}<={prev}),"Check: dates out of order",'
                                    f'IF(V{r}<0,"Cash short",IF(M{r}=0,IF(C{r}>TODAY(),"Upcoming","No income logged"),IF(R{r}<0,"Overspent","OK")))))'))
            carried = "N(StartCash)" if i == 0 else f"N(V{r - 1})"
            self.calc(ws[f"T{r}"], f'=IF(C{r}="","",{carried})', MONEY)
            self.calc(ws[f"U{r}"], f'=IF(C{r}="","",IF(AND(M{r}=0,C{r}>TODAY()),L{r},R{r}))', MONEY)
            self.calc(ws[f"V{r}"], f'=IF(C{r}="","",T{r}+U{r})', MONEY, bold=True)
        self.name(wb, "PayNums", col_rng(S_PAY, "B", f, l))
        self.name(wb, "PayDates", col_rng(S_PAY, "C", f, l))
        self.name(wb, "PayMonth", col_rng(S_PAY, "F", f, l))
        self.name(wb, "PayExpected", col_rng(S_PAY, "G", f, l))
        self.name(wb, "PayPlannedBills", col_rng(S_PAY, "H", f, l))
        self.name(wb, "PayCash", col_rng(S_PAY, "V", f, l))
        self.dv_date(ws, f"D{f}:D{l}")
        self.dv_num(ws, f"G{f}:K{l}")
        ws.conditional_formatting.add(f"R{f}:R{l}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        ws.conditional_formatting.add(f"L{f}:L{l}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        ws.conditional_formatting.add(f"S{f}:S{l}", FormulaRule(formula=[f'OR(S{f}="Overspent",S{f}="Cash short",LEFT(S{f},5)="Check")'], fill=RED))
        ws.conditional_formatting.add(f"V{f}:V{l}", CellIsRule(operator="lessThan", formula=["0"], fill=RED))
        # totals
        tr = l + 1
        ws[f"B{tr}"] = "Total"
        ws[f"B{tr}"].font = Font(bold=True)
        for c in "GHIJKLMNOPQRU":
            self.calc(ws[f"{c}{tr}"], f"=SUM({c}{f}:{c}{l})", MONEY, bold=True)
        # bills for the selected paycheck
        ws["X7"] = "Bills assigned to the selected paycheck"
        ws["X7"].font = Font(bold=True)
        for j, (h, w) in enumerate([("Due date", 12), ("Bill", 24), ("Amount", 11), ("Status", 16)]):
            self.head(ws, hr, 24 + j, h, w)
        for k in range(1, DETAIL_N + 1):
            r = hr + k
            key = f"SMALL(OccDetailKey,{k})"
            row = f"MATCH({key},OccDetailKey,0)"
            self.calc(ws[f"X{r}"], f'=IFERROR(INDEX(OccDue,{row}),"")', DATE)
            self.calc(ws[f"Y{r}"], f'=IFERROR(INDEX(OccName,{row}),"")')
            self.calc(ws[f"Z{r}"], f'=IFERROR(INDEX(OccAmount,{row}),"")', MONEY)
            self.calc(ws[f"AA{r}"], f'=IFERROR(INDEX(OccStatus,{row}),"")')
        r = hr + DETAIL_N + 1
        ws[f"X{r}"] = "Total"
        self.calc(ws[f"Z{r}"], f"=SUM(Z{hr + 1}:Z{hr + DETAIL_N})", MONEY, bold=True)
        ws.freeze_panes = f"D{f}"
        for n, (var, sav, debt) in self.data.get("plan_overrides", {}).items():
            r = f + n - 1
            ws[f"I{r}"], ws[f"J{r}"], ws[f"K{r}"] = var, sav, debt
        for i, (date, exp) in enumerate(self.data.get("pay_overrides", [])):
            if date:
                ws[f"D{f + i}"] = date
            if exp is not None:
                ws[f"G{f + i}"] = exp
        self.protect(ws)
