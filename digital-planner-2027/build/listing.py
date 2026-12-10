"""Etsy listing for the GoodNotes / Notability / Apple Notes planner: 7 images (2700x2025) and LISTING.md.

Every screenshot is a real page of the 2027 PDF (rendered by build_planner_apps.py into dist/screens).
Run build_planner_apps.py first.  Usage: python listing.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT.parent / "productivity-bundle" / "build"))
import brand as BR  # noqa: E402
import brand_listing as BL  # noqa: E402
import hero_thumb as HT  # noqa: E402

PROD = "../../digital-planner-2027/dist"          # brand_listing reads <listings>/<prod>/screens and writes .../images
IMAGES = DIST / "images"
NAME = "Digital Planner 2027"

SPEC = dict(
    prod=PROD, name=NAME,
    hero=dict(kicker="", headline="", sub="", facts=[]),
    included=dict(headline="212 planner pages, each one tap from the index.", columns=[
        ("Start", ["General index", "How to use", "Yearly goals", "Year at a glance", "Resources"]),
        ("The year", ["12 monthly calendars", "Monthly goals and reflection pages", "53 weekly trackers, Monday to Sunday",
                      "Goals, priorities, daily plan, habits and reflection each week"]),
        ("Your work", ["111 templates in 10 categories", "Tasks, projects, meetings, clients, invoices",
                       "8 note layouts", "Every page also as a single template", "Every page as an image for Apple Notes"]),
    ]),
    main=dict(kicker="The weekly tracker", headline="One page for the week: goals, plan, habits.", shot="w1", points=[
        ("Top 3 goals and priorities", "Decide what matters before the week starts."),
        ("A plan for each day", "With appointments and notes."),
        ("Habits and reflection", "Tick habits daily and review the week at the end."),
    ]),
    summary=dict(kicker="Hyperlinked", headline="Tap a tab and you are there.", shot="index", points=[
        ("Tabs on every page", "Months, weeks and each template section, down the left side."),
        ("A linked index", "Every month, week and template listed on one page."),
        ("Outline included", "GoodNotes and Notability also list every section in their outline view."),
    ]),
    steps=dict(headline="Download, import, and start at the index.", steps=[
        ("Download", "Get the files from your Etsy Purchases page as soon as you check out."),
        ("Import", "Open the PDF in GoodNotes or Notability, or add the page images to Apple Notes."),
        ("Plan", "Start at the general index. A step-by-step guide for each app is included."),
    ]),
    compat=dict(headline="Made for the note apps on your iPad.", rows=[
        (True, "GoodNotes 5 and 6", "Hyperlinked PDF: tabs, index links and outline work. Single pages for the template library."),
        (True, "Notability", "Hyperlinked PDF: tabs and links work. Insert single pages into any note."),
        (True, "Apple Notes", "Every page as an image to write on with Markup, plus the PDF. Links do not jump in Apple Notes."),
        (True, "Noteshelf, Xodo, Samsung Notes", "The same hyperlinked PDF works in most PDF note apps."),
        (True, "Paper", "Print at home: landscape, US Letter, fit to page."),
    ]),
    receive=dict(headline="Two planners, single pages, Apple Notes pages and a guide.", files=[
        ("Planner PDF, dated 2027", "226 pages, hyperlinked"), ("Planner PDF, undated", "Same pages, blank dates"),
        ("Single-page templates (.zip)", "212 pages + guide"), ("Apple Notes pages, 2027 (.zip)", "212 images + PDF"),
        ("Apple Notes pages, undated (.zip)", "212 images")],
        notes=["Instant digital download. Nothing is shipped.", "Landscape pages, sized for iPad and US Letter.",
               "The undated edition can be reused every year.", "For personal use. Please do not resell the files."]),
)

HERO = dict(fam="planning", out=IMAGES / "01_hero.png", title=NAME,
            line="For GoodNotes, Notability and Apple Notes.", badges=["Hyperlinked tabs", "2027 and undated"],
            shots=[(DIST / "screens" / "m1_cal.png", (0, 0, 1, 0.85)), (DIST / "screens" / "index.png", (0, 0, 1, 0.85)),
                   (DIST / "screens" / "w1.png", (0, 0, 1, 0.85))])

TITLE = ("Digital Planner 2027 for GoodNotes, Notability, Apple Notes, Undated iPad Planner, Hyperlinked Weekly Monthly "
         "Planner, Work Templates")
TAGS = ["digital planner 2027", "goodnotes planner", "notability planner", "apple notes planner", "ipad planner",
        "hyperlinked planner", "undated planner", "2027 planner", "weekly planner", "monthly planner", "work planner",
        "landscape planner", "goodnotes template"]

DESCRIPTION = """A 2027 digital planner for GoodNotes, Notability and Apple Notes, with an undated edition you can start any month and reuse every year.

