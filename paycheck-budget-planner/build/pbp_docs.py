"""PDF documents and listing text for the Paycheck Budget Planner.

Usage: python pbp_docs.py   -> dist/*.pdf, Etsy_Listing_Copy.txt, Etsy_SEO.txt (run test_pbp.py first for test numbers)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
import pbp_research as R
from pbp_base import *  # noqa: F401,F403
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402  (after pbp_base: its Table is openpyxl's)

OUT = Path(__file__).resolve().parent.parent / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "productivity-bundle" / "build"))
import brand as BR  # noqa: E402
import md_to_pdf  # noqa: E402,F401  (registers the Body (Inter) and Head (Fraunces) fonts)
from brandimg import logo_rgba  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.platypus import Flowable, Image  # noqa: E402

C_GREEN, C_BRASS, C_PAPER, C_INK, C_INK2, C_BORDER = (colors.HexColor("#" + h) for h in
                                                      ("1F3D36", "D29A3A", "FAF7F2", "222222", "444444", "E6E1D8"))
H1 = ParagraphStyle("h1", fontName="Head", fontSize=26, leading=31, textColor=C_GREEN, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Head", fontSize=15, leading=19, textColor=C_GREEN, spaceBefore=12, spaceAfter=5)
H3 = ParagraphStyle("h3", fontName="Body-Bold", fontSize=10.5, leading=14, textColor=C_GREEN, spaceBefore=7, spaceAfter=2)
KICK = ParagraphStyle("k", fontName="Body-Bold", fontSize=8, leading=11, textColor=C_BRASS, spaceAfter=3)
P = ParagraphStyle("p", fontName="Body", fontSize=9.8, leading=14, textColor=C_INK, spaceAfter=5)
SMALL = ParagraphStyle("s", parent=P, fontSize=8.3, leading=11, textColor=C_INK2)
CELL = ParagraphStyle("c", parent=P, fontSize=8, leading=10, spaceAfter=0)
CELLH = ParagraphStyle("ch", parent=CELL, fontName="Body-Bold", textColor=C_PAPER)


class Rule(Flowable):
    """Brass double rule: thick, then thin."""
    def __init__(self, width=70, em=24):
        super().__init__()
        self.w, self.em = width, em

    def wrap(self, aw, ah):
        return self.w, self.em * 0.25

    def draw(self):
        cv, e = self.canv, self.em
        cv.setFillColor(C_BRASS)
        cv.rect(0, e * 0.12, self.w, e * 0.075, stroke=0, fill=1)
        cv.rect(0, e * 0.12 - 0.072 * e, self.w, e * 0.022, stroke=0, fill=1)


_LOGO = None


def cover(subtitle, intro=None):
    """Logo, kicker, product name, brass rule, subtitle."""
    global _LOGO
    if _LOGO is None:
        import tempfile
        _LOGO = Path(tempfile.mkdtemp()) / "logo.png"
        logo_rgba(1200).save(_LOGO)
    from PIL import Image as PI
    im = PI.open(_LOGO)
    w = 2.0 * inch
    out = [Image(str(_LOGO), width=w, height=w * im.height / im.width, hAlign="LEFT"), Spacer(1, 18),
           Paragraph("&nbsp;&nbsp;&nbsp;".join("&nbsp;".join(w) for w in subtitle.upper().split()), KICK),
           Paragraph("Paycheck Budget Planner", H1), Rule(90, 30), Spacer(1, 8)]
    if intro:
        out.append(Paragraph(intro, ParagraphStyle("i", parent=P, fontSize=11.5, leading=16)))
    return out


def shot(name, width=7.0 * inch, max_h=3.6 * inch):
    """A real screenshot of the demo workbook in a thin border."""
    from PIL import Image as PI
    path = OUT / "screens" / f"{name}.png"
    if not path.exists():
        return Spacer(1, 1)
    im = PI.open(path)
    w = width
    if w * im.height / im.width > max_h:
        w = max_h * im.width / im.height
    t = Table([[Image(str(path), width=w, height=w * im.height / im.width)]], colWidths=[w + 8])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, C_BORDER), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def p(t, st=P):
    return Paragraph(t, st)


def bullets(items):
    return [p("<font color='#D29A3A'><b>&#8212;</b></font>&nbsp;&nbsp;" + t) for t in items]


def table(rows, widths, head=True, size=8):
    st = ParagraphStyle("t", parent=CELL, fontSize=size, leading=size + 2.2)
    sh = ParagraphStyle("th", parent=CELLH, fontSize=size, leading=size + 2.2)
    data = [[Paragraph(str(c), sh if (head and i == 0) else st) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.5, C_BORDER), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
             ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head:
        style.append(("BACKGROUND", (0, 0), (-1, 0), C_GREEN))
    t.setStyle(TableStyle(style))
    return t


def doc(name, story, title, land=False):
    size = landscape(LETTER) if land else LETTER

    def page(cv, d):
        cv.saveState()
        cv.setFillColor(C_PAPER)
        cv.rect(0, 0, size[0], size[1], stroke=0, fill=1)
        if d.page > 1:
            x, y, em = 0.7 * inch, 0.42 * inch, 10
            cv.setFillColor(C_GREEN)
            cv.setFont("Head", em)
            cv.drawString(x, y, "Brass Ledger")
            wd = pdfmetrics.stringWidth("Brass Ledger", "Head", em)
            cv.setFillColor(C_BRASS)
            cv.rect(x, y - 0.24 * em, wd, 0.075 * em, stroke=0, fill=1)
            cv.rect(x, y - 0.24 * em - 0.072 * em, wd, 0.022 * em, stroke=0, fill=1)
            cv.setFillColor(C_INK2)
            cv.setFont("Body", 7.5)
            cv.drawCentredString(size[0] / 2, 0.4 * inch, f"Paycheck Budget Planner · {title}")
            cv.drawRightString(size[0] - 0.7 * inch, 0.4 * inch, f"Page {d.page}")
            cv.setStrokeColor(C_BORDER)
            cv.line(0.7 * inch, 0.62 * inch, size[0] - 0.7 * inch, 0.62 * inch)
        cv.restoreState()
    d = SimpleDocTemplate(str(OUT / name), pagesize=size, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                          topMargin=0.7 * inch, bottomMargin=0.85 * inch, title=f"Paycheck Budget Planner: {title}", author="Brass Ledger")
    d.build(story, onFirstPage=page, onLaterPages=page)
    print("wrote", name)


SHEETS = [
    (S_START, "Instructions, setup steps, how the calculations work, troubleshooting."),
    (S_SET, "Currency, budget start date (any month), pay frequency and pay days, plan per paycheck, bill and debt options, "
            "and the lists behind every dropdown: income sources, expense / savings / debt categories with monthly budgets, payment methods."),
    (S_DASH, "Pick a month: income, expenses, savings, debt payments, remaining money, budget balance, savings rate; budget-year-to-date "
             "totals; upcoming and overdue bills; top spending categories; savings progress; debt summary; three charts."),
    (S_PAY, "One row per paycheck (up to 60): pay date, period, expected income, planned bills (automatic), planned spending, savings "
            "and debt, planned left over, then actual income, bills, variable spending, savings, debt and the remaining balance. "
            "A panel lists the bills assigned to any paycheck."),
    (S_MB, "Budget against actual for a chosen month: income by source, expenses / savings / debt by category, totals and "
           "differences. A grid lets you change any expense budget for a single month."),
    (S_BILL, "Each bill once (amount, first due date, how it repeats, which paycheck pays it, autopay). Shows the next unpaid due "
             "date, status, paycheck, payments logged and a 12-month status grid."),
    (S_TX, "The transaction list (1,500 rows). Every real money movement is entered here once."),
    (S_SAV, "Savings goals: target, starting amount, deposits, withdrawals, current amount, remaining, % complete, months left, "
            "amount needed per month."),
    (S_DEBT, "Debts: balances, APR, minimum and extra payments, payments logged, current balance, snowball and avalanche order, "
             "estimated months, payoff dates and interest."),
    (S_SUB, "Subscriptions: cost, billing frequency, next payment date, monthly and yearly cost, paid this budget year."),
    (S_ANN, "The 12 months side by side: paychecks, budgeted and actual income and expenses, savings, debt payments, remaining, "
            "savings rate, cumulative remaining; debt and savings summary; chart."),
]


# ================================================================== USER GUIDE
def user_guide():
    s = [*cover("User guide", "Plan every paycheck, pay every bill on time, and see where your money goes."),
         p("This workbook plans your money paycheck by paycheck. You enter your setup once, then log real transactions as they "
           "happen. Every plan, total, status and chart is calculated from those two things. There are two editions with the same "
           "formulas: one for Microsoft Excel 2016 or later (Windows or Mac) and one for Google Sheets. No macros."),
         p("1. How the workbook is organised", H2),
         p("<b>White cells with a border</b> are for you. Shaded cells are formulas and are locked so they cannot be overwritten by accident "
           "(Review &gt; Unprotect Sheet; there is no password)."),
         table([["Sheet", "What it is for"]] + [[a, b] for a, b in SHEETS], [1.6 * inch, 5.3 * inch]),
         Spacer(1, 6), shot("dash_top"), p("The dashboard of the demo file.", SMALL),
         p("The golden rule: every real transaction is typed once, on EXPENSE TRACKER. The paycheck planner, monthly budget, "
           "bill status, savings goals, debt balances and dashboard all read from that list. You never type the same amount "
           "twice, so nothing is counted twice."),
         p("2. Setting up (about 20 minutes)", H2),
         p("2.1 General", H3),
         *bullets(["<b>Currency symbol</b>: shown in headings. Amounts are plain numbers with two decimals.",
                   "<b>Budget start date</b>: any date. The budget year is the 12 calendar months starting with that month, "
                   "so you can start in July or any other month. The first paycheck is the first payday on or after this date."]),
         p("2.2 Pay schedule", H3),
         table([["Frequency", "What to enter", "How dates are worked out"],
                ["Weekly", "A recent pay date", "Every 7 days from that date (52 or 53 paychecks a year)"],
                ["Biweekly", "A recent pay date", "Every 14 days from that date (26 or 27 a year). Months with 3 paychecks happen "
                                                  "automatically and are counted in that month"],
                ["Semi-monthly", "Two days of the month (31 = last day)", "Twice a month on those days (24 a year). "
                                                                          "Short months use the last day"],
                ["Monthly", "The payday (31 = last day)", "Once a month (12 a year)"],
                ["Custom", "Each pay date on PAYCHECK PLANNER", "Your dates, in order. Use this for irregular or gig income"]],
               [1.1 * inch, 2.1 * inch, 3.7 * inch]),
         p("For semi-monthly and monthly pay, choose what happens when a payday falls on a weekend: no change, the Friday "
           "before, or the Monday after. Biweekly and weekly dates never move: they count from your real payday."),
         p("2.3 Income sources", H3),
         p("List every source on SETTINGS. Type <b>Paycheck</b> = take-home pay received on the pay schedule; the amount is "
           "per paycheck, and all Paycheck sources are added together for each paycheck. Type <b>Monthly</b> or <b>Irregular</b> "
           "= other income, amount per month (rent from a tenant, child support, side jobs). These add to each month's budgeted income."),
         p("2.4 Categories and budgets", H3),
         p("Expense, savings and debt categories each have a monthly budget. Keep each list without blank rows in the middle "
           "(the dropdowns stop at the first gap). Change any expense budget for one month in the grid at the bottom of MONTHLY BUDGET."),
         p("2.5 Plan per paycheck", H3),
         p("How much of each paycheck goes to variable spending (groceries, gas...), savings, and debt payments that are not "
           "bills. These fill every paycheck on PAYCHECK PLANNER; type over any paycheck to change just that one."),
         p("2.6 Bills", H3),
         p("On BILL TRACKER enter each bill once: name (unique), category, amount, first due date, how it repeats (monthly, every "
           "2 months, quarterly, every 6 months, annually, one-time), an optional end date, payment method, which paycheck pays it, "
           "and whether it is on autopay."),
         *bullets(["<b>Auto</b>: the last paycheck on or before the due date (the usual choice).",
                   "<b>1st / 2nd / last paycheck of the month</b>: a fixed paycheck within the due month. If that paycheck comes "
                   "after the due date, the Check column warns you."]),
         p("2.7 Savings goals, debts and subscriptions", H3),
         p("One row each on SAVINGS TRACKER, DEBT TRACKER and SUBSCRIPTION TRACKER. Names must be unique: they appear in the "
           "'Bill / goal / debt / subscription' dropdown on EXPENSE TRACKER."),
         PageBreak(),
         p("3. Entering transactions", H2),
         table([["Column", "What to type"],
                ["Date", "The date the money moved."],
                ["Description", "Anything that helps you recognise it."],
                ["Type", "Income · Expense · Bill · Subscription · Savings · Savings withdrawal · Debt payment."],
                ["Category", "From the list. Can be blank for a linked bill, subscription, goal or debt (their category is used)."],
                ["Amount", "Always positive. The Type says which way the money moved."],
                ["Payment method", "From the list (optional)."],
                ["Bill / goal / debt / subscription", "Required for Bill, Subscription and Debt payment; recommended for Savings."],
                ["Paycheck #", "Leave blank: it is set from the date. Type a number to move this transaction to another paycheck."],
                ["Notes", "Optional."]], [2.1 * inch, 4.8 * inch]),
         p("Calculated columns: ID, Paycheck #, Budget month #, Category used, Group (Income, Spending, Savings, Debt), Net amount "
           "(withdrawals count negative toward savings) and <b>Check</b>, which tells you when something is missing, outside the "
           "budget year, not linked, or a possible duplicate (same date, description, type and amount)."),
         p("Examples", H3),
         table([["You...", "Type", "Bill / goal / debt"],
                ["get paid", "Income (category: the income source)", ""],
                ["pay rent", "Bill", "Rent"],
                ["buy groceries", "Expense (category Groceries)", ""],
                ["are charged for Netflix", "Subscription", "Netflix"],
                ["move $200 to savings", "Savings", "Emergency fund"],
                ["take $500 out of savings", "Savings withdrawal", "Emergency fund"],
                ["pay the credit card", "Debt payment", "Visa card"]], [2.2 * inch, 2.8 * inch, 1.9 * inch]),
         p("Paying a credit card bill: if you track the card as a debt, log the payment as a Debt payment. If you buy things on "
           "the card, log each purchase as an Expense when you buy it; then the card payment is a Debt payment, not another "
           "expense, so nothing is counted twice."),
         p("4. What is calculated, and how", H2),
         p("4.1 Paycheck planner", H3),
         p("Each paycheck's period runs from its pay date to the day before the next pay date. A transaction belongs to the "
           "paycheck whose period contains its date (transactions before the first paycheck belong to paycheck 1)."),
         p("<b>Planned left over</b> = Expected income - planned bills - planned variable spending - planned savings - planned "
           "debt payments. <b>Remaining balance</b> = Actual income - bills, subscriptions and variable expenses - savings (net) - "
           "debt payments. Status shows Upcoming, OK, Overspent, No income logged, or a check if custom dates are out of order."),
         shot("planner_cash", max_h=3.0 * inch), p("PAYCHECK PLANNER in the demo file: pay dates, plan, actual result and the cash carried from paycheck to paycheck.", SMALL),
         p("<b>Cash on hand</b>: type the cash in your account on the start date (SETTINGS). Each paycheck row then shows the cash "
           "carried in, that paycheck's result (the actual remaining balance once you're paid; the planned left over before), and "
           "the cash on hand after it. The status says <b>Cash short</b> when the running total goes below zero, so you see a "
           "tight paycheck weeks ahead. The dashboard shows today's estimate."),
         p("4.2 Bills", H3),
         p("For each bill and each budget month the workbook decides whether a due date falls in that month, the due date (the day "
           "of the first due date, or the last day of shorter months), and the paycheck that covers it. A bill is <b>Paid</b> when "
           "Bill payments linked to it within the matching window (default 15 days either side of the due date) reach the share "
           "set on SETTINGS (default 50 %, so a variable electric bill still counts as paid). Each payment can only match one due "
           "date: the windows never overlap. Otherwise the status is Partly paid, Overdue, Autopay scheduled, Due soon or Upcoming."),
         shot("bills_left", max_h=3.0 * inch), p("BILL TRACKER: next unpaid due date, status and the paycheck that covers it.", SMALL),
         p("4.3 Monthly budget and annual overview", H3),
         p("Budgeted income for a month = the expected income of the paychecks dated in that month (from PAYCHECK PLANNER, so a "
           "month with 3 biweekly paychecks has 3) + Monthly and Irregular sources. Actual figures are SUMIFS of EXPENSE TRACKER "
           "by budget month and group. Remaining = income - expenses - savings - debt payments. Savings rate = savings / income."),
         p("4.4 Savings and debts", H3),
         p("Goal current amount = amount already saved + Savings - Savings withdrawals linked to the goal (all dates). Needed per "
           "month = remaining / months left to the target date."),
         p("Debt current balance = the latest statement balance if you type one, otherwise starting balance - payments logged "
           "(interest is not deducted from your payments, so enter a statement balance from time to time). The payoff plan is an "
           "<b>estimate</b>: fixed APR, interest charged monthly at APR/12, the monthly payment budget (all minimums + extra) paid "
           "every month, no new charges, and the payment of a paid-off debt rolls into the next one. Snowball pays the smallest "
           "balance first; avalanche pays the highest APR first. The plan starts next month and runs up to 30 years."),
         p("5. Google Sheets edition", H2),
         *bullets(["<b>Open it</b>: upload Paycheck_Budget_Planner_GoogleSheets.xlsx (or the Demo file) to Google Drive, open it, and "
                   "choose File &gt; Save as Google Sheets. If START_HERE.pdf has a copy link, you can open that and choose Make a copy instead.",
                   "<b>Same formulas, same sheets.</b> Every calculation is identical to the Excel edition.",
                   "<b>Differences</b>: the icon bar on the left is Excel-only (use the text links in column A or the tabs); data bars "
                   "are not shown; locked cells show a warning instead of blocking the edit.",
                   "<b>Speed</b>: Google Sheets recalculates the whole year after each change. Give it a second after typing.",
                   "<b>Phone</b>: the Google Sheets app opens it, and EXPENSE TRACKER works for quick entries; setup is easier on a computer."]),
         p("6. Troubleshooting", H2),
         *bullets(["<b>A transaction isn't counted</b>: read its Check column.",
                   "<b>A bill still shows Overdue</b>: the payment must be Type 'Bill', linked to that bill, and dated within the "
                   "matching window.",
                   "<b>A name is missing from a dropdown</b>: remove blank rows in the middle of that list on SETTINGS.",
                   "<b>Duplicate names</b> turn red: bill, goal, debt and subscription names must be unique.",
                   "<b>Pay dates look wrong</b>: check the frequency and paydays on SETTINGS; for Custom, dates must increase.",
                   "<b>Totals don't change</b>: Formulas &gt; Calculation Options &gt; Automatic.",
                   "<b>More than 1,500 transactions</b>: start a new file for the next budget year, or unprotect EXPENSE TRACKER and "
                   "copy the last row down (the totals use fixed ranges to row 1505, so also extend the named ranges Tx* in "
                   "Formulas &gt; Name Manager).",
                   "<b>New budget year</b>: save a copy, change the budget start date, delete last year's transactions. Your "
                   "lists, bills, goals, debts and subscriptions carry over."]),
         p("7. Limits", H2),
         *bullets(["60 paychecks, 1,500 transactions, 50 bills, 20 savings goals, 15 debts, 30 subscriptions, 40 expense categories.",
                   "Bills repeat monthly, every 2 / 3 / 6 / 12 months, or once. Weekly or biweekly bills: add them to variable "
                   "spending or log them as Expenses.",
                   "Estimates only. Not financial, tax or legal advice."])]
    doc("User_Guide.pdf", s, "User guide")


# ================================================================== QUICK START
def quick_start():
    s = [*cover("Quick start"),
         p("White cells with a border are yours. Everything else calculates. Excel 2016 or later (Windows and Mac), or the "
           "Google Sheets edition (upload the GoogleSheets file to Google Drive and save it as a Google Sheet). No macros."),
         p("Set up once (about 20 minutes)", H2),
         *[p(f"<b>{i}.</b> {t}") for i, t in enumerate([
             "<b>SETTINGS</b>: budget start date (any month), pay frequency, and your payday (a recent pay date for weekly or "
             "biweekly; the two days for semi-monthly; the day for monthly). Add the cash in your account on the start date.",
             "<b>SETTINGS, Income sources</b>: your take-home pay per paycheck (type Paycheck), plus any other monthly income.",
             "<b>SETTINGS, Categories</b>: adjust the expense, savings and debt categories and type a monthly budget for each.",
             "<b>SETTINGS, Plan per paycheck</b>: how much of each paycheck goes to spending, savings and extra debt payments.",
             "<b>BILL TRACKER</b>: each bill once, with its first due date and how often it repeats.",
             "<b>SAVINGS, DEBT and SUBSCRIPTION TRACKERS</b>: your goals, debts and subscriptions."], 1)],
         p("Every day or every payday", H2),
         *[p(f"<b>{i}.</b> {t}") for i, t in enumerate([
             "On <b>EXPENSE TRACKER</b>, add one row per transaction: date, description, Type, category, amount.",
             "For a bill, subscription, savings deposit or debt payment, pick it in 'Bill / goal / debt / subscription'.",
             "Open <b>PAYCHECK PLANNER</b> to see what each paycheck must cover and what's left, and <b>DASHBOARD</b> for "
             "the month, upcoming bills and progress."], 1)],
         p("Good to know", H2),
         *bullets(["Months with three biweekly paychecks are handled automatically.",
                   "Amounts are always positive; the Type says which way the money moved.",
                   "A bill shows Paid as soon as a linked payment is logged near its due date.",
                   "The Check column on EXPENSE TRACKER tells you if a row is not counted, and flags possible duplicates.",
                   "Sheets are protected without a password (Review > Unprotect Sheet) so formulas are not overwritten by accident.",
                   "The full User Guide explains every sheet."]),
         p("Estimates only. Not financial, tax or legal advice.", SMALL)]
    doc("Quick_Start_Guide.pdf", s, "Quick start")


# ================================================================== TECHNICAL
def technical(results):
    names = [("Settings", "Currency, BudgetStart, BudgetMonth1, BudgetEnd, PayFreq, PayAnchor, SemiDay1, SemiDay2, MonthlyDay, "
                          "WeekendRule, DefVariable, DefSavings, DefDebt, BillGrace, DueSoonDays, UpcomingDays, PaidShare, "
                          "DebtStrategy, ExpPerPaycheck"),
             ("Lists", "IncNames, IncType, IncAmount, ExpNames, ExpBudget, SavCatNames, SavCatBudget, DebtCatNames, DebtCatBudget, "
                       "lstPayMethod, lstAllCats, lstLinked, lstMonthLabels, lstRecur, RecurMonths, lstPayFrom, lstSubFreq, SubFreqMonths"),
             ("Months", "MonthLabels, MonthStarts, MonthEnds, MBMonth, DashMonth"),
             ("Transactions", "TxDate, TxDesc, TxType, TxAmount, TxLinked, TxPaycheck, TxMonth, TxCat, TxGroup, TxNet, TxCheck"),
             ("Paychecks", "PayNums, PayDates, PayMonth, PayExpected, PayPlannedBills, SelPaycheck"),
             ("Bills", "BillNames, BillCats, OccName, OccDue, OccAmount, OccPaid, OccPaycheck, OccStatus, OccUpKey, OccDetailKey, OccOccurs"),
             ("Goals / debts / subs", "GoalNames, GoalCats, GoalTarget, GoalCurrent, GoalPct, DebtNames, DebtCats, DebtStart, DebtAPR, "
                                      "DebtMin, DebtExtra, DebtCurBal, PlanStart, SubNames, SubCats, SubMonthlyTotal"),
             ("Monthly budget grid", "GridM1 ... GridM12, GridDefault")]
    s = [*cover("Technical documentation"),
         p("Workbook built with Python (openpyxl). Every calculated cell is a formula; nothing is pasted as a value. No VBA, "
           "macros, external connections, Power Query, LAMBDA, LET, XLOOKUP, FILTER, SORT, UNIQUE or other dynamic-array "
           "functions, so it calculates the same in Excel 2016, 2019, 2021 and Microsoft 365. Functions used: SUMIFS, COUNTIFS, "
           "COUNTIF, SUMPRODUCT, INDEX, MATCH, SMALL, LARGE, IFERROR, IF/AND/OR, CHOOSE, MIN/MAX, DATE, EDATE, EOMONTH, YEAR, "
           "MONTH, DAY, WEEKDAY, INT, MOD, TODAY, TEXT, LEFT, LOWER, ROUND, N."),
         p("1. Single source of truth and data flow", H2),
         table([["Question", "Answer"],
                ["Where is income entered?", "Expected income: SETTINGS income sources (per paycheck / per month), adjustable per "
                                             "paycheck on PAYCHECK PLANNER col G. Actual income: EXPENSE TRACKER, Type = Income."],
                ["Where are expenses entered?", "EXPENSE TRACKER only (Type Expense, Bill or Subscription). Budgets: SETTINGS "
                                                "category budgets and the MONTHLY BUDGET grid. Bill definitions: BILL TRACKER (plans, not money)."],
                ["How are expenses assigned to paychecks?", "TxPaycheck = the paycheck whose period contains the date: "
                                                            "MAX(1, COUNTIF(PayDates, \"<=\"&date)), or the number typed in column I."],
                ["How are recurring bills handled?", "Defined once on BILL TRACKER. CALC_BILLS expands each bill into 12 month rows "
                                                     "(600 rows) with occurrence, due date, covering paycheck, amount paid and status. "
                                                     "These rows are plans; they never add to actual totals."],
                ["How are savings contributions recorded?", "EXPENSE TRACKER, Type Savings (+) or Savings withdrawal (-), linked to a goal."],
                ["How are debt payments recorded?", "EXPENSE TRACKER, Type Debt payment, linked to a debt."],
                ["Where does the dashboard get its figures?", "ANNUAL OVERVIEW rows (selected month and year-to-date), CALC_BILLS "
                                                              "(upcoming bills), CALC (top categories), SAVINGS / DEBT TRACKER totals."],
                ["How are monthly and annual totals calculated?", "SUMIFS over the Tx* ranges by TxMonth (1-12 within the budget "
                                                                  "year, 0 outside) and TxGroup. Annual = sum of the 12 months."]],
               [2.0 * inch, 4.9 * inch]),
         p("Because every actual figure is a SUMIFS of the one transaction list, a transaction can only be counted once per "
           "total. Bill status reads payments but adds nothing to spending; the paycheck planner's planned bills are plans and "
           "are never added to actuals."),
         p("Identifiers: transactions get ID T0001... from their row; bills, goals, debts and subscriptions are identified by their "
           "(unique, duplicate-highlighted) names; paychecks by number 1-60; budget months by number 1-12."),
         p("2. Sheets", H2),
         table([["Sheet", "Role", "Size"], [S_SET, "Inputs, lists (Excel tables)", "5 list tables"],
                [S_TX, "Ledger (Excel table tblTransactions)", "1,500 rows, 9 inputs + 7 calculated columns"],
                [S_PAY, "Pay schedule, plan and actuals per paycheck", "60 paychecks"],
                [S_BILL, "Bill definitions + status grid (table tblBills)", "50 bills x 12 months"],
                [S_SAV, "Goals (tblSavingsGoals)", "20"], [S_DEBT, "Debts (tblDebts)", "15"],
                [S_SUB, "Subscriptions (tblSubscriptions)", "30"], [S_MB, "Monthly budget vs actual + budget grid", "40/15/15 categories"],
                [S_ANN, "12-month totals", "12 rows"], [S_DASH, "Selected month, YTD, upcoming bills, charts", ""],
                [S_CALC + " (hidden)", "Months, pay-date generator, compacted dropdown lists, lookup lists, top categories", ""],
                [S_CB + " (hidden)", "Bill occurrences", "600 rows"],
                [S_SNOW + ", " + S_AVAL + " (hidden)", "Debt payoff simulations", "360 months x 15 debts each"]],
               [2.0 * inch, 3.4 * inch, 1.5 * inch]),
         p("3. Key calculations", H2),
         p("3.1 Pay dates (CALC D5:K64)", H3),
         *bullets(["Weekly / biweekly: first paycheck P1 = anchor + step x CEILING((start - anchor) / step), "
                   "implemented as anchor + step*(-INT(-(start-anchor)/step)); paycheck k = P1 + step(k-1).",
                   "Semi-monthly: candidate j = DATE(Y, M + INT(j/2), MIN(day1 or day2, last day of that month)), weekend rule "
                   "applied; shift s = number of start-month candidates before the start date; paycheck k = candidate(k-1+s).",
                   "Monthly: candidate j = DATE(Y, M + j, MIN(payday, last day)), weekend rule, shift 0 or 1.",
                   "Custom: PAYCHECK PLANNER column D. A pay date after the budget year's last day is dropped.",
                   "Weekend rule: date - (Sat 1 / Sun 2) for Friday before; date + (Sat 2 / Sun 1) for Monday after (WEEKDAY(d,2)).",
                   "Period end = next pay date - 1 (last paycheck: end of the budget year). Budget month of a paycheck = month of its pay date."]),
         p("3.2 Transactions", H3),
         p("TxMonth = (YEAR(d)-YEAR(BudgetMonth1))*12 + MONTH(d)-MONTH(BudgetMonth1) + 1 inside the budget year, else 0. "
           "TxGroup: Income / Savings (Savings, Savings withdrawal) / Debt (Debt payment) / Spending (Expense, Bill, "
           "Subscription). TxNet = amount, negative for Savings withdrawal. Category used = the typed category, else the linked "
           "item's category (bill, subscription, goal, debt), else 'Uncategorized'.", P),
         p("3.3 Bill occurrences (CALC_BILLS)", H3),
         *bullets(["diff = months from the first due date to the month; occurs if diff >= 0 and (one-time: diff = 0; else diff MOD "
                   "repeat-months = 0) and the due date is on or before the optional end date.",
                   "Due date = DATE(year, month, MIN(DAY(first due), last day of the month)).",
                   "Matching window = (EDATE(due, -repeat months) + grace, due + grace]; one-time: (due - 366, due + grace]. "
                   "Consecutive windows touch but never overlap, so a payment matches at most one due date.",
                   "Paid = SUMIFS(TxAmount, TxLinked, bill, TxType, \"Bill\", TxDate in window). Status: Paid if paid > 0 and "
                   ">= amount x PaidShare; Partly paid; Overdue (due < today); Autopay scheduled; Due soon; Upcoming.",
                   "Covering paycheck: Auto = MAX(1, COUNTIF(PayDates, \"<=\"&due)); 1st of month = COUNTIF(PayDates, \"<\"&month "
                   "start) + 1; 2nd = that + 1; last = COUNTIF(PayDates, \"<=\"&month end); falls back to Auto when the month "
                   "doesn't have that paycheck.",
                   "Upcoming list: key = due + ROW()/100000 for unpaid occurrences due within UpcomingDays (overdue included), "
                   "sorted with SMALL and looked up with INDEX/MATCH."]),
         p("3.4 Debt payoff simulation", H3),
         p("Debts are ordered by a key (snowball: current balance; avalanche: 1000 - APR x 100; ties by row) using SMALL/MATCH. "
           "Each month t and position p: owed = previous end x (1 + APR/12) (0 when paid off); min = MIN(minimum, owed); need = "
           "owed - min; left = MAX(0, budget - sum of mins); extra = MAX(0, MIN(need, left - needs of earlier positions)); end = owed - "
           "min - extra. Budget = sum of minimum + extra payments of debts with a balance. Months to payoff = COUNTIF(end column, "
           "\">0.005\") + 1 (\"30+ years\" if never). Interest = sum(owed) - start balance - sum(end, months 1..359).", P),
         p("3.5 Subscriptions", H3),
         p("Next payment: weekly = first + 7 x CEILING(days since first / 7); others = EDATE(first, k x CEILING(months since first / k)), "
           "plus one period if that date is already past. Monthly cost = cost x (52/12 weekly, 1/k otherwise); yearly = x 12.", P),
         p("4. Named ranges", H2),
         table([["Group", "Names"]] + [[a, b] for a, b in names], [1.5 * inch, 5.4 * inch]),
         p("5. Protection, validation and formatting", H2),
         *bullets(["Every sheet protected without a password; input cells unlocked (yellow), formulas locked. Filtering and "
                   "sorting are allowed in the protected tables; sorting EXPENSE TRACKER is fine because every calculated column "
                   "depends only on its own row and on other sheets.",
                   "Data validation: lists for every dropdown field, dates (2000-2099), non-negative amounts, day 1-31, "
                   "paycheck 1-60, percentages.",
                   "Conditional formatting: negative balances and over-budget lines red; Overdue red, Due soon / Partly paid amber, "
                   "Paid green; duplicate names red; Check messages amber; data bars for goal and debt progress.",
                   "Excel tables: tblIncome, tblExpenseCats, tblSavingsCats, tblDebtCats, tblPayMethods, tblTransactions, tblBills, "
                   "tblSavingsGoals, tblDebts, tblSubscriptions. Formulas use named fixed ranges (not structured references), which "
                   "keeps them identical across Excel versions and lets the test engine evaluate them."]),
         p("3.6 Cash carried between paychecks", H3),
         p("PAYCHECK PLANNER T:V. Carried in = StartCash for paycheck 1, else the previous row's cash on hand. This paycheck = the "
           "planned left over (L) while the pay date is in the future and no income is logged, else the actual remaining balance (R). "
           "Cash on hand = carried in + this paycheck. Status 'Cash short' when it is below zero. Dashboard: INDEX(PayCash, the "
           "latest paycheck on or before today).", P),
         p("6. Editions", H2),
         table([["", "Excel edition", "Google Sheets edition"],
                ["Formulas", "Identical", "Identical"],
                ["Sidebar", "Drawn icon bar + text links in column A", "Text links in column A (Sheets can't show drawn shapes)"],
                ["Lists and logs", "Excel tables (filter buttons)", "Plain ranges (Sheets converts Excel tables unpredictably)"],
                ["Progress bars", "Data bars", "Not shown (Sheets has no data bars); the percentages remain"],
                ["Dropdowns", "Direct range references", "Direct range references"],
                ["Protection", "Locked formula cells, no password", "Imported as protected ranges that warn before an edit"]],
               [1.3 * inch, 2.8 * inch, 2.8 * inch]),
         p("6b. Design decisions and alternatives", H2),
         table([["Requested", "Decision", "Why"],
                ["Dynamic formulas where supported", "Not used", "Excel 2016/2019 lack dynamic arrays; buyers' most common complaint "
                                                                "is templates that break in their Excel version. Sorted lists use SMALL/INDEX instead."],
                ["Excel tables", "Used for all lists and logs", "Tables can't auto-grow on a protected sheet, so they are pre-sized "
                                                               "(1,500 transactions etc.)."],
                ["Recurring bills without duplicates", "Bill definitions + occurrence engine + payment matching windows",
                 "A bill is entered once; payments are entered once; status is derived."],
                ["Weekly / biweekly bills", "Not in BILL TRACKER", "Log as Expenses or budget as variable spending; repeating "
                                                                  "every N days would need a different occurrence model."],
                ["Debt current balance", "Statement balance if given, else start - payments", "Actual interest charged is unknown "
                                                                                              "to the workbook; payoff dates are labelled estimates."]],
               [1.6 * inch, 2.0 * inch, 3.3 * inch]),
         p("7. Testing", H2),
         p(results["summary"]),
         p("Tested with LibreOffice Calc (headless) as the calculation engine and compared with an independent Python model. "
           "<b>The workbook was not opened or calculated in Microsoft Excel during development.</b> Function choices are restricted "
           "to ones that exist in Excel 2016, but conditional-format rendering, chart appearance and table styling should be "
           "checked once in desktop Excel before sale.", P)]
    doc("Technical_Documentation.pdf", s, "Technical documentation")


# ================================================================== RESEARCH
def research():
    rows = [["#", "Product (as titled)", "Price", "Reviews", "Main features", "Pay frequencies", "Platform", "Differentiator",
             "Complaints", "Gaps / improvements"]]
    for i, c in enumerate(R.COMPETITORS, 1):
        name, url, price, rev, feat, freq, comp, diff, compl, gaps = c
        rows.append([i, f"{name}<br/><font size=6 color='#1F4E79'>{url}</font>", price, rev, feat, freq, comp, diff, compl, gaps])
    w = [0.25, 2.2, 0.65, 0.7, 1.35, 0.8, 0.7, 0.95, 0.9, 1.0]
    s = [*cover("Etsy market research, December 2026"),
         p("Method and limits", H3),
         p(R.__doc__.replace("\n", " ")),
         p(f"{len(R.COMPETITORS)} listings were reviewed across the searched terms (paycheck budget planner, budget by paycheck, "
           "biweekly budget, Excel budget planner, monthly budget, paycheck expense tracker, bill payment tracker, personal "
           "finance spreadsheet)."),
         p("Competitor comparison", H2),
         table(rows, [x * inch for x in w], size=6.5),
         p("Market overview", H2), *bullets(R.MARKET),
         p("Customer complaints seen in reviews", H2), *bullets(R.COMPLAINTS),
         p("Most common features", H2), *bullets(R.COMMON),
         p("Features that sit at the top of the price range", H2), *bullets(R.PREMIUM),
         p("Missing or weak functionality", H2), *bullets(R.MISSING),
         p("Opportunities and resulting product requirements", H2),
         *bullets(["Excel-native, version-safe: built for desktop Excel 2016+ with no dynamic arrays or macros; states it plainly "
                   "(answers the most common complaint).",
                   "Real pay schedules: weekly, biweekly (26/27 paychecks, 3-paycheck months), semi-monthly (two set days, last day "
                   "of month, weekend rule), monthly, custom/irregular; start in any month.",
                   "Bills assigned to paychecks automatically, with paid / overdue status from logged payments and a 12-month grid.",
                   "One transaction list feeding every sheet, with duplicate and error checks.",
                   "Debt snowball and avalanche side by side with stated assumptions; savings goals with needed-per-month.",
                   "Subscription tracker with true monthly and yearly cost.",
                   "Documentation that removes the learning-curve complaint: Start Here sheet, quick start, full guide."]),
         p("Pricing", H2),
         p("Observed listing prices cluster at $2-$25, with frequent 30-50 % sales. Multi-tab 'ultimate' paycheck files with "
           "hundreds of reviews are the established competitors. A new shop with no reviews cannot win on reviews, so the offer has "
           "to win on function and Excel reliability."),
         *bullets(["Suggested list price: <b>$16.99</b>, with a launch sale of 30-40 % (about $10-12) for the first weeks to "
                   "collect reviews.",
                   "After 10+ reviews, test $19.99. Above ~$25 the listing competes with bundles that include Google Sheets versions.",
                   "Do not price at $2-5: those listings are mostly simple single-tab files, and the product's depth would be undersold."]),
         p("No sales figures are reported: Etsy does not show listing sales, and sellers' own claims were excluded.", SMALL)]
    doc("Etsy_Research_Report.pdf", s, "Etsy research report", land=True)


# ================================================================== LISTING TEXT
TITLE = ("Paycheck Budget Planner, Excel & Google Sheets, Budget by Paycheck Spreadsheet, Biweekly Budget, Bill Tracker, "
         "Debt Snowball")
TAGS = ["paycheck budget", "budget by paycheck", "biweekly budget", "excel budget", "budget spreadsheet", "bill tracker",
        "paycheck planner", "debt snowball", "savings tracker", "expense tracker", "semi monthly budget", "monthly budget",
        "google sheets budget"]


def listing_txt():
    assert len(TITLE) <= 140, len(TITLE)
    assert len(TAGS) == 13 and all(len(t) <= 20 for t in TAGS) and len(set(TAGS)) == 13
    copy = f"""TITLE ({len(TITLE)}/140)
{TITLE}

