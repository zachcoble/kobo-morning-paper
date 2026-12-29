#!/usr/bin/env python3
"""Put the newest paper on a private web page that the Kobo's own browser can open.

  publish.py            build the page in work/site
  publish.py --deploy   build it and put it on your free Cloudflare account

The page is plain files with no code. Its address has a secret part, kept outside the project,
so only people you give it to can find it. Treat the address like a password.
"""
import datetime as dt, json, os, re, secrets, shutil, subprocess, sys, zipfile
from html import escape
from pathlib import Path

import build, kepub

SITE = build.WORK / "site"
SECRET = Path(os.environ.get("KOBO_DAILY_PATH_FILE", "~/.local/share/kobo-daily/page-path")).expanduser()
WORDS = """amber anchor apple aspen atlas autumn badger bamboo barley basil beacon birch bison breeze bridge bronze
butter canyon carbon cedar cherry cinder clover cobalt comet copper coral cotton coyote cricket crystal dahlia desert
dragon eagle ember falcon feather fennel fern fiddle forest fossil galaxy garden ginger glacier granite harbor hazel
heron hickory honey indigo island ivory jasper juniper kettle lantern lemon lilac lizard lotus magnet maple marble
meadow mint mocha moss nectar nickel nutmeg oak ocean olive onyx orbit orchid otter owl panda paper pearl pebble
pepper pine planet plum pollen poppy prairie pumpkin quartz rabbit raven river robin rocket saddle saffron sage salmon
sierra silver sparrow spruce summit sunset thistle thunder tiger timber topaz tulip turtle valley velvet violet walnut
willow winter zebra zephyr""".split()


def new_path():
    """About 35 bits: words are far easier to type on a Kobo than random letters."""
    return "-".join([*(secrets.choice(WORDS) for _ in range(3)), f"{secrets.randbelow(10000):04}"])


def path():
    if "KOBO_DAILY_PATH" in os.environ:
        given = os.environ["KOBO_DAILY_PATH"].strip()
        if not re.fullmatch(r"[a-z0-9-]{12,}", given):
            sys.exit("KOBO_DAILY_PATH must be only the last part of your address, like word-word-word-1234.")
        return given
    if not SECRET.exists():
        SECRET.parent.mkdir(parents=True, exist_ok=True)
        SECRET.touch(mode=0o600)
        SECRET.write_text(new_path())
    return SECRET.read_text().strip()


def page(name, day, file):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta name="robots" content="noindex,nofollow"><title>{escape(name)}</title></head>
<body style="font-family:serif;text-align:center;margin:0;padding:20px">
<h1 style="background:{build.INK};color:#fff;padding:20px 5px;margin:0 0 20px">{escape(name)}</h1>
<p style="font-size:1.3em">{escape(day)}</p>
<p><a href="{escape(file)}" style="display:block;border:4px solid #000;padding:35px 10px;font-size:1.7em;font-weight:bold;color:#000">
Download today's paper</a></p>
<p style="font-size:1.1em">Then go back to your Kobo's Home screen and open My Books.</p>
</body></html>
"""


def hide(text):
    """Cloud logs can be read later, so they never show the private address."""
    return re.sub(r"[\w.-]+\.workers\.dev", "(site)", (text or "").replace(path(), "(private)"))


def main():
    sync = build.SETTINGS["sync_button"]  # off: only a page. on: also a small program that answers the Kobo's Sync button
    issue = max((build.ROOT / "issues").glob("*.epub"))
    day = dt.date.fromisoformat(issue.stem)
    file = re.sub(r"\W+", "-", build.NAME) + f"-{issue.stem}.epub"
    shutil.rmtree(SITE, ignore_errors=True)
    folder = SITE / path()
    folder.mkdir(parents=True)
    shutil.copyfile(issue, folder / file)
    if sync:
        # what the Kobo's Sync button needs (see sync/worker.js)
        kepub.convert(issue, folder / "paper.kepub.epub")
        with zipfile.ZipFile(issue) as z:
            (folder / "cover.jpg").write_bytes(z.read("OEBPS/cover.jpg"))
        (folder / "papers.json").write_text(json.dumps({"name": build.NAME, "keep_days": build.SETTINGS["keep_days"], "paper": {
            "date": issue.stem, "title": f"{build.NAME}: {day:%b} {day.day}, {day.year}", "author": build.NAME,
            "description": f"Your paper for {day:%A, %B} {day.day}.", "file": "paper.kepub.epub",
            "size": (folder / "paper.kepub.epub").stat().st_size}}))
    (folder / "index.html").write_text(page(build.NAME, f"{day:%A, %B} {day.day}, {day.year}", file))
    (SITE / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (SITE / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n  Cache-Control: no-cache\n"
                                  f"/:key/{file}\n  Content-Type: application/epub+zip\n  Content-Disposition: attachment; filename=\"{file}\"\n"
                                  "/:key/paper.kepub.epub\n  Content-Type: application/epub+zip\n")
    config = build.WORK / "wrangler.json"
    setup = {"name": "morning-paper", "compatibility_date": "2026-12-01", "workers_dev": True, "preview_urls": False,
             "observability": {"enabled": False}, "assets": {"directory": "./site"}}
    if sync:
        setup["main"] = "../sync/worker.js"
        setup["assets"]["binding"] = "ASSETS"
    config.write_text(json.dumps(setup))
    print("Page ready for", issue.stem)
    if "--deploy" in sys.argv:
        cloud = bool(os.environ.get("CI"))
        r = subprocess.run(["npx", "--yes", "wrangler@4.177.0", "deploy", "--config", str(config)], text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT if cloud else None)
        url = re.search(r"https://\S+\.workers\.dev", r.stdout or "")
        if r.returncode or not url:
            sys.exit((hide(r.stdout) if cloud else r.stdout or "") + "\nIt was not published.")
        if cloud:
            print("Published.")
            return
        print("\nPublished. Your private page:\n\n   " + f"{url[0]}/{path()}/\n")
        if sync:
            print("For the Kobo's api_endpoint line, use the same address without the last slash.")


if __name__ == "__main__":
    main()
