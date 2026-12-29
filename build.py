#!/usr/bin/env python3
"""Turn work/issue.json (written by Claude) into a checked EPUB in issues/.

Names, dates and links always come from the fetched feeds, never from the writer.
A story fails the build if it has no fetched source or repeats 12+ words of one.
"""
import datetime as dt, io, json, re, sys, uuid, zipfile
from html import escape as html_escape
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

import fetch
import photos

ROOT = Path(__file__).parent
WORK = ROOT / "work"
SETTINGS = fetch.SETTINGS
NAME = SETTINGS["name"]
SECTIONS = {k: v["title"] for k, v in SETTINGS["sections"].items()}
# strong, dark colors: pale ones wash out on color e-ink
COLORS = {k: v["color"] for k, v in SETTINGS["sections"].items()}
INK = "#12233f"
TZ = ZoneInfo(SETTINGS["timezone"])
FONTS = ["/usr/share/fonts/google-noto-vf/NotoSerif[wght].ttf", "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
         "C:/Windows/Fonts/georgiab.ttf"]

CSS = """
body { margin: 0; padding: 0; font-family: serif; line-height: 1.4; }
h1, h2, h3 { font-weight: bold; line-height: 1.2; text-align: left; hyphens: none; -webkit-hyphens: none;
  page-break-after: avoid; break-after: avoid; }
p { margin: 0 0 0.7em; text-align: left; orphans: 2; widows: 2; }
a { color: inherit; }
.masthead { font-size: 1.9em; text-align: center; margin: 0.1em 0 0.15em; color: #12233f; }
.dateline { text-align: center; font-size: 0.85em; border-top: 3px double #000; border-bottom: 1px solid #000;
  padding: 0.35em 0; margin: 0 0 1em; }
.section { font-size: 1.35em; color: #fff; background: #12233f; padding: 0.3em 0.45em; margin: 0 0 0.8em; }
.kicker { font-size: 0.75em; font-weight: bold; text-transform: uppercase; letter-spacing: 0.06em; margin: 0 0 0.2em; }
.photo { margin: 0 0 0.6em; page-break-inside: avoid; break-inside: avoid; }
.photo img { width: 100%; }
.photo p { font-size: 0.72em; line-height: 1.3; margin: 0.25em 0 0; }
.lead { font-size: 1.5em; margin: 0 0 0.4em; }
.columns { width: 100%; border-collapse: collapse; border-top: 2px solid #000; margin-top: 0.8em; }
.columns td { width: 50%; vertical-align: top; padding: 0.5em 0.5em 0 0; }
.columns td + td { padding: 0.5em 0 0 0.5em; border-left: 1px solid #000; }
.columns p { font-size: 0.85em; line-height: 1.25; margin: 0 0 0.6em; }
.columns a, .lead a, .kicker a, .more a { text-decoration: none; }
.more { font-size: 0.85em; line-height: 1.25; margin: 0 0 0.5em; }
.headline { font-size: 1.25em; margin: 0 0 0.5em; }
.story { margin: 0 0 1.3em; padding: 0 0 0.3em; border-bottom: 1px solid #000; }
.source { font-size: 0.8em; margin-top: 0.2em; }
.action { border-left: 4px solid #000; padding-left: 0.7em; page-break-inside: avoid; break-inside: avoid; }
.note { font-style: italic; font-size: 0.9em; }
.label { page-break-after: avoid; break-after: avoid; font-weight: bold; font-size: 1em; margin: 1em 0 0.4em; }
.brief { margin-bottom: 0.9em; }
nav ol { list-style: none; padding-left: 0.8em; margin: 0.3em 0; }
nav li { margin: 0.45em 0; }
"""

CSS += "".join(f".{k} {{ color: {c}; }}\n.bar-{k} {{ background: {c}; }}\n" for k, c in COLORS.items())


def escape(s):
    """Escape for XML, with typographic quotes and apostrophes."""
    s = re.sub(r'(^|[\s(\[])"', "\\1\u201c", s).replace('"', "\u201d")
    s = re.sub(r"(^|[\s(\[\u201c])'", "\\1\u2018", s).replace("'", "\u2019")
    return html_escape(s)


def load():
    issue = json.loads((WORK / "issue.json").read_text())
    fetched = json.loads((WORK / "candidates.json").read_text())
    return issue, fetched, {i["id"]: i for i in fetched["items"]}


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("'", "").replace("’", ""))


