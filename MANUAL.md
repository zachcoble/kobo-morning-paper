# The technical guide

This page is for people who are comfortable with a terminal. **New to this? Go back to the [front page](README.md).** Claude
can do most of these steps for you.

## Common questions

**Is this made by Kobo?**
No. It's an unofficial hobby project, and a Kobo update could break it.

**What does it change on my Kobo?**
One line in a settings file, so that **Sync now** also checks for your paper. Your Kobo's sync and sign-in requests then go
through your own Cloudflare account on their way to Kobo. The project doesn't store or log them.

**Will my other books still work?**
Buying books and syncing other books haven't been tested with this yet.

**Can I skip that change?**
Yes. You can download the paper in the Kobo's web browser instead. Tell Claude you don't want the Sync button.

**Can I undo it?**
Yes. Put that one line back **before** you delete anything on Cloudflare, or your Kobo can't sync. The steps are in
[Turn it off](#turn-it-off).

**Can I share my paper?**
Please don't. It summarizes other people's reporting and is meant for your own reading. Keep its web address private too.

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

## Change your paper

Edit `settings.json`:

| Setting | What it changes |
|---|---|
| `name` | The name on the cover |
| `timezone` | Which day counts as today, like `America/Chicago` |
| `minutes` | How long the paper takes to read |
| `reader` | Who you are, what you like and what to leave out, in plain words. This matters most |
| `model` | Which Claude model writes it. Bigger ones use more of your plan |
| `photos` | The most photos in one paper |
| `keep_days` | How many days a paper stays before Sync takes it off |
| `sync_button` | `true` for **Sync now**, `false` for only the download page |
| `sections` | Each section's title and color. Dark colors look best |
| `sources` | The news feeds. Each one's `section` must match one of your `sections` |
| `max_age_hours` | How old a story can be |

- **Tone and writing rules** are in `CLAUDE.md`. The limit on politics, about a third of the paper, is in `daily.py`.
- **The time it runs** is near the top of `.github/workflows/paper.yml`, in UTC.
- **Check new feeds** with `python3 fetch.py feeds`.

If GitHub makes your paper, commit and push the change to your own private copy, or it will keep using the old settings. You'll
see it in the next day's paper.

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
