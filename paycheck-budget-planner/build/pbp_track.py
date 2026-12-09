"""BILL TRACKER (+ CALC_BILLS occurrences), SAVINGS TRACKER, DEBT TRACKER (+ payoff simulations), SUBSCRIPTION TRACKER."""
from __future__ import annotations

from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Font
from openpyxl.utils import column_index_from_string as ci, get_column_letter as gl

from pbp_base import *  # noqa: F401,F403
from pbp_core import AMBER, GREEN, RED

SEL = None


class Track(Cells):
    # ============================================================ lookup lists on CALC (recurrence, pay-from, sub freq)
    def build_lookups(self):
        ws, wb = self.ws[S_CALC], self.wb
        ws["W4"], ws["X4"], ws["Z4"], ws["AB4"], ws["AC4"] = "Recurrence", "months", "Pay from", "Billing", "months"
        for i, (n, m) in enumerate(RECUR):
            ws[f"W{5 + i}"], ws[f"X{5 + i}"] = n, m
        for i, n in enumerate(PAY_FROM):
            ws[f"Z{5 + i}"] = n
        for i, (n, m) in enumerate(SUB_FREQ):
            ws[f"AB{5 + i}"], ws[f"AC{5 + i}"] = n, m
        self.name(wb, "lstRecur", ref(S_CALC, f"$W$5:$W${4 + len(RECUR)}"))
        self.name(wb, "RecurMonths", ref(S_CALC, f"$X$5:$X${4 + len(RECUR)}"))
        self.name(wb, "lstPayFrom", ref(S_CALC, f"$Z$5:$Z${4 + len(PAY_FROM)}"))
        self.name(wb, "lstSubFreq", ref(S_CALC, f"$AB$5:$AB${4 + len(SUB_FREQ)}"))
        self.name(wb, "SubFreqMonths", ref(S_CALC, f"$AC$5:$AC${4 + len(SUB_FREQ)}"))

    # ============================================================ BILL TRACKER
    BILL_COLS = [("B", "Bill name", 24, "in", None), ("C", "Category", 20, "in", None), ("D", "Amount", 11, "in", MONEY),
                 ("E", "First due date", 12, "in", DATE), ("F", "Repeats", 14, "in", None), ("G", "End date (optional)", 12, "in", DATE),
                 ("H", "Payment method", 18, "in", None), ("I", "Pay it from", 35, "in", None), ("J", "Autopay", 8, "in", None),
                 ("K", "Notes", 18, "in", None), ("L", "Next unpaid due date", 12, "calc", DATE), ("M", "Status", 19, "calc", None),
                 ("N", "Paycheck #", 9, "calc", INT0), ("O", "Paycheck date", 12, "calc", DATE),
                 ("P", "Paid this budget year", 12, "calc", MONEY), ("Q", "Payments logged", 9, "calc", INT0),
                 ("R", "Overdue now", 9, "calc", INT0), ("S", "Monthly equivalent", 11, "calc", MONEY),
                 ("T", "Check", 26, "calc", None)]

    def build_bills(self):
        ws, wb = self.ws[S_BILL], self.wb
        self.title(ws, "BILL TRACKER",
                   "Enter each bill once with its first due date and how often it repeats. Due dates, the paycheck that "
                   "covers each bill and paid / overdue status are worked out for all 12 months.")
        ws["A3"] = ("A bill is Paid when EXPENSE TRACKER has a 'Bill' payment linked to it within the matching window around "
                    "the due date (SETTINGS). Bills are never counted twice: totals use the payments you log, not this list.")
        ws["A3"].font = Font(italic=True, size=9)
        hr = BILL_FIRST - 1
        for col, h, w, kind, fmt in self.BILL_COLS:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 45
        f, l = BILL_FIRST, BILL_LAST
        bills = self.data.get("bills", [])
        for i in range(BILL_N):
            r = f + i
            for col, h, w, kind, fmt in self.BILL_COLS:
                (self.inp if kind == "in" else self.calc)(ws[f"{col}{r}"], None, fmt)
            if i < len(bills):
                b = bills[i]
                for col, key in zip("BCDEFGHIJK", ("name", "cat", "amount", "first", "recur", "end", "method", "payfrom", "autopay", "notes")):
                    v = b.get(key)
                    if v not in (None, ""):
                        ws[f"{col}{r}"] = v
            o1 = OCC_FIRST + i * 12
            o2 = o1 + 11
            blk = lambda c: f"{q(S_CB)}!${c}${o1}:${c}${o2}"   # noqa: E731
            ws[f"L{r}"] = f'=IF(B{r}="","",IF(MIN({blk("Q")})=99999,"All paid",MIN({blk("Q")})))'
            ws[f"M{r}"] = f'=IF(OR(B{r}="",L{r}="All paid"),IF(L{r}="All paid","All paid",""),INDEX({blk("P")},MATCH(L{r},{blk("K")},0)))'
            ws[f"N{r}"] = f'=IF(OR(B{r}="",L{r}="All paid"),"",INDEX({blk("O")},MATCH(L{r},{blk("K")},0)))'
            ws[f"O{r}"] = f'=IF(N{r}="","",IFERROR(INDEX(PayDates,N{r}),""))'
            ws[f"P{r}"] = f'=IF(B{r}="","",SUMIFS(TxAmount,TxLinked,B{r},TxType,"Bill",TxMonth,">0"))'
            ws[f"Q{r}"] = f'=IF(B{r}="","",COUNTIFS(TxLinked,B{r},TxType,"Bill",TxMonth,">0"))'
            ws[f"R{r}"] = f'=IF(B{r}="","",COUNTIF({blk("P")},"Overdue"))'
            ws[f"T{r}"] = (f'=IF(B{r}="","",IF(SUM({blk("V")})>0,"Chosen paycheck is after the due date in "'
                           f'&SUM({blk("V")})&" month(s)",""))')
            ws[f"S{r}"] = (f'=IF(OR(B{r}="",F{r}=""),"",IFERROR(IF(INDEX(RecurMonths,MATCH(F{r},lstRecur,0))=0,0,'
                           f'N(D{r})/INDEX(RecurMonths,MATCH(F{r},lstRecur,0))),""))')
        # 12-month status grid
        ws["V5"] = "Status by budget month"
        ws["V5"].font = Font(bold=True)
        for j in range(12):
            c = gl(ci("V") + j)
            h = self.head(ws, hr, ci("V") + j, None, 17)
            h.value = f"=INDEX(MonthLabels,{j + 1})"
            for i in range(BILL_N):
                r = f + i
                o = OCC_FIRST + i * 12 + j
                self.calc(ws[f"{c}{r}"], f'=IF({q(S_CB)}!J{o}=1,{q(S_CB)}!P{o},"")')
        grid = f"V{f}:AG{l}"
        ws.conditional_formatting.add(grid, FormulaRule(formula=[f'V{f}="Paid"'], fill=GREEN))
        ws.conditional_formatting.add(grid, FormulaRule(formula=[f'V{f}="Overdue"'], fill=RED))
        ws.conditional_formatting.add(grid, FormulaRule(formula=[f'OR(V{f}="Due soon",V{f}="Partly paid")'], fill=AMBER))
        ws.conditional_formatting.add(f"T{f}:T{l}", FormulaRule(formula=[f'T{f}<>""'], fill=AMBER))
        ws.conditional_formatting.add(f"M{f}:M{l}", FormulaRule(formula=[f'M{f}="Overdue"'], fill=RED))
        ws.conditional_formatting.add(f"M{f}:M{l}", FormulaRule(formula=[f'OR(M{f}="Due soon",M{f}="Partly paid")'], fill=AMBER))
        ws.conditional_formatting.add(f"B{f}:B{l}", FormulaRule(formula=[f'AND(B{f}<>"",COUNTIF($B${f}:$B${l},B{f})>1)'], fill=RED))
        self.name(wb, "BillNames", col_rng(S_BILL, "B", f, l))
        self.name(wb, "BillCats", col_rng(S_BILL, "C", f, l))
        self.dv_list(ws, f"C{f}:C{l}", "ExpNames")
        self.dv_num(ws, f"D{f}:D{l}")
        self.dv_date(ws, f"E{f}:E{l}")
        self.dv_list(ws, f"F{f}:F{l}", "lstRecur")
        self.dv_date(ws, f"G{f}:G{l}")
        self.dv_list(ws, f"H{f}:H{l}", "lstPayMethod")
        self.dv_list(ws, f"I{f}:I{l}", "lstPayFrom")
        self.dv_list(ws, f"J{f}:J{l}", '"Yes,No"')
        self.table(ws, "tblBills", f"B{hr}:T{l}")
        # summary
        ws["B5"] = "Bills overdue:"
        self.calc(ws["C5"], f"=COUNTIF(OccStatus,\"Overdue\")", INT0, bold=True)
        ws["E5"] = "Due in the next 7 days:"
        self.calc(ws["G5"], f'=COUNTIFS(OccStatus,"<>Paid",OccStatus,"<>",OccDue,">="&TODAY(),OccDue,"<="&TODAY()+7)', INT0, bold=True)
        ws["I5"] = "Monthly bills total:"
        self.calc(ws["K5"], f"=SUM(S{f}:S{l})", MONEY, bold=True)
        ws.freeze_panes = f"C{f}"
        self.protect(ws)
        self.build_occurrences()

    def build_occurrences(self):
        ws, wb = self.ws[S_CB], self.wb
        ws["A1"] = "One row per bill per budget month. Do not edit."
        heads = ["bill #", "month #", "month start", "month end", "name", "amount", "repeat months", "first due", "end date",
                 "occurs", "due date", "amount due", "window start", "paid", "paycheck #", "status", "next key",
                 "upcoming key", "detail key", "autopay", "pay from", "paycheck after due"]
        for j, h in enumerate(heads):
            ws.cell(row=4, column=1 + j, value=h)
        for i in range(BILL_N):
            br = BILL_FIRST + i
            B = lambda c: f"{q(S_BILL)}!${c}${br}"   # noqa: E731
            for m in range(12):
                r = OCC_FIRST + i * 12 + m
                ws[f"A{r}"], ws[f"B{r}"] = i + 1, m + 1
                ws[f"C{r}"] = f"=INDEX(MonthStarts,B{r})"
                ws[f"D{r}"] = f"=INDEX(MonthEnds,B{r})"
                ws[f"E{r}"] = f'={B("B")}&""'
                ws[f"F{r}"] = f'=N({B("D")})'
                ws[f"G{r}"] = f'=IFERROR(INDEX(RecurMonths,MATCH({B("F")},lstRecur,0)),-1)'
                ws[f"H{r}"] = f'={B("E")}'
                ws[f"I{r}"] = f'={B("G")}'
                ws[f"K{r}"] = f'=IF(N(H{r})=0,"",DATE(YEAR(C{r}),MONTH(C{r}),MIN(DAY(H{r}),DAY(D{r}))))'
                for c in "CDHIKM":
                    ws[f"{c}{r}"].number_format = DATE
                diff = f"((YEAR(C{r})-YEAR(H{r}))*12+MONTH(C{r})-MONTH(H{r}))"
                ws[f"J{r}"] = (f'=IF(OR(E{r}="",F{r}<=0,N(H{r})=0,G{r}<0),0,IF({diff}<0,0,IF(G{r}=0,IF({diff}=0,1,0),'
                               f'IF(MOD({diff},G{r})<>0,0,IF(AND(N(I{r})>0,K{r}>I{r}),0,1)))))')
                ws[f"L{r}"] = f"=IF(J{r}=1,F{r},0)"
                ws[f"M{r}"] = f'=IF(J{r}=0,"",IF(G{r}=0,K{r}-366,EDATE(K{r},-G{r})+BillGrace))'
                ws[f"N{r}"] = f'=IF(J{r}=0,0,SUMIFS(TxAmount,TxLinked,E{r},TxType,"Bill",TxDate,">"&M{r},TxDate,"<="&K{r}+BillGrace))'
                ws[f"T{r}"] = f'={B("J")}&""'
                ws[f"U{r}"] = f'={B("I")}&""'
                cnt = f'COUNTIFS(PayDates,">="&C{r},PayDates,"<="&D{r})'
                auto = f'MAX(1,COUNTIF(PayDates,"<="&K{r}))'
                first = f'(COUNTIF(PayDates,"<"&C{r})+1)'
                ws[f"O{r}"] = (f'=IF(J{r}=0,"",CHOOSE(IFERROR(MATCH(U{r},lstPayFrom,0),1),{auto},IF({cnt}>=1,{first},{auto}),'
                               f'IF({cnt}>=2,{first}+1,{auto}),IF({cnt}>=1,COUNTIF(PayDates,"<="&D{r}),{auto})))')
                ws[f"P{r}"] = (f'=IF(J{r}=0,"",IF(AND(N{r}>0,N{r}>=L{r}*PaidShare-0.005),"Paid",IF(N{r}>0,"Partly paid",IF(K{r}<TODAY(),"Overdue",'
                               f'IF(T{r}="Yes","Autopay scheduled",IF(K{r}<=TODAY()+DueSoonDays,"Due soon","Upcoming"))))))')
                ws[f"Q{r}"] = f'=IF(AND(J{r}=1,P{r}<>"Paid"),K{r},99999)'
                ws[f"R{r}"] = f'=IF(AND(J{r}=1,P{r}<>"Paid",K{r}<=TODAY()+UpcomingDays),K{r}+ROW()/100000,"")'
                ws[f"V{r}"] = (f'=IF(J{r}=0,0,IF(IFERROR(MATCH(U{r},lstPayFrom,0),1)=1,0,'
                               f'IF(IFERROR(INDEX(PayDates,O{r}),0)>K{r},1,0)))')
                ws[f"S{r}"] = f'=IF(AND(J{r}=1,O{r}=SelPaycheck),K{r}+ROW()/100000,"")'
        for nm, c in (("OccName", "E"), ("OccDue", "K"), ("OccAmount", "L"), ("OccPaid", "N"), ("OccPaycheck", "O"),
                      ("OccStatus", "P"), ("OccUpKey", "R"), ("OccDetailKey", "S"), ("OccOccurs", "J")):
            self.name(wb, nm, col_rng(S_CB, c, OCC_FIRST, OCC_LAST))

    # ============================================================ SAVINGS TRACKER
    def build_savings(self):
        ws, wb = self.ws[S_SAV], self.wb
        self.title(ws, "SAVINGS TRACKER",
                   "One row per goal. Deposits and withdrawals come from EXPENSE TRACKER (type Savings or Savings withdrawal, "
                   "linked to the goal).")
        cols = [("B", "Goal", 22, "in", None), ("C", "Savings category", 18, "in", None), ("D", "Target amount", 12, "in", MONEY),
                ("E", "Amount already saved at start", 12, "in", MONEY), ("F", "Target date", 12, "in", DATE),
                ("G", "Notes", 18, "in", None), ("H", "Contributions", 12, "calc", MONEY), ("I", "Withdrawals", 12, "calc", MONEY),
                ("J", "Current amount", 12, "calc", MONEY), ("K", "Remaining", 12, "calc", MONEY),
                ("L", "Complete", 10, "calc", PCT), ("M", "Months left", 8, "calc", INT0),
                ("N", "Needed per month", 12, "calc", MONEY), ("O", "Number of deposits", 9, "calc", INT0),
                ("P", "Status", 24, "calc", None)]
        hr = SAV_FIRST - 1
        for col, h, w, kind, fmt in cols:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 45
        f, l = SAV_FIRST, SAV_LAST
        goals = self.data.get("goals", [])
        for i in range(SAV_N):
            r = f + i
            for col, h, w, kind, fmt in cols:
                (self.inp if kind == "in" else self.calc)(ws[f"{col}{r}"], None, fmt)
            if i < len(goals):
                for col, key in zip("BCDEFG", ("name", "cat", "target", "start", "date", "notes")):
                    v = goals[i].get(key)
                    if v not in (None, ""):
                        ws[f"{col}{r}"] = v
            ws[f"H{r}"] = f'=IF(B{r}="","",SUMIFS(TxAmount,TxLinked,B{r},TxType,"Savings"))'
            ws[f"I{r}"] = f'=IF(B{r}="","",SUMIFS(TxAmount,TxLinked,B{r},TxType,"Savings withdrawal"))'
            ws[f"J{r}"] = f'=IF(B{r}="","",N(E{r})+H{r}-I{r})'
            ws[f"K{r}"] = f'=IF(B{r}="","",MAX(0,N(D{r})-J{r}))'
            ws[f"L{r}"] = f'=IF(OR(B{r}="",N(D{r})=0),"",MIN(1,MAX(0,J{r}/D{r})))'
            ws[f"M{r}"] = f'=IF(OR(B{r}="",F{r}=""),"",MAX(0,(YEAR(F{r})-YEAR(TODAY()))*12+MONTH(F{r})-MONTH(TODAY())))'
            ws[f"N{r}"] = f'=IF(OR(B{r}="",M{r}="",N(K{r})=0),"",IF(M{r}=0,K{r},K{r}/M{r}))'
            ws[f"O{r}"] = f'=IF(B{r}="","",COUNTIFS(TxLinked,B{r},TxType,"Savings"))'
            ws[f"P{r}"] = (f'=IF(B{r}="","",IF(AND(N(D{r})>0,J{r}>=D{r}),"Complete",IF(F{r}="","In progress",'
                           f'IF(F{r}<TODAY(),"Target date passed","Save "&TEXT(N{r},"#,##0.00")&" a month to reach it"))))')
        self.name(wb, "GoalNames", col_rng(S_SAV, "B", f, l))
        self.name(wb, "GoalCats", col_rng(S_SAV, "C", f, l))
        self.name(wb, "GoalTarget", col_rng(S_SAV, "D", f, l))
        self.name(wb, "GoalCurrent", col_rng(S_SAV, "J", f, l))
        self.name(wb, "GoalPct", col_rng(S_SAV, "L", f, l))
        self.dv_list(ws, f"C{f}:C{l}", "SavCatNames")
        self.dv_num(ws, f"D{f}:E{l}")
        self.dv_date(ws, f"F{f}:F{l}")
        self.table(ws, "tblSavingsGoals", f"B{hr}:P{l}")
        ws.conditional_formatting.add(f"L{f}:L{l}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="2E7D4F"))
        ws["B5"] = "Total saved toward goals:"
        self.calc(ws["D5"], f"=SUM(J{f}:J{l})", MONEY, bold=True)
        ws["F5"] = "Total targets:"
        self.calc(ws["H5"], f"=SUM(D{f}:D{l})", MONEY, bold=True)
        ws["J5"] = "Overall:"
        self.calc(ws["K5"], f"=IFERROR(D5/H5,0)", PCT, bold=True)
        ws.freeze_panes = f"C{f}"
        self.protect(ws)

    # ============================================================ DEBT TRACKER
    def build_debts(self):
        ws, wb = self.ws[S_DEBT], self.wb
        self.title(ws, "DEBT TRACKER",
                   "One row per debt. Payments come from EXPENSE TRACKER (type Debt payment, linked to the debt). Payoff dates are "
                   "ESTIMATES (assumptions below).")
        cols = [("B", "Debt", 22, "in", None), ("C", "Debt category", 16, "in", None), ("D", "Starting balance", 12, "in", MONEY),
                ("E", "Interest rate (APR)", 9, "in", "0.00%"), ("F", "Minimum payment", 11, "in", MONEY),
                ("G", "Extra payment", 11, "in", MONEY), ("H", "Payment day", 8, "in", INT0),
                ("I", "Balance from latest statement (optional)", 13, "in", MONEY), ("J", "Notes", 16, "in", None),
                ("K", "Payments logged", 12, "calc", MONEY), ("L", "Current balance (est.)", 12, "calc", MONEY),
                ("M", "Paid off", 8, "calc", PCT), ("N", "Interest this month (est.)", 11, "calc", MONEY),
                ("O", "Warning", 22, "calc", None), ("P", "Snowball order", 8, "calc", INT0), ("Q", "Avalanche order", 8, "calc", INT0),
                ("R", "Months to payoff (your method)", 10, "calc", None), ("S", "Payoff date (est.)", 12, "calc", DATE),
                ("T", "Interest to payoff (est.)", 12, "calc", MONEY)]
        hr = DEBT_FIRST - 1
        for col, h, w, kind, fmt in cols:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 58
        f, l = DEBT_FIRST, DEBT_LAST
        debts = self.data.get("debts", [])
        snow, aval = q(S_SNOW), q(S_AVAL)
        for i in range(DEBT_N):
            r = f + i
            for col, h, w, kind, fmt in cols:
                (self.inp if kind == "in" else self.calc)(ws[f"{col}{r}"], None, fmt)
            if i < len(debts):
                for col, key in zip("BCDEFGHIJ", ("name", "cat", "start", "apr", "min", "extra", "day", "stmt", "notes")):
                    v = debts[i].get(key)
                    if v not in (None, ""):
                        ws[f"{col}{r}"] = v
            ws[f"K{r}"] = f'=IF(B{r}="","",SUMIFS(TxAmount,TxLinked,B{r},TxType,"Debt payment"))'
            ws[f"L{r}"] = f'=IF(B{r}="","",IF(I{r}<>"",N(I{r}),MAX(0,N(D{r})-K{r})))'
            ws[f"M{r}"] = f'=IF(OR(B{r}="",N(D{r})=0),"",MAX(0,1-L{r}/D{r}))'
            ws[f"N{r}"] = f'=IF(B{r}="","",L{r}*N(E{r})/12)'
            ws[f"O{r}"] = f'=IF(B{r}="","",IF(AND(L{r}>0,N(F{r})<=N{r}),"Minimum does not cover the interest",""))'
            k = i + 1
            ws[f"P{r}"] = f'=IF(OR(B{r}="",N(L{r})<=0),"",IFERROR(MATCH({k},{snow}!$E$5:$E$19,0),""))'
            ws[f"Q{r}"] = f'=IF(OR(B{r}="",N(L{r})<=0),"",IFERROR(MATCH({k},{aval}!$E$5:$E$19,0),""))'
            pos = f"IF(LEFT(DebtStrategy,4)=\"Snow\",P{r},Q{r})"
            sheet_m = f'IF(LEFT(DebtStrategy,4)="Snow",INDEX({snow}!$I$5:$I$19,P{r}),INDEX({aval}!$I$5:$I$19,Q{r}))'
            sheet_i = f'IF(LEFT(DebtStrategy,4)="Snow",INDEX({snow}!$J$5:$J$19,P{r}),INDEX({aval}!$J$5:$J$19,Q{r}))'
            ws[f"R{r}"] = f'=IF({pos}="",IF(B{r}="","","Paid off"),{sheet_m})'
            ws[f"S{r}"] = f'=IF(OR({pos}="",NOT(ISNUMBER(R{r}))),"",EDATE(PlanStart,R{r}-1))'
            ws[f"T{r}"] = f'=IF({pos}="","",{sheet_i})'
        for nm, c in (("DebtNames", "B"), ("DebtCats", "C"), ("DebtStart", "D"), ("DebtAPR", "E"), ("DebtMin", "F"),
                      ("DebtExtra", "G"), ("DebtCurBal", "L")):
            self.name(wb, nm, col_rng(S_DEBT, c, f, l))
        self.dv_list(ws, f"C{f}:C{l}", "DebtCatNames")
        self.dv_num(ws, f"D{f}:D{l}")
        self.dv_num(ws, f"E{f}:E{l}", 0, 1, msg="Enter the yearly rate as a percentage, for example 19.99%.")
        self.dv_num(ws, f"F{f}:G{l}")
        self.dv_num(ws, f"H{f}:H{l}", 1, 31, "whole", "Enter a day from 1 to 31.")
        self.dv_num(ws, f"I{f}:I{l}")
        self.table(ws, "tblDebts", f"B{hr}:T{l}")
        ws.conditional_formatting.add(f"O{f}:O{l}", FormulaRule(formula=[f'O{f}<>""'], fill=RED))
        ws.conditional_formatting.add(f"M{f}:M{l}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="D29A3A"))
        # summary
        tr = l + 1
        ws[f"B{tr}"] = "Total"
        ws[f"B{tr}"].font = Font(bold=True)
        for c in "DFGKLNT":
            self.calc(ws[f"{c}{tr}"], f"=SUM({c}{f}:{c}{l})", MONEY, bold=True)
        r0 = DEBT_SUM
        self.kicker(ws, f"B{r0 - 1}", "Summary and payoff estimates", to_col=4)
        rows = [("DebtTotalStart", "Total starting balance", "=SUM(D{f}:D{l})", MONEY),
                ("DebtTotalCurrent", "Total current balance (est.)", "=SUM(L{f}:L{l})", MONEY),
                ("DebtReduction", "Total debt reduction", "=D{a}-D{b}", MONEY),
                ("DebtBudget", "Monthly payment budget (minimums + extra)", f"={snow}!$B$2", MONEY),
                ("SnowMonths", "Snowball: months to debt-free", f"={snow}!$B$3", INT0),
                ("AvalMonths", "Avalanche: months to debt-free", f"={aval}!$B$3", INT0),
                ("SnowInterest", "Snowball: total interest (est.)", f"={snow}!$B$4", MONEY),
                ("AvalInterest", "Avalanche: total interest (est.)", f"={aval}!$B$4", MONEY),
                ("DebtFreeDate", "Debt-free date (your method, est.)",
                 '=IF(ISNUMBER(IF(LEFT(DebtStrategy,4)="Snow",SnowMonths,AvalMonths)),EDATE(PlanStart,IF(LEFT(DebtStrategy,4)="Snow",SnowMonths,AvalMonths)-1),"")', DATE)]
        for i, (nm, text, fml, fmt) in enumerate(rows):
            r = r0 + i
            ws[f"B{r}"] = text
            self.calc(ws[f"D{r}"], fml.format(f=f, l=l, a=r0, b=r0 + 1), fmt, bold=True)
            self.name(wb, nm, ref(S_DEBT, f"$D${r}"))
        # the two figures people look for first, at the top
        ws["B4"] = "Total current balance (est.)"
        self.calc(ws["D4"], "=DebtTotalCurrent", MONEY, bold=True)
        ws["B5"] = "Debt-free date (est.)"
        self.calc(ws["D5"], "=DebtFreeDate", DATE, bold=True)
        ws["F4"] = "Snowball vs avalanche and the assumptions are below the table."
        ws["F4"].font = Font(italic=True, size=9)
        ws[f"B{tr + 2}"] = ("Estimates assume: the APR stays the same; interest is charged monthly (APR / 12) on the balance; you pay "
                            "the monthly payment budget every month (all minimums plus all extra payments); no new charges; when a "
                            "debt is paid off its payment moves to the next debt (snowball = smallest balance first, avalanche = "
                            "highest APR first). The plan starts next month from the current balance. Real statements will differ.")
        ws[f"B{tr + 2}"].alignment = __import__("openpyxl").styles.Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(f"B{tr + 2}:T{tr + 4}")
        ws.row_dimensions[tr + 2].height = 30
        self.name(wb, "PlanStart", ref(S_DEBT, "$T$6"))
        ws["R6"] = "Payoff plan starts:"
        self.calc(ws["T6"], "=EOMONTH(TODAY(),0)+1", DATE)
        ws.freeze_panes = f"C{f}"
        self.protect(ws)
        self.build_plan(S_SNOW, "snow")
        self.build_plan(S_AVAL, "aval")

    def build_plan(self, sheet, kind):
        ws = self.ws[sheet]
        n, T = DEBT_N, PLAN_MONTHS
        ws["A1"] = f"Debt payoff simulation ({'snowball' if kind == 'snow' else 'avalanche'}). Do not edit."
        ws["A2"], ws["A3"], ws["A4"] = "Monthly budget", "Months to debt-free", "Total interest"
        ws["B2"] = "=SUMPRODUCT((DebtNames<>\"\")*(DebtCurBal>0.005),DebtMin+DebtExtra)"
        for j, h in enumerate(["debt #", "order key", "", "position", "debt # at position", "balance", "monthly rate",
                               "minimum", "months", "interest"]):
            ws.cell(row=4, column=1 + j, value=h) if j >= 2 else None
        for i in range(1, n + 1):
            r = 4 + i
            dr = DEBT_FIRST + i - 1
            D = lambda c: f"{q(S_DEBT)}!${c}${dr}"   # noqa: E731
            ws[f"A{r}"] = i
            valid = f'AND({D("B")}<>"",N({D("L")})>0.005)'
            metric = f'N({D("L")})' if kind == "snow" else f'1000-N({D("E")})*100'
            ws[f"B{r}"] = f"=IF({valid},{metric}+A{r}/1000000,1000000000000+A{r})"
            ws[f"D{r}"] = i
            ws[f"E{r}"] = f"=IF(SMALL($B$5:$B${4 + n},D{r})>=1000000000000,\"\",MATCH(SMALL($B$5:$B${4 + n},D{r}),$B$5:$B${4 + n},0))"
            ws[f"F{r}"] = f'=IF(E{r}="",0,INDEX(DebtCurBal,E{r}))'
            ws[f"G{r}"] = f'=IF(E{r}="",0,N(INDEX(DebtAPR,E{r}))/12)'
            ws[f"H{r}"] = f'=IF(E{r}="",0,N(INDEX(DebtMin,E{r})))'
        # grid
        hdr = PLAN_FIRST - 1
        o0, m0, n0, e0 = 3, 3 + n, 3 + 2 * n, 3 + 3 * n
        lc = gl(3 + 4 * n)
        ws.cell(row=hdr, column=2, value="month")
        for p in range(n):
            for base, lab in ((o0, "owed"), (m0, "min"), (n0, "need"), (e0, "end")):
                ws.cell(row=hdr, column=base + p, value=f"{lab} {p + 1}")
        ws.cell(row=hdr, column=3 + 4 * n, value="left for extra")
        first, last = PLAN_FIRST, PLAN_FIRST + T - 1
        for t in range(T):
            r = first + t
            ws[f"B{r}"] = t + 1
            mins = f"{gl(m0)}{r}:{gl(m0 + n - 1)}{r}"
            ws[f"{lc}{r}"] = f"=MAX(0,$B$2-SUM({mins}))"
            for p in range(n):
                prow = 5 + p
                oc, mc, nc, ec = gl(o0 + p), gl(m0 + p), gl(n0 + p), gl(e0 + p)
                prev = f"$F${prow}" if t == 0 else f"{ec}{r - 1}"
                ws[f"{oc}{r}"] = f"=IF({prev}<=0.005,0,{prev}*(1+$G${prow}))"
                ws[f"{mc}{r}"] = f"=MIN($H${prow},{oc}{r})"
                ws[f"{nc}{r}"] = f"={oc}{r}-{mc}{r}"
                before = f"SUM({gl(n0)}{r}:{gl(n0 + p - 1)}{r})" if p else "0"
                ws[f"{ec}{r}"] = f"={oc}{r}-{mc}{r}-MAX(0,MIN({nc}{r},{lc}{r}-{before}))"
        for p in range(n):
            prow = 5 + p
            ec, oc = gl(e0 + p), gl(o0 + p)
            endcol = f"{ec}{first}:{ec}{last}"
            ws[f"I{prow}"] = (f'=IF($F${prow}<=0.005,"",IF(COUNTIF({endcol},">0.005")>={T},"30+ years",'
                              f'COUNTIF({endcol},">0.005")+1))')
            ws[f"J{prow}"] = f'=IF($F${prow}<=0.005,"",SUM({oc}{first}:{oc}{last})-$F${prow}-SUM({ec}{first}:{ec}{last - 1}))'
        ws["B3"] = (f'=IF(COUNT(F5:F{4 + n})=0,"",IF(COUNTIF(I5:I{4 + n},"30+ years")>0,"30+ years",'
                    f'IF(MAX(I5:I{4 + n})=0,"No debt",MAX(I5:I{4 + n}))))')
        ws["B4"] = f"=SUM(J5:J{4 + n})"

    # ============================================================ SUBSCRIPTION TRACKER
    def build_subs(self):
        ws, wb = self.ws[S_SUB], self.wb
        self.title(ws, "SUBSCRIPTION TRACKER",
                   "Every subscription with its next payment date and true monthly and yearly cost. Log the payments on "
                   "EXPENSE TRACKER (type Subscription).")
        cols = [("B", "Subscription", 22, "in", None), ("C", "Cost", 10, "in", MONEY), ("D", "Billing frequency", 14, "in", None),
                ("E", "First (or any past) billing date", 13, "in", DATE), ("F", "Category", 18, "in", None),
                ("G", "Payment method", 14, "in", None), ("H", "Status", 10, "in", None), ("I", "Notes", 18, "in", None),
                ("J", "Next payment", 12, "calc", DATE), ("K", "Monthly cost", 11, "calc", MONEY),
                ("L", "Yearly cost", 11, "calc", MONEY), ("M", "Paid this budget year", 12, "calc", MONEY)]
        hr = SUB_FIRST - 1
        for col, h, w, kind, fmt in cols:
            self.head(ws, hr, ci(col), h, w)
        ws.row_dimensions[hr].height = 45
        f, l = SUB_FIRST, SUB_LAST
        subs = self.data.get("subs", [])
        for i in range(SUB_N):
            r = f + i
            for col, h, w, kind, fmt in cols:
                (self.inp if kind == "in" else self.calc)(ws[f"{col}{r}"], None, fmt)
            if i < len(subs):
                for col, key in zip("BCDEFGHI", ("name", "cost", "freq", "first", "cat", "method", "status", "notes")):
                    v = subs[i].get(key)
                    if v not in (None, ""):
                        ws[f"{col}{r}"] = v
            k = f"IFERROR(INDEX(SubFreqMonths,MATCH(D{r},lstSubFreq,0)),1)"
            mm = f"((YEAR(TODAY())-YEAR(E{r}))*12+MONTH(TODAY())-MONTH(E{r}))"
            nper = f"MAX(0,-INT(-{mm}/{k}))"
            cand = f"EDATE(E{r},{k}*{nper})"
            ws[f"J{r}"] = (f'=IF(OR(B{r}="",E{r}="",H{r}<>"Active"),"",IF({k}=0,E{r}+7*MAX(0,-INT(-(TODAY()-E{r})/7)),'
                           f'IF({cand}<TODAY(),EDATE(E{r},{k}*({nper}+1)),{cand})))')
            ws[f"K{r}"] = f'=IF(OR(B{r}="",H{r}<>"Active"),0,N(C{r})*IF({k}=0,52/12,1/{k}))'
            ws[f"L{r}"] = f"=K{r}*12"
            ws[f"M{r}"] = f'=IF(B{r}="","",SUMIFS(TxAmount,TxLinked,B{r},TxType,"Subscription",TxMonth,">0"))'
        self.name(wb, "SubNames", col_rng(S_SUB, "B", f, l))
        self.name(wb, "SubCats", col_rng(S_SUB, "F", f, l))
        self.dv_num(ws, f"C{f}:C{l}")
        self.dv_list(ws, f"D{f}:D{l}", "lstSubFreq")
        self.dv_date(ws, f"E{f}:E{l}")
        self.dv_list(ws, f"F{f}:F{l}", "ExpNames")
        self.dv_list(ws, f"G{f}:G{l}", "lstPayMethod")
        self.dv_list(ws, f"H{f}:H{l}", '"' + ",".join(SUB_STATUS) + '"')
        self.table(ws, "tblSubscriptions", f"B{hr}:M{l}")
        ws["B4"] = "Active subscriptions:"
        self.calc(ws["D4"], f'=COUNTIFS(H{f}:H{l},"Active",B{f}:B{l},"<>")', INT0, bold=True)
        ws["B5"] = "Monthly cost (active):"
        self.calc(ws["D5"], f"=SUM(K{f}:K{l})", MONEY, bold=True)
        ws["F5"] = "Yearly cost (active):"
        self.calc(ws["H5"], f"=SUM(L{f}:L{l})", MONEY, bold=True)
        self.name(wb, "SubMonthlyTotal", ref(S_SUB, "$D$5"))
        ws.freeze_panes = f"C{f}"
        self.protect(ws)
