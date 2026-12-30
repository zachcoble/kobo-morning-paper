![Your own morning newspaper: pick topics, tap Sync, read. Three e-readers show pages from a sample paper](docs/hero.jpg)

# Kobo Morning Paper

I wanted to wake up, grab my Kobo and read a newspaper made for me. So I built one with Claude Code.

You pick the topics. Claude reads the news and writes a 15-minute paper. You tap **Sync now**, and it's on your Kobo.

**Runs on:** a Kobo, a $20/month Claude Pro plan, and free GitHub and Cloudflare accounts. No server and no separate API bill.

**[Download](../../archive/refs/heads/main.zip)** &nbsp;/&nbsp; **[Set it up](#make-your-own)** &nbsp;/&nbsp; **[Technical guide](MANUAL.md)**

## Why I made it

I saw people on Twitter making their own newspapers and wanted one for my e-reader. I had a few rules:

- **It has to look like a real newspaper.** Color, photos, sections and a front page, not a wall of text.
- **It has to be easy.** Tap **Sync now** and there's a new paper. That's it.
- **It has to work anywhere.** My first version ran on a server at my house. I scrapped that, so now nothing has to stay on
  at home.
- **Other people should be able to copy it,** even if they've never written a line of code.

Mine is called *The Morning Uplink*, and it covers US news, tech and AI, and homelab stuff. Name yours whatever you want and
fill it with whatever you're into.

## How it works

1. **It collects.** New stories come in from about 20 free news sites.
2. **Claude writes.** It picks the best ones and sums them up in plain words, with a link to every source.
3. **You read.** Tap **Sync now** and the paper shows up like any other book.

Once it's set up, it can run every morning by itself, even with your computer off.

## What you need

- A Kobo e-reader and its USB cable
- A computer for the setup
- A [Claude Pro](https://claude.com/pricing) plan, $20 a month. This is the only thing you pay for
- A free [GitHub](https://github.com/signup) account, which runs it each morning
- A free [Cloudflare](https://dash.cloudflare.com/sign-up) account, which delivers the paper to your Kobo

## Make your own

You don't need to know how to code. Claude Code does the technical steps and stops when it needs you.

1. Install [Claude Code](https://code.claude.com/docs) and sign in with your Claude account.
2. [Download this project](../../archive/refs/heads/main.zip) and unzip it.
3. Open the unzipped folder in Claude Code.
4. Paste this and press Enter:

```
Read SETUP.md in this folder and help me set up my own daily Kobo newspaper.
I'm not technical, so do the technical steps yourself and explain each one in plain words.
Stop and wait when you need me to sign in, make a choice or plug in my Kobo.
Never ask me to paste a password or key into this chat.
```

## Make it yours

You're not stuck with my version, or with your first one. To change your paper, open your project folder in Claude Code and say
what you want in plain words:

```
Read "Changing it later" in SETUP.md. I want to change my newspaper:
more science, less politics, and make it a 10-minute read.
```

Swap in your own changes. A few ideas:

- **Topics:** "Add a sports section" or "Drop the homelab section"
- **News sites:** "Add my local paper" or "Stop using The Verge"
- **Length and photos:** "Make it 5 minutes" or "Use fewer photos"
- **Look:** "Call it The Daily Zach" or "Make the tech section purple"
- **Time:** "Have it ready by 6 AM"

Your next new paper will have the changes. Like doing it by hand? Almost everything is in [`settings.json`](settings.json), and
the [technical guide](MANUAL.md#change-your-paper) explains each setting.

## Before you try it

This is brand new. I've only tested it on my own setup: Linux and a Kobo Clara Colour. It isn't made by Kobo.

It changes one setting on your e-reader, so syncing goes through your own Cloudflare account. You can undo it. I haven't tested
buying books or syncing your other books with it yet. [Here's exactly what it changes](MANUAL.md#common-questions), and how to
skip that part.

Claude can also get a story wrong, so check the source on anything important.

If you try it and get stuck, [tell me where](../../issues). I want to make this easier.

**Zach Coble** &nbsp;/&nbsp; [GitHub](https://github.com/zachcoble) &nbsp;/&nbsp; [X](https://x.com/ZachCoble)

## Credits

- **Eclipse photo in the picture above:** [Thomas Shahan](https://commons.wikimedia.org/wiki/File:4-8-2024_total_solar_eclipse_totality_w-_corona_and_plasma_-_Heavener,_Oklahoma_-_Flickr_-_Thomas_Shahan_3.jpg),
  [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), cropped with stronger colors. The pages are from a real sample
  paper with its name changed and stories reordered, and the e-readers are drawn.
- **Photos in your own papers** are Creative Commons or public domain, credited under each one.
- **Sync:** [Calibre-Web](https://github.com/janeczku/calibre-web) and Calibre-Web Automated showed how the Kobo's sync
  works. This is a separate program and includes none of their code.
- **Font in the sample:** Noto Serif, under the SIL Open Font License. No fonts are included here.

## License

[MIT](LICENSE). The eclipse photo keeps its own license, listed above.

Kobo is a trademark of Rakuten Kobo Inc. This project isn't connected with them.
