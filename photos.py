#!/usr/bin/env python3
"""Find photos anyone may reuse, on Wikimedia Commons. News sites' own photos are never taken.

  photos.py search "WORDS"     list usable photos
"""
import io, json, re, sys, time, urllib.error, urllib.parse as up
from PIL import Image, ImageEnhance, ImageOps
import fetch

API = "https://commons.wikimedia.org/w/api.php?"
AGENT = "kobo-daily/1.0 (personal e-reader newspaper, a few photos a day) Python-urllib"
GAP = 5  # seconds between requests
WAITS = (30, 60, 120, 240)  # after a refusal, unless Wikimedia names its own time
PATIENCE = 900  # most seconds to wait in one run. After that, the paper goes out with fewer photos
last = waited = 0.0


def ask(url):
    """Get something from Wikimedia the way they ask: one request at a time, never fast, and waiting when told to."""
    global last, waited
    for wait in (*WAITS, None):
        time.sleep(max(0, last + GAP - time.monotonic()))
        asked = None
        try:
            data = fetch.get(url, AGENT)
            problem = ""
            if url.startswith(API):
                problem = json.loads(data).get("error", {}).get("code", "")
            if not problem:
                return data
            if not re.search("busy|maxlag|ratelimit|readonly", problem):
                raise ValueError("Commons: " + problem)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504):
                raise
            problem, asked = f"HTTP {e.code}", e.headers.get("Retry-After", "")
        finally:
            last = time.monotonic()
        if wait is None:
            raise OSError(f"Wikimedia is still busy ({problem})")
        if asked and asked.isdigit():
            wait = max(wait, int(asked))
        if waited + wait > PATIENCE:
            raise OSError(f"Wikimedia is busy ({problem}), and waiting longer would hold up the paper")
        waited += wait
        print(f"Wikimedia is busy ({problem}). Waiting {wait} seconds.", flush=True)
        time.sleep(wait)


FREE = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? [1-4]\.\d)", re.I)


def query(**kw):
    q = {"action": "query", "format": "json", "maxlag": 5, "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
         "iiurlwidth": 1280, "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription|DateTimeOriginal|LicenseUrl", **kw}
    got = json.loads(ask(API + up.urlencode(q)))
    pages = got.get("query", {}).get("pages", {}).values()
    out = []
    for p in sorted(pages, key=lambda p: p.get("index", 0)):
        i = (p.get("imageinfo") or [{}])[0]
        m = {k: fetch.plain(v["value"]) for k, v in i.get("extmetadata", {}).items() if isinstance(v.get("value"), str)}
        if i.get("mime") in ("image/jpeg", "image/png") and i["width"] >= 900 and FREE.match(m.get("LicenseShortName", "")):
            out.append({"title": p["title"], "about": m.get("ImageDescription", "")[:200], "taken": m.get("DateTimeOriginal", "")[:20],
                        "by": m.get("Artist", "")[:60] or "Unknown", "license": m["LicenseShortName"],
                        "image": i.get("thumburl") or i["url"], "page": i["descriptionurl"], "shape": round(i["width"] / i["height"], 2)})
    return out


def search(words, limit=12):
    return query(generator="search", gsrnamespace=6, gsrsearch=words + " filetype:bitmap", gsrlimit=limit)


def named(title):
    return query(titles=title)[0]


def save(story, folder):
    """Download the photo a story names. Returns its credit, or None so the paper can go on without it."""
    try:
        p = named(story["photo"]["title"])
        folder.mkdir(exist_ok=True)
        name = re.sub(r"\W+", "", story["ids"][0]) + ".jpg"
        if not (folder / name).exists():
            data = ask(p["image"])
            (folder / name).write_bytes(for_eink(data))
        year = re.search(r"\b(1[5-9]|20)\d\d\b", p["taken"])
        return {**p, "file": name, "caption": story["photo"].get("caption", ""), "year": year[0] if year else ""}
    except Exception as e:
        print("No photo for", story["headline"], "-", str(e)[:120])
        return None


def for_eink(data, width=1000, ratio=1.6):
    """Crop to newspaper shape and strengthen the color, which looks pale on color e-ink."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    if img.width / img.height < ratio:  # keep the top part of tall pictures, where faces usually are
        img = ImageOps.fit(img, (width, round(width / ratio)), centering=(0.5, 0.3))
    else:
        img = img.resize((width, round(width * img.height / img.width)))
    img = ImageOps.autocontrast(img, cutoff=0.5, preserve_tone=True)
    for tool, much in ((ImageEnhance.Color, 1.5), (ImageEnhance.Brightness, 1.1), (ImageEnhance.Contrast, 1.1)):
        img = tool(img).enhance(much)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82, optimize=True)
    return buf.getvalue()


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "search":
        sys.exit(__doc__)
    for p in search(sys.argv[2]):
        print(p["title"], "|", p["shape"], "|", p["license"], "|", p["by"], "|", p["taken"], "|", p["about"][:90])
