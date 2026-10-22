# founder-video — job notes

Xtimates founder video with Brent. Shot 2026-10-21 on one camera (Sony, 4K UHD 3840×2160 HEVC
Main10 4:2:0, 59.94 fps NDF, 2-ch 48 kHz PCM; both channels carry the same mic). Three parts:
scripted open → four interview answers → close. Edited for **free DaVinci Resolve**: no MCP and
nothing installed into Resolve. The handoff is FCPXML via `workflows/script-takes.py`.

## Status (2026-10-21)

- ✅ Main timeline + short-form selects exported (approved). Nothing rendered.
- ⏳ **Pickups needed** (placeholders are in the timeline, each carrying a purple `PICKUP` marker):
  1. **Line 8, the guarantee:** "If we don't hit it in your first 45 days, you get back every
     dollar you paid us." The only word-for-word read (C0129 1:41.9) is rushed: 6.2 syllables/s
     against 4.3–4.6 for the lines either side. Every slower read drops "us", so none of them can
     substitute. Get one clean, unhurried read with "us".
  2. **Line 10:** "We've built businesses across a lot of industries, and it's the same everywhere.
     Owners make good decisions when they can see their numbers." The read (C0130 2:09) opens with
     a false start ("We've built the business— we've built…") and a 1.0 s pause. The placeholder
     starts at his restart and tightens the pause to about 0.2 s; it's a mid-sentence edit.
- ⏳ In Resolve: clip gain, punch-ins (from the JOIN markers), on-screen text, end card.
- **Pickups are dropped in by hand. Do NOT re-export the main timeline:** finishing work (gain,
  punch-ins, text) lives only in Resolve. See "When the pickups arrive" below.

## Files

| Path | What |
|---|---|
| `raw/C0127–C0131.MP4` | Verified copies of the card (SHA-256 matched; card never written) |
| `script.txt` | What Brent actually said in the approved reads (the scripted wording is in git history and `takes/review.md`) |
| `transcript/words.json` | WhisperX large-v3, word-level. Canonical; don't re-transcribe |
| `transcript/speakers.json` | Per-word speaker labels (talent vs producer), from voice fingerprints. See Lessons |
| `takes/review.md` | The full review sheet: every read of every line, interview takes, ad-libs, flags, reshoot list |
| `takes/takes-plan.{json,md}` | `script-takes.py match` output (line 1 overridden to read c) |
| `takes/main.edit.json` | **The main edit**: picks, cut points, all markers |
| `takes/selects.edit.json` | Short-form selects reel |
| `takes/founder-video-main.fcpxml` (+ `.edl`, `.markers.edl`) | Main timeline, 3:24.3, 21 clips, 46 markers |
| `takes/founder-video-selects.fcpxml` (+ `.edl`, `.markers.edl`) | Selects, 1:18.6, 4 clips with 1 s gaps |

`main.edit.json` reproduces the exported timeline (`build --edit … --dry-run` shows it), but **once
finishing has started in Resolve, never re-import a rebuilt timeline over it**. Changes from then
on are hand edits (see below).

## When the pickups arrive (hand drop-in, no re-export)

1. **Copy** the pickup clips off the card into `pickups/<date>/raw/` (copy, never move; verify
   size + SHA-256 against the card). Keep them out of the job's own `raw/`, so the main transcript
   and `takes-plan.json` stay exactly as exported.
2. **Transcribe only the pickups:** `bash .claude/skills/rough-cut/scripts/transcribe.sh
   projects/founder-video/pickups/<date>`. That writes `pickups/<date>/transcript/words.json`; the
   main `transcript/words.json` is untouched.
3. **Pick the best read of each.** Put the two lines in `pickups/<date>/script.txt` and run
   `uv run workflows/script-takes.py match projects/founder-video/pickups/<date>`. Then:
   - Run `workflows/speakers.py` on the pickups folder if the producer talked.
   - Line 8 must contain **"…every dollar you paid us"**. Reject any read without "us".
   - Check pace against the neighbours. Line 8's target is ≈ 4.3–4.6 syllables/s (the placeholder
     was 6.2).
4. **Report to the user, for each pickup:**
   - the clip name and **source in/out timecode**: the file's embedded timecode plus the padded
     in/out, frame-accurate at 59.94. That's what Resolve's source viewer shows.
   - **where it goes:** the placeholder it replaces, by record timecode (table below), plus the
     length difference in frames. Everything after it shifts by that amount if it's
     ripple-inserted, so recheck the text, punch-ins and markers downstream.
   - **clip gain** to match the clips around it (method below).
5. Update this file: pickups done, which read went where, and the gain applied.

**Placeholders in the exported main timeline** (record TC, 59.94 NDF, timeline starts 01:00:00:00):

| Placeholder | Record in → out | Length | Current source | Neighbours |
|---|---|---|---|---|
| **Line 8** (guarantee) | 01:00:35:24 → 01:00:39:39 | 4.25 s (255 fr) | C0129 1:41.94 | line 7 before (01:00:30:29–35:24), line 9 after (01:00:39:39–43:29) |
| **Line 10** (two pieces) | 01:00:43:29 → 01:00:52:20 | 8.85 s (53 + 478 fr) | C0130 2:10.05 + 2:11.61 | line 9 before, line 11 after (01:00:52:20–54:16) |

