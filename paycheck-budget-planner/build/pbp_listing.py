"""Etsy listing for the Paycheck Budget Planner, in the same format as the shop's other listings.

  dist/LISTING.md                         every field of Etsy's listing form: photos + alt text, title, details, tags,
                                          materials, price, description, FAQ, digital files, seller checklist
  dist/etsy-files/Paycheck_Budget_Planner.zip   what the buyer downloads: 4 workbooks, user guide, quick start
  dist/etsy-files/START_HERE.pdf          which file to open, plus Google Sheets copy links once you add them

Google Sheets copy links: paste them in ../listing_config.json and run this again.
Run after pbp_engine.py, pbp_docs.py and pbp_listing_images.py.   Usage: python pbp_listing.py
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pbp_docs as D
from pbp_docs import H2, OUT, SMALL, Spacer, bullets, cover, doc, p, table
from reportlab.lib.units import inch

ROOT = OUT.parent
CONFIG = ROOT / "listing_config.json"
FILES = OUT / "etsy-files"
NAME = "Paycheck Budget Planner"
BUYER = ["Paycheck_Budget_Planner.xlsx", "Paycheck_Budget_Planner_Demo.xlsx", "Paycheck_Budget_Planner_GoogleSheets.xlsx",
         "Paycheck_Budget_Planner_Demo_GoogleSheets.xlsx", "User_Guide.pdf", "Quick_Start_Guide.pdf"]
PHOTOS = [("01_hero.png", "Paycheck Budget Planner for Excel and Google Sheets: plan every paycheck before it arrives"),
          ("02_whats_included.png", "What's included in the Paycheck Budget Planner"),
          ("03_paycheck_planner.png", "Paycheck planner with bills, spending, savings and cash on hand for each paycheck"),
          ("04_bill_tracker.png", "Bill tracker with due dates, the paycheck that pays each bill and a 12-month status grid"),
          ("05_dashboard.png", "Budget dashboard with income, expenses, upcoming bills and charts"),
          ("06_compatibility.png", "Works in Excel 2016 or later and Google Sheets"),
          ("07_what_you_receive.png", "The files you receive with the Paycheck Budget Planner")]
MATERIALS = "Microsoft Excel, Google Sheets, digital download, spreadsheet template"


def config():
    if not CONFIG.exists():
        CONFIG.write_text(json.dumps({
            "_help": "Paste your Google Sheets 'make a copy' links (ending in /copy), then run: python build/pbp_listing.py",
            "google_sheets_blank_copy_link": "", "google_sheets_demo_copy_link": ""}, indent=2) + "\n")
    return json.loads(CONFIG.read_text())


def start_here(cfg):
    links = [(k, cfg.get(f"google_sheets_{k}_copy_link", "").strip()) for k in ("blank", "demo")]
    s = [*cover("Start here", "Thank you for your purchase. Here is which file to open."),
         table([["You use", "Open this file"],
                ["Microsoft Excel 2016 or later (Windows or Mac)",
                 "<b>Paycheck_Budget_Planner.xlsx</b> for your own numbers, or <b>_Demo.xlsx</b> to see a sample year."],
                ["Google Sheets",
                 "Upload <b>Paycheck_Budget_Planner_GoogleSheets.xlsx</b> (or the Demo file) to Google Drive, open it, and choose "
                 "<b>File › Save as Google Sheets</b>."
                 + ("".join(f"<br/>Or open the {k} copy link and choose <b>Make a copy</b>: <link href='{u}' color='#1F3D36'><u>{u}</u></link>"
                            for k, u in links if u))]],
               [2.3 * inch, 4.7 * inch], size=9),
         Spacer(1, 6), p("First steps", H2),
         *bullets(["Unzip the download (double-click on a computer).",
                   "Open the Demo file first to see every sheet working with a sample year.",
                   "In your own file, start on <b>SETTINGS</b>: budget start date, pay frequency and payday. The Quick Start Guide "
                   "takes about 20 minutes.",
                   "Every transaction goes on <b>EXPENSE TRACKER</b>, once. Everything else updates from it."]),
         p("Need help?", H2),
         p("Send a message through Etsy and say which app you use. The User Guide covers setup, how each sheet calculates and "
           "troubleshooting."),
         p("Not financial, tax or legal advice. For personal use; please don't share or resell the files.", SMALL)]
    doc("START_HERE.pdf", s, "Start here")
    return OUT / "START_HERE.pdf"


def package(cfg):
    shutil.rmtree(FILES, ignore_errors=True)
    FILES.mkdir(parents=True)
    sh = shutil.move(str(start_here(cfg)), FILES / "START_HERE.pdf")
    z = FILES / "Paycheck_Budget_Planner.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in BUYER:
            zf.write(OUT / f, f)
        zf.write(sh, "START_HERE.pdf")
    for f in (z, Path(sh)):
        assert f.stat().st_size < 20 * 1024 * 1024, f
        print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB")


def listing_md(cfg):
    has_links = all(cfg.get(f"google_sheets_{k}_copy_link") for k in ("blank", "demo"))
    photos = "\n".join(f"| {i} | {f} | {a} |" for i, (f, a) in enumerate(PHOTOS, 1))
    tags = ", ".join(D.TAGS)
    md = f"""# Etsy listing: {NAME}