DESCRIPTION
{description()}
FEATURE LIST (short)
{FEATURES}"""
    (OUT / "Etsy_Listing_Copy.txt").write_text(copy, encoding="utf-8")
    _seo()


def description():
    return """Plan every paycheck before it arrives: which bills it has to cover, what's left for groceries and gas, and how much goes to savings and debt.

The Paycheck Budget Planner is an Excel workbook that builds your real pay schedule for you (weekly, biweekly, semi-monthly, monthly or custom), assigns each bill to the paycheck that pays it, and tracks every dollar from one simple transaction list. Months with three biweekly paychecks are handled automatically.

WHAT IT DOES
- Paycheck planner: up to 60 paychecks with pay dates generated from your schedule, expected pay, bills due, planned spending, savings and debt, and what's actually left
- Bill tracker: enter each bill once; due dates, the paycheck that covers it and Paid / Due soon / Overdue status for all 12 months
- Expense tracker: one list for every transaction (1,500 rows), with automatic paycheck, month and category, and a check column that flags mistakes and possible duplicates
- Monthly budget: budget vs actual by category, with a grid to change any category for a single month
- Savings tracker: up to 20 goals with progress, months left and how much to save per month
- Debt tracker: up to 15 debts with debt snowball and debt avalanche compared, estimated payoff dates and interest
- Subscription tracker: next payment dates and the true monthly and yearly cost
- Annual overview: 12 months of income, expenses, savings, debt payments and savings rate
- Dashboard: the month at a glance, upcoming and overdue bills, top spending categories, savings progress and charts

