# Guided setup

These are instructions for Claude Code. The person asked you to help them set up their own daily Kobo newspaper.
MANUAL.md has the same steps in more detail. Read it, `settings.json` and `.github/workflows/paper.yml` first.

## How to help

- Assume the person has never used a terminal. Do the technical steps yourself and use plain, short sentences.
- Go one stage at a time. Say what you're about to do and why, then check that it worked before moving on.
- Stop and wait when you need them: sign-ins, keys, choices, plugging in the Kobo, and every "ask first" below.
- **Never ask for a password, token or key in the chat, and never print one.** They paste keys straight into GitHub's
  website. Don't run `claude setup-token` yourself, because it shows the key.
- Never print the contents of `Kobo eReader.conf`. It can hold their Kobo sign-in.
- Never turn on anything that costs money. They need a Claude plan ($20 a month) and free Cloudflare and GitHub accounts.
- This has only been tested on Linux and one Kobo Clara Colour. On Windows or a Mac, say so at the start and expect
  to solve small problems.
- If something fails, explain it plainly and fix the cause. Don't skip a check or guess.

## Stage 1: Get ready

1. Check for Python 3.12 or newer, Node.js 22.19 or newer, and that `claude` runs in a terminal. Ask before installing
   anything.
2. Install what `requirements.txt` lists, in a virtual environment if the system needs one.
3. Run both sets of tests (the commands are in MANUAL.md).

## Stage 2: Make it theirs

1. Ask what to call the paper, what topics they like, what to leave out, how many minutes they want to read, and what
   time they wake up and where.
2. Update `settings.json`. For new sources, use only official RSS or Atom feeds and check that each one loads with
   `python3 fetch.py feeds`. Every source's `section` must match one of the `sections`.
3. Run `python3 daily.py`. It takes several minutes and uses some of their Claude plan. If it says "Not logged in", have
   them run `claude auth login` in their own terminal.
4. Show them the result in `issues/` and ask what to change.

## Stage 3: Put it online

1. Have them make a free Cloudflare account and open **Workers & Pages** in its dashboard once, so it gives them a
   `workers.dev` name.
2. Have them run `npx wrangler@4.177.0 login` in their own terminal, in this folder, and approve it in the browser.
3. **Ask first:** say that `python3 publish.py --deploy` puts the paper on a hidden page on their Cloudflare account, and
   that it would replace a Worker called `morning-paper` if they already have one. Then run it.
4. It prints their private address. Tell them to treat it like a password and never post it.
5. Have them open the address in a browser to check it.

## Stage 4: Connect the Kobo

1. **Ask first.** Explain that the Kobo's sync and sign-in requests will go through their own Cloudflare account, that
   Kobo doesn't support this, that an update could break it, and that it can be undone. If they'd rather not, set
   `sync_button` to `false`, publish again and show them how to use the page in the Kobo's browser. Then skip to stage 5.
2. Have them plug in the Kobo and tap **Connect**. Find `.kobo/Kobo/Kobo eReader.conf` on it.
3. Copy that file to a private folder outside this project, readable only by them. Tell them where it is.
4. Change only the `api_endpoint=` line, to their private address with `https://` and no slash at the end. Compare the
   file with the backup and confirm that exactly one line changed, without printing the other lines.
5. Eject the Kobo safely and tell them when it's safe to unplug.
6. Have them tap **Sync now**. The paper should appear in My Books. If not, put the old line back before anything else.

## Stage 5: Run it every morning

1. Have them make a free GitHub account and sign in with `gh auth login` in their own terminal. Ask before installing `gh`.
2. **Ask first,** then put this project in a new **private** repo on their account. If the folder already points to the
   project it came from, make their own repo the one you push to. Check that the repo is private before pushing.
3. Have them open **Settings > Secrets and variables > Actions** in that repo and add the four secrets from the table in
   MANUAL.md, one at a time. Tell them where each one comes from. For `KOBO_DAILY_PATH`, they copy the last part of
   their private address, with no slashes.
4. **Ask first,** then run the **Make the paper** workflow once and watch it finish. A paper with today's date won't come
   again through Sync if the Kobo already has one, so check the page instead.
5. **Ask first,** then turn on the schedule in `.github/workflows/paper.yml`. The time is in UTC, so work it out from where
   they live. Aim for about three hours before they wake up, because GitHub can start late. Mention that the time
   shifts by an hour when the clocks change.

## Finish

Tell them, in a few lines: when the paper comes, to tap **Sync now**, what happens if a morning fails, how to ask for
changes, that the Claude token lasts a year, and where MANUAL.md explains how to turn it all off.

## Changing it later

Use this part when the person already has a working paper and wants to change it. Skip the stages above.

1. Work out what they want, and ask only if it's unclear. "Change your paper" in MANUAL.md says where each setting lives.
2. Change only what they asked for. Likes and dislikes go in `reader` in `settings.json`. If they want more or less politics,
   also change the line about it in `daily.py`.
3. For a new news site, use only its official RSS or Atom feed and check that it loads with `python3 fetch.py feeds`. If it has
   none, say so and suggest one that does. If a section is removed, move or remove its sources too.
4. For a new time, change the schedule in `.github/workflows/paper.yml`. It's in UTC. Aim for about three hours early.
5. Run both sets of tests, then show them what changed in plain words.
6. Offer a preview with `python3 daily.py --force`. It takes several minutes and uses some of their Claude plan.
7. **Ask first,** then commit and push to their own **private** repo, so the next morning's paper uses it. Check that the repo
   is theirs and private. If they don't use GitHub for this, the change applies the next time they run `daily.py`.
8. Tell them when they'll see it. A paper already on the Kobo won't change.