Line 10 replaces **both** pieces ("we've built" + "businesses across…") with one clean read, and
the PICKUP and JOIN 8/9 markers on them go with it.

**Clip-gain matching.** Measure integrated loudness (`ffmpeg -ss <in> -t <dur> -i <clip> -map 0:a:0
-af ebur128 -f null -`) on the pickup's chosen range. Source loudness before any gain:

| Clip | Source range | Integrated loudness |
|---|---|---|
| Line 7 | C0130 0:41.52 +4.92 s | −12.7 LUFS |
| Line 8 placeholder | C0129 1:41.94 +4.25 s | −12.9 LUFS |
| Line 9 | C0130 2:00.15 +3.84 s | −11.7 LUFS |
| Line 10 placeholder | C0130 2:10.05 +8.85 s | −13.3 LUFS |
| Line 11 | C0130 2:19.97 +1.94 s | −14.8 LUFS |

Report gain as **(average of the two neighbours) − (pickup)**, and give the placeholder delta too.
If the user normalized every clip to one target (Normalize Audio Levels, e.g. −16 LUFS
independent), the instruction is simpler: normalize the pickup to the same target. Ask which
they did. Their gain only exists in Resolve.

## The edit (main, 3:24.3)

Lines 1–11 (open) → Q1 → Q2 → Q3 → Q4 → close.
- **Script changes (approved):**
  - Lines 3+4 are his combined "can't predict… system-built valuable business… leaving a lot of
    money on the table" read. He objected on camera to "you have a guess" and "glorified job" as
    offensive.
  - The scripted close ("Estimates, not leads. Guaranteed…") was dropped. The close is his
    "Estimates land inside of your dashboard… one step away from the sale" (C0131 16:41.9, with
    "Step three," trimmed). The CTA lives on the end card.
- **Line 11 is two pieces** (C0130 2:20.0 + 2:27.9). The "best" read at 2:26.6 had the
  **producer** saying "Most contractors can't." Brent's own "can't" has a falling, finished pitch.
- **In-take cleanups:**
  - Q2 2a: false start + 2.7 s pause removed ("So this is what we built." → "To create the most
    value…").
  - Q3 3a: starts at "How private equity…". The doubled "how how" had no clean cut that kept
    "helps understand"; the question card covers the lead-in.
- **Markers.** Prefix tells the type; colors only come through via the markers EDL:
  - **TEXT** (red, 4 s): Q1–Q4 question cards, the line-8 guarantee placeholder, "Elevated
    Coatings — live client dashboard", "You own your accounts and your data.", "After 45 days,
    you've seen it yourself."
  - **PICKUP** (purple): lines 8 and 10.
  - **JOIN n** (green), one at every join: alternate clips say `PUNCH IN 118%` with Inspector
    values (e.g. Zoom 1.18, Position X +24 Y −194) centred on the measured face. Y is clamped to
    the most an 18% punch-in allows. Punch-ins are markers, not baked in, because nobody has
    verified that Resolve keeps FCPXML scale on import.
  - **END CARD** (yellow): "See if your area's open, or talk to our team."
- **Join levels:** 2–4 dB steps at several joins (worst 4.1 dB at 01:35). One clip-gain pass fixes it.

## Not used, kept for later

- **Selects reel (`founder-video-selects.fcpxml`):** DoorDash analogy (C0131 2:10), levers/backhoe
  (8:05), "Unfortunately for contractors… That's why we built Xtimates." (C0130 3:29), "Hey, this
  isn't for everybody." (C0131 12:38).
- **Left out on purpose:** "What if it *does* work?…" (C0131 11:24) makes an absolute claim ("we
  know it works"). The alt close (C0131 13:18) promises a roadmap feature ("maybe next version").
- **Interview gaps the footage can't fill:** Elevated Coatings is never named. "You own your
  accounts and your data" is never said by Brent (it's covered by text markers). Q3's "money
  follows" half is never answered.
- **C0132–C0136 on the same card are a different shoot:** mic checks, then a 41-min dashboard
  walkthrough by a different presenter, with off-camera swearing near the start of C0136. Not copied.

## Lessons from this job

- **Two voices on one track.** The producer read script lines and bullet points aloud, and those
  reads look exactly like answers in a transcript. Run `workflows/speakers.py` before trusting
  any pick, and cross-check by loudness: Brent ≈ −12 dB, producer −15 to −22 dB.
- **Whisper hid a restart.** "We've built the business— we've built" came out as one 1.1 s "built".
  Re-transcribing just that window exposed it. Treat any long-span word as a possible hidden take.
- **Whisper's long-span words have fake edges.** The producer's "That's" was stamped 2 s early,
  which made the cut clip Brent's "guessing". Fixed in the tool.
- **Pace is measurable:** syllables/s against the neighbouring lines flagged line 8 before anyone
  listened.
