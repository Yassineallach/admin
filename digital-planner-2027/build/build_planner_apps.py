"""Brass Ledger Digital Planner 2027 for GoodNotes, Notability and Apple Notes.

Built from the Ultimate Planner (productivity-bundle/build/planner_pdf.py):
  * GoodNotes / Notability: hyperlinked PDFs (2027 and undated), landscape, clickable tabs on every page, PDF outline.
  * Template library: every undated page as a single-page PDF (links removed) for the apps' template pickers.
  * Apple Notes: every page as a JPG to insert into a note and write on with Markup (Apple Notes does not follow links
    inside PDFs), plus the same PDF, which iPadOS 17+ Notes shows inline for annotation.
Checks: page count, every internal link resolves, outline present, each Etsy file under 20 MB.

Usage: python build_planner_apps.py   -> ../dist/
"""
from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parent.parent
PB = ROOT.parent / "productivity-bundle" / "build"
sys.path.insert(0, str(PB))
import brand as BR  # noqa: E402
import planner_content as PC  # noqa: E402
import planner_pdf as P  # noqa: E402

DIST = ROOT / "dist"
WORK = DIST / "work"
YEAR = 2027
ETSY_MAX = 20 * 1024 * 1024
NAME = "Brass_Ledger_Digital_Planner"


def slug(t):
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")[:48]


def build_pdfs():
    WORK.mkdir(parents=True, exist_ok=True)
    out = {}
    for year in (YEAR, None):
        P.MARKS.clear()
        P.FIT_LOG.clear()
        f = WORK / f"{NAME}_{year or 'Undated'}_GoodNotes_Notability.pdf"
        P.build_pdf(f, year)
        out[year] = f
        MARKS[year] = dict(P.MARKS)
        TITLES[year] = page_titles(year, MARKS[year])
        print("wrote", f.name)
    return out


def check_pdf(path):
    """Every link must land on a page of this PDF (explicit or named destination); none may point outside."""
    r = PdfReader(str(path))
    page_ids = {pg.indirect_reference.idnum: i for i, pg in enumerate(r.pages)}
    named = {k: r.get_destination_page_number(v) for k, v in r.named_destinations.items()}
    links, broken, external = 0, [], 0
    for i, pg in enumerate(r.pages):
        for a in pg.get("/Annots") or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Link":
                continue
            links += 1
            act = a.get("/A")
            act = act.get_object() if act is not None else {}
            if act.get("/URI"):
                external += 1
                continue
            dest = a.get("/Dest") if a.get("/Dest") is not None else act.get("/D")
            if isinstance(dest, str):
                ok = dest in named
            elif dest is not None and len(dest) and hasattr(dest[0], "idnum"):
                ok = dest[0].idnum in page_ids
            else:
                ok = False
            if not ok:
                broken.append((i + 1, str(dest)[:60]))
    return dict(pages=len(r.pages), links=links, external=external, broken=broken, outline=len(r.outline),
                size=path.stat().st_size)


TITLES, MARKS = {}, {}


def page_titles(year, marks):
    """Page number (1-based) -> (section, title), from the bookmarks planner_pdf recorded while laying out."""
    keyinfo = {"cover": ("Start", "Cover"), "index": ("Start", "General index")}
    for s in PC.build(year):
        keyinfo[f"contents_{s.key}"] = (s.name, f"{s.name} contents")
        for p in s.pages:
            keyinfo[p.key] = (s.name, p.title)
    return {pg: keyinfo[k] for k, pg in marks.items() if k in keyinfo}


def template_pages(undated_pdf):
    """Single-page PDFs of the undated planner, links stripped, grouped by section."""
    r = PdfReader(str(undated_pdf))
    titles = TITLES[None]
    out = WORK / "templates"
    shutil.rmtree(out, ignore_errors=True)
    files = []
    for i, pg in enumerate(r.pages, 1):
        sec, title = titles.get(i, ("Other", f"Page {i}"))
        if title.endswith("contents") or title in ("Cover", "General index"):
            continue
        if "/Annots" in pg:
            del pg["/Annots"]          # before copying: the link targets would pull in every other page
        w = PdfWriter()
        w.add_page(pg)
        w.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
        d = out / slug(sec)
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{i:03d}_{slug(title)}.pdf"
        with open(f, "wb") as fh:
            w.write(fh)
        files.append(f)
    print("templates:", len(files))
    return out, files