PAY SCHEDULES
- Weekly and biweekly: counted from your real payday (52/53 or 26/27 paychecks a year)
- Semi-monthly: two set days a month, including "last day of the month"
- Monthly
- Weekend paydays can move to the Friday before or the Monday after
- Custom: type your own dates and amounts for irregular or gig income
- Start in any month: your budget year doesn't have to begin in January

WHY IT'S DIFFERENT
- Excel and Google Sheets editions with the same formulas. The Excel edition works in Excel 2016, 2019, 2021 and Microsoft 365 on Windows and Mac: no macros, no add-ons, no newer functions that break in older versions.
- Cash on hand carried from paycheck to paycheck, with a warning when a future paycheck will run short.
- Enter each transaction once. Every total, status and chart comes from that list, so nothing is counted twice.
- Formulas are locked so you can't break them by accident (no password, so you can still change anything).

WHAT YOU GET
- Paycheck_Budget_Planner.xlsx (blank, ready for your numbers, with common US categories)
- Paycheck_Budget_Planner_Demo.xlsx (filled with a sample year so you can see every sheet working)
- Paycheck_Budget_Planner_GoogleSheets.xlsx and _Demo_GoogleSheets.xlsx (the Google Sheets edition, blank and demo)
- User Guide (PDF), Quick Start Guide (PDF) and a Start Here page

