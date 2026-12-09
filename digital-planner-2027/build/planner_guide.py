"""Buyer guide: How_to_use_GoodNotes_Notability_Apple_Notes.pdf (Brass Ledger style).

Usage: python planner_guide.py   -> ../dist/
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADMIN = ROOT.parent
sys.path.insert(0, str(ADMIN / "productivity-bundle" / "build"))
sys.path.insert(0, str(ADMIN / "paycheck-budget-planner" / "build"))
import md_to_pdf  # noqa: E402,F401  (registers Body = Inter, Head = Fraunces)
from brandimg import logo_rgba  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import LETTER  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import inch  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.platypus import (Flowable, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,  # noqa: E402
                                Table, TableStyle)

DIST = ROOT / "dist"
NAME = "Brass_Ledger_Digital_Planner"
GUIDE = "How_to_use_GoodNotes_Notability_Apple_Notes.pdf"
G, B, PAPER, INK, INK2, BORDER = (colors.HexColor("#" + h) for h in ("1F3D36", "D29A3A", "FAF7F2", "222222", "444444", "E6E1D8"))
H1 = ParagraphStyle("h1", fontName="Head", fontSize=26, leading=31, textColor=G, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Head", fontSize=15, leading=19, textColor=G, spaceBefore=12, spaceAfter=5)
H3 = ParagraphStyle("h3", fontName="Body-Bold", fontSize=10.5, leading=14, textColor=G, spaceBefore=7, spaceAfter=2)
KICK = ParagraphStyle("k", fontName="Body-Bold", fontSize=8, leading=11, textColor=B, spaceAfter=3)
P = ParagraphStyle("p", fontName="Body", fontSize=9.8, leading=14, textColor=INK, spaceAfter=5)
SMALL = ParagraphStyle("s", parent=P, fontSize=8.3, leading=11, textColor=INK2)
CELL = ParagraphStyle("c", parent=P, fontSize=8.4, leading=11, spaceAfter=0)
CELLH = ParagraphStyle("ch", parent=CELL, fontName="Body-Bold", textColor=PAPER)


class Rule(Flowable):
    def __init__(self, width=70, em=24):
        super().__init__()
        self.w, self.em = width, em

    def wrap(self, aw, ah):
        return self.w, self.em * 0.25

    def draw(self):
        cv, e = self.canv, self.em
        cv.setFillColor(B)
        cv.rect(0, e * 0.12, self.w, e * 0.075, stroke=0, fill=1)
        cv.rect(0, e * 0.12 - 0.072 * e, self.w, e * 0.022, stroke=0, fill=1)


def p(t, st=P):
    return Paragraph(t, st)


def kicker(t):
    return p("&nbsp;&nbsp;&nbsp;".join("&nbsp;".join(w) for w in t.upper().split()), KICK)


def steps(items):
    return [p(f"<font color='#D29A3A'><b>{i}.</b></font>&nbsp;&nbsp;{t}") for i, t in enumerate(items, 1)]


def bullets(items):
    return [p("<font color='#D29A3A'><b>&#8212;</b></font>&nbsp;&nbsp;" + t) for t in items]


def table(rows, widths):
    data = [[Paragraph(str(c), CELLH if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BORDER), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                           ("BACKGROUND", (0, 0), (-1, 0), G), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def preview(path, width=6.9 * inch):
    from PIL import Image as PI
    if not path.exists():
        return Spacer(1, 1)
    im = PI.open(path)
    t = Table([[Image(str(path), width=width, height=width * im.height / im.width)]], colWidths=[width + 8])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BORDER), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def story():
    logo = Path(tempfile.mkdtemp()) / "logo.png"
    logo_rgba(1200).save(logo)
    from PIL import Image as PI
    lw = 2.0 * inch
    lh = lw * PI.open(logo).height / PI.open(logo).width
    s = [Image(str(logo), width=lw, height=lh, hAlign="LEFT"), Spacer(1, 18), kicker("How to use it"),
         p("Digital Planner 2027", H1), Rule(90, 30), Spacer(1, 8),
         p("For GoodNotes, Notability and Apple Notes. A 2027 edition and an undated edition you can start any month.",
           ParagraphStyle("i", parent=P, fontSize=11.5, leading=16)),
         Spacer(1, 6),
         p("Each planner has 226 landscape pages: yearly goals, 12 monthly calendars with goals and reflection pages, "
           "53 weekly trackers, 111 templates in 10 categories and 8 note layouts. The tabs on the left of every page are "
           "clickable in GoodNotes and Notability, and every page has an Index link at the top right."),
         preview(DIST / "screens" / "m1_cal.png"),
         Spacer(1, 4), p("January 2027 calendar page. The tabs on the left jump to each month, the weeks and every template section.", SMALL),
         PageBreak(),
         kicker("Your files"), p("What is in the download", H2),
         table([["File", "Use it for"],
                [f"1_{NAME}_2027_GoodNotes_Notability.pdf", "<b>The 2027 planner.</b> Import into GoodNotes or Notability. Dated pages, clickable tabs and links."],
                [f"2_{NAME}_Undated_GoodNotes_Notability.pdf", "<b>The undated planner.</b> Same pages with blank dates. Start any month, reuse every year."],
                ["3_Single_Page_Templates_and_Guide.zip", "Every undated page as its own one-page PDF, sorted into folders by section. "
                 "Add them to your app's template library, or to any notebook, one page at a time."],
                ["4_Apple_Notes_2027_Pages.zip", "<b>For Apple Notes.</b> Every 2027 page as an image, named by section and page, plus the 2027 PDF."],
                ["5_Apple_Notes_Undated_Pages.zip", "Every undated page as an image for Apple Notes."]],
               [2.75 * inch, 4.15 * inch]),
         Spacer(1, 6),
         p("<b>Which one do I need?</b> GoodNotes or Notability: file 1 or 2 (and 3 if you want single templates). "
           "Apple Notes: file 4 or 5. Unzip a .zip file by tapping it in the Files app."),
         kicker("Before you start"), p("Getting the files onto your iPad", H2),
         *steps(["On Etsy, open <b>Purchases</b> and download the files. On an iPad or iPhone they go to <b>Files › Downloads</b>.",
                 "Downloaded on a computer? Send them to your iPad with AirDrop, iCloud Drive, or email.",
                 "Tap a .zip file in the Files app to unzip it. A folder with the same name appears next to it."]),
         PageBreak(),
         kicker("GoodNotes"), p("GoodNotes 5 and 6", H2),
         p("Import the planner", H3),
         *steps(["In the Files app, tap and hold the PDF, tap <b>Share</b>, then choose <b>GoodNotes</b>. "
                 "Or in GoodNotes, tap <b>New › Import</b> and pick the PDF.",
                 "Choose <b>Import as new document</b>. The planner opens as its own notebook.",
                 "Tap any tab on the left, or a link on the Index page, to jump there."]),
         p("If tapping a link draws instead", H3),
         p("GoodNotes follows links when you are not writing. Switch to <b>Read-only</b> mode (the pen icon at the top right), "
           "tap the link, then switch back to write. The <b>Outline</b> (the bookmark icon, then Outline) also lists every month, "
           "every week and every template section."),
         p("Add single pages as templates", H3),
         *steps(["Unzip file 3. Each section has its own folder (Finance, Health, Work and so on).",
                 "In GoodNotes, open <b>Settings › Notebook Templates</b> (GoodNotes 6) or the template picker when you create a "
                 "notebook (GoodNotes 5), then <b>Import</b> and pick one or more single-page PDFs.",
                 "When you add a page to any notebook (the + page button), choose the template you imported."]),
         Spacer(1, 4),
         kicker("Notability"), p("Notability", H2),
         *steps(["In the Files app, tap and hold the PDF, tap <b>Share</b>, then <b>Notability</b>. Or in Notability, "
                 "tap <b>Import</b> and pick the PDF.",
                 "The planner opens as a note. The tabs and links work; tap a tab to jump to that page.",
                 "If tapping draws instead of jumping, tap the link with your finger rather than the Pencil, or switch to the "
                 "selection tool first.",
                 "Single pages: in a note, tap the page options, choose <b>Insert › Pages from file</b>, and pick a page from file 3."]),
         PageBreak(),
         kicker("Apple Notes"), p("Apple Notes on iPad, iPhone and Mac", H2),
         p("Apple Notes does not follow links inside a PDF, so the planner tabs will not jump between pages there. "
           "Files 4 and 5 give you every page as its own image, named by section and page, so you can build the notes you want."),
         p("Option A: one page per note (recommended)", H3),
         *steps(["Unzip file 4 or 5 in the Files app.",
                 "In Notes, create a folder such as <b>Planner 2027</b>, then a note such as <b>January</b>.",
                 "In the note, tap the <b>paperclip</b> (or camera) icon, then <b>Choose File</b>, and pick the January calendar, "
                 "goals and reflection images.",
                 "Tap an image, then the <b>Markup</b> (pen) icon, and write on it with your Apple Pencil or finger. Tap <b>Done</b> to save.",
                 "Repeat for the weeks and templates you use. Pin the notes you open most."]),
         p("Option B: the whole PDF in one note", H3),
         p("File 4 includes the 2027 PDF. On iPadOS 17 or later, attach it to a note with <b>Choose File</b>. Notes shows all "
           "pages inline and you can write on them directly. Scroll to move between pages; the tabs and links will not jump."),
         p("On a Mac", H3),
         p("Drag the images into a note. To write on an image, open it from the note and use Markup."),
         Spacer(1, 4),
         kicker("Tips"), p("Getting the most from it", H2),
         *bullets(["<b>Start on the Index page</b> (page 2). It links to every month, week and template section.",
                   "<b>Keep a clean copy.</b> Duplicate the notebook before you start writing so you can start over.",
                   "<b>Undated edition:</b> write the month and year at the top of each page. Week numbers run 1 to 53.",
                   "<b>Print it</b> if you like paper: print the PDF in landscape with <b>Fit to page</b>.",
                   "This is a digital download. No physical item will be shipped."]),
         kicker("Help"), p("Something not working?", H2),
         p("Send a message through Etsy with the app name and what you tapped. We will get back to you as soon as we can."),
         p("For personal use. Please do not share or resell the files.", SMALL)]
    return s


def page(cv, d):
    cv.saveState()
    cv.setFillColor(PAPER)
    cv.rect(0, 0, *LETTER, stroke=0, fill=1)
    if d.page > 1:
        x, y, em = 0.7 * inch, 0.42 * inch, 10
        cv.setFillColor(G)
        cv.setFont("Head", em)
        cv.drawString(x, y, "Brass Ledger")
        wd = pdfmetrics.stringWidth("Brass Ledger", "Head", em)
        cv.setFillColor(B)
        cv.rect(x, y - 0.24 * em, wd, 0.075 * em, stroke=0, fill=1)
        cv.rect(x, y - 0.24 * em - 0.072 * em, wd, 0.022 * em, stroke=0, fill=1)
        cv.setFillColor(INK2)
        cv.setFont("Body", 7.5)
        cv.drawCentredString(LETTER[0] / 2, 0.4 * inch, "Digital Planner 2027 · How to use it")
        cv.drawRightString(LETTER[0] - 0.7 * inch, 0.4 * inch, f"Page {d.page}")
        cv.setStrokeColor(BORDER)
        cv.line(0.7 * inch, 0.62 * inch, LETTER[0] - 0.7 * inch, 0.62 * inch)
    cv.restoreState()


def main():
    DIST.mkdir(parents=True, exist_ok=True)
    d = SimpleDocTemplate(str(DIST / GUIDE), pagesize=LETTER, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                          topMargin=0.7 * inch, bottomMargin=0.85 * inch, title="Digital Planner 2027: How to use it",
                          author="Brass Ledger")
    d.build(story(), onFirstPage=page, onLaterPages=page)
    print("wrote", GUIDE)


if __name__ == "__main__":
    main()