Copy-paste ready. Fields are in the order Etsy's listing form asks for them.

---

## Photos (upload in this order)

Files are in `listing-images/`, 2700 × 2025 px (4:3), in the Brass Ledger layout. Every screenshot is a real render of the demo workbook.

| # | File | Alt text |
|---|---|---|
{photos}

The first image is the thumbnail shown in search results.

---

## Title ({len(D.TITLE)} / 140 characters)

```
{D.TITLE}
```

---

## Listing details

| Field | Value |
|---|---|
| Who made it | I did |
| What is it | A finished product |
| When was it made | 2020 – 2026 |
| Type | Digital files |
| Category (suggested) | Paper & Party Supplies › Paper › Calendars & Planners (pick the closest current option) |
| Renewal | Automatic |
| Instant download | Yes |

---

## Tags (13 / 13, each 20 characters or fewer)

```
{tags}
```

## Materials (optional field)

```
{MATERIALS}
```

---

## Price

- **Launch: $7.99**, shown as a 50 % sale from a $15.99 list price, for the first 5–10 orders.
- **Then: $9.99–$11.99**, still shown as a sale from $15.99.
- **Why this level.** This is a focused paycheck planner, so it sits below your 28-tab Budget Spreadsheet (launch $9.99). In the research (`Etsy_Research_Report.pdf`), one paycheck listing showed $5.99. Another showed £6.82 on sale from £13.65. Most paycheck and budget spreadsheets ran $2–$25, and many use 30–50 % sales, so the list price is rarely what buyers pay.
- **What you keep (US Etsy fees).**
  - At $7.99: about $1.21 in fees, so about $6.78 per sale. The fees are the $0.20 listing fee, the 6.5 % transaction fee, and 3 % + $0.25 payment processing.
  - At $9.99: about $1.40 in fees, so about $8.59 per sale.
  - Sales from Etsy's offsite ads carry an extra fee.
- **The bar to beat.** The leading paycheck listings have 237–669 reviews. Your first reviews matter more than a lower price, so keep the launch price until you have 5 reviews.
- **Best season:** January, when people reset budgets. List it before the end of December.

---

## Description

```
{D.description().rstrip()}
```

---

## FAQ (add to the shop's FAQ section or use when answering messages)

**My pay is biweekly. Does it handle three-paycheck months?** Yes. Pay dates come from your real payday, and three-paycheck months are counted automatically.

**My income changes every paycheck.** Choose Custom pay dates on SETTINGS and type each date and amount, or log the actual pay on EXPENSE TRACKER as it arrives.

**Can I start in the middle of the year?** Yes. Pick any month as the budget start date on SETTINGS.

**Does it connect to my bank?** No. It's a private spreadsheet. You type or paste your transactions, and nothing leaves your computer.

**Do I need Microsoft Excel?** No. The Google Sheets edition works with a free Google account.

**Does it contain macros?** No. Standard .xlsx files with formulas only.

**Can I get a refund?** Digital downloads usually can't be returned. Message me if anything doesn't work and I'll help.

---

## Files to upload in the "Digital files" section

Upload both files in `etsy-files/` (each is under Etsy's 20 MB limit):

1. `Paycheck_Budget_Planner.zip`: the four workbooks (Excel and Google Sheets, blank and demo), the User Guide, the Quick Start Guide and START_HERE.pdf
2. `START_HERE.pdf`: which file to open in which app{"" if has_links else ". Add your Google Sheets copy links first (see the checklist)"}

---

## Seller checklist before publishing

- [ ] Open the Excel Demo file in real Excel (Windows or Mac). Check that it opens without a "repair" message, the sidebar icons switch sheets and all charts show.
- [ ] Upload `Paycheck_Budget_Planner_GoogleSheets.xlsx` and the Demo version to Google Drive and save each as a Google Sheet. Check that the PAYCHECK PLANNER and the DASHBOARD charts show.
- [ ] Optional but recommended: make "copy" links.
  - In each Google Sheet's URL, replace `/edit…` with `/copy`.
  - Paste the links into `listing_config.json`, then run `python build/pbp_listing.py`. START_HERE.pdf will include them.
- [ ] Upload the 7 images in order and add the alt text.
- [ ] Paste the title, tags, description and materials.
- [ ] Set the price ($15.99) and start the 50 % launch sale.
- [ ] Upload the two files from `etsy-files/`.
- [ ] Preview the listing on mobile.
- [ ] Pin the three paycheck pins (`productivity-bundle/listings/pins/`) once the listing is live.
"""
    (OUT / "LISTING.md").write_text(md, encoding="utf-8")
    print("wrote LISTING.md")


if __name__ == "__main__":
    cfg = config()
    D.listing_txt()
    package(cfg)
    listing_md(cfg)
