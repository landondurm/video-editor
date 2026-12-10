# Screen + cam composite (two-source walkthroughs)

A face cam and a screen recording of the same session, recorded separately, cut into one 16:9 video
that switches between the speaker and the screen. First job: `projects/xtimates-landon-dashboard/`
(Landon walking through the Xtimates dashboard, 2026-10-22).

**Read the transcript before deciding on cuts.** A clean, rehearsed walkthrough can run continuous
(trim head and tail only). A raw session can't: the first job had retakes, producer chatter,
swearing, and a personal phone call *inside* the screen recording. Cut it first with the house
rough-cut rules (last take of every repeated line; drop calls, chatter, false starts). Then build the
layouts on the cut timeline. The cut lives in `edl.json` → `pieces` (cam in/out, frame-snapped), and
the screen follows through the sync. Say clearly in the report that you cut, and list the calls.

## Tools

| Step | Tool |
|---|---|
| Activity | `workflows/screen_activity.py <screen.mp4> <out.npz> [--tpl widget.png]`: per-sample change fraction, change-centroid, change bbox, cursor guess, recorder-widget position |
| Sync | `workflows/av_sync.py <cam16k.wav> <screen16k.wav> --out sync.json`: envelope xcorr (coarse) + GCC-PHAT windows across the overlap (fine + drift) |
| Face | `workflows/face_track.py <cam> <out.npz>`: raw YuNet track at 5 Hz (same model as `prerender.py`) |
| Transcribe | `.claude/skills/rough-cut/scripts/transcribe.sh <job>` on `raw/master-audio.mov` (the master track, cam timeline) |
| Composite | `workflows/screen_cam.py {check,highlights,audio,render,stills,report} <job>/edl.json` |
| Highlights | Remotion `Highlight` composition in `workflows/remotion-overlays` (ProRes 4444 + alpha) |

## Step 0: ingest

- **Copy** both sources into `projects/<job>/source/` before anything else; verify size + duration
  against the originals; never read the card again after the copy.
- ffprobe both: resolution, fps, duration, channels. Check the screen recording for a baked-in
  webcam bubble AND for recorder chrome (the Vimeo recorder puts a control widget with a countdown
  bottom-right; it lands in `screen_masks` and gets patched out every frame).
- Note any **sensitive screens** (inboxes, file pickers, personal calendars, addresses/phone numbers
  typed into forms). They go in the report's flags; don't silently ship them.

## Step 1: sync

- `ffmpeg -ac 1 -ar 16000` both tracks → `av_sync.py`. `ref_time = other_time + offset`.
- Trust it when the coarse peak z-score is high (Landon: z 64, 7.8× the runner-up) and the GCC
  windows agree to a few ms. Drift is the slope of the per-window offsets; `screen_cam.py` applies it
  (`sync.drift_ppm`) when it maps timeline → screen time. Report offset, confidence, drift.
- If only one source has usable audio: say so and stop.
- **Master audio** = the cleaner/closer track. Judge it on the spectrogram, not just SNR: browser /
  recorder mics usually run noise suppression (black gaps between words, dull top end); a lav into
  the camera keeps a steady floor Auphonic cleans well. Landon: lav on the cam = master.

## Step 2: layouts (the EDL)

`edl.json` holds everything; times are **timeline seconds** (t = 0 at `cam_in`).

- **A: full face cam.** Talking to camera: intros, outros, opinions, "why this matters", any stretch
  where what he says matters more than what's on screen, and any time the screen sits idle while
  he makes a point. Face centred (zoom floor computed per shot so the face stays within 2 % of centre,
  min 1.12, never above 1.40 of the 4K), eyes ~36 % down, plus a slow linear push base → base × 1.05
  over the shot (never reads as a zoom).