COMPATIBILITY
Microsoft Excel 2016 or later, desktop (Windows or Mac), and Google Sheets (upload the Google Sheets file to Google Drive; a free Google account is enough). The Google Sheets app on a phone works for quick entries; setup is easier on a computer. Not designed for Apple Numbers.

HOW IT WORKS
Instant digital download. No physical item is shipped. After purchase, download the files from your Etsy account (Purchases and reviews).

PLEASE NOTE
Calculations are estimates based on the numbers you enter. Debt payoff dates are estimates with the assumptions explained in the file. Not financial, tax or legal advice. For personal use; please don't resell or share the files.

Designed by Brass Ledger with help from AI tools; the workbook was built and tested by the seller.
"""


FEATURES = """- Excel and Google Sheets editions
- Weekly, biweekly, semi-monthly, monthly and custom pay schedules
- Cash on hand carried from paycheck to paycheck
- Automatic pay dates and three-paycheck months
- Bills assigned to paychecks automatically
- Paid / due soon / overdue bill status
- 1,500-row transaction tracker with duplicate check
- Monthly budget vs actual with per-month budgets
- Savings goals, debt snowball and avalanche, subscriptions
- Annual overview and dashboard with charts
- Excel 2016+ desktop, no macros
"""


def _seo():
    seo = f"""ETSY TAGS (13, each 20 characters or fewer)
{chr(10).join(f"{i + 1}. {t} ({len(t)})" for i, t in enumerate(TAGS))}