def check(issue, items):
    errors, warnings = [], []
    for s in issue["stories"] + issue["briefs"]:
        label = s.get("headline") or s["text"][:50]
        if s["section"] not in SECTIONS or not s["ids"] or any(i not in items for i in s["ids"]):
            errors.append(f"no fetched source or bad section: {label}")
            continue
        src = ""
        for i in s["ids"]:
            f = WORK / "articles" / f"{i}.txt"
            src += f"\n{items[i]['title']}\n{items[i]['blurb']}\n" + (f.read_text() if f.exists() else "")
        ours = " ".join([label, *s.get("body", []), s.get("text", "")])
        a, b = tokens(ours), " " + " ".join(tokens(src)) + " "
        for n in range(len(a) - 11):
            if " " + " ".join(a[n:n + 12]) + " " in b:
                errors.append(f"copies its source: {label}: {' '.join(a[n:n + 12])}")
                break
        have = set(re.findall(r"\d+(?:[.,]\d+)*", src))
        for num in sorted(set(re.findall(r"\d+(?:[.,]\d+)*", ours)) - have):
            warnings.append(f"number {num} is not in the source: {label}")
    return errors, warnings


def source_name(it):
    if it["source"] == "Hacker News":
        return urlsplit(it["link"]).hostname.removeprefix("www.") + ", via Hacker News"
    return it["source"]


def day(iso):
    d = dt.datetime.fromisoformat(iso).astimezone(TZ)
    return f"{d:%b} {d.day}, {d.year}"


def sources(ids, items):
    return "; ".join(f'<a href="{html_escape(items[i]["link"])}">{escape(source_name(items[i]))}</a>, {day(items[i]["date"])}'
                     for i in ids)


