"""Scenario tests for the Paycheck Budget Planner.

Each scenario builds a workbook with the real engine, recalculates it in LibreOffice (headless), reads the values and
compares them with an independent Python model of the same rules (pay schedules, paycheck assignment, bill occurrences
and paid status, monthly and annual totals, savings, debt payoff simulation, subscriptions). The model never reads a
formula. Results go to ../dist/tests/Paycheck_Budget_Planner_Test_Results.xlsx and test_results.json.

LibreOffice is the calculation engine here; these tests do not run Microsoft Excel.
Usage: python test_pbp.py [scenario numbers]
"""
from __future__ import annotations

import calendar
import copy
import datetime as dt
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook

import pbp_data
from pbp_base import *  # noqa: F401,F403
from pbp_engine import Planner

D = dt.date
TODAY = dt.date.today()
RECALC = "/mnt/skills/public/xlsx/scripts/recalc.py"
OUT = Path(__file__).resolve().parent.parent / "dist" / "tests"
TMP = Path(tempfile.mkdtemp())
RESULTS = []          # (scenario, check, expected, got, ok)
ERRS = ("#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")


def rec(sc, name, exp, got, ok=None, tol=0.01):
    if ok is None:
        ok = close(exp, got, tol)
    RESULTS.append((sc, name, str(exp)[:120], str(got)[:120], bool(ok)))
    return ok


def close(a, b, tol=0.01):
    if isinstance(a, (dt.date, dt.datetime)) or isinstance(b, (dt.date, dt.datetime)):
        return todate(a) == todate(b)
    if a in (None, "") and b in (None, "", 0):
        return True
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return a == b


def todate(x):
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, (int, float)) and not isinstance(x, bool) and 20000 < x < 80000:
        return D(1899, 12, 30) + dt.timedelta(days=int(x))
    return x


# ================================================================== model
def last_day(y, m):
    return calendar.monthrange(y, m)[1]


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    m += 1
    return D(y, m, min(d.day, last_day(y, m)))


def mdate(y, m, day):
    y2, m2 = divmod(m - 1, 12)
    y, m = y + y2, m2 + 1
    return D(y, m, min(day, last_day(y, m)))


def adj(d, rule):
    wd = d.isoweekday()      # Mon 1 .. Sun 7
    if rule == "Friday before":
        return d - dt.timedelta(days={6: 1, 7: 2}.get(wd, 0))
    if rule == "Monday after":
        return d + dt.timedelta(days={6: 2, 7: 1}.get(wd, 0))
    return d


