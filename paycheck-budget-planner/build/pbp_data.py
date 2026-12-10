"""Starting lists for the blank workbook and the demo household (generated with a fixed seed, so it is reproducible)."""
from __future__ import annotations

import datetime as dt
import random

D = dt.date

EXPCATS = [("Housing", "Fixed"), ("Utilities", "Fixed"), ("Phone & internet", "Fixed"), ("Insurance", "Fixed"),
           ("Transportation", "Variable"), ("Groceries", "Variable"), ("Dining out", "Variable"), ("Household", "Variable"),
           ("Health & medical", "Variable"), ("Childcare", "Fixed"), ("Personal care", "Variable"), ("Entertainment", "Variable"),
           ("Subscriptions", "Fixed"), ("Gifts & donations", "Variable"), ("Pets", "Variable"), ("Clothing", "Variable"),
           ("Education", "Fixed"), ("Miscellaneous", "Variable")]
SAVCATS = ["Emergency fund", "Vacation", "Car replacement", "Holidays & gifts", "Retirement (extra)"]
DEBTCATS = ["Credit card", "Car loan", "Student loan", "Personal loan", "Medical debt"]
PAYMETHODS = ["Checking account", "Debit card", "Credit card", "Cash", "Bank autopay", "Payment app"]


def blank():
    return dict(currency="$", start=D(2027, 1, 1), freq="Biweekly", anchor=None,
                income=[("Paycheck (take-home)", "Paycheck", None, "Net pay per paycheck")],
                expcats=[(c, g, None) for c, g in EXPCATS], savcats=[(c, None) for c in SAVCATS],
                debtcats=[(c, None) for c in DEBTCATS], paymethods=PAYMETHODS)