- **B: dashboard + PiP.** He's referencing, clicking, or explaining the dashboard. Screen fills the
  frame (the app viewport only: macOS menu bar and browser chrome cropped off via `screen_view`).
  PiP: 24 % of frame width, 4:3, 40 px margin, 22 px radius, 3 px Signal Violet (#6C5CE7) border,
  soft drop shadow, head-and-shoulders crop with the face centred. Corner = top-left or top-right,
  whichever is AWAY from the area being discussed. A corner only changes at a segment boundary, and
  only when the focus moves into the PiP's corner.
- **C: zoom / highlight** (inside a B segment). When he names or points at one element: eased zoom
  toward it (0.6 s in, 0.6 s out, ease-in-out, never a snap) and/or a hand-drawn circle / rounded box
  (draws on 0.4 s, holds while he talks about it, fades 0.3 s). Brand purple. The highlight draws
  only after the zoom lands and fades before the zoom leaves, so it never has to track a moving view.
  - **Zoom cap 1.6× over the fill** because the source is 720p (the fill itself is already ~1.73×).
    If text goes soft at the zoom you want, use less zoom + a highlight and flag it.
  - **Annotate only what he actually references.** Find it by sampling the screen at the moment he
    names it, read the frame, record the bbox (screen px). If you can't locate it confidently, skip it
    and list it in the report. Never circle something to add motion.
- **Deciding A vs B:** transcript (deictic language: "here", "this number", "if you click", "you
  can see", UI names) + screen activity (`screen_activity.npz`). Talking about the dashboard with
  nothing moving → B is fine. Making a point to camera with the screen idle → A. Outside the screen
  recording's span, only A exists.

### Pacing

- **Minimum shot 3 s, any layout** (`check` enforces it). A→B→A inside ~3 s merges into whichever
  layout dominates.
- A↔B transition: 9 frames at 59.94: the face scales from full frame into the PiP corner (or back),
  the dashboard crossfades. Corner moves: 14 frames. No wipes.

## Step 3: captions

Phrase-chunked from the WhisperX words, 1–2 lines (≤ 34 chars a line, ≤ 4 s a page, break on
sentence ends, pauses > 0.45 s and layout cuts). Brand: Inter Bold 44 px white on a near-black box,
active word on a Signal Violet pill. Placement is computed per page (`place_captions`):

1. Bottom-centre (always for A).
2. In B/C, if bottom-centre collides with the PiP or any highlight/zoom target that's up during the
   page (target box in output px at its zoomed hold): top band on the side opposite the PiP, then
   bottom-left, bottom-right, the other top side.
3. Still colliding: shrink (90 %, then 80 %) and retry.
4. Still colliding: **drop the caption for that phrase**, never cover the element.

Every non-default placement and every drop is logged to `work/caption-log.json` and the report.

Caption text fixes live in `edl.json`: `caption_fixes` (word → word) and `caption_phrase_fixes`
(word sequence → one caption token, e.g. `["forty","one","hundred","dollars"] → "$4,100"`,
`["asking","excellence"] → "Ask Xtimates"`). Brand names get mangled every time, so grep the kept
transcript for them before rendering. Pages sort by timeline (pieces aren't in cam order), break at
cuts (not at layout changes), and one-word orphans merge into a neighbour.

## Privacy blur

`screen_blurs` entries: `{what, ref_t, anchor: [x,y,w,h], box: [dx,dy,w,h], range: [s0,s1]}` in
screen px / screen seconds. `screen_cam.py blurtrack` template-matches the **anchor** (use the
field's *label*, which is stable even while the value is being typed) in every screen frame of the
range and blurs `box` relative to it. It follows scrolls, and it stops when the label leaves the page.
Output `work/analysis/blur_track.json`. The blur is pixelate + Gaussian, so it survives a 1.6× zoom.

**What to blur, by default (don't wait to be asked):** every email address and password field, the
browser's **autofill / password-manager dropdown** (Chrome pops one open under a password field
and lists every saved login: on the Landon job it showed three personal addresses for ~5 s), phone
numbers, street addresses, card fields. Find the dropdowns by scanning the form area for a dark
panel (`roi < 60` luma over > 8 % of the form). Give a popup a fixed `static` box over its open window
plus ~0.5 s either side, because the tracked anchor can miss its fade-in frames.

## Bleeps

`bleeps: [{"t": timeline s, "dur": s, "word": "…"}]` in `edl.json`. `render` applies them on top of
whatever audio it muxes (the raw master for previews, the Auphonic file for the final): a 1 kHz tone
at −16 dBFS with 5 ms ramps replaces the word. The source WAV is never modified, so the Auphonic
file stays clean. Find candidates with a profanity regex over the kept words. Whisper drops muttered
swears, though: if the user hears one the transcript doesn't have, get the timestamp from them
rather than guessing.

## Verifying annotations (do this before the full render)

1. Grid frames (`workflows/gridframe.py <screen.mp4> out.jpg t…`, 50 px grid) at each reference → read the bbox.
2. `stills` → contact sheet; look at every C tile, the box must sit on the element.
3. Check each annotation window against `screen_activity.npz`: any sample > 2 % changed pixels
   inside the window is a scroll / page change, and the box will slide off. Shorten the window or
   drop the zoom. (Landon job: 3 of 28 needed it.)

## Step 4: preview → notes → final

```
E=projects/<job>/edl.json
uv run workflows/screen_cam.py check $E
uv run workflows/screen_cam.py blurtrack $E    # privacy blurs → work/analysis/blur_track.json
uv run workflows/screen_cam.py audio $E        # → audio/master_for_auphonic.wav (exact timeline length)
uv run workflows/screen_cam.py highlights $E   # Remotion, one ProRes 4444 per highlight
uv run workflows/screen_cam.py render $E       # → preview/preview_v1.mp4 (1080p 59.94, 7 Mbps, cam decoded at 1080)
uv run workflows/screen_cam.py stills $E       # → preview/contact_sheet_*.jpg (+ preview/stills/)
uv run workflows/screen_cam.py report $E       # → preview/edl_report.md
```

Output 1920×1080 at the face cam's rate (the 29.97 screen is conformed by frame repeat). Send the
preview, report, contact sheet; **stop** and wait for notes + the Auphonic file.

**Auphonic pads both ends** (Landon job: 307,618 samples = 6.409 s at each end, constant, zero drift).
Find it with `av_sync.py <auphonic16k> <master16k>`, pin the exact sample with a 48 kHz correlation at
three points, then `atrim=start_sample=<pad>:end_sample=<pad + master samples>`. Keep the Auphonic file
untouched and render from the trimmed copy.

**When the cleaned audio comes back:** check it's the same length (samples) as
`master_for_auphonic.wav`, cross-correlate it against that file at start / middle / end (Auphonic
can add padding; trim any constant offset), apply the notes to `edl.json`, then
`render $E --final --audio <cleaned.wav> --out projects/<job>/final/final_v1.mp4` (cam decoded at 4K,
40 Mbps).