def jpg_pages(pdf, folder, width=1500, quality=80, first=None, last=None):
    folder.mkdir(parents=True, exist_ok=True)
    dpi = int(width / 11)
    args = ["pdftoppm", "-r", str(dpi), "-jpeg", "-jpegopt", f"quality={quality}"]
    if first:
        args += ["-f", str(first)]
    if last:
        args += ["-l", str(last)]
    subprocess.run(args + [str(pdf), str(folder / "p")], check=True)
    return sorted(folder.glob("p-*.jpg"))


def apple_notes(pdfs):
    out = {}
    for year, pdf in pdfs.items():
        titles = TITLES[year]
        folder = WORK / f"apple_notes_{year or 'undated'}"
        shutil.rmtree(folder, ignore_errors=True)
        files = jpg_pages(pdf, folder)
        named = []
        for i, f in enumerate(files, 1):
            sec, title = titles.get(i, ("Other", f"Page {i}"))
            if title.endswith("contents") or title in ("Cover", "General index"):
                f.unlink()
                continue
            g = folder / f"{i:03d}_{slug(sec)}_{slug(title)}.jpg"
            f.rename(g)
            named.append(g)
        out[year] = (folder, named)
        print(f"apple notes {year or 'undated'}:", len(named), "pages")
    return out


SHOTS = ["cover", "index", "m1_cal", "m1_goals", "m1_refl", "w1", "contents_weekly", "contents_notes"]


def screens(pdf, marks, keys_extra=()):
    """PNG renders of chosen pages (for the guide and the listing images)."""
    d = DIST / "screens"
    d.mkdir(parents=True, exist_ok=True)
    for k in list(SHOTS) + list(keys_extra):
        n = marks[k]
        subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", "-f", str(n), "-l", str(n), str(pdf), str(d / k)], check=True)
    return d


def zip_dir(src_files, base, dest, extra=()):
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for f in src_files:
            z.write(f, f.relative_to(base))
        for f, arc in extra:
            z.write(f, arc)
    return dest


def main():
    BR.ensure_fonts()
    DIST.mkdir(parents=True, exist_ok=True)
    pdfs = build_pdfs()
    report = {}
    for y, f in pdfs.items():
        c = check_pdf(f)
        report[str(y or "undated")] = c
        print(f.name, {k: v for k, v in c.items() if k != "broken"}, "broken links:", len(c["broken"]))
    tdir, tfiles = template_pages(pdfs[None])
    an = apple_notes(pdfs)
    secs = PC.build(YEAR)
    extra = [f"contents_{s.key}" for s in secs if s.group == "Templates"] + [s.pages[0].key for s in secs if s.group == "Templates"]
    screens(pdfs[YEAR], MARKS[YEAR], extra)
    import planner_guide
    planner_guide.main()
    guide = DIST / planner_guide.GUIDE
    pkg = DIST / "etsy-files"
    shutil.rmtree(pkg, ignore_errors=True)
    pkg.mkdir(parents=True)
    f1 = shutil.copy(pdfs[YEAR], pkg / f"1_{NAME}_{YEAR}_GoodNotes_Notability.pdf")
    f2 = shutil.copy(pdfs[None], pkg / f"2_{NAME}_Undated_GoodNotes_Notability.pdf")
    f3 = zip_dir(tfiles, tdir, pkg / "3_Single_Page_Templates_and_Guide.zip", [(guide, guide.name)])
    f4 = zip_dir(an[YEAR][1], an[YEAR][0], pkg / f"4_Apple_Notes_{YEAR}_Pages.zip",
                 [(guide, guide.name), (pdfs[YEAR], f"{NAME}_{YEAR}_for_Notes_PDF_view.pdf")])
    f5 = zip_dir(an[None][1], an[None][0], pkg / "5_Apple_Notes_Undated_Pages.zip", [(guide, guide.name)])
    sizes = {}
    for f in (f1, f2, f3, f4, f5):
        f = Path(f)
        sizes[f.name] = f.stat().st_size
        print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB", "OK" if f.stat().st_size < ETSY_MAX else "TOO BIG FOR ETSY")
    report["etsy_files"] = sizes
    report["templates"] = len(tfiles)
    report["apple_notes_pages"] = {str(k or "undated"): len(v[1]) for k, v in an.items()}
    (DIST / "build_report.json").write_text(json.dumps(report, indent=1, default=str))


if __name__ == "__main__":
    main()