def demo():
    """A two-income household in 2026: biweekly pay, a side job, 10 bills, 4 subscriptions, 3 savings goals, 3 debts."""
    rnd = random.Random(2026)
    d = dict(currency="$", start=D(2026, 1, 1), freq="Biweekly", anchor=D(2026, 1, 2), defvar=600, defsav=450, defdebt=625, startcash=1850,
             income=[("Paycheck (take-home)", "Paycheck", 2150, "Net pay every other Friday"),
                     ("Partner's paycheck (take-home)", "Paycheck", 1050, "Part-time, same Fridays"),
                     ("Side job (weekend tutoring)", "Irregular", 350, "Varies; about $350 a month")],
             expcats=[("Housing", "Fixed", 1450), ("Utilities", "Fixed", 210), ("Phone & internet", "Fixed", 155),
                      ("Insurance", "Fixed", 142), ("Transportation", "Variable", 220), ("Groceries", "Variable", 520),
                      ("Dining out", "Variable", 110), ("Household", "Variable", 80), ("Health & medical", "Variable", 60),
                      ("Childcare", "Fixed", 0), ("Personal care", "Variable", 45), ("Entertainment", "Variable", 60),
                      ("Subscriptions", "Fixed", 70), ("Gifts & donations", "Variable", 50), ("Pets", "Variable", 40),
                      ("Clothing", "Variable", 50), ("Education", "Fixed", 0), ("Miscellaneous", "Variable", 20)],
             savcats=[("Emergency fund", 760), ("Vacation", 220), ("Car replacement", 0), ("Holidays & gifts", 0),
                      ("Retirement (extra)", 0)],
             debtcats=[("Credit card", 395), ("Car loan", 385), ("Student loan", 220), ("Personal loan", 0), ("Medical debt", 0)],
             paymethods=PAYMETHODS,
             grid=[("Utilities", 7, 240), ("Utilities", 8, 240)])
    d["bills"] = [
        dict(name="Rent", cat="Housing", amount=1450, first=D(2026, 1, 1), recur="Monthly", method="Checking account",
             payfrom="Auto (last paycheck before due date)", autopay="No"),
        dict(name="Electric", cat="Utilities", amount=115, first=D(2026, 1, 18), recur="Monthly", method="Bank autopay", autopay="Yes"),
        dict(name="Water & trash", cat="Utilities", amount=65, first=D(2026, 1, 22), recur="Monthly", method="Checking account", autopay="No"),
        dict(name="Gas (heating)", cat="Utilities", amount=40, first=D(2026, 1, 12), recur="Monthly", method="Bank autopay", autopay="Yes"),
        dict(name="Internet", cat="Phone & internet", amount=70, first=D(2026, 1, 9), recur="Monthly", method="Credit card", autopay="Yes"),
        dict(name="Cell phone", cat="Phone & internet", amount=85, first=D(2026, 1, 24), recur="Monthly", method="Credit card", autopay="Yes"),
        dict(name="Car insurance", cat="Insurance", amount=142, first=D(2026, 1, 5), recur="Monthly", method="Checking account", autopay="No"),
        dict(name="Renters insurance", cat="Insurance", amount=96, first=D(2026, 3, 15), recur="Annually", method="Credit card", autopay="No"),
        dict(name="Car registration", cat="Transportation", amount=118, first=D(2026, 6, 30), recur="Annually", method="Debit card", autopay="No"),
        dict(name="Water filter delivery", cat="Household", amount=36, first=D(2026, 2, 10), recur="Quarterly", method="Credit card", autopay="Yes"),
    ]
    d["subs"] = [dict(name="Netflix", cost=15.49, freq="Monthly", first=D(2025, 8, 14), cat="Subscriptions", method="Credit card", status="Active"),
                 dict(name="Spotify", cost=11.99, freq="Monthly", first=D(2025, 3, 3), cat="Subscriptions", method="Credit card", status="Active"),
                 dict(name="Gym membership", cost=35, freq="Monthly", first=D(2026, 1, 20), cat="Health & medical", method="Debit card", status="Active"),
                 dict(name="Cloud storage", cost=29.99, freq="Annually", first=D(2025, 11, 2), cat="Subscriptions", method="Credit card", status="Active"),
                 dict(name="Meal kit", cost=59.94, freq="Weekly", first=D(2026, 2, 2), cat="Groceries", method="Credit card", status="Cancelled")]
    d["goals"] = [dict(name="Emergency fund (3 months)", cat="Emergency fund", target=15000, start=1800, date=D(2027, 12, 31)),
                  dict(name="Summer vacation 2027", cat="Vacation", target=3500, start=0, date=D(2027, 5, 31)),
                  dict(name="Holiday gifts", cat="Holidays & gifts", target=600, start=0, date=D(2026, 12, 15))]
    d["debts"] = [dict(name="Visa card", cat="Credit card", start=4200, apr=0.2449, min=95, extra=300, day=21),
                  dict(name="Car loan", cat="Car loan", start=14800, apr=0.0689, min=385, extra=0, day=15),
                  dict(name="Student loan", cat="Student loan", start=18500, apr=0.0505, min=220, extra=0, day=28)]
    for b in d["bills"]:
        b.setdefault("payfrom", "Auto (last paycheck before due date)")
    # the paycheck that pays the rent gets a lighter plan (as a real paycheck budget would)
    pays = [D(2026, 1, 2) + dt.timedelta(days=14 * k) for k in range(27)]
    rent_pc = {max(1, sum(1 for p in pays if p <= D(2026, mo, 1))) for mo in range(1, 13)}
    d["plan_overrides"] = {n: ((600, 450, 0) if n in rent_pc else (600, 450, 625)) for n in range(1, 27)}
    tx = []

    def add(date, desc, typ, amount, cat="", method="Checking account", linked="", notes=""):
        tx.append(dict(date=date, desc=desc, type=typ, cat=cat, amount=round(amount, 2), method=method, linked=linked, notes=notes))

    today = D(2026, 12, 9)
    pay = D(2026, 1, 2)
    while pay <= today:
        add(pay, "Paycheck", "Income", 2150 if pay < D(2026, 7, 1) else 2236, "Paycheck (take-home)",
            notes="3% raise from July" if pay == D(2026, 7, 10) else "")
        add(pay, "Partner's paycheck", "Income", 1050, "Partner's paycheck (take-home)")
        add(pay, "Transfer to savings", "Savings", 350, linked="Emergency fund (3 months)", method="Checking account")
        add(pay + dt.timedelta(days=1), "Transfer to vacation fund", "Savings", 100, linked="Summer vacation 2027")
        pay += dt.timedelta(days=14)
    m = D(2026, 1, 1)
    while m <= today:
        y, mo = m.year, m.month
        # side job
        if mo not in (7, 8):
            add(D(y, mo, 27) if D(y, mo, 27) <= today else today, "Tutoring payments", "Income", rnd.choice([280, 320, 350, 410, 440]),
                "Side job (weekend tutoring)", method="Payment app")
        # bills
        for b in d["bills"]:
            k = {"Monthly": 1, "Quarterly": 3, "Annually": 12}[b["recur"]]
            diff = (y - b["first"].year) * 12 + mo - b["first"].month
            if diff < 0 or diff % k:
                continue
            import calendar
            due = D(y, mo, min(b["first"].day, calendar.monthrange(y, mo)[1]))
            if b["name"] == "Rent":
                cover = max([p for p in pays if p <= due] or [pays[0]])          # paid from the paycheck that covers it
                paid = max(cover, due - dt.timedelta(days=rnd.choice([1, 2, 3])))
            else:
                cover = max([p for p in pays if p <= due] or [pays[0]])
                paid = max(cover, due - dt.timedelta(days=rnd.choice([0, 1, 2, 4])))
            if paid > today:
                continue
            if (y, mo) == (2026, 12) and b["name"] in ("Car insurance",):
                continue                                  # left unpaid in the demo: shows as overdue
            amt = b["amount"]
            if b["name"] == "Electric":
                amt = round(b["amount"] * (1.35 if mo in (7, 8) else 1.15 if mo in (1, 2, 12) else 0.92) + rnd.uniform(-8, 8), 2)
            add(paid, b["name"], "Bill", amt, method=b["method"], linked=b["name"])
        # subscriptions
        for s in d["subs"][:4]:
            if s["freq"] == "Annually" and mo != 11:
                continue
            day = s["first"].day
            date = D(y, mo, min(day, 28))
            if date <= today and date >= s["first"]:
                add(date, s["name"], "Subscription", s["cost"], method=s["method"], linked=s["name"])
        # debts
        for db in d["debts"]:
            date = D(y, mo, min(db["day"], 28))
            if date <= today:
                add(date, f'{db["name"]} payment', "Debt payment", db["min"] + db["extra"], method="Checking account", linked=db["name"])
        # variable spending
        days = [D(y, mo, x) for x in range(1, 29) if D(y, mo, x) <= today]
        for dd in days[::4]:
            add(dd, rnd.choice(["Kroger", "Aldi", "Costco", "Walmart groceries"]), "Expense", rnd.uniform(85, 165), "Groceries", "Debit card")
        for dd in days[2::6]:
            add(dd, rnd.choice(["Shell", "Chevron", "QuikTrip"]), "Expense", rnd.uniform(38, 58), "Transportation", "Credit card")
        for dd in days[5::9]:
            add(dd, rnd.choice(["Chipotle", "Pizza night", "Coffee shop", "Thai takeout"]), "Expense", rnd.uniform(14, 48), "Dining out", "Credit card")
        for dd in days[7::13]:
            add(dd, rnd.choice(["Target", "Home Depot", "Amazon"]), "Expense", rnd.uniform(18, 70), "Household", "Credit card")
        if days and mo % 2 == 0:
            add(days[min(10, len(days) - 1)], "Pharmacy", "Expense", rnd.uniform(12, 45), "Health & medical", "Debit card")
        if days and mo in (3, 6, 9, 12):
            add(days[min(12, len(days) - 1)], "Haircut", "Expense", 38, "Personal care", "Cash")
        if days and mo in (5, 11):
            add(days[min(14, len(days) - 1)], "Vet visit", "Expense", rnd.uniform(60, 140), "Pets", "Credit card")
        if days:
            add(days[min(15, len(days) - 1)], rnd.choice(["Movies", "Concert tickets", "Bowling"]), "Expense", rnd.uniform(25, 70), "Entertainment", "Credit card")
        if mo == 12 and days:
            add(days[-1], "Holiday gifts", "Expense", 180, "Gifts & donations", "Credit card")
            add(D(2026, 12, 1), "Transfer to gift fund", "Savings", 0.01, linked="Holiday gifts")
        m = D(y + (mo == 12), mo % 12 + 1, 1)
    tx = [t for t in tx if t["amount"] > 0.01]
    add(D(2026, 8, 14), "Car repair (paid from emergency fund)", "Expense", 640, "Transportation", "Debit card")
    add(D(2026, 8, 14), "Moved money from emergency fund", "Savings withdrawal", 640, linked="Emergency fund (3 months)")
    for mo in range(9, 13):
        date = D(2026, mo, 3)
        if date <= today:
            add(date, "Transfer to gift fund", "Savings", 100, linked="Holiday gifts")
    tx.sort(key=lambda t: t["date"])
    d["tx"] = tx
    return d
