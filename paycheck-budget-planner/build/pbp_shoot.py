"""Real screenshots of the demo workbook (LibreOffice headless -> PDF -> PNG) for the listing images and the guide.

Usage: python pbp_shoot.py [names]   -> ../dist/screens/<name>.png
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

import pbp_brand
import pbp_data
from pbp_base import *  # noqa: F401,F403
from pbp_engine import Planner

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "productivity-bundle" / "build"))
import brand  # noqa: E402

RECALC = "/mnt/skills/public/xlsx/scripts/recalc.py"
OUT = Path(__file__).resolve().parent.parent / "dist" / "screens"
# name: (sheet, print area, columns to hide, width px, orientation)
SHOTS = {
    "dash_top": (S_DASH, "A1:M28", [], 2600, "landscape"),
    "dash_full": (S_DASH, "A1:M62", [], 2600, "portrait"),
    "planner": (S_PAY, "A1:S24", [], 3000, "landscape"),
    "planner_left": (S_PAY, "A1:L24", ["F"], 2400, "landscape"),
    "planner_cash": (S_PAY, "A1:V24", ["D", "F", "I", "J", "K", "N", "O", "P", "Q"], 2600, "landscape"),
    "planner_bills": (S_PAY, "T7:X12", [], 1400, "landscape"),
    "bills": (S_BILL, "A1:AG19", ["E", "G", "H", "K", "P", "Q", "R", "S", "T"], 3200, "landscape"),
    "bills_left": (S_BILL, "A1:O19", ["E", "G", "H", "K"], 2400, "landscape"),
    "tx": (S_TX, "A1:Q26", ["J", "K", "M", "P"], 3000, "landscape"),
    "monthly": (S_MB, "A1:F48", [], 1800, "portrait"),
    "debt": (S_DEBT, "A1:T13", ["C", "H", "I", "J", "N"], 3000, "landscape"),
    "savings": (S_SAV, "A1:P12", ["G"], 2600, "landscape"),
    "subs": (S_SUB, "A1:M14", ["I"], 2400, "landscape"),
    "annual": (S_ANN, "A1:M36", [], 2400, "landscape"),
    "settings": (S_SET, "A1:E28", [], 2200, "landscape"),
}


def crop_tail(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    x0 = int(w * 0.06)
    last = h - 1
    while last > 0 and all(min(px[x, last]) > 240 for x in range(x0, w, 7)):
        last -= 1
    im.crop((0, 0, w, min(h, last + 14))).save(path)


def shoot(name, data):
    sheet, area, hide, width, orient = SHOTS[name]
    tmp = Path(tempfile.mkdtemp())
    p = tmp / "s.xlsx"
    wb = Planner(data).build()
    layers = pbp_brand.add_sidebars(wb)
    for ws in wb.worksheets:
        if ws.title == sheet:
            ws.print_area = area
            ws.print_title_rows = None
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 1
            ws.page_setup.orientation = orient
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            for col in hide:
                ws.column_dimensions[col].hidden = True
        else:
            ws.print_area = "ZZ900:ZZ900"
    wb.save(p)
    pbp_brand.finish(p, layers)
    subprocess.run([sys.executable, RECALC, str(p), "300"], capture_output=True, timeout=900)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(p)], capture_output=True, timeout=600)
    pdf = tmp / "s.pdf"
    n = int(subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
    best, best_len = 1, -1
    for i in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), str(pdf), "-"], capture_output=True, text=True).stdout
        if len(t.strip()) > best_len:
            best, best_len = i, len(t.strip())
    probe = tmp / "probe"
    subprocess.run(["pdftoppm", "-f", str(best), "-l", str(best), "-r", "100", "-png", "-singlefile", str(pdf), str(probe)])
    subprocess.run(["convert", f"{probe}.png", "-trim", "+repage", f"{probe}_t.png"])
    w100 = Image.open(f"{probe}_t.png").width
    dpi = max(100, int(100 * width / w100))
    stem = tmp / "hi"
    subprocess.run(["pdftoppm", "-f", str(best), "-l", str(best), "-r", str(dpi), "-png", "-singlefile", str(pdf), str(stem)])
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{name}.png"
    subprocess.run(["convert", f"{stem}.png", "-trim", "+repage", str(dest)])
    crop_tail(dest)
    subprocess.run(["convert", str(dest), "-bordercolor", "#FAF7F2", "-border", "12", str(dest)])
    shutil.rmtree(tmp, ignore_errors=True)
    return dest


if __name__ == "__main__":
    brand.ensure_fonts()
    data = pbp_data.demo()
    for n in sys.argv[1:] or list(SHOTS):
        d = shoot(n, data)
        print(n, Image.open(d).size, flush=True)
