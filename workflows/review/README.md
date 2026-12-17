# Render review page

Every finished render opens in a local review page instead of just landing in `~/Downloads`. The page has a video
player, a timeline with a thumbnail strip, frame-accurate scrubbing, and **Comment at this frame**. Comments are saved
per version, and open comments become the change list for the next render. `finalize.sh` still makes the Downloads export copy.

## The loop
1. Render, then **`python3 workflows/review/review.py ship <job> <render.mp4> --label "v3: new hook"`**.
   This registers the render as the next version, starts the job's server (or reuses it), and opens the page on that version.
2. The user comments at frames in the page.
3. On the user's next message: **`review.py open <job>`** prints the change list: every open comment, by version then
   time, with timecode and frame. Exit 1 = there are open comments; exit 0 = none.
4. Apply them, render, and **`ship`** the new version.
5. **`review.py resolve <job> c3 c4 --in v4 --note "what changed"`** for each comment the new version fixes.

## Commands
```bash
R=workflows/review/review.py
python3 $R add     <job> <render.mp4> [--label ...]   # version only: projects/<job>/review/versions/vN.mp4 + sprite
python3 $R serve   <job> [--port 8790] [--no-open]    # foreground server on 127.0.0.1
python3 $R ship    <job> <render.mp4> [--label ...]   # add + background server (server.pid) + open #vN
python3 $R open    <job> [--json]                     # open comments = change list; exit 1 if any
python3 $R resolve <job> <id...> --in vN --note "..."
python3 $R stop    <job>                              # stop the background server
```
- **Storage** (`projects/<job>/review/`): `review.json` holds each version's number, label, source, created time,
  rational fps, duration, frames, SHA-256 and comments. Each comment has id, version, frame, time, timecode, text,
  status, created, resolved_in_version and resolution_note. Writes are atomic under a lock, and the previous file is
  kept as `review.json.bak`. Versions are APFS clones of the render (copy-on-write, no extra space). If cloning fails
  the render is hardlinked, and if that fails it is copied. The original is never moved. Adding the exact same file
  (same SHA-256) twice is refused unless you pass `--force`.
- **Frames:** frame `n` covers `[n/fps, (n+1)/fps)`. Every seek goes to the frame centre `(n + 0.5)/fps`. While the
  video plays, the readout comes from the frame actually on screen (`requestVideoFrameCallback`). When you pause, the
  page snaps to that frame. Timecode is non-drop-frame at the nominal rate (29.97 counts as 30).
- **Keys:** `←`/`→` or `,`/`.` move one frame (hold `⇧` for ten), `space` plays or pauses, and `c` comments. Drag the
  timeline to scrub. URL `#v2@f137` opens a version at a frame, and the page keeps the URL updated, so a reload
  returns you to the same place.
- You can edit or delete your own comments while they're open. Resolved comments are locked. A version's page also
  lists the comments it fixed ("Fixed in vN") and the comments still open on other versions.
- **Browser playback:** use H.264/HEVC MP4s. A ProRes `.mov` will register but Chrome can't play it.

Tested 2026-12-17 on a scratch job with two real renders (59.94 and 29.97 fps). Headless Chrome (Playwright) drove the
real page. After timeline clicks and key steps, the readout matched the frame ffprobe reports for `currentTime`, and the
pixels on screen matched that ffmpeg frame and not its neighbours. A comment was added at the frame, edited, and still
there after a reload. `open` exited 1, `resolve --in v2` succeeded, and `open` then exited 0. Test data was removed.