Every page has clickable tabs down the left side, so each month, week and template section is one tap away. A general index lists every page.

WHAT IS INSIDE (226 pages, landscape)
- Start: general index, how to use, yearly goals, year at a glance, resources
- 12 monthly calendars, each with a goals page and a reflection page
- 53 weekly trackers: top 3 goals, priorities, a plan for each day, habits and reflection
- 111 templates in 10 categories: tasks, projects, meetings, goals, time, clients, finance, reports, brainstorming and more
- 8 note layouts: lined, dotted, grid, Cornell and others

WHAT YOU RECEIVE (5 files)
1. Planner PDF, dated 2027: hyperlinked, for GoodNotes and Notability
2. Planner PDF, undated: the same pages with blank dates
3. Single-page templates (.zip): every undated page as its own PDF, to add to your template library, plus the guide
4. Apple Notes pages, 2027 (.zip): every page as an image, named by section and page, plus the 2027 PDF
5. Apple Notes pages, undated (.zip): every undated page as an image

WHICH APP
- GoodNotes 5 and 6: tabs, index links and the outline work
- Notability: tabs and links work
- Apple Notes: insert the page images and write on them with Markup, or attach the PDF (iPadOS 17 or later shows it inline). Apple Notes does not follow links inside a PDF, so the tabs will not jump there.
- Also works in Noteshelf, Xodo, Samsung Notes and other PDF note apps, or print it at home.

A step-by-step guide for each app is included.

GOOD TO KNOW
- Instant digital download. Nothing is shipped.
- You need a note app and a device to use it. An Apple Pencil or stylus is recommended but not required.
- For personal use. Please do not share or resell the files.

Brass Ledger. Simple tools for small business numbers."""


def listing_md():
    assert len(TITLE) <= 140, len(TITLE)
    assert len(TAGS) == 13 and all(len(t) <= 20 for t in TAGS), [t for t in TAGS if len(t) > 20]
    md = [f"# Etsy listing: {NAME}", "", f"## Title ({len(TITLE)}/140)", "", TITLE, "", "## Tags (13)", "",
          ", ".join(TAGS), "", "## Description", "", DESCRIPTION, "", BL.photos_table(SPEC).replace("`images/`", "`images/`"),
          "## Digital files (upload in this order)", "",
          "Upload the five files in `dist/etsy-files/` as the listing's digital files. Each is under Etsy's 20 MB limit.", "",
          "## Listing settings", "", "- Type: digital download", "- Category: Paper & Party Supplies › Paper › Calendars & Planners",
          "- Who made it: I did · What is it: a finished product · When was it made: 2020–2026", ""]
    (DIST / "LISTING.md").write_text("\n".join(md))
    (DIST / "LISTING.txt").write_text(f"TITLE\n{TITLE}\n\nTAGS\n{', '.join(TAGS)}\n\nDESCRIPTION\n{DESCRIPTION}\n")


def main():
    BR.ensure_fonts()
    shutil.rmtree(IMAGES, ignore_errors=True)
    IMAGES.mkdir(parents=True)
    HT.HEROES["goodnotes"] = HERO
    HT.hero("goodnotes")
    BL.img_included(SPEC)
    BL.img_shot(SPEC, "main", "03_main_tool.png")
    BL.img_shot(SPEC, "summary", "04_summary.png")
    BL.img_steps(SPEC)
    BL.img_compat(SPEC)
    BL.img_receive(SPEC)
    listing_md()
    print(sorted(p.name for p in IMAGES.glob("*.png")))


if __name__ == "__main__":
    main()
