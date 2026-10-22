# founder-video — job notes

Xtimates founder video with Brent. Shot 2026-10-21 on one camera (Sony, 4K UHD 3840×2160 HEVC
Main10 4:2:0, 59.94 fps NDF, 2-ch 48 kHz PCM; both channels carry the same mic). Three parts:
scripted open → four interview answers → close. Edited for **free DaVinci Resolve**: no MCP and
nothing installed into Resolve. The handoff is FCPXML via `workflows/script-takes.py`.

## Status (2026-10-22)

- ✅ **v2 delivered:** final master + upload copy rendered (see "v2 — FINAL" below). The v1 FCPXML
  timeline below is superseded by v2 for this video; it's kept for reference.
- ✅ v1: main timeline + short-form selects exported (approved).
- ⏳ **Pickups** (placeholders are in the v1 timeline, each carrying a purple `PICKUP` marker):
  1. **Line 8, the guarantee: OPTIONAL (v2, 2026-10-21).** The C0129 1:41.9 read was dropped:
     Brent looks off-camera toward the producer for all of it. v2 piece d uses **C0130 1:22.4**
     ("If we don't hit it in your first 45 days, you get back every single dollar you paid."),
     eyes on the lens throughout, cut before the producer's "Perfect." The video **ships with this
     read plus on-screen text** spanning the line: main line "Hit your number in 45 days, or every
     dollar you paid us back." and a smaller second line "Ad spend not included." If a pickup is
     ever shot (looking straight into the lens, producer standing directly behind the camera,
     saying "If we don't hit it in your first 45 days, you get back every dollar you paid us."
     with "us" required), it can replace this read and the text can drop the second line.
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

## v2 — FINAL (delivered 2026-10-22)

**Deliverables** (in `v2/final/`, copies in `~/Downloads/`; media is git-ignored):

| File | Format | Size |
|---|---|---|
| `founder-video-master.mov` | Archive master. ProRes 422 HQ, 2560×1440, 59.94 fps (60000/1001), yuv422p10le, Rec.709; audio = `founder-voice-auphonic.wav` **untouched**, 48 kHz 24-bit PCM (bit-identical over the cut), silence under the end card. −13.7 LUFS, −0.8 dBTP | 25.75 GB |
| `founder-video-upload.mp4` | Upload copy. H.264 High, 2560×1440, 59.94 fps, ~35 Mbps (max 40), yuv420p; AAC 320 kbps through a gentle true-peak limiter (192 kHz oversampled `alimiter`, limit −1.3 dBFS, `latency=1`). −13.8 LUFS, **−1.2 dBTP** | 1.14 GB |

Both: **15,741 frames = 4:22.612** (the 15,441-frame cut + a 300-frame end card), the same as the
approved preview. Audio sync: master bit-identical to the voice WAV; upload copy 0 offset at the start,
middle and end (the limiter's 5 ms lookahead showed up once as a +5 ms offset; fixed with `latency=1`).

**The edit:** `v2/pieces.json`, 21 pieces (a b c d e f g h2 i j lev k l m m2 m3 s0 s1 s2 s3 n), source
in/out per piece. Earlier rounds: `v2/pieces.round2.json`, `v2/pieces.round4.json`.

**Picture** (`render` block in pieces.json; `workflows/prerender.py`):
- Grade: contrast 1.06 at a 42 % pivot, saturation 1.05, warmth +3/−3 (Cb/Cr code values), 10-bit.
- Framing locked per piece at his median face position (no tracking moves; one slow eased pan only if
  he drifts > 4 % of the frame; none needed). One base zoom for the whole video: **1.356**, a ±3 % pulse
  (1.315–1.397) that carries across cuts (≤ 1.2 %/s; m3 holds, 1.4 s). f, g, h2 set the base (cup at
  x 310–550 there). The cup is cropped out of every piece.
- Final render: from the 4K originals at **2560×1440** (the crop is ~2,750–2,900 px wide; no upscale),
  ProRes 422 HQ pieces in `v2/processed-1440p/`, overlays in `v2/overlays-1440p/`.

**Voice:** `v2/audio/founder-voice-auphonic.wav` = Auphonic's output of the round-5 preview (which
carried `founder-video-voice-camera.wav`: −16 LUFS per piece, join-matched levels within 0.3 dB, up to
70 ms crossfades), trimmed by a constant 309,666 samples (6.451 s jingle padding; 0 drift across all
21 pieces). Map: `founder-voice-auphonic.map.json`. **It fits only this cut;** any in/out change means a
new Auphonic pass and rebuild (method in the map files / below).