TITLE ({len(TITLE)}/140)
{TITLE}

PRIMARY KEYWORDS
paycheck budget, budget by paycheck, paycheck budget planner, biweekly budget spreadsheet, budget by paycheck spreadsheet,
excel budget template, paycheck to paycheck budget

SECONDARY KEYWORDS
bill tracker spreadsheet, bill payment tracker, monthly budget spreadsheet, semi monthly budget, weekly budget template,
debt snowball spreadsheet, debt avalanche, savings goal tracker, sinking funds, subscription tracker, expense tracker excel,
personal finance spreadsheet, zero based budget, 3 paycheck month, budget planner excel, financial planner

ATTRIBUTES TO SET
Category: Paper & Party Supplies > Paper > Stationery > Design & Templates > Templates (or the closest 'Templates' option)
Type: Digital download · File types: XLSX, PDF · Designed by seller: Yes · Who made it: I did · What is it: A finished product

NOTES
- Lead the title with the phrases buyers type ("paycheck budget", "budget by paycheck", "biweekly budget").
- Mention both "Excel" and "Google Sheets" early: buyers filter by the app they use.
- Do not use competitors' shop names or trademarked terms in tags.
"""
    (OUT / "Etsy_SEO.txt").write_text(seo, encoding="utf-8")
    print("wrote Etsy_Listing_Copy.txt and Etsy_SEO.txt")


def test_summary():
    f = OUT / "tests" / "test_results.json"
    if not f.exists():
        return dict(summary="Test results not available.")
    res = json.loads(f.read_text())
    ok = sum(1 for r in res if r[4])
    scen = sorted({r[0].split(" (after")[0] for r in res})
    return dict(summary=f"{ok} of {len(res)} checks passed across {len(scen)} test runs (15 scenarios and the demo file). "
                        "Full results: tests/Paycheck_Budget_Planner_Test_Results.xlsx.", ok=ok, n=len(res))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    t = test_summary()
    user_guide()
    quick_start()
    technical(t)
    research()
    listing_txt()