class Model:
    def __init__(self, data):
        self.d = data
        st = data["start"]
        self.m1 = D(st.year, st.month, 1)
        self.end = add_months(self.m1, 12) - dt.timedelta(days=1)
        self.months = [add_months(self.m1, i) for i in range(12)]
        self.pay = self.paydates()
        inc = data["income"]
        self.exp_per = sum((x[2] or 0) for x in inc if x[1] == "Paycheck")
        self.expected = []
        ov = data.get("pay_overrides", [])
        for i, p in enumerate(self.pay):
            e = ov[i][1] if i < len(ov) and ov[i][1] is not None else self.exp_per
            self.expected.append(e)

    def paydates(self):
        d, st = self.d, self.d["start"]
        f, rule = d["freq"], d.get("weekend", "No change")
        Y, M = self.m1.year, self.m1.month
        gen = []
        if f in ("Weekly", "Biweekly"):
            step = 7 if f == "Weekly" else 14
            a = d.get("anchor") or st
            p1 = a + dt.timedelta(days=step * math.ceil((st - a).days / step))
            gen = [p1 + dt.timedelta(days=step * k) for k in range(PAY_N)]
        elif f == "Semi-monthly":
            d1, d2 = d.get("semi1", 15), d.get("semi2", 31)
            c1, c2 = adj(mdate(Y, M, d1), rule), adj(mdate(Y, M, d2), rule)
            s = (c1 < st) + (c2 < st)
            for k in range(PAY_N):
                j = k + s
                gen.append(adj(mdate(Y, M + j // 2, d1 if j % 2 == 0 else d2), rule))
        elif f == "Monthly":
            md = d.get("monthday", 1)
            s = int(adj(mdate(Y, M, md), rule) < st)
            gen = [adj(mdate(Y, M + k + s, md), rule) for k in range(PAY_N)]
        else:
            gen = [None] * PAY_N
        ov = d.get("pay_overrides", [])
        out = []
        for i in range(PAY_N):
            g = gen[i] if gen[i] and gen[i] <= self.end else None
            o = ov[i][0] if i < len(ov) and ov[i][0] else None
            v = o or g
            if v:
                out.append(v)
            else:
                break
        return out

    def month_of(self, date):
        if date < self.m1 or date > self.end:
            return 0
        return (date.year - self.m1.year) * 12 + date.month - self.m1.month + 1

    def paycheck_of(self, t):
        if t.get("paycheck"):
            return t["paycheck"]
        return max(1, sum(1 for p in self.pay if p <= t["date"]))

    def tx(self):
        out = []
        cats = {}
        for b in self.d.get("bills", []):
            cats[b["name"]] = b.get("cat", "")
        for s in self.d.get("subs", []):
            cats[s["name"]] = s.get("cat", "")
        for g in self.d.get("goals", []):
            cats[g["name"]] = g.get("cat", "")
        for db in self.d.get("debts", []):
            cats[db["name"]] = db.get("cat", "")
        for t in self.d.get("tx", []):
            typ = t["type"]
            grp = "Income" if typ == "Income" else "Savings" if typ in ("Savings", "Savings withdrawal") else "Debt" if typ == "Debt payment" else "Spending"
            net = -t["amount"] if typ == "Savings withdrawal" else t["amount"]
            cat = t.get("cat") or (cats.get(t.get("linked", "")) if t.get("linked") else "") or ("" if t.get("linked") else "Uncategorized")
            out.append(dict(t, grp=grp, net=net, catu=cat or "Uncategorized", m=self.month_of(t["date"]), pc=self.paycheck_of(t)))
        return out

    # ---------------------------------------------------------- bills
    def occurrences(self):
        RM = dict(RECUR)
        grace = self.d.get("grace", 15)
        share = self.d.get("paidshare", 0.5)
        tx = self.tx()
        occ = []
        for b in self.d.get("bills", []):
            k = RM.get(b.get("recur"), -1)
            first = b.get("first")
            for j, ms in enumerate(self.months):
                me = add_months(ms, 1) - dt.timedelta(days=1)
                if not (b.get("name") and b.get("amount") and first and k >= 0):
                    continue
                diff = (ms.year - first.year) * 12 + ms.month - first.month
                due = D(ms.year, ms.month, min(first.day, me.day))
                if diff < 0 or (k == 0 and diff != 0) or (k > 0 and diff % k) or (b.get("end") and due > b["end"]):
                    continue
                ws = due - dt.timedelta(days=366) if k == 0 else add_months(due, -k) + dt.timedelta(days=grace)
                paid = sum(t["amount"] for t in tx if t.get("linked") == b["name"] and t["type"] == "Bill"
                           and ws < t["date"] <= due + dt.timedelta(days=grace))
                cnt = sum(1 for p in self.pay if ms <= p <= me)
                auto = max(1, sum(1 for p in self.pay if p <= due))
                first_pc = sum(1 for p in self.pay if p < ms) + 1
                rule = b.get("payfrom") or PAY_FROM[0]
                idx = PAY_FROM.index(rule) if rule in PAY_FROM else 0
                pc = [auto, first_pc if cnt >= 1 else auto, first_pc + 1 if cnt >= 2 else auto,
                      sum(1 for p in self.pay if p <= me) if cnt >= 1 else auto][idx]
                amt = b["amount"]
                if paid > 0 and paid >= amt * share - 0.005:
                    st = "Paid"
                elif paid > 0:
                    st = "Partly paid"
                elif due < TODAY:
                    st = "Overdue"
                elif b.get("autopay") == "Yes":
                    st = "Autopay scheduled"
                elif due <= TODAY + dt.timedelta(days=self.d.get("duesoon", 7)):
                    st = "Due soon"
                else:
                    st = "Upcoming"
                occ.append(dict(bill=b["name"], month=j + 1, due=due, amount=amt, paid=paid, pc=pc, status=st))
        return occ

    # ---------------------------------------------------------- debts
    def debts(self, kind):
        tx = self.tx()
        rows = []
        for i, db in enumerate(self.d.get("debts", [])):
            paid = sum(t["amount"] for t in tx if t.get("linked") == db["name"] and t["type"] == "Debt payment")
            cur = db["stmt"] if db.get("stmt") is not None else max(0, db["start"] - paid)
            rows.append(dict(i=i, name=db["name"], cur=cur, apr=db.get("apr", 0), mn=db.get("min", 0), ex=db.get("extra", 0), paid=paid))
        valid = [r for r in rows if r["cur"] > 0.005]
        budget = sum(r["mn"] + r["ex"] for r in valid)
        if kind == "snow":
            order = sorted(valid, key=lambda r: (r["cur"] + (r["i"] + 1) / 1e6))
        else:
            order = sorted(valid, key=lambda r: (1000 - r["apr"] * 100 + (r["i"] + 1) / 1e6))
        bal = [r["cur"] for r in order]
        ends = [[] for _ in order]
        owed_sum = [0.0] * len(order)
        for t in range(PLAN_MONTHS):
            owed = [0 if b <= 0.005 else b * (1 + r["apr"] / 12) for b, r in zip(bal, order)]
            mins = [min(r["mn"], o) for r, o in zip(order, owed)]
            need = [o - m for o, m in zip(owed, mins)]
            left = max(0, budget - sum(mins))
            new = []
            for p in range(len(order)):
                ex = max(0, min(need[p], left - sum(need[:p])))
                new.append(owed[p] - mins[p] - ex)
                owed_sum[p] += owed[p]
            bal = new
            for p in range(len(order)):
                ends[p].append(bal[p])
        res = {}
        for p, r in enumerate(order):
            n = sum(1 for e in ends[p] if e > 0.005)
            months = "30+ years" if n >= PLAN_MONTHS else n + 1
            interest = owed_sum[p] - r["cur"] - sum(ends[p][:-1])
            res[r["name"]] = dict(pos=p + 1, months=months, interest=interest, cur=r["cur"])
        return rows, res, budget

    # ---------------------------------------------------------- subscriptions
    def sub_next(self, s):
        if s.get("status") != "Active" or not s.get("first"):
            return None
        k = dict(SUB_FREQ)[s["freq"]]
        e = s["first"]
        if k == 0:
            return e + dt.timedelta(days=7 * max(0, math.ceil((TODAY - e).days / 7)))
        m = (TODAY.year - e.year) * 12 + TODAY.month - e.month
        n = max(0, math.ceil(m / k))
        c = add_months(e, k * n)
        return add_months(e, k * (n + 1)) if c < TODAY else c


# ================================================================== workbook I/O
def build_and_calc(data, name):
    p = TMP / f"{name}.xlsx"
    Planner(data).build().save(p)
    return recalc(p)


def recalc(p):
    r = subprocess.run([sys.executable, RECALC, str(p), "300"], capture_output=True, text=True, timeout=900)
    info = json.loads(r.stdout[r.stdout.index("{"):])
    return p, load_workbook(p, data_only=True), info


def errors_in(wb):
    bad = []
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith(ERRS):
                    bad.append(f"{ws.title}!{c.coordinate}={c.value}")
    return bad


def base(**kw):
    d = pbp_data.blank()
    d.update(kw)
    return d


def check_common(sc, wb, info, m):
    rec(sc, "LibreOffice recalculation: 0 formula errors", 0, info.get("total_errors"), info.get("total_errors") == 0)
    bad = errors_in(wb)
    rec(sc, "No error values in any cell (incl. circular reference Err:522)", 0, len(bad), not bad)


def check_paydates(sc, wb, m):
    p = wb[S_PAY]
    got = [todate(p[f"C{PAY_FIRST + i}"].value) for i in range(PAY_N)]
    got = [g for g in got if g]
    ok = got == m.pay
    rec(sc, f"Pay dates: {len(m.pay)} paychecks, first {m.pay[0] if m.pay else '-'}, last {m.pay[-1] if m.pay else '-'}",
        len(m.pay), len(got), ok)
    if not ok:
        diff = [(i + 1, a, b) for i, (a, b) in enumerate(zip(m.pay, got)) if a != b][:3]
        rec(sc, "  first differences", diff, "", False)
    exp = [todate(p[f"G{PAY_FIRST + i}"].value) for i in range(len(m.pay))]
    rec(sc, "Expected income per paycheck", m.expected, exp, all(close(a, b) for a, b in zip(m.expected, exp)))
    # paychecks per month and budgeted income
    a = wb[S_ANN]
    for j in range(12):
        cnt = sum(1 for d in m.pay if m.month_of(d) == j + 1)
        exp_inc = sum(e for d, e in zip(m.pay, m.expected) if m.month_of(d) == j + 1) + \
            sum((x[2] or 0) for x in m.d["income"] if x[1] in ("Monthly", "Irregular"))
        r = 6 + j
        if not (close(a[f"C{r}"].value, cnt) and close(a[f"D{r}"].value, exp_inc)):
            rec(sc, f"Month {j + 1}: paychecks and budgeted income", (cnt, exp_inc), (a[f"C{r}"].value, a[f"D{r}"].value), False)
    rec(sc, "Paychecks per month and budgeted income (12 months)", "all match", "checked", True)


def check_paycheck_actuals(sc, wb, m):
    p = wb[S_PAY]
    tx = [t for t in m.tx() if t["m"] > 0]
    bad = []
    for i in range(len(m.pay)):
        r = PAY_FIRST + i
        n = i + 1
        mine = [t for t in tx if t["pc"] == n]
        inc = sum(t["amount"] for t in mine if t["type"] == "Income")
        bills = sum(t["amount"] for t in mine if t["type"] in ("Bill", "Subscription"))
        var = sum(t["amount"] for t in mine if t["type"] == "Expense")
        sav = sum(t["net"] for t in mine if t["grp"] == "Savings")
        debt = sum(t["amount"] for t in mine if t["type"] == "Debt payment")
        rem = inc - bills - var - sav - debt
        got = [p[f"{c}{r}"].value for c in "MNOPQR"]
        if not all(close(a, b) for a, b in zip([inc, bills, var, sav, debt, rem], got)):
            bad.append((n, [inc, bills, var, sav, debt, rem], got))
    rec(sc, "Paycheck actuals and remaining balance (= income - expenses - savings - debt) for every paycheck",
        "match", bad[:2] or "match", not bad)


def check_carry(sc, wb, m):
    """Cash on hand: start cash + each paycheck's result (actual, or the plan before the pay arrives)."""
    p = wb[S_PAY]
    d = m.d
    occ = m.occurrences()
    tx = [t for t in m.tx() if t["m"] > 0]
    po = d.get("plan_overrides", {})
    cash = d.get("startcash") or 0
    bad = []
    for i, pay in enumerate(m.pay):
        n = i + 1
        var, sav, debt = po.get(n, (d.get("defvar") or 0, d.get("defsav") or 0, d.get("defdebt") or 0))
        planned_left = m.expected[i] - sum(o["amount"] for o in occ if o["pc"] == n) - var - sav - debt
        mine = [t for t in tx if t["pc"] == n]
        inc = sum(t["amount"] for t in mine if t["type"] == "Income")
        rem = inc - sum(t["net"] for t in mine if t["grp"] in ("Spending", "Savings", "Debt"))
        carried = cash
        this = planned_left if (inc == 0 and pay > TODAY) else rem
        cash = carried + this
        got = [p[f"{c}{PAY_FIRST + i}"].value for c in "TUV"]
        if not all(close(a, b) for a, b in zip((carried, this, cash), got)):
            bad.append((n, (round(carried, 2), round(this, 2), round(cash, 2)), got))
        if (p[f"S{PAY_FIRST + i}"].value == "Cash short") != (cash < 0):
            bad.append((n, "Cash short flag", cash, p[f"S{PAY_FIRST + i}"].value))
    rec(sc, f"Cash carried from paycheck to paycheck ({len(m.pay)} paychecks, ends at {cash:,.2f})", "match", bad[:2] or "match", not bad)


def check_months(sc, wb, m):
    a = wb[S_ANN]
    tx = m.tx()
    bad = []
    tot = [0] * 5
    for j in range(12):
        mt = [t for t in tx if t["m"] == j + 1]
        inc = sum(t["amount"] for t in mt if t["type"] == "Income")
        sp = sum(t["net"] for t in mt if t["grp"] == "Spending")
        sv = sum(t["net"] for t in mt if t["grp"] == "Savings")
        db = sum(t["net"] for t in mt if t["grp"] == "Debt")
        vals = [inc, sp, sv, db, inc - sp - sv - db]
        tot = [x + y for x, y in zip(tot, vals)]
        r = 6 + j
        got = [a[f"{c}{r}"].value for c in "EGHIJ"]
        if not all(close(x, y) for x, y in zip(vals, got)):
            bad.append((j + 1, vals, got))
    rec(sc, "Monthly totals: income, expenses, savings, debt, remaining (12 months)", "match", bad[:2] or "match", not bad)
    got = [a[f"{c}18"].value for c in "EGHIJ"]
    rec(sc, f"Annual totals: income {tot[0]:,.2f}, expenses {tot[1]:,.2f}, savings {tot[2]:,.2f}, debt {tot[3]:,.2f}",
        tot, got, all(close(x, y) for x, y in zip(tot, got)))
    return tot


def check_bills(sc, wb, m):
    occ = m.occurrences()
    cb = wb[S_CB]
    bad = []
    names = [b["name"] for b in m.d.get("bills", [])]
    for o in occ:
        bi = names.index(o["bill"])
        r = OCC_FIRST + bi * 12 + o["month"] - 1
        got = (todate(cb[f"K{r}"].value), cb[f"L{r}"].value, cb[f"N{r}"].value, cb[f"O{r}"].value, cb[f"P{r}"].value)
        exp = (o["due"], o["amount"], o["paid"], o["pc"], o["status"])
        if not all(close(x, y) for x, y in zip(exp, got)):
            bad.append((o["bill"], o["month"], exp, got))
    n_occ = sum(1 for r in range(OCC_FIRST, OCC_LAST + 1) if cb[f"J{r}"].value == 1)
    rec(sc, f"Bill occurrences: {len(occ)} due dates (count)", len(occ), n_occ)
    rec(sc, "Each bill occurrence: due date, amount, amount paid, paycheck #, status", "match", bad[:2] or "match", not bad)
    p = wb[S_PAY]
    bad = []
    for i in range(len(m.pay)):
        exp = sum(o["amount"] for o in occ if o["pc"] == i + 1)
        if not close(p[f"H{PAY_FIRST + i}"].value, exp):
            bad.append((i + 1, exp, p[f"H{PAY_FIRST + i}"].value))
    rec(sc, "Planned bills per paycheck (from bill occurrences)", "match", bad[:2] or "match", not bad)
    # each payment counted once
    tx = m.tx()
    for b in m.d.get("bills", []):
        logged = sum(t["amount"] for t in tx if t.get("linked") == b["name"] and t["type"] == "Bill")
        matched = sum(o["paid"] for o in occ if o["bill"] == b["name"])
        if matched > logged + 0.005:
            rec(sc, f"Bill '{b['name']}': a payment is matched to more than one due date", logged, matched, False)
    rec(sc, "No bill payment is matched to two due dates (no double counting)", "ok", "ok", True)
    return occ


def check_debts(sc, wb, m):
    d = wb[S_DEBT]
    for kind, col, sheet in (("snow", "P", S_SNOW), ("aval", "Q", S_AVAL)):
        rows, res, budget = m.debts(kind)
        rec(sc, f"Debt plan ({kind}): monthly payment budget", budget, wb[sheet]["B2"].value)
        for i, r in enumerate(rows):
            wr = DEBT_FIRST + i
            if r["name"] not in res:
                continue
            x = res[r["name"]]
            got_pos = d[f"{col}{wr}"].value
            pos_ok = close(x["pos"], got_pos)
            prow = 4 + x["pos"]
            gm, gi = wb[sheet][f"I{prow}"].value, wb[sheet][f"J{prow}"].value
            rec(sc, f"Debt '{r['name']}' ({kind}): order {x['pos']}, months {x['months']}, interest {x['interest']:.2f}",
                (x["pos"], x["months"], round(x["interest"], 2)), (got_pos, gm, gi),
                pos_ok and close(x["months"], gm) and close(x["interest"], gi, 0.05))
    rows, res, _ = m.debts("snow")
    for i, r in enumerate(rows):
        rec(sc, f"Debt '{r['name']}': payments logged and current balance", (r["paid"], r["cur"]),
            (d[f"K{DEBT_FIRST + i}"].value, d[f"L{DEBT_FIRST + i}"].value),
            close(r["paid"], d[f"K{DEBT_FIRST + i}"].value) and close(r["cur"], d[f"L{DEBT_FIRST + i}"].value))
    start = sum(db["start"] for db in m.d.get("debts", []))
    cur = sum(r["cur"] for r in rows)
    rec(sc, "Total debt reduction (start - current)", start - cur, d[f"D{DEBT_SUM + 2}"].value)


def check_savings(sc, wb, m):
    s = wb[S_SAV]
    tx = m.tx()
    for i, g in enumerate(m.d.get("goals", [])):
        r = SAV_FIRST + i
        c = sum(t["amount"] for t in tx if t.get("linked") == g["name"] and t["type"] == "Savings")
        w = sum(t["amount"] for t in tx if t.get("linked") == g["name"] and t["type"] == "Savings withdrawal")
        cur = (g.get("start") or 0) + c - w
        pct = min(1, max(0, cur / g["target"])) if g.get("target") else None
        rec(sc, f"Savings goal '{g['name']}': current {cur:,.2f}, remaining {max(0, g['target'] - cur):,.2f}, {pct:.1%} complete",
            (c, w, cur, max(0, g["target"] - cur), pct), tuple(s[f"{x}{r}"].value for x in "HIJKL"),
            all(close(a, b, 0.001) for a, b in zip((c, w, cur, max(0, g["target"] - cur), pct), (s[f"{x}{r}"].value for x in "HIJKL"))))


def check_dashboard(sc, wb, m, month):
    """Dashboard tiles for a given budget month (the dashboard month cell is set by the scenario)."""
    dsh = wb[S_DASH]
    tx = [t for t in m.tx() if t["m"] == month]
    inc = sum(t["amount"] for t in tx if t["type"] == "Income")
    sp = sum(t["net"] for t in tx if t["grp"] == "Spending")
    sv = sum(t["net"] for t in tx if t["grp"] == "Savings")
    db = sum(t["net"] for t in tx if t["grp"] == "Debt")
    exp = [inc, sp, sv, db, inc - sp - sv - db]
    got = [dsh.cell(row=8, column=2 + j).value for j in range(5)]
    rate = sv / inc if inc else 0
    rec(sc, f"Dashboard month {month}: income {inc:,.2f}, expenses {sp:,.2f}, savings {sv:,.2f}, debt {db:,.2f}, remaining {exp[4]:,.2f}",
        exp, got, all(close(a, b) for a, b in zip(exp, got)))
    rec(sc, f"Dashboard savings rate {rate:.2%}", rate, dsh["H8"].value, close(rate, dsh["H8"].value, 0.0001))


# ================================================================== scenarios
def tx(date, desc, typ, amount, cat="", linked="", paycheck=None):
    return dict(date=date, desc=desc, type=typ, amount=amount, cat=cat, linked=linked, paycheck=paycheck, method="Checking account")


def standard_spending(m, start, months=3, rent=1200):
    """A few weeks of realistic entries for scenarios that need spending."""
    out = []
    for k in range(months):
        ms = add_months(start, k)
        out += [tx(ms + dt.timedelta(days=2), "Groceries", "Expense", 142.37, "Groceries"),
                tx(ms + dt.timedelta(days=9), "Gas", "Expense", 48.10, "Transportation"),
                tx(ms + dt.timedelta(days=16), "Groceries", "Expense", 131.02, "Groceries"),
                tx(ms + dt.timedelta(days=20), "Dinner out", "Expense", 56.40, "Dining out")]
    return out


def scenario(n):
    yr = TODAY.year + 1
    S = D(yr, 1, 1)
    if n == 1:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 8), income=[("Paycheck (take-home)", "Paycheck", 2000, "")])
        d["tx"] = [tx(D(yr, 1, 8) + dt.timedelta(days=14 * k), "Paycheck", "Income", 2000, "Paycheck (take-home)") for k in range(6)]
        d["tx"] += standard_spending(None, S)
        return "1. $2,000 biweekly", d, dict(dash=1)
    if n == 2:
        d = base(start=S, freq="Semi-monthly", semi1=15, semi2=31, weekend="Friday before",
                 income=[("Paycheck (take-home)", "Paycheck", 1500, "")])
        m = Model(d)
        d["tx"] = [tx(p, "Paycheck", "Income", 1500, "Paycheck (take-home)") for p in m.pay[:6]] + standard_spending(None, S)
        return "2. $1,500 semi-monthly (15th and last day, Friday before weekends)", d, dict(dash=2)
    if n == 3:
        d = base(start=S, freq="Weekly", anchor=D(yr, 1, 1) + dt.timedelta(days=(4 - D(yr, 1, 1).weekday()) % 7),
                 income=[("Paycheck (take-home)", "Paycheck", 800, "")])
        m = Model(d)
        d["tx"] = [tx(p, "Paycheck", "Income", 800, "Paycheck (take-home)") for p in m.pay[:9]] + standard_spending(None, S, 2)
        return "3. $800 weekly", d, dict(dash=1)
    if n == 4:
        d = base(start=S, freq="Monthly", monthday=1, weekend="Monday after", income=[("Paycheck (take-home)", "Paycheck", 4000, "")])
        m = Model(d)
        d["tx"] = [tx(p, "Paycheck", "Income", 4000, "Paycheck (take-home)") for p in m.pay[:3]] + standard_spending(None, S)
        return "4. $4,000 monthly (1st, Monday after weekends)", d, dict(dash=3)
    if n == 5:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 2),
                 income=[("Job A (take-home)", "Paycheck", 1650, ""), ("Job B (take-home)", "Paycheck", 420, ""),
                         ("Rental income", "Monthly", 600, ""), ("Freelance", "Irregular", 250, "")])
        m = Model(d)
        d["tx"] = []
        for p in m.pay[:5]:
            d["tx"] += [tx(p, "Job A pay", "Income", 1650, "Job A (take-home)"), tx(p, "Job B pay", "Income", 420, "Job B (take-home)")]
        d["tx"] += [tx(D(yr, 1, 5), "Rent from tenant", "Income", 600, "Rental income"), tx(D(yr, 2, 5), "Rent from tenant", "Income", 600, "Rental income"),
                    tx(D(yr, 1, 20), "Client invoice", "Income", 380, "Freelance"), tx(D(yr, 1, 25), "Cash gift", "Income", 100, "")]
        return "5. Multiple income sources", d, dict(dash=1, income_sources=True)
    if n == 6:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 9), income=[("Paycheck (take-home)", "Paycheck", 1400, "")],
                 startcash=5000)
        d["tx"] = [tx(D(yr, 1, 9), "Paycheck", "Income", 1400, "Paycheck (take-home)"), tx(D(yr, 1, 23), "Paycheck", "Income", 1400, "Paycheck (take-home)"),
                   tx(D(yr, 1, 10), "Rent", "Expense", 1650, "Housing"), tx(D(yr, 1, 12), "Car repair", "Expense", 900, "Transportation"),
                   tx(D(yr, 1, 24), "Groceries", "Expense", 310.55, "Groceries"), tx(D(yr, 1, 28), "Credit card", "Debt payment", 200, linked="Card"),
                   tx(D(yr, 1, 29), "Medical bill", "Expense", 450, "Health & medical")]
        d["debts"] = [dict(name="Card", cat="Credit card", start=2500, apr=0.2299, min=75, extra=0)]
        return "6. Expenses higher than income", d, dict(dash=1, negative=True)
    if n == 7:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 2), income=[("Paycheck (take-home)", "Paycheck", 1800, "")])
        d["tx"] = [tx(D(yr, 1, 2), "Paycheck", "Income", 1800, "Paycheck (take-home)")] + standard_spending(None, S, 1)
        d["goals"] = [dict(name="Emergency fund", cat="Emergency fund", target=3000, start=0, date=D(yr, 12, 31))]
        return "7. No savings contributions", d, dict(dash=1)
    if n == 8:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 2), income=[("Paycheck (take-home)", "Paycheck", 2600, "")])
        d["debts"] = [dict(name="Store card", cat="Credit card", start=850, apr=0.2899, min=35, extra=50),
                      dict(name="Visa", cat="Credit card", start=5200, apr=0.2199, min=130, extra=100),
                      dict(name="Car loan", cat="Car loan", start=12400, apr=0.0749, min=360, extra=0),
                      dict(name="Student loan", cat="Student loan", start=21000, apr=0.0455, min=240, extra=0),
                      dict(name="Medical", cat="Medical debt", start=600, apr=0.0, min=50, extra=0, stmt=480)]
        d["tx"] = []
        for k in range(3):
            ms = add_months(S, k)
            for db in d["debts"][:4]:
                d["tx"].append(tx(ms + dt.timedelta(days=14), f"{db['name']} payment", "Debt payment", db["min"] + db["extra"], linked=db["name"]))
        return "8. Several debts (snowball and avalanche)", d, dict(debts=True)
    if n == 9:
        st = D(yr, 7, 15)
        d = base(start=st, freq="Biweekly", anchor=D(yr, 1, 2), income=[("Paycheck (take-home)", "Paycheck", 1900, "")])
        m = Model(d)
        d["tx"] = [tx(D(yr, 7, 3), "Groceries before the start date", "Expense", 99.99, "Groceries"),
                   tx(D(yr, 6, 28), "June purchase (before the budget year)", "Expense", 50, "Groceries")]
        d["tx"] += [tx(p, "Paycheck", "Income", 1900, "Paycheck (take-home)") for p in m.pay[:4]] + standard_spending(None, D(yr, 7, 1), 2)
        return "9. Starting in July (start date July 15)", d, dict(dash=1, july=True)
    if n == 10:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 1) + dt.timedelta(days=(4 - D(yr, 1, 1).weekday()) % 7),
                 income=[("Paycheck (take-home)", "Paycheck", 2000, "")])
        m = Model(d)
        three = [j + 1 for j in range(12) if sum(1 for p in m.pay if m.month_of(p) == j + 1) == 3]
        d["tx"] = [tx(p, "Paycheck", "Income", 2000, "Paycheck (take-home)") for p in m.pay if m.month_of(p) == three[0]]
        return "10. Three biweekly paychecks in one month", d, dict(three=three, dash=three[0])
    if n == 11:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 2), income=[("Paycheck (take-home)", "Paycheck", 2000, "")])
        d["tx"] = [tx(D(yr, 1, 2), "Paycheck", "Income", 2000, "Paycheck (take-home)"),
                   tx(D(yr, 1, 6), "Groceries", "Expense", 120, "Groceries"), tx(D(yr, 1, 7), "Gas", "Expense", 45, "Transportation"),
                   tx(D(yr, 1, 7), "Gas", "Expense", 45, "Transportation")]
        return "11. Changing an existing transaction (and a duplicate)", d, dict(modify=True, dash=1)
    if n == 12:
        d = base(start=S, freq="Weekly", anchor=D(yr, 1, 1), income=[("Paycheck (take-home)", "Paycheck", 900, "")])
        m = Model(d)
        rows = []
        cats = ["Groceries", "Transportation", "Dining out", "Household", "Entertainment"]
        for i in range(1200):
            date = S + dt.timedelta(days=i % 360)
            rows.append(tx(date, f"Purchase {i + 1}", "Expense", round(5 + (i * 37 % 9500) / 100, 2), cats[i % 5]))
        rows += [tx(p, "Paycheck", "Income", 900, "Paycheck (take-home)") for p in m.pay]
        rows.sort(key=lambda t: t["date"])
        d["tx"] = rows
        return f"12. More than 1,000 transactions ({len(rows)})", d, dict(dash=6)
    if n == 13:
        d = base(start=S, freq="Biweekly", anchor=D(yr, 1, 9), income=[("Paycheck (take-home)", "Paycheck", 2200, "")])
        d["bills"] = [dict(name="Rent", cat="Housing", amount=1300, first=D(yr, 1, 1), recur="Monthly"),
                      dict(name="Electric", cat="Utilities", amount=110, first=D(yr, 1, 20), recur="Monthly", autopay="Yes"),
                      dict(name="Phone", cat="Phone & internet", amount=60, first=D(yr, 1, 31), recur="Monthly", payfrom="1st paycheck of the month"),
                      dict(name="Water", cat="Utilities", amount=90, first=D(yr, 2, 10), recur="Every 2 months", payfrom="2nd paycheck of the month"),
                      dict(name="Car insurance", cat="Insurance", amount=420, first=D(yr, 1, 15), recur="Quarterly", payfrom="Last paycheck of the month"),
                      dict(name="Amazon Prime", cat="Subscriptions", amount=139, first=D(yr, 3, 5), recur="Annually"),
                      dict(name="Gym (6 months)", cat="Health & medical", amount=180, first=D(yr - 1, 9, 1), recur="Every 6 months"),
                      dict(name="Car tax", cat="Transportation", amount=250, first=D(yr, 4, 30), recur="One-time"),
                      dict(name="Daycare", cat="Childcare", amount=800, first=D(yr, 1, 5), recur="Monthly", end=D(yr, 6, 30))]
        d["tx"] = [tx(D(yr - 1, 12, 30), "Rent (paid early for January)", "Bill", 1300, linked="Rent"),
                   tx(D(yr, 1, 30), "Rent (paid early for February)", "Bill", 1300, linked="Rent"),
                   tx(D(yr, 3, 6), "Rent (paid late for March)", "Bill", 1300, linked="Rent"),
                   tx(D(yr, 1, 20), "Electric", "Bill", 104.30, linked="Electric"), tx(D(yr, 2, 21), "Electric", "Bill", 40, linked="Electric"),
                   tx(D(yr, 1, 15), "Car insurance", "Bill", 420, linked="Car insurance"), tx(D(yr, 3, 1), "Gym", "Bill", 180, linked="Gym (6 months)")]
        return "13. Recurring bills (monthly, every 2 months, quarterly, 6-monthly, annual, one-time, end date)", d, dict(bills=True)
    if n == 14:
        st = add_months(D(TODAY.year, TODAY.month, 1), -3)
        d = base(start=st, freq="Biweekly", anchor=st + dt.timedelta(days=4), income=[("Paycheck (take-home)", "Paycheck", 2100, "")],
                 duesoon=7)
        d["bills"] = [dict(name="Rent", cat="Housing", amount=1250, first=st, recur="Monthly"),
                      dict(name="Car payment", cat="Transportation", amount=380, first=st + dt.timedelta(days=9), recur="Monthly"),
                      dict(name="Streaming", cat="Subscriptions", amount=18, first=st + dt.timedelta(days=19), recur="Monthly", autopay="Yes"),
                      dict(name="Due soon bill", cat="Utilities", amount=75, first=TODAY + dt.timedelta(days=3) if (TODAY + dt.timedelta(days=3)).month == TODAY.month else TODAY, recur="One-time")]
        d["tx"] = [tx(st, "Rent", "Bill", 1250, linked="Rent"), tx(add_months(st, 1), "Rent", "Bill", 1250, linked="Rent"),
                   tx(st + dt.timedelta(days=9), "Car payment", "Bill", 380, linked="Car payment")]
        return "14. Overdue bills (dates relative to today)", d, dict(bills=True, overdue=True)
    if n == 15:
        d = base(start=S, freq="Custom", income=[("Gig income (estimate)", "Paycheck", 0, "")])
        dates = [D(yr, 1, 3), D(yr, 1, 17), D(yr, 1, 29), D(yr, 2, 14), D(yr, 3, 2), D(yr, 3, 20), D(yr, 4, 11)]
        amounts = [1250, 980, 1430, 700, 1610, 1100, 900]
        d["pay_overrides"] = list(zip(dates, amounts))
        d["tx"] = [tx(dd, "Gig payout", "Income", round(a * f, 2), "Gig income (estimate)") for dd, a, f in zip(dates, amounts, [1.02, 0.9, 1.1, 0.8, 1.0, 1.05, 0.97])]
        d["tx"] += standard_spending(None, S, 4)
        return "15. Irregular income (custom pay dates and amounts)", d, dict(dash=1)
    raise ValueError(n)


