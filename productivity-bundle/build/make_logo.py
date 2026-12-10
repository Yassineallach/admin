"""Regenerate the Brass Ledger logo PNG used by the guides and listing images (brand/*.png is not stored in git).

Usage: python make_logo.py   -> ../brand/logo_light.png (wordmark + double rule + descriptor on white)
"""
from pathlib import Path

from PIL import Image

import brand as BR

OUT = Path(__file__).resolve().parent.parent / "brand" / "logo_light.png"

if __name__ == "__main__":
    BR.ensure_fonts()
    img = Image.new("RGB", (2400, 900), (255, 255, 255))
    BR.wordmark(img, (150, 150), 320, descriptor=True)
    box = Image.eval(img.convert("L"), lambda v: 255 if v < 245 else 0).getbbox()
    img = img.crop((box[0] - 60, box[1] - 60, box[2] + 60, box[3] + 60))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print("wrote", OUT, img.size)
