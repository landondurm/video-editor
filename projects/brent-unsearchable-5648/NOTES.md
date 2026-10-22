# brent-unsearchable-5648 — job notes

Brent Engelman, talking to camera, freestyle (no script): the **Day Two** lesson for the Unsearchable
Skool community, delivered 16:9. One of two separate videos shot 2026-10-22 (the other is
`brent-unsearchable-5641`). Look, motion, captions, end card: `brand/unsearchable/BRAND-VIDEO.md`.

## Status

- ✅ Steps 1–3 · ✅ Checkpoint 1 approved (2026-10-22) · ✅ step 4 cut · ✅ step 5 framing/zoom/grade
- ✅ **FINAL delivered (2026-10-22).** Mono Auphonic audio synced; finals rendered and QC'd (below).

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

### ✅ CONFIRMED by Brent (2026-10-22): figures and titles (were pending)
| Item | Used until confirmed (his wording) |
|---|---|
| $12 million in sales | `$12 MILLION` / `in sales · 24 staff members` |
| 24 staff members | in the $12M label |
| Lost $500,000 | G3 supporting line: `Lost $500,000 and one of my best friends.` |
| Slept on the beach for several days | audio only (no graphic) |
| "Built the Hard Way" (course title) | Built the Hard Way |
| "club strategy" story: formal title? | club strategy story (captions, title case if it's a title) |


### Checkpoint 3b + grade APPROVED, cut LOCKED (2026-10-22)
- **5648 = zoom version B** (alternating ~5 % punch at every join) + the approved grade.
- **The cut is LOCKED.** No timing changes from here; any change after the Auphonic export means rerunning Auphonic.
- Approved: pacing, eye-line fixes, the split of "…hit you the hardest." / "And why.", and the mid-piece glance at 38.10–38.37 s (left as a natural glance).
- `gaze.py` (head-pose residual + blink-adjacency fixes) is the standard eye-line check; contact sheets are judged
  at full resolution only.

### FINAL (2026-10-22): mono Auphonic synced → delivered
**Audio.** `~/Downloads/brent-unsearchable-5648_for-auphonic_mono (1).wav` = Auphonic's output of the MONO (right-channel)
export: 1 ch, 51.142 s, title "…for auphonic mono", −14.6 LUFS. (The "(1).wav" without "_mono" sent first was the OLD
stereo output, same checksum as before, not used.) → `v2/audio/brent-unsearchable-5648_auphonic-output-mono.wav` →
`workflows/auphonic-sync.py` → `v2/audio/brent-unsearchable-5648_auphonic-synced.wav` (+ `.sync.json`); the stereo-derived
file is kept as `…_auphonic-synced_stereo-v1.wav`.
- Start padding **307,617 samples = 6.4087 s** (1 sample less than 5641: the sync reference was built from L+R, this file
  is the right mic only, and the two mics sit 1 sample apart). No end jingle; trimmed to exactly 44.733 s.
- Per-piece offsets vs global −2 … 0 samples; drift start/middle/end −1 / −1 / −1 samples: constant offset, no rebuild.
- Lip check (`v2/stills/lips-pb-check.jpg`): "Built", "beach", "best", "post": lips closed 1–2 frames before the burst,
  opening on it ✓ ("paid" follows an open mouth: inconclusive).
- Synced audio −14.7 LUFS, −0.9 dBTP.

**Loudness across the pair:** 5648 upload −14.8 LUFS vs 5641 −15.0 → 0.2 LU apart (within 0.5): **no upload gain applied.**

| File | Format | Size | Duration | Loudness |
|---|---|---|---|---|
| `brent-unsearchable-5648_master_1440p.mov` | ProRes 422 HQ 2560×1440, yuv422p10le, PCM 48 kHz/24-bit mono, Auphonic audio untouched | 2,254 MB | 48.733 s (1,462 fr) | −14.7 LUFS, −0.9 dBTP |
| `brent-unsearchable-5648_skool_1440p.mp4` | H.264 High 31.9 Mbps (max 40), AAC dual-mono (236 kbps avg), faststart | 196.0 MB | 48.733 s | −14.8 LUFS, −4.2 dBTP |
| `brent-unsearchable-5648_skool_1440p_nocaptions.mp4` | same, no burned-in captions | 196.0 MB | 48.733 s | −14.8 LUFS, −4.2 dBTP |
| `brent-unsearchable-5648.srt` | 33 cues, final chunking | | | |

QC (`workflows/final-qc.py`, stills in `v2/final/qc/`): duration ✓; colour tags bt709/bt709/bt709/tv ✓; no black frames
or frozen stretches before the end card (44.30 s); no audio dropouts; grade vs the approved preview at the first frame,
all 4 graphics and all 10 punch-in frames: mean |ΔRGB| 1.4–2.5/255, luma shift ≤ 0.3 (no gamma/range shift). The
caption-free copy reads ≤ 3.2/255 only because the preview it's compared with has captions. H.264 + .srt in ~/Downloads.

### Checkpoint 5c APPROVED (2026-10-22) — finals waiting on the mono Auphonic file
Approved: cut, framing/zoom (version B punches), grade, captions, graphics, end card (two-line tagline at 40 px).
Not rendered yet, by instruction: the cleaned MONO Auphonic file had not arrived. When it does:
1. `uv run workflows/auphonic-sync.py <file> v2/audio/brent-unsearchable-5648_sync-reference.wav --out v2/audio/brent-unsearchable-5648_auphonic-synced.wav`
   (replaces the stereo-derived file), check drift + p/b lips, report offsets.
2. Loudness vs 5641 (−14.9 LUFS master / −15.0 upload): if 5648's cleaned audio is > 0.5 LU away, set
   `--upload-gain` on the master command (upload copies only, never the master) so the two uploads match, keeping −1 dBTP.
3. `prerender.py render v2/pieces.B.json --size 2560x1440 --hq`, `overlays … --size 2560x1440`, `master … --size 2560x1440
   --audio <synced> --tail 4 [--upload-gain dB]`, `srt`; QC with `workflows/final-qc.py --expect 48.73`; copy H.264 + .srt to ~/Downloads.

### Checkpoint 5b APPROVED → 5c (2026-10-22)
- Captions FINAL as delivered in 5b (52 px, ≤ 6 words, one line). Do not re-chunk.
- **Figures and titles CONFIRMED as spoken** by Brent: $12 million in sales, 24 staff, $500,000, the beach story,
  "Founder Perks", "Built the Hard Way", "Club Strategy". The PENDING flags are removed; nothing is blocked.
- Approved: phone sizes (eyebrow 30, supporting 38, captions 52), the expanded overflow check, the duplicate-word
  check, the "Your action" headline POST THE LESSON THAT HIT HARDEST.
- **End-card tagline: two lines**, "THE NEXT GENERATION" / "OF OPERATORS STARTS HERE", Inter 600, 0.28em tracking,
  40 px at 1080p, muted, centered under the lockup (centering compensates the trailing letter-space), 300 ms after the
  lockup. Wider line 850 px = 44 % of frame. BRAND-VIDEO.md updated.
- "Your action" supporting line → "Comment on the welcome post and say why."
- The mono Auphonic pass had NOT arrived at 5c: preview `v2/brent-unsearchable-5648_full-with-overlays_720p.mp4` is on the
  PREVIEW audio (−16.1 LUFS). When the mono Auphonic file arrives: sync it like 5641 and replace
  `…_auphonic-synced.wav` (the current one is from the stereo export).

### Checkpoint 5 review → 5b (2026-10-22)
- **Sizes raised for phones** (brand.json + BRAND-VIDEO.md defaults): eyebrow 30, supporting line 38, captions 52,
  end-card tagline 30 (at 1080p). Captions re-chunked to ≤ 6 words, right edge ≤ ~900 px (measured in the font),
  titles/figures never split across lines (`keep_together`); supporting lines balanced over two lines.
- **Eyebrows final** (BRAND-VIDEO.md rule: makes sense with the sound off, not a sentence fragment, never repeats
  the headline). Built the Hard Way: DAY TWO · OPEN THE COURSE · $12 MILLION: FROM ONE CLIENT · handshake: THE EXPENSIVE LESSON · Your action: YOUR ACTION with headline **POST THE LESSON THAT HIT HARDEST** (his words: "post the one thing, the one lesson that hit you the hardest"; 6 words, the action itself) and supporting line "Comment on the welcome post, and why."
- Overflow check extended to eyebrows (one line) and list items; it stopped one render (an eyebrow at 666 vs 664 px)
  until the tracking estimate was corrected (letter-spacing counts between letters, not after the last): 658 px.
- "Club Strategy Strategy": not reproducible. The caption data, the rendered frame and the audio all have it once
  (WhisperX and a beam-5 re-transcription both hear one 0.52 s "strategy"). A duplicate-word check now runs on
  every caption line before render: none in either video.
- Phone (390 px) stills: `v2/stills/brent-unsearchable-5648_phone-390px-sheet.png`. Full preview with everything:
  `v2/brent-unsearchable-5648_full-with-overlays_720p.mp4` (preview audio).

### Auphonic file back #1 (2026-10-22): synced
`~/Downloads/brent-unsearchable-5648_for-auphonic (1).wav` (Auphonic output: STEREO input → stereo output, −14.3 LUFS, +6.41 s padding, title tag) →
`v2/audio/brent-unsearchable-5648_auphonic-output.wav` → `workflows/auphonic-sync.py` →
`v2/audio/brent-unsearchable-5648_auphonic-synced.wav` (+ `.sync.json`).
- Start jingle/padding: **307,618 samples = 6.4087 s** (found by cross-correlation, confidence 422); end jingle cut
  by the cut length (44.733 s exactly).
- Per-piece offsets vs global: −3 … 0 samples (≤ 0.06 ms: phase from Auphonic's processing, not timing). Drift start/middle/end −1 / −2 / −1 samples. Written at the constant offset (no rebuild).
- Lip check (p/b bursts in the synced audio vs frames, `v2/stills/lips-pb-check.jpg`): 'Built', 'beach', 'best', 'post': lips closed 1–2 frames before the burst, opening on it ✓ ('paid' follows 'already' with the mouth open: inconclusive).

### 5648 MONO export (2026-10-22) — for a fresh Auphonic pass
`v2/audio/brent-unsearchable-5648_for-auphonic.wav` (+ `~/Downloads/brent-unsearchable-5648_for-auphonic_mono.wav`):
mono, 48 kHz / 24-bit, 44.733 s, raw −27.3 LUFS, peak −5.3 dBFS, same raw-gain rules. Source = the RIGHT channel only:
measured on speech, R is louder (−26.6 vs −29.1 dB) with the best SNR (40.2 dB vs L 39.0, sum 39.1), and a sum
comb-filters (notches to −10 dB in 150–6000 Hz; the two mics hear this room differently). The earlier stereo export
is kept as `…_for-auphonic_stereo-v1.wav`. The synced Auphonic file above came from the STEREO export; when the mono
pass comes back it replaces it (same sync procedure).

### Checkpoint 4: Auphonic export (2026-10-22)
- `v2/audio/brent-unsearchable-5648_for-auphonic.wav` (+ copy in ~/Downloads): 48 kHz / 24-bit, **STEREO (not effectively mono: L/R correlation 0.66 on speech, left channel 2.75 dB quieter, side channel only −6.4 dB; the iPhone's mic pair hears this room differently, so it's left for Auphonic rather than summed)**, **44.733 s**
  (cut only, no end-card tail). RAW gain: every piece at its original level, only the 70 ms crossfades (and the
  L/J-cut audio tails), no leveling / normalization / limiter / EQ. Peak −5.3 dBFS.
- Kept stereo (see above).
- Noise floor: the export adds no gain changes (the preview's per-piece leveling added up to 6 dB at joins), but this ROOM's noise itself drifts ~9 dB over the recording (source pauses: −57 → −66 → −58 dB median), so the floor still steps at some joins where the pieces come from different moments. Auphonic's noise reduction is the fix; nothing in the export can make it constant without re-leveling the voice.
- Sync reference for the returned file: `v2/audio/brent-unsearchable-5648_sync-reference.wav` (+ `.map.json` with every
  piece's start sample): the −16 LUFS preview track of the locked cut.
- When the Auphonic file comes back: strip jingles, cross-correlate against the sync reference, check drift
  start/middle/end, rebuild piece by piece at measured offsets if needed, verify with p/b lip frames, report offsets.

### Checkpoint 5: graphics + captions test clips (2026-10-22)
Built in Remotion with the Unsearchable set (`workflows/remotion-overlays/src/unsearchable/`, its own entry point);
plan in `v2/overlays.json` (anchors on source word times), rendered with `prerender.py overlays` (+ a font lint
that stops any display line from breaking out of its panel / the 96 px safe margin). Graphics are screen-space
overlays: they don't move with zoom or punch-ins (checked across the 5648 punch at 25.56 s: graphic text pixels
91 % identical before/after; the rest is footage showing through the 85 % panel).
| Graphic | Trigger (timeline) | On screen | Eyebrow (proposed) | Display / content | Teal |
|---|---|---|---|---|---|
| Built the Hard Way | "Open the **Built** the Hard Way course" 3.03 s | 5.4 s | DAY TWO · OPEN THE COURSE. Alt: LEARN FROM MY MISTAKES FIRST | BUILT THE / HARD WAY | rule |
| $12 MILLION | "up to **$12** million in sales…" 13.43 s | 6.6 s | BUILT THAT COMPANY UP TO (his words) | $12 MILLION (98 px, one line) · in sales and 24 staff members | rule |
| All on a handshake | "…on a **handshake**." 24.50 s | 7.2 s | THE EXPENSIVE LESSON (his "very expensive lesson"). Alt: none | ALL ON A / HANDSHAKE · Lost $500,000 and one of my best friends. | rule |
| Your action | "**Here's** your action." 36.33 s | 7.2 s | YOUR ACTION (his words) | THE ONE / LESSON THAT / HIT HARDEST · Comment on the welcome post, and why. | rule |

✅ CONFIRMED by Brent (2026-10-22), was pending: $12 million in sales, 24 staff members, lost $500,000,
the beach story, the course title "Built the Hard Way", and whether "Club Strategy" is the story's formal name
(captioned "Club Strategy" in title case until confirmed).
"Your action" triggers on "Here's your action" (not "lesson") so it can be read twice before the end card.
Captions: `v2/captions.json` (chunking list in the report). Inter 600 44 px white, soft shadow, lower-left from x 96,
baseline ≈ y 960, ≤ 860 px wide (measured in the real font), 3–7 words per line chosen by a small line-breaker
(prefers breaks after commas / at pauses / before connectives; never ends a line on "the", "of", "my"…).
Captions follow the AUDIO across L/J-cuts. Never overlap a graphic: captions end by x ≈ 890, graphics start at
x 1080. Brand fixes: Unsearchable, Club Strategy (title case, pending); no "Skool"/"school" is said.
End card: from his last word, footage → brand-black over 500 ms, white lockup at 34 % width, tagline (eyebrow
style, muted) 300 ms later; ends at cut + 4 s. No CTA, no URL.
**Phone width (390 px):** headlines read (~15 pt); captions small but legible (~9 pt); supporting lines marginal
(~6.5 pt); eyebrows and the end-card tagline are NOT legible (~4.5 pt) unless the phone is turned sideways.
Clips: `v2/test/` (test-1 Built the Hard Way, test-2 $12 million, test-3 handshake, test-4 your action, test-5 captions + graphic through the 25.56 s punch-in, test-6 end card), `v2/test/*phone-width-390px.png`, full previews `*_full-with-overlays_720p.mp4`.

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

## Wrap-up: what we'd do differently next shoot
- **More headroom above Brent.** In 5641 his hair is 25–45 px from the top of the 4K frame before any crop, so the
  zoom pulse had to be cut to ±2.5 % and the curl tips still touch the edge at the tightest point. Frame him lower /
  tilt down a touch so the top of his head sits ~10 % below the frame edge.
- **Notes behind the lens.** Most of the edit's eye-line work (L/J-cuts, the 112 ms join, glances at cut points) came
  from him reading notes off to the side. Put the notes (or a teleprompter) directly under or behind the lens.
- **Match lighting between setups.** 5641 and 5648 were shot an hour apart from different positions; the light on his
  face and the room differed enough to need a full shared-object LUT match. Same position, same lights, same exposure
  (and lock the iPhone's exposure/white balance) for everything in one session.
- **Record room tone.** 10–15 s of silence at the start of each setup gives Auphonic and any patching a clean noise
  profile; 5648's room noise drifted ~9 dB during the take and there was no clean reference.
- Also: shoot SDR (or lock HDR off) on the iPhone if the delivery is SDR, and use one mic setup (5648's two channels
  differed enough that we exported one).