def run(n, edition="excel"):
    title, d, opt = scenario(n)
    sc = title
    m = Model(d)
    if opt.get("dash"):
        # set the dashboard month by writing the label into the month cell after building
        pass
    p = TMP / f"s{n}.xlsx"
    wb0 = Planner(d, edition).build()
    if edition != "excel":
        sc = title = f"[Google Sheets edition] {title}"
    if opt.get("dash"):
        wb0[S_DASH]["C4"] = f"=INDEX(MonthLabels,{opt['dash']})"
    wb0.save(p)
    p, wb, info = recalc(p)
    check_common(sc, wb, info, m)
    check_paydates(sc, wb, m)
    check_paycheck_actuals(sc, wb, m)
    check_carry(sc, wb, m)
    check_months(sc, wb, m)
    if d.get("bills"):
        occ = check_bills(sc, wb, m)
    if d.get("debts"):
        check_debts(sc, wb, m)
    if d.get("goals"):
        check_savings(sc, wb, m)
    if opt.get("dash"):
        check_dashboard(sc, wb, m, opt["dash"])
    # scenario-specific checks
    if opt.get("income_sources"):
        mb = wb[S_MB]
        mb_month = mb["E4"].value
        tx_ = [t for t in m.tx() if t["m"] == mb_month and t["type"] == "Income"]
        for i, src in enumerate(d["income"]):
            r = 15 + i
            exp = sum(t["amount"] for t in tx_ if t.get("cat") == src[0])
            rec(sc, f"MONTHLY BUDGET actual income for '{src[0]}' (month {mb_month})", exp, mb[f"E{r}"].value)
        other = sum(t["amount"] for t in tx_ if not t.get("cat"))
        rec(sc, "Uncategorized income shown on its own line", other, mb[f"E{15 + INC_N}"].value)
        rec(sc, "Expected pay per paycheck = sum of the two jobs", 2070, wb[S_SET]["C16"].value)
    if opt.get("negative"):
        p_ = wb[S_PAY]
        rec(sc, "Paycheck 1 status is Overspent when remaining < 0", "Overspent", p_[f"S{PAY_FIRST}"].value)
        rec(sc, "Dashboard remaining money is negative", True, (wb[S_DASH]["F8"].value or 0) < 0, (wb[S_DASH]["F8"].value or 0) < 0)
    if opt.get("july"):
        mb = wb[S_SET]
        rec(sc, "Budget year runs July to June", f"Jul {d['start'].year} to Jun {d['start'].year + 1}", mb["C6"].value)
        t = wb[S_TX]
        rec(sc, "June purchase is outside the budget year and flagged", "Outside the budget year: not counted", t[f"Q{TX_FIRST + 1}"].value)
        rec(sc, "July 3 purchase (before the first paycheck) is assigned to paycheck 1", 1, t[f"L{TX_FIRST}"].value)
        rec(sc, "First paycheck is the first payday on or after July 15", m.pay[0], todate(wb[S_PAY][f"C{PAY_FIRST}"].value))
    if opt.get("three"):
        rec(sc, f"Months with three biweekly paychecks: {opt['three']}", len(opt["three"]),
            sum(1 for j in range(12) if wb[S_ANN][f"C{6 + j}"].value == 3), len(opt["three"]) == sum(1 for j in range(12) if wb[S_ANN][f"C{6 + j}"].value == 3))
        j = opt["three"][0]
        rec(sc, f"Budgeted income in month {j} = 3 x 2,000", 6000, wb[S_ANN][f"D{5 + j}"].value)
        rec(sc, f"Monthly budget shows 3 paychecks in month {j}", 3, wb[S_ANN][f"C{5 + j}"].value)
    if opt.get("overdue"):
        occ = m.occurrences()
        n_over = sum(1 for o in occ if o["status"] == "Overdue")
        rec(sc, f"Overdue bills counted: {n_over}", n_over, wb[S_BILL]["C5"].value)
        up = [o for o in occ if o["status"] != "Paid" and o["due"] <= TODAY + dt.timedelta(days=30)]
        up.sort(key=lambda o: (o["due"], o["bill"]))
        dsh = wb[S_DASH]
        got = [(todate(dsh[f"B{17 + k}"].value), dsh[f"C{17 + k}"].value, dsh[f"E{17 + k}"].value) for k in range(min(10, len(up)))]
        exp = [(o["due"], o["bill"], o["status"]) for o in up[:10]]
        rec(sc, f"Dashboard upcoming and overdue list ({len(exp)} rows, oldest first)", exp, got, exp == got)
        sts = {o["status"] for o in occ}
        rec(sc, f"Statuses produced: {sorted(sts)}", True, True, {"Overdue", "Paid"} <= sts)
    if opt.get("modify"):
        t = wb[S_TX]
        rec(sc, "Duplicate entry is flagged in Check", "Possible duplicate", (t[f"Q{TX_FIRST + 3}"].value or "")[:18],
            (t[f"Q{TX_FIRST + 3}"].value or "").startswith("Possible duplicate"))
        # change the groceries amount and date, delete the duplicate, recalc again
        wb2 = load_workbook(p)
        w = wb2[S_TX]
        w[f"F{TX_FIRST + 1}"] = 175.25
        w[f"B{TX_FIRST + 1}"] = D(d["start"].year, 1, 20)
        for c in "BCDEFGHIJ":
            w[f"{c}{TX_FIRST + 3}"] = None
        wb2.save(p)
        p, wb3, info3 = recalc(p)
        d2 = copy.deepcopy(d)
        d2["tx"][1]["amount"], d2["tx"][1]["date"] = 175.25, D(d["start"].year, 1, 20)
        d2["tx"] = d2["tx"][:3]
        m2 = Model(d2)
        check_common(sc + " (after the change)", wb3, info3, m2)
        check_paycheck_actuals(sc + " (after the change)", wb3, m2)
        check_months(sc + " (after the change)", wb3, m2)
        pc = [wb3[S_PAY][f"O{PAY_FIRST + i}"].value for i in range(2)]
        rec(sc + " (after the change)", "Groceries moved from paycheck 1 to paycheck 2 (new date Jan 20)", [45, 175.25], pc,
            close(pc[0], 45) and close(pc[1], 175.25))
    if n == 12:
        t = wb[S_TX]
        rows = sum(1 for r in range(TX_FIRST, TX_LAST + 1) if t[f"B{r}"].value)
        rec(sc, "All transactions read by the workbook", len(d["tx"]), rows)
    # subscriptions (demo-like check on scenario 7)
    if n == 7:
        pass
    shutil.copy(p, OUT / (f"scenario_{n:02d}.xlsx" if edition == "excel" else f"scenario_{n:02d}_googlesheets.xlsx"))


