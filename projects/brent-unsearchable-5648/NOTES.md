# brent-unsearchable-5648 — job notes

Brent Engelman, talking to camera, freestyle (no script): the **Day Two** lesson for the Unsearchable
Skool community, delivered 16:9. One of two separate videos shot 2026-10-22 (the other is
`brent-unsearchable-5641`). Look, motion, captions, end card: `brand/unsearchable/BRAND-VIDEO.md`.

## Status

- ✅ Steps 1–3 · ✅ Checkpoint 1 approved (2026-10-22) · ✅ step 4 cut · ✅ step 5 framing/zoom/grade
- ✅ Checkpoint 2 approved with fixes · ✗ Checkpoint 3 rejected (pacing, eye line) · ⏸ **Checkpoint 3b: new previews A/B sent**, waiting.

## Source

| | |
|---|---|
| File | `raw/IMG_5648.MOV`, copied from `~/Downloads/IMG_5648.MOV` (original untouched). 496,036,642 B, SHA-256 `16f4ab26…5d5b78b68`, matched |
| Camera | iPhone 16 Pro Max (same session as 5641) |
| Duration | 104.31 s video (3,129 frames); stereo audio 104.30 s |
| Picture | HEVC Main 10, 3840×2160, **HDR: HLG, BT.2020, Dolby Vision profile 8.4** |
| Orientation | −180° display matrix; displays **horizontal 16:9, upright** (checked on a frame) |
| Frame rate | 30 fps nominal, avg 29.998: **mildly VFR** (3,117 intervals at 33.3 ms, 11 jittered ±1.7 ms). 3,129 frames = duration × 30, so the CFR conform is 1:1 (0 dup, 0 drop) |
| Audio | Track 1: AAC-LC stereo 48 kHz (used). Track 2: Apple APAC spatial audio, 4 ch (ignored) |

