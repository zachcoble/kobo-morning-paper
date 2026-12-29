#!/usr/bin/env python3
"""Rough page pictures at a Kobo's screen size, using Chrome. A real Kobo breaks pages a little differently.

  preview.py issues/DATE.epub [WIDTHxHEIGHT]   (default 1072x1448, a 6-inch Clara)
"""
import re, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

epub = Path(sys.argv[1])
W, H = map(int, (sys.argv[2] if len(sys.argv) > 2 else "1072x1448").split("x"))
SCALE, PAD = 2.5, 20
w, h = round(W / SCALE), round(H / SCALE)
out = Path(__file__).parent / "work" / f"pages-{W}x{H}"
out.mkdir(parents=True, exist_ok=True)
for old in out.glob("*.*"):
    old.unlink()
with tempfile.TemporaryDirectory(dir=out.parent) as tmp, zipfile.ZipFile(epub) as z:
    tmp = Path(tmp)
    css = z.read("OEBPS/style.css").decode()
    opf = z.read("OEBPS/content.opf").decode()
    (out / "00-cover.jpg").write_bytes(z.read("OEBPS/cover.jpg"))

    for n in z.namelist():
        if n.endswith(".jpg"):
            (tmp / Path(n).name).write_bytes(z.read(n))

    def draw(f):
        body = re.search(r"<body[^>]*>(.*)</body>", pages[f], re.S)[1]
        cols = 16
        # 19px at this scale is close to a comfortable middle setting on the Kobo's text slider
        (tmp / f"{f}.html").write_text(f"""<!DOCTYPE html><html lang="en-US"><meta charset="utf-8"><style>{css}
html {{ font-size: 19px; background: #fff; }} body {{ font-family: 'Noto Serif', serif; margin: 0; padding: {PAD}px;
box-sizing: border-box; height: {h}px; width: {w}px; column-width: {w - 2 * PAD}px; column-gap: {2 * PAD}px; column-fill: auto; }}</style>
<body>{body}</body></html>""")
        subprocess.run(["google-chrome", "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/c-{f}",
                        f"--force-device-scale-factor={SCALE}", f"--window-size={w * cols},{h}",
                        f"--screenshot={tmp}/{f}.png", f"file://{tmp}/{f}.html"], check=True, capture_output=True, timeout=60)
        img = Image.open(tmp / f"{f}.png").convert("RGB")
        for n in range(cols):
            page = img.crop((n * W, 0, (n + 1) * W, H))
            if page.convert("L").getextrema()[0] < 200:
                page.save(out / f"{f}-{n + 1:02}.png")

    names = [f for f in re.findall(r'idref="(\w+)"', opf) if f != "cover"]
    pages = {f: z.read(f"OEBPS/{f}.xhtml").decode() for f in names}
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(draw, names))
print(out, len(list(out.glob("*.*"))), "pages")