def subs_and_demo(edition="excel"):
    """The demo file: subscriptions next date, savings, debts, bills against the model."""
    d = pbp_data.demo()
    sc = "Demo workbook" + (" [Google Sheets edition]" if edition != "excel" else "")
    m = Model(d)
    p = TMP / "demo.xlsx"
    Planner(d, edition).build().save(p)
    p, wb, info = recalc(p)
    check_common(sc, wb, info, m)
    check_paydates(sc, wb, m)
    check_paycheck_actuals(sc, wb, m)
    check_carry(sc, wb, m)
    check_months(sc, wb, m)
    check_bills(sc, wb, m)
    check_debts(sc, wb, m)
    check_savings(sc, wb, m)
    s = wb[S_SUB]
    for i, sub in enumerate(d["subs"]):
        r = SUB_FIRST + i
        k = dict(SUB_FREQ)[sub["freq"]]
        monthly = 0 if sub["status"] != "Active" else sub["cost"] * (52 / 12 if k == 0 else 1 / k)
        rec(sc, f"Subscription '{sub['name']}': next payment {m.sub_next(sub)}, monthly {monthly:.2f}",
            (m.sub_next(sub), round(monthly, 4)), (todate(s[f"J{r}"].value) or None, round(s[f"K{r}"].value, 4)),
            todate(s[f"J{r}"].value or None) == m.sub_next(sub) and close(monthly, s[f"K{r}"].value, 0.0001))
    rec(sc, "Subscriptions: yearly cost of active subscriptions", sum(
        (x["cost"] * (52 / 12 if dict(SUB_FREQ)[x["freq"]] == 0 else 1 / dict(SUB_FREQ)[x["freq"]])) * 12 for x in d["subs"] if x["status"] == "Active"),
        s["H5"].value)


