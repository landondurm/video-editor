# Publish: approved exports → Instagram, stats later

> **Status (2026-12-10): built, tested locally only, never run against Instagram.** See TODO.md before the first real run.

Optional, after Export (step 7). Posting goes through **Composio** (CLI at `~/.local/bin/composio`, logged in once with
`composio login`; Instagram connected with `composio link instagram`). **Nothing runs in the background**: when the user
says **"publish what's due"**, run

```
python3 workflows/publish/publish.py due
```

which posts every queued video whose time has come and pulls every stats check that's due. That is the only command
that posts, and it posts only what was queued.

## Queue a video

```
python3 workflows/publish/publish.py queue <export.mp4> --at "2026-12-12 09:00" --caption "…"   [--account <alias>] [--no-feed]
python3 workflows/publish/publish.py list
```

**The gate.** A video is queued only if its exact bytes (SHA-256) match a storyboard review in which every beat is
approved; `serve.py` records the video's SHA-256 when the review is saved. The check runs again right before upload. A
re-render or re-encode after approval, a flagged or unreviewed beat, or no review → refused. The approved bytes are copied
to `projects/_publish/media/` at queue time, so later edits to the job can't change what posts.

## Accounts

`publish.py accounts` lists connected Instagram accounts. To post to another account: `composio link instagram --alias
<name>` (log in as that account; it must be a Business or Creator account linked to a Facebook Page), then queue with
`--account <name>`. Without `--account`, the default connected account is used. The account is fixed at queue time.

## What Instagram can and can't do here

- **Scheduling:** Instagram's API has no scheduling; the time is kept in the queue and honoured when "publish what's due" runs.
- **Drafts / private posts:** not possible through the API. `due --stop-before-publish` uploads the video as an unpublished
  container (processed by Instagram, invisible, expires after 24 h) and stops: the safe test. Running `due` later within
  23 h publishes that container; after that it uploads again.
- **Trial reels:** Meta's API supports them (`trial_params`, since Dec 2025), but Composio's upload tool doesn't pass that
  parameter. Not wired yet; see TODO.md.
- **Upload path:** Composio puts the file on a temporary public URL so Instagram can fetch it.

## Stats

On publish, stats pulls are queued for **3 and 7 days** later and run on the next "publish what's due" after they're due:
views, reach, likes, comments, saves, shares, total interactions, average watch time and total watch time. Each snapshot is
logged in `projects/<job>/posts.json` next to the post's **hook structure** (variation, hook arrangement, opening line,
hook-card/title copy, and the context → lean → snapback parts when a hook pass ran), and as a row in
`projects/_publish/stats.csv` for comparing hooks across videos.
