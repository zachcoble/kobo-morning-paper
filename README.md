# Your own morning newspaper, on a Kobo

Wake up, tap **Sync now** on your Kobo e-reader, and a fresh newspaper about the things you like is waiting. Claude, an AI,
reads the news overnight and writes it for you.

![Six pages from a sample paper: a cover with a photo, a front page, and US, tech and IT news sections](issues/2026-12-28-preview.png)

*Pages from a sample paper. Yours covers the topics you pick.*

## What you get

- **A new paper every morning**, in your Kobo's My Books, like any other book.
- **About a 15-minute read**, in plain words, with color photos.
- **Your topics.** More science, less politics, shorter, longer: just ask.
- **Nothing to leave running.** It's made online while you sleep, even with your computer off.
- **Links to the original articles.** AI can get things wrong, so check anything important.

## How it works

1. **Collect.** Early each morning, it gathers new stories from about 20 free news sites.
2. **Write.** Claude picks the best ones and writes short summaries.
3. **Deliver.** You tap **Sync now**, and the paper downloads to your Kobo over Wi-Fi.

## What you need

| | Cost | What it's for |
|---|---|---|
| A Kobo e-reader | You own it | Reading the paper. Only tested on a Clara Colour so far |
| A computer and USB cable | You own them | Setting it up |
| [Claude Pro](https://claude.com/pricing) | $20 a month | Writing the paper |
| [GitHub](https://github.com/signup) account | Free | Making the paper each morning |
| [Cloudflare](https://dash.cloudflare.com/sign-up) account | Free | Holding the paper until your Kobo picks it up |

## Set it up

**You don't need to know how to code.** Claude Code is an app that can do the technical steps on your computer for you.

1. Install [Claude Code](https://code.claude.com/docs) and sign in with your Claude account.
2. [Download this project](../../archive/refs/heads/main.zip) and unzip it.
3. Open the unzipped folder in Claude Code.
4. Copy this, paste it in and press Enter:

```
Read SETUP.md in this folder and help me set up my own daily Kobo newspaper.
I'm not technical, so do the technical steps yourself and explain each one in plain words.
Stop and wait when you need me to sign in, make a choice or plug in my Kobo.
Never ask me to paste a password or key into this chat.
```

Claude will stop when it needs you to pick topics, sign in, copy four keys into GitHub's website or plug in your Kobo.

> **This is new, so expect a few bumps.** No beginner has done the whole setup yet, and it's only been tested on Linux, not
> Windows or Mac. If you get stuck, tell Claude what you see on the screen.

Comfortable with a terminal? Use the [technical guide](MANUAL.md) instead.

## Good to know first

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
[Turn it off](MANUAL.md#turn-it-off).

**Can I share my paper?**
Please don't. It summarizes other people's reporting and is meant for your own reading. Keep its web address private too.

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