**On-screen text and graphics** (`v2/overlays.json`, rendered by `workflows/remotion-overlays`, Remotion
4.0.240, as ProRes 4444 + alpha, then composited). Look and motion from `~/xtimates/packages/ui`
(DESIGN.md, globals.css, fonts.ts): Saira Condensed 700 sentence-case headings, Inter body, #0A0A0A
panels, violet #9D8FFF as a highlighter only, one radius; panel fade-up 12 px / 0.4 s easeOut, word
reveal 10 px / 0.4 s / 75 ms stagger, ease [0.44, 0, 0.56, 1]; holds still; 0.35 s fade out. Each card
stays up long enough to read twice at 250 wpm. Logo: `xtimates-logo-light.png` (copied in at render
time from `~/xtimates/packages/brand/logo`). Cards: d guarantee, h2 "You own your accounts and your
data.", i "What's in it for us?", k and s2 refund lines ("Ad spend not included."), a "Not leads. →
Estimates.", b voice-only "A lead vs An estimate" (Brent off screen), f DoorDash tracker + "Your
marketing: No data", lev ad-spend slider → estimates bar (no numbers), the "Getting started" step
tracker (s0 → n), the 5 s end card ("See if your area's open, or talk to our team."). Skipped on
purpose: "Elevated Coatings — live client dashboard" (no dashboard footage yet).
**Captions:** whole video, one line at a time, active word on a violet highlighter; words from the
canonical transcript remapped through the cut (no re-transcribing), with fixes in overlays.json
`caption_fixes` (Xtimence→Xtimates, DoorDash, Get Started, the restored "The" at j's start).

**Re-render** (from the repo root; nothing to do by hand):
```
P=projects/founder-video/v2/pieces.json
uv run workflows/prerender.py render   $P --size 2560x1440 --hq
uv run workflows/prerender.py overlays $P --size 2560x1440
uv run workflows/prerender.py master   $P --audio projects/founder-video/v2/audio/founder-voice-auphonic.wav --size 2560x1440
```
(1080p working set: the same commands without `--size/--hq`; `preview … --audio … --overlays` for a
720p check.) First run of the overlay app: `npm install` in `workflows/remotion-overlays/`.

**Known, accepted:** blinks on the first frame of g, l and m2 (no clean cut point); brief head sways
past ±4 % of centre on d, f, g, lev, k, n (framing is locked, so the frame never moves).

**If the guarantee pickup is ever shot** (see the pickups list above): replace piece d's in/out, re-render
d, re-run Auphonic on a new preview and rebuild the voice track with the same constant-offset trim
(check per-piece offsets first; rebuild piece by piece only if they differ).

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
   - **clip gain:** "Normalize it to −16 LUFS (Normalize Audio Levels, ITU-R BS.1770,
     independent), same as every other clip." No calculated gain: the user normalizes the whole
     timeline to −16 LUFS when finishing.
5. Update this file: pickups done, which read went where, and the gain applied.

**Placeholders in the exported main timeline** (record TC, 59.94 NDF, timeline starts 01:00:00:00):

| Placeholder | Record in → out | Length | Current source | Neighbours |
|---|---|---|---|---|
| **Line 8** (guarantee) | 01:00:35:24 → 01:00:39:39 | 4.25 s (255 fr) | C0129 1:41.94 | line 7 before (01:00:30:29–35:24), line 9 after (01:00:39:39–43:29) |
| **Line 10** (two pieces) | 01:00:43:29 → 01:00:52:20 | 8.85 s (53 + 478 fr) | C0130 2:10.05 + 2:11.61 | line 9 before, line 11 after (01:00:52:20–54:16) |

Line 10 replaces **both** pieces ("we've built" + "businesses across…") with one clean read, and
the PICKUP and JOIN 8/9 markers on them go with it.

**Clip gain:** the user normalizes every clip in the finished timeline to **−16 LUFS** (Normalize
Audio Levels, ITU-R BS.1770, independent), so a pickup just gets the same treatment. Don't
calculate a matching gain.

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