def page(title, body, kind=""):
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en-US" lang="en-US">
<head><meta charset="utf-8"/><title>{escape(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body{kind}>
{body}
</body>
</html>
"""


def cover(date_line, stories, lead_photo=None):
    W, H, M = 1072, 1448, 60
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def font(size, weight=700):
        path = next((p for p in FONTS if Path(p).exists()), None)
        f = ImageFont.truetype(path, size) if path else ImageFont.load_default(size)
        if path and "[wght]" in path:
            f.set_variation_by_axes([weight])
        return f

    def wrap(text, f):
        lines, cur = [], ""
        for w in text.replace("'", "\u2019").split():
            if d.textlength(f"{cur} {w}".strip(), font=f) > W - 2 * M:
                lines.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        return lines + [cur]
    size = 130
    while d.textlength(NAME, font=font(size)) > W - 2 * M:
        size -= 2
    d.rectangle((0, 0, W, 190), fill=INK)
    d.text((W / 2, 95), NAME, font=font(size), fill="white", anchor="mm")
    d.text((W / 2, 222), date_line, font=font(34, 600), fill=INK, anchor="mm")
    y = 256
    if lead_photo:
        p = Image.open(lead_photo).convert("RGB")
        p = p.resize((W, round(W * p.height / p.width)))
        p = p.crop((0, 0, W, min(p.height, 600)))
        img.paste(p, (0, y))
        y += p.height
    y += 28
    for n, s in enumerate(stories):
        f, color = font(66 if n == 0 else 40, 800 if n == 0 else 650), COLORS[s["section"]]
        lines, step = wrap(s["headline"], f), int((66 if n == 0 else 40) * 1.22)
        if y + 44 + len(lines) * step > H - 30:
            break  # no room left: show fewer
        if n:
            d.rectangle((M, y, W - M, y + 2), fill="#777777")
            y += 16
        d.text((M, y), SECTIONS[s["section"]].upper(), font=font(26, 800), fill=color)
        y += 38
        for line in lines:
            d.text((M, y), line, font=f, fill="black")
            y += step
        y += 20
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88, optimize=True)
    return buf.getvalue()


def build():
    issue, fetched, items = load()
    errors, warnings = check(issue, items)
    for w in warnings:
        print("CHECK:", w)
    if errors:
        sys.exit("\n".join(["Build stopped:", *errors]))

    date = dt.date.fromisoformat(issue["date"])
    long_date = f"{date:%A, %B} {date.day}, {date.year}"
    text = " ".join(" ".join([s["headline"], *s["body"], s.get("action", "")]) for s in issue["stories"])
    n_words = len((text + " ".join(b["text"] for b in issue["briefs"])).split())
    minutes = round(n_words / 220)
    date_line = " | ".join(x for x in (long_date, issue.get("edition")) if x)

    pics = {s["ids"][0]: p for s in issue["stories"] if s.get("photo") for p in [photos.save(s, WORK / "photos")] if p}

    def figure(s):
        p = pics.get(s["ids"][0])
        if not p:
            return ""
        about = " ".join(x for x in (p["caption"], f"File photo{', ' + p['year'] if p['year'] else ''}.") if x)
        return (f'<div class="photo"><img src="{p["file"]}" alt="{escape(p["caption"] or "Photo")}"/><p>{escape(about)} '
                f'<a href="{html_escape(p["page"])}">{escape(p["by"])}, {escape(p["license"])}</a></p></div>')
    pages, toc = {}, []
    for sec, title in SECTIONS.items():
        stories = [s for s in issue["stories"] if s["section"] == sec]
        briefs = [b for b in issue["briefs"] if b["section"] == sec]
        if not stories and not briefs:
            continue
        out, entries = [f'<h1 class="section bar-{sec}">{escape(title)}</h1>'], []
        for n, s in enumerate(stories, 1):
            out.append(f'<div class="story" id="s{n}"><h2 class="headline">{escape(s["headline"])}</h2>')
            out.append(figure(s))
            out += [f"<p>{escape(p)}</p>" for p in s["body"]]
            if s.get("action"):
                out.append(f'<p class="action"><b class="{sec}">What to do:</b> {escape(s["action"])}</p>')
            if s.get("note"):
                out.append(f'<p class="note">{escape(s["note"])}</p>')
            out.append(f'<p class="source">Source: {sources(s["ids"], items)}</p></div>')
            entries.append((f"{sec}.xhtml#s{n}", s["headline"]))
        if briefs:
            out.append('<h2 class="headline" id="briefs">In brief</h2>')
            out += [f'<p class="brief">{escape(b["text"])} <span class="source">({sources(b["ids"], items)})</span></p>'
                    for b in briefs]
            entries.append((f"{sec}.xhtml#briefs", "In brief"))
        pages[f"{sec}.xhtml"] = page(title, "\n".join(out))
        toc.append((f"{sec}.xhtml", title, entries))

    front = [f'<h1 class="masthead">{escape(NAME)}</h1>', f'<p class="dateline">{escape(date_line)}<br/>{minutes} minute read</p>']
    lead = issue["stories"][0]
    lead_sec = lead["section"]
    front += [f'<p class="kicker {lead_sec}">Top story</p>',
              f'<h2 class="lead"><a href="{lead_sec}.xhtml#s1">{escape(lead["headline"])}</a></h2>',
              f'<p>{escape(re.split(r"(?<=[a-z][.!?])(?<!\.m\.) ", lead["body"][0])[0])}</p>', '<table class="columns"><tr>']
    for f, title, entries in toc[:2]:  # a taste of each section; the contents menu lists everything
        sec = f.split(".")[0]
        tops = [(h, t) for h, t in entries if t not in (lead["headline"], "In brief")][:3]
        front.append(f'<td><p class="kicker {sec}"><a href="{f}">{escape(title)}</a></p>'
                     + "".join(f'<p><a href="{h}">{escape(t)}</a></p>' for h, t in tops) + "</td>")
    front.append("</tr></table>")
    for f, title, entries in toc[2:]:
        sec = f.split(".")[0]
        front.append(f'<p class="kicker {sec}"><a href="{f}">{escape(title)}</a></p>')
        front += [f'<p class="more"><a href="{h}">{escape(t)}</a></p>' for h, t in entries[:3]]

    used = {}
    for s in issue["stories"] + issue["briefs"]:
        for i in s["ids"]:
            used.setdefault(items[i]["source"], set()).add(i)
    notes = ['<h1 class="section">About this issue</h1>',
             "<p>Claude picked these stories and wrote the summaries from the sources linked under each one. "
             "It can make mistakes, so open the source before acting on something important. "
             "Lines marked \u201cWhat to do\u201d may include Claude\u2019s own practical advice.</p>",
             '<h2 class="headline">Sources used</h2>',
             "<p>" + escape(", ".join(sorted(used))) + "</p>"]
    if pics:
        notes.append('<h2 class="headline">Photos</h2><p>Photos are free-to-use pictures from Wikimedia Commons, not from the '
                     "news event itself. They were cropped and their colors strengthened for e-ink. Tap a credit for the "
                     "original and its license.</p>")
    failed = [s for s in fetched["sources"] if s["error"] or not s["count"]]
    if failed:
        notes.append('<h2 class="headline">Sources skipped</h2>')
        notes += [f'<p>{escape(s["name"])}: {"could not be read" if s["error"] else "nothing recent"}</p>' for s in failed]
    feed_only = sorted({source_name(items[i]) for s in issue["stories"] + issue["briefs"] for i in s["ids"]
                        if not (WORK / "articles" / f"{i}.txt").exists()})
    if feed_only:
        notes.append("<p>For " + escape(", ".join(feed_only)) + ", only the short summary in the news feed was read.</p>")
    got = dt.datetime.fromisoformat(fetched["fetched"]).astimezone(TZ)
    notes.append(f"<p>News gathered {got:%B} {got.day}, {got.year} at {got.hour % 12 or 12}:{got:%M %p %Z}.</p>")
    toc.append(("notes.xhtml", "About this issue", []))
    pages["notes.xhtml"] = page("About this issue", "\n".join(notes))
    pages["front.xhtml"] = page("Front page", "\n".join(front))
    pages["cover.xhtml"] = page("Cover", '<div><img src="cover.jpg" alt="Front cover" style="max-width:100%;max-height:100%"/></div>',
                                ' epub:type="cover"')
    toc.insert(0, ("front.xhtml", "Front page", []))

    lis = "".join(f'<li><a href="{f}">{escape(t)}</a>' +
                  ("<ol>" + "".join(f'<li><a href="{h}">{escape(x)}</a></li>' for h, x in e) + "</ol>" if e else "") + "</li>"
                  for f, t, e in toc)
    pages["nav.xhtml"] = page("Contents", f'<nav epub:type="toc" id="toc"><h1 class="section">Contents</h1><ol>{lis}</ol></nav>')

    uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "kobo-daily/" + issue["date"]))
    order = 0
    points = ""
    for f, t, e in toc:
        order += 1
        points += f'<navPoint id="n{order}" playOrder="{order}"><navLabel><text>{escape(t)}</text></navLabel><content src="{f}"/>'
        for h, x in e:
            order += 1
            points += f'<navPoint id="n{order}" playOrder="{order}"><navLabel><text>{escape(x)}</text></navLabel><content src="{h}"/></navPoint>'
        points += "</navPoint>"
    ncx = f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{uid}"/></head>
<docTitle><text>{escape(NAME)}</text></docTitle><navMap>{points}</navMap></ncx>"""
    spine = ["cover.xhtml"] + [f for f, _, _ in toc]
    manifest = "".join(f'<item id="{p.split(".")[0]}" href="{p}" media-type="application/xhtml+xml"'
                       + (' properties="nav"' if p == "nav.xhtml" else "") + "/>" for p in pages)
    images = "".join(f'<item id="p-{n}" href="{p["file"]}" media-type="image/jpeg"/>' for n, p in enumerate(pics.values()))
    now = dt.datetime.now(dt.timezone.utc)
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en-US">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">{uid}</dc:identifier>
<dc:title>{escape(NAME)}: {date:%b} {date.day}, {date.year}</dc:title><dc:language>en-US</dc:language><dc:creator>{escape(NAME)}</dc:creator>
<dc:date>{issue["date"]}</dc:date><meta property="dcterms:modified">{now:%Y-%m-%dT%H:%M:%SZ}</meta><meta name="cover" content="cover-img"/></metadata>
<manifest>{manifest}<item id="css" href="style.css" media-type="text/css"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
<item id="cover-img" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>{images}</manifest>
<spine toc="ncx">{"".join(f'<itemref idref="{f.split(".")[0]}"/>' for f in spine)}</spine></package>"""

    out = ROOT / "issues" / f"{issue['date']}.epub"
    out.parent.mkdir(exist_ok=True)
    pick = [lead] + [s for x in list(SECTIONS)[1:3] for s in [t for t in issue["stories"] if t["section"] == x][:1]] + issue["stories"][1:2]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/content.opf", opf)
        z.writestr("OEBPS/toc.ncx", ncx)
        z.writestr("OEBPS/style.css", CSS)
        z.writestr("OEBPS/cover.jpg", cover(date_line, pick if lead["ids"][0] in pics else pick + [s for s in issue["stories"] if s not in pick], WORK / "photos" / pics[lead["ids"][0]]["file"] if lead["ids"][0] in pics else None))
        for p in pics.values():
            z.write(WORK / "photos" / p["file"], "OEBPS/" + p["file"], zipfile.ZIP_STORED)
        for p, c in pages.items():
            z.writestr("OEBPS/" + p, c)
    used_items = [{k: v for k, v in items[i].items() if k != "blurb"} for i in dict.fromkeys(i for s in issue["stories"] + issue["briefs"] for i in s["ids"])]
    out.with_suffix(".json").write_text(json.dumps({**issue, "sources": used_items, "skipped": failed}, indent=1, ensure_ascii=False))
    print(f"{out}  {len(issue['stories'])} stories, {len(issue['briefs'])} briefs, {n_words} words, {minutes} minutes, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    build()