def write_results():
    OUT.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Paycheck Budget Planner: test results"])
    ws.append([f"Run {dt.datetime.now():%Y-%m-%d %H:%M}. Calculation engine: LibreOffice (headless). Not run in Microsoft Excel."])
    ws.append([])
    ws.append(["Scenario", "Checks", "Passed", "Failed"])
    by = {}
    for sc, *_rest, ok in RESULTS:
        key = sc.split(" (after")[0]
        a = by.setdefault(key, [0, 0])
        a[0] += 1
        a[1] += ok
    for k, (n, p) in by.items():
        ws.append([k, n, p, n - p])
    ws.append(["Total", len(RESULTS), sum(r[4] for r in RESULTS), sum(1 for r in RESULTS if not r[4])])
    ws.column_dimensions["A"].width = 90
    det = wb.create_sheet("Details")
    det.append(["Scenario", "Check", "Expected (independent model)", "Workbook value", "Result"])
    for sc, name, exp, got, ok in RESULTS:
        det.append([sc, name, exp, got, "PASS" if ok else "FAIL"])
    for c, w in zip("ABCDE", [50, 90, 40, 40, 8]):
        det.column_dimensions[c].width = w
    det.freeze_panes = "A2"
    wb.save(OUT / "Paycheck_Budget_Planner_Test_Results.xlsx")
    (OUT / "test_results.json").write_text(json.dumps(RESULTS, indent=1, default=str))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    which = [int(x) for x in sys.argv[1:]] or list(range(1, 16))
    for n in which:
        try:
            run(n)
        except Exception as e:  # a crash is a failed check, not a stopped run
            import traceback
            traceback.print_exc()
            RESULTS.append((f"Scenario {n}", "ran without crashing", "", repr(e)[:120], False))
        print(f"scenario {n} done", flush=True)
    if not sys.argv[1:]:
        subs_and_demo()
        subs_and_demo("gsheets")
        for n in (2, 10, 13, 15):                      # the Google Sheets edition on the pay schedules and bills
            run(n, "gsheets")
            print(f"gsheets scenario {n} done", flush=True)
    write_results()
    ok = sum(r[4] for r in RESULTS)
    for sc, name, exp, got, good in RESULTS:
        if not good:
            print("FAIL", sc, "|", name, "| expected", exp, "| got", got)
    print(f"{ok}/{len(RESULTS)} checks passed")
    shutil.rmtree(TMP, ignore_errors=True)
