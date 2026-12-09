"""Seven Etsy listing images (2700 x 2025 PNG) from real screenshots of the demo workbook (pbp_shoot.py).

Photo 1 uses the shop's thumbnail system (productivity-bundle/build/hero_thumb.py); photos 2-7 use the Brass Ledger
listing layout: paper background, brass kicker, green Fraunces headline, brass double rule, logo bottom-left.
Usage: python pbp_listing_images.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "productivity-bundle" / "build"))
import brand as BR  # noqa: E402
import brand_listing as BL  # noqa: E402
import hero_thumb as HT  # noqa: E402
from brand_listing import BRASS, GREEN, H, INK, INK2, M, PAPER, W, WHITE, F, canvas, frame, head, para, points  # noqa: E402

from brandimg import logo_rgba  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ROOT / "dist" / "screens"
OUT = ROOT / "dist" / "listing-images"
POS, NEG = BR.rgb("2E7D4F"), BR.rgb("B3261E")
TINT = BR.rgb("F6EBD3")
_LOGO = None


def shot(name, crop=None):
    im = Image.open(SCREENS / f"{name}.png").convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop(tuple(int(v * s) for v, s in zip(crop, (w, h, w, h))))
    return im


def logo(img):
    global _LOGO
    if _LOGO is None:
        _LOGO = logo_rgba(560)
    img.paste(_LOGO, (M, H - M - _LOGO.height + 30), _LOGO)


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / name, "PNG", optimize=True)
    print("wrote", name)


def hero():
    HT.HEROES["paycheck"] = dict(fam="finance", out=OUT / "01_hero.png", title="Paycheck Budget Planner",
                                 line="Plan every paycheck before it arrives.", badges=["Excel + Google Sheets", "Weekly to monthly pay"],
                                 shots=[(SCREENS / "planner_cash.png", (0.03, 0, 1, 1))])
    OUT.mkdir(parents=True, exist_ok=True)
    HT.hero("paycheck")
    print("wrote 01_hero.png")


def included():
    img = canvas()
    y = head(img, "What's included", "Eleven tabs that work together.") + 70
    cols = [("Plan", ["PAYCHECK PLANNER: every paycheck, its bills and cash on hand", "MONTHLY BUDGET: budget vs actual",
                      "SETTINGS: pay schedule, income, categories", "START HERE: setup in 20 minutes"]),
            ("Track", ["EXPENSE TRACKER: 1,500 transactions", "BILL TRACKER: due dates and status",
                       "SAVINGS TRACKER: 20 goals", "DEBT and SUBSCRIPTION TRACKERS"]),
            ("See", ["DASHBOARD: the month at a glance", "ANNUAL OVERVIEW: 12 months side by side",
                     "Upcoming and overdue bills", "User guide and quick start (PDF)"])]
    d = ImageDraw.Draw(img)
    cw = (W - 2 * M - 120) // 3
    bottom = y + 900
    for i, (title, items) in enumerate(cols):
        x = M + i * (cw + 60)
        d.rounded_rectangle((x, y, x + cw, bottom), 18, fill=WHITE, outline=BR.rgb(BR.BORDER), width=3)
        d.rectangle((x, y, x + cw, y + 12), fill=GREEN)
        BR.spaced(d, (x + 48, y + 58), title.upper(), F(30, 700), BRASS, 0.2)
        yy = y + 140
        for it in items:
            d.rectangle((x + 48, yy + 26, x + 70, yy + 33), fill=BRASS)
            yy = para(img, (x + 92, yy), it, F(46, 500), INK, cw - 140, 1.22) + 48
    logo(img)
    save(img, "02_whats_included.png")


def planner():
    img = canvas()
    y = head(img, "Paycheck planner", "Know what every paycheck has to cover.", max_w=2450, size=108) + 50
    box = frame(img, shot("planner_cash"), (M + 640, y - 20, W - M, H - M + 40), "tr")
    points(img, [("Your real pay dates", "Weekly, biweekly, semi-monthly, monthly or custom."),
                 ("Three-paycheck months", "Counted automatically, every year."),
                 ("Cash carried forward", "See a short paycheck weeks ahead.")], M, y + 60, 560, 44, 36, 50)
    logo(img)
    save(img, "03_paycheck_planner.png")


def bills():
    img = canvas()
    y = head(img, "Bill tracker", "Enter a bill once. See every due date.", max_w=2450, size=108) + 50
    box = frame(img, shot("bills_left"), (M, y, W - M, y + 900), "tl")
    points(img, [("Paid, due soon or overdue", "Status comes from the payments you log."),
                 ("Any repeat", "Monthly, every 2, 3, 6 or 12 months, or once.")], M + 700, box[3] + 50, 1800, 42, 34, 36)
    logo(img)
    save(img, "04_bill_tracker.png")


def dashboard():
    img = canvas()
    y = head(img, "Dashboard", "See where your money goes, every month.", max_w=2450, size=108) + 40
    frame(img, shot("dash_top"), (M + 640, y, W - M, H - M + 40), "tr")
    points(img, [("Income, spending, savings", "For any month and the year so far."),
                 ("Upcoming bills", "What's due next and from which paycheck."),
                 ("Savings rate", "And progress on every goal.")], M, y + 60, 560, 44, 36, 50)
    logo(img)
    save(img, "05_dashboard.png")


def compat():
    img = canvas()
    y = head(img, "Compatibility", "Excel or Google Sheets.") + 80
    rows = [("Yes", POS, "Excel 2016, 2019, 2021, Microsoft 365", "Windows and Mac desktop. No macros, no add-ons."),
            ("Yes", POS, "Google Sheets", "Its own edition with the same formulas: make a copy from the link."),
            ("Locked", INK2, "Formulas protected", "No password: you can still unlock and change anything."),
            ("Phone", INK2, "Google Sheets app", "Fine for quick entries; set it up on a computer."),
            ("Digital", INK2, "Instant download", "No physical item is shipped.")]
    d = ImageDraw.Draw(img)
    rh = (H - M - 260 - y) // len(rows)
    d.rounded_rectangle((M, y, W - M, y + rh * len(rows)), 18, fill=WHITE, outline=BR.rgb(BR.BORDER), width=3)
    for i, (tag, colr, name, note) in enumerate(rows):
        ry = y + i * rh
        if i:
            d.line((M + 50, ry, W - M - 50, ry), fill=BR.rgb(BR.BORDER), width=3)
        d.text((M + 60, ry + rh / 2), tag, font=F(40, 700), fill=colr, anchor="lm")
        d.text((M + 330, ry + rh / 2), name, font=F(44, 700), fill=GREEN, anchor="lm")
        nf = F(36, 400)
        lines = BL.wrap(d, note, nf, W - 2 * M - 1460)
        para(img, (M + 1400, ry + rh / 2 - len(lines) * 24 - 4), note, nf, INK2, W - 2 * M - 1460, 1.3)
    logo(img)
    save(img, "06_compatibility.png")


def receive():
    img = canvas()
    y = head(img, "What you receive", "Excel and Google Sheets, plus guides.", max_w=1600) + 80
    d = ImageDraw.Draw(img)
    files = [("Paycheck_Budget_Planner.xlsx", "Blank, ready for your numbers"),
             ("Paycheck_Budget_Planner_Demo.xlsx", "A full sample year to explore"),
             ("Google Sheets edition", "A link to make your own copy (blank and demo)"),
             ("User_Guide.pdf", "Every sheet explained"),
             ("Quick_Start_Guide.pdf", "Set up in about 20 minutes")]
    for i, (name, note) in enumerate(files):
        ry = y + i * 175
        d.rounded_rectangle((M, ry, 1640, ry + 155), 16, fill=WHITE, outline=BR.rgb(BR.BORDER), width=3)
        d.rectangle((M, ry, M + 16, ry + 155), fill=BRASS)
        d.text((M + 64, ry + 52), name, font=F(40, 700), fill=GREEN, anchor="lm")
        d.text((M + 64, ry + 108), note, font=F(36, 400), fill=INK2, anchor="lm")
    d.rounded_rectangle((1740, y, W - M, y + 805), 18, fill=GREEN)
    BR.spaced(d, (1800, y + 64), "GOOD TO KNOW", F(30, 700), BRASS, 0.2)
    yy = y + 150
    for it in ["Instant download, no physical item shipped", "Estimates based on your inputs",
               "Not financial, tax or legal advice"]:
        d.rectangle((1800, yy + 26, 1826, yy + 34), fill=BRASS)
        yy = para(img, (1856, yy), it, F(44, 500), PAPER, W - M - 1856 - 50, 1.25) + 40
    logo(img)
    save(img, "07_what_you_receive.png")


if __name__ == "__main__":
    BR.ensure_fonts()
    for fn in (hero, included, planner, bills, dashboard, compat, receive):
        fn()