**Working master:** `conformed/IMG_5648.mov` (ProRes 422 HQ, SDR Rec.709,
30 fps CFR), via `workflows/hdr-conform.py` (same LUT + reasoning as 5641's NOTES).

## Speakers

`workflows/speakers.py`: one cluster (151/154 words); the 3 unlabeled single words are at Brent's level
(−24 to −26 dB). No second voice in any transcribed speech.

**This is the clip with the background noise:** room floor −54 to −59 dB mean (5641: −73 to −75), with
transients up to −23 dB peak in the 1:12–1:19 gap. speakers.py only fingerprints transcribed speech, so
untranscribed sounds in gaps aren't checked by it; that gap is dropped from the cut entirely, and
every kept stretch is Brent. Auphonic's noise reduction (step 7) is the right place to handle the floor.

## Decisions

### Checkpoint 1 rulings (2026-10-22)
- Picks approved: "…course" at 0:15.2; second action read at 1:29.3; keep "one, one client" (pause
  tightened only if eyes are open at the join); keep "But like I said, then I sold it all."; ~1 s after
  "Then I sold it." and "handshake."
- Graphics approved: "Built the Hard Way", "$12 MILLION", "All on a handshake" (+ $500,000 in the
  supporting line), "Your action".

### ⚠ PENDING CONFIRMATION (final graphics don't render until Lance confirms with Brent)
| Item | Used until confirmed (his wording) |
|---|---|
| $12 million in sales | `$12 MILLION` / `in sales · 24 staff members` |
| 24 staff members | in the $12M label |
| Lost $500,000 | G3 supporting line: `Lost $500,000 and one of my best friends.` |
| Slept on the beach for several days | audio only (no graphic) |
| "Built the Hard Way" (course title) | Built the Hard Way |
| "club strategy" story: formal title? | club strategy story (captions, title case if it's a title) |


### Checkpoint 3 REJECTED (2026-10-22): rulings
- **The cut is NOT locked.** Any earlier instruction to lock or export for Auphonic is void.
- **Join pacing:** total air across a join (end of last sound → start of next sound, breaths count as sound)
  ~150–200 ms, never > 250 ms. Exception (5648 only): ~0.5 s after "Then I sold it." and "handshake.".
- **Eye line at EVERY cut, per frame:** the first and last picture frame of every piece on-lens, measured with
  `workflows/gaze.py`; L-cut / J-cut where the eyes and the words disagree; conflicts reported, never silently broken.
- **5641 regraded to match 5648** (5648's grade is the reference). **Grain stays off.**
- Versions: A = continuous pulse; B = ~5 % punch at EVERY join, alternating in/out (never stacking), inside
  `zoom_floor`/`zoom_ceiling`.

### How the cut is built now
`v2/picks.json` (approved picks; word times only locate the words) → `uv run workflows/join-planner.py
v2/picks.json [A|B|addressB]` → `v2/pieces*.json` + `v2/joins*.json`. Every edge is measured: sound edges incl.
breaths, air per join snapped so both picture edges sit on the frame grid, the smallest L/J-cut that puts the cut
frames on-lens. Table: `v2/cut-table.md`. (`make-pieces.py` is retired.)

Gaze (`transcript/gaze.json`): MediaPipe iris + head pose, calibrated on his own mid-sentence gaze. Two fixes
found by checking frames: (1) score the iris residual after head-pose compensation (a head tilt with eyes on the
lens is not a glance); (2) MediaPipe lags lids ~1 frame, so 2 frames either side of a blink and half-closed lids
(< 80 % of normal) are unusable.

### Banding (checked, both videos)
The chain is 10-bit end to end (HEVC 10-bit → conform ProRes 10-bit → grade in float → ProRes 10-bit; wall code
values step by 1, not 4). ffmpeg's single 10 → 8-bit step already dithers (errors spread ±3 codes). The blotches
come from (a) the iPhone's own HEVC blocking on the flat wall (visible in the untouched source when contrast is
stretched ×20), amplified by (b) the old 6 Mbps VideoToolbox preview encode, and (c) the stills script truncating
10 → 8 bits without dither. Fixed: previews now libx264 CRF 16 with aq-mode 3; stills TPDF-dithered; the
upload encode also gets aq-mode 3.

### 5648 specifics (Checkpoint 3b)
- **Runtime 44.73 s + 4 s black = 48.73 s** (was 50.57 s).
- **Piece j held a 2.56 s note-reading pause** between "…hit you the hardest." and "And why." (inside one piece,
  so the join rules never touched it). Split into j + k: now a normal 175 ms join (L +138).
- Joins (all on-lens at both cut frames, no conflicts): 158–190 ms; the two beats 515 ms (e→f) and 488 ms (g→h).
- Mid-piece glance (report only): **e, 38.10–38.37 s** (8 frames) inside "…up to $12 million in sales…".
- **Room-tone steps at some joins** (this is the noisy room): each piece's speech is gain-matched, and pieces need up
  to ~6 dB different gain, so the noise floor jumps with them (g→h: ~−40 dB before vs ~−58 dB after, in the preview
  track). Auphonic's noise reduction at Checkpoint 4 is the fix; not chased in the preview.
- B punch frames (in at joins 1/3/5/7/9, zoom 1.11–1.17): hair headroom ≥ 3 % on all, checked on stills.

### Checkpoint 2 rulings (2026-10-22)
- Approved as-is: HDR conform; grade (black 0.03, contrast 1.08 @ 0.48, shoulder 0.9, warm 1.5, shadow
  neutral 0.7); black panel as the bright-room graphics default; the eyes-open adjustments.
- **Grain: OFF, final** (Skool re-encodes; grain turns into compression noise).
- **Graphics stack from the TOP of the zone**: his hands own the lower right.
- **Number graphics: one line, never wrapped; number + panel inside the zone and the 96 px safe margin.**
  brand.json graphic-number is now 104 px at 1080p.
- Preview B = A + a deliberate ~5 % punch-in (straight cut to the tighter frame, pulse continues) at the joins
  where his hands pop in/out. Spec: `v2/pieces.B.json` (`make-pieces.py <job> B`), renders to `processed-B/`.
- "one, one client" stays one uncut piece (approved).
- **Graphics start at x ≈ 1080** in this video (his hair reaches ≈ x 1000). With the zone 1080–1824 and 40 px
  panel padding, "$12 MILLION" must be ≤ 98 px (652 px wide) here, not the 104 px default.
- Pulse stays ±3 % (1.048 ↔ 1.112). B punch join: 31.30 s (h→i): i opens at 1.100. Hair headroom at the punch
  frame checked on a still.

### The cut (`v2/pieces.json`, generated by `v2/make-pieces.py`)
Same method as 5641: cuts 0.10 s before measured onset, 0.55 s after measured offset (0.85 s after "Then
I sold it." and "handshake." for the beats), frame-snapped, every edge ≥ 20 dB under speech. j's out moved
to 99.867 (between room clicks; this is the noisy clip).
- **"one, one client" is NOT cut.** Measured acoustically, the pause is 0.42 s (WhisperX's 0.82 s was its
  own timing error: "one" really starts at 32.075). That's already about the ~0.3 s target, and a cut would
  remove ~0.1 s at the price of a jump cut mid-phrase. So d is one piece. The blink (32.4–32.6) stays inside it.
- Eyes open on every piece's first and last frame (f's last frame: head tilted, eyes on lens).

See `v2/cut-table.md`. **Runtime 50.57 s** (1,517 frames) + end card.

**Audio** (preview voice track): −16 LUFS per piece, 70 ms crossfades at all 9 joins, join levels matched
on speech. Residual steps 2.1 dB (e→f) and 3.4 dB (g→h): both sit across the deliberate ~1 s beats, and he
comes back louder after each (the ramp can't reach speech that far from the cut without lifting the
pause's room tone). Everything else ≤ 1.1 dB. Auphonic will level these anyway.

### Framing / zoom / grade (`render` block)
- Face locked at **x 43.0 %** (his natural median), eyes at 30.5 %, every frame, every piece (measured).
  Base zoom 1.08, pulse 1.048 ↔ 1.112, alternating, continuous across joins, pivoting on his face. Crop
  3,453–3,665 px. Nothing small sliced at the edges (light switch fully in frame).
- **Grade** (identical both videos, `render` block): black point 3 %, contrast 1.08 pivoted at skin level
  (0.48), soft shoulder from 90 % (whites never clip; max ≈ 92–94 %), warm +1.5, shadow chroma pulled 70 %
  toward neutral (the conform's blacks leaned blue: shirt 19/25/30 → 7/9/10). Saturation 1.0. Skin measured
  before/after: 165/118/117 → 161/114/112 (5641), 169/125/122 → 167/122/119 (5648). No low-light faking
  (ruling below). Grain: shown on/off at 5 code values (luma only, ~1 px); **off** until you choose.
- Join most likely to read as a jump: 8 h→i (both hands come up). Same note as 5641 on continuous zoom.

### Graphics zone (checked on stills)
His hair ends ≈ x 1000 at 1080p, only ~40 px from the brand zone's left edge (1040), so **start graphics at
x ≈ 1080** in this video. His hands gesture up into the lower zone, so stack from the top.
**`$12 MILLION` doesn't fit:** at the brand's 132 px Number size it's 878 px wide vs a 784 px zone. Options:
two lines (`$12` / `MILLION`) or ~112 px. Decide before graphics.
