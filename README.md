# kobo-daily

A daily newspaper for a Kobo e-reader, written by Claude. It reads about 20 free news feeds, picks and summarizes the
best stories, and puts a color issue with photos on your Kobo when you tap **Sync now**.

![Six pages of a sample issue: a cover with a photo, a front page and three colored sections](issues/2026-12-28-preview.png)

## What you get

- **A new paper every morning.** Tap **Sync now** on your Kobo and it appears in My Books, like any other book.
- **About a 15-minute read.** Short stories in plain words, with photos and colored sections.
- **The topics you choose.** Ask for more science, less politics, a shorter paper or your favorite news sites.
- **Nothing running at home.** GitHub makes the paper while you sleep, with your computer off.
- **Links to the original articles.** Claude can get things wrong, so check anything important.

> **Unofficial.** This isn't made or supported by Kobo. The Sync button part has been tested on one Kobo Clara Colour
> (software 4.46.23852). It sends your Kobo's sync and sign-in requests through your own Cloudflare account. If you'd
> rather not do that, use the [download page](#without-the-sync-button) instead.

## What it costs

| | |
|---|---|
| Claude Pro plan | $20 a month. One paper used at most about 4% of a 5-hour limit in the one run measured |
| Cloudflare account | Free. Holds your newest paper |
| GitHub account | Free. Only needed to run it with your computer off |

There are no news subscriptions or API keys to buy.

## The easy way: let Claude set it up

You don't need to know how to code. Claude does the technical steps and tells you when it needs you.

1. Get [Claude Code](https://code.claude.com/docs) and sign in with your Claude plan.
2. On this page, press **Code**, then **Download ZIP**, and unzip it.
3. Open the unzipped folder in Claude Code.
4. Paste this and press Enter:

```
Read SETUP.md in this folder and help me set up my own daily Kobo newspaper.
I'm not technical, so do the technical steps yourself and explain each one in plain words.
Stop and wait when you need me to sign in, make a choice or plug in my Kobo.
Never ask me to paste a password or key into this chat.
```

Your part is to pick your topics, sign in to Cloudflare and GitHub, paste four keys into GitHub's website, and plug in the
Kobo once.

**This way is new.** No beginner has tried it from start to finish yet, and the project has only been tested on Linux.
Expect some bumps, especially on Windows or a Mac.

## Set it up yourself

You need Python 3.12 or newer, [Node.js](https://nodejs.org) 22.19 or newer, and
[Claude Code](https://code.claude.com/docs). Run `claude` once to sign in. Make a free
[Cloudflare account](https://dash.cloudflare.com/sign-up) too. This has only been tested on Linux.

1. Download this project, open a terminal in its folder and run `pip install -r requirements.txt`.
2. Open `settings.json`. Change the name, time zone, reader, sections and news sources to suit you.
3. Run `python3 daily.py`. After several minutes, today's paper is in `issues/`.
4. In the Cloudflare dashboard, open **Workers & Pages** once so it gives you a `workers.dev` name.
5. Run `python3 publish.py --deploy`. Approve Cloudflare in your browser. It prints your private address, which
   ends in something like `word-word-word-1234`.

**Keep that address private.** Anyone who has it can open your paper. Don't post it or show it in a screenshot.

## Connect the Kobo

You do this once, with a USB cable.

1. Plug the Kobo into a computer and tap **Connect**.
2. Find the file `.kobo/Kobo/Kobo eReader.conf` on it. The `.kobo` folder is hidden, so turn on hidden files.
3. **Make a backup.** Copy the file somewhere private. It can hold your Kobo sign-in, so never share it.
4. Open the file in a plain text editor and find the line that starts with `api_endpoint=`. Write down what it says. It's
   normally `api_endpoint=https://storeapi.kobo.com`.
5. Change only that line, to `api_endpoint=` followed by your private address. Start with `https://` and leave off
   the last slash. Save.
6. Eject the Kobo, unplug it and tap **Sync now**. The paper appears in My Books.

After that, run steps 3 and 5 of the setup for each new paper, or let GitHub do it.

## Run it with your computer off

1. Put a **private** copy of this project on your own GitHub account, with your `settings.json`.
2. In that copy, open **Settings > Secrets and variables > Actions** and add four secrets:

| Secret | Where to get it |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Run `claude setup-token` in a wide terminal window. It uses your Claude plan and lasts a year |
| `CLOUDFLARE_API_TOKEN` | Cloudflare dashboard > API Tokens > Create Custom Token. Give it one permission, **Workers Scripts: Edit**, on your account only |
| `CLOUDFLARE_ACCOUNT_ID` | Your Cloudflare dashboard |
| `KOBO_DAILY_PATH` | Only the last part of your private address, like `word-word-word-1234` |

   **Copy the whole Claude token.** A narrow window splits it across lines. If you save only part of it, the run fails
   with "401 OAuth access token is invalid". Join the lines with no spaces and save the secret again.

3. Open **Actions > Make the paper > Run workflow**. Without the secrets, it only checks the news sources.
4. For a paper every morning, turn on the schedule near the top of `.github/workflows/paper.yml`. The time is in UTC.

### If a morning fails

GitHub emails you when a run fails, if your notification settings allow it. You can also look under **Actions**: a red
mark means no new paper went out. Open that run to see which step stopped, then press **Run workflow** to try again.

Nothing breaks on the Kobo. **Sync now** just brings nothing new, and the last paper stays where it is.

## Without the Sync button

Open your private address in the Kobo's web browser and tap **Download today's paper**. It lands in My Books. If you
only want this, set `sync_button` to `false` in `settings.json` and skip the USB steps.

## Turn it off

Do these in order. If you delete the Cloudflare part first, your Kobo can't sync at all.

1. Plug the Kobo in and put the old `api_endpoint` line back. Change only that line, because the rest of your backup
   may be out of date. Eject it and tap **Sync now** to check it still works.
2. Remove the schedule from your GitHub copy, or delete the copy.
3. In the Cloudflare dashboard, delete the Worker called `morning-paper`.
4. Delete the Claude and Cloudflare tokens you made.

## Known limits

- **Kobo could break Sync at any time** with an update. The download page would still work.
- **Not checked on a Kobo yet:** store purchases, syncing other books, and taking old papers off by themselves. Papers
  should come off after `keep_days` (30), but only ones that Sync delivered.
- **One paper per date.** If you remake a paper, Sync won't replace the copy your Kobo already has. The download page has
  the new one.
- **Some sites don't allow automated reading.** Their stories can only be short briefs from the feed.
- **X isn't included.** Reading posts through its API costs money, and scraping breaks its rules.
- **Keep your papers to yourself.** They summarize other people's reporting and are meant for personal reading.

## How it works

```
news feeds -> fetch.py -> Claude picks and writes -> build.py checks and builds -> publish.py -> Sync now
```

| File | What it does |
|---|---|
| `settings.json` | Everything you might want to change |
| `SETUP.md` | The steps Claude follows when it sets this up for you |
| `CLAUDE.md` | The writing rules Claude follows |
| `daily.py` | Makes a whole paper: fetch, choose, write, check, build |
| `fetch.py` | Reads the feeds and articles. Skips what `robots.txt` doesn't allow |
| `photos.py` | Finds free-to-use photos on Wikimedia Commons |
| `build.py` | Checks the writing and makes the e-book |
| `kepub.py` | Converts it to the Kobo's own format |
| `publish.py` | Puts the newest paper on your Cloudflare account |
| `sync/worker.js` | Answers the Sync button, and passes everything else on to Kobo without storing or logging it |
| `preview.py` | Draws the pages at Kobo size, using Google Chrome |

**Safety checks.** Claude gets news as plain text and has no tools: no commands, no files, no network. Names, dates and
links come from the feeds, not from Claude. The build rejects a story with no source or with copied sentences, and the
daily run drops any story with a number its source doesn't contain.

Run the tests with `python3 tests/test_paper.py` and `node --test tests/test_sync.mjs`.

## Credits

- **Sample issue photos:** [Havana Port](https://commons.wikimedia.org/wiki/File:Havana_Port_(40389777970).jpg) by kuhnmi,
  [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), cropped with stronger colors.
  [Nor'easter satellite image](https://commons.wikimedia.org/wiki/File:March_2017_nor%27easter_2017-03-13_1745Z.png)
  by NOAA, public domain.
- **Photos in your own papers** are Creative Commons or public domain, credited under each one.
- **Sync:** [Calibre-Web](https://github.com/janeczku/calibre-web) and Calibre-Web Automated showed how the Kobo's sync
  works. This is a separate program and includes none of their code.
- **Font in the sample:** Noto Serif, under the SIL Open Font License. No fonts are included here.

## License

[MIT](LICENSE). The sample photos keep their own licenses, listed above.

Kobo is a trademark of Rakuten Kobo Inc. This project isn't connected with them.
