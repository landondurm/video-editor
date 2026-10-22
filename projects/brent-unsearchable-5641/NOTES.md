# brent-unsearchable-5641 — job notes

Brent Engelman, talking to camera, freestyle (no script). A Skool lesson for the Unsearchable
community, delivered 16:9. One of two separate videos shot 2026-10-22 (the other is
`brent-unsearchable-5648`). Look, motion, captions, end card: `brand/unsearchable/BRAND-VIDEO.md`.

## Status

- ✅ Steps 1–3 · ✅ Checkpoint 1 approved (2026-10-22) · ✅ step 4 cut · ✅ step 5 framing/zoom/grade
- ✅ Checkpoint 2 approved with fixes · ✗ Checkpoint 3 rejected · ✗ 3b grade options rejected ("make it look like 5648")
- ✅ **FINAL delivered (2026-10-22).** Everything approved at Checkpoint 5c; finals rendered and QC'd (below).

## Source

| | |
|---|---|
| File | `raw/IMG_5641.mov`, copied from `~/Downloads/IMG_5641.mov` (original untouched). 181,265,357 B, SHA-256 `c9fd5406…14790c9`, matched |
| Camera | iPhone 16 Pro Max, iOS 26.6.1, recorded 2026-10-22 12:03 −04:00 |
| Duration | 77.44 s video (2,323 frames); stereo audio 77.17 s |
| Picture | HEVC Main 10, 3840×2160, **HDR: HLG (arib-std-b67), BT.2020, Dolby Vision profile 8.4** |
| Orientation | Stored with a −180° display matrix (phone held upside-down landscape). Displays **horizontal 16:9, upright** once the rotation is applied; checked on a frame |
| Frame rate | 30 fps nominal, avg 29.997: **mildly VFR**. 2,318 frame intervals at 33.3 ms, 4 jittered by ±1.7 ms. 2,323 frames = 77.44 s × 30, so a CFR conform is 1:1 (no dup/drop) |
| Audio | Track 1: AAC-LC stereo 48 kHz (used). Track 2: Apple APAC spatial audio, 5.0 (not decodable by ffmpeg; ignored) |
| Level | Speech −31 to −39 dBFS RMS; room silence −72 to −79 dBFS (very quiet room; the "faint background noise" isn't on this clip) |

**Working master:** `conformed/IMG_5641.mov` (ProRes 422 HQ, SDR Rec.709, 30 fps CFR, rotation
applied, PCM 24-bit), made by `workflows/hdr-conform.py conform`. Everything downstream reads this,
never the HDR original. Conversion = `workflows/luts/hlg-to-sdr709.cube`: BT.2100 HLG decode →
BT.2020→709 in linear light → a tone curve **measured from Apple's own SDR rendering of this
footage** (RMS error 0.012–0.013 vs Apple's frames) → BT.1886. Reasoning in the script's docstring:
the textbook BT.2408 mapping ran ~1 stop hot and blew the daylight room out.

## Speakers

`workflows/speakers.py`: one cluster (124/125 words); the unlabeled first "Hey," is at Brent's level
(−28 dB). No second voice.

## Decisions

### Checkpoint 1 rulings (2026-10-22)
- Picks approved as proposed: full "Hey, welcome" read at 0:06.7; the "where you're— where you're" stumble
  dropped; "where you're located" only; end before the look-away after "section"; long pauses → ~0.7 s.
- **"your address" is CUT, non-negotiable** (we don't tell members to post a home address publicly).
- "hundreds of thousands of dollars' worth of free stuff": audio only, never on screen.
- Graphics approved: "You found it", "Introduce yourself" list (minus address), "Founder Perks". No
  "Your action" card. "Founder Perks" (confirmed 2026-10-22) of the exact section name (title case
  as said until confirmed).

### The address cut couldn't keep "where you're located" (measured)
"…calling from, where you're located" is one unbroken voiced run (30.29–31.34 s, never below −40 dB
against a −73 dB room). There is no silence to cut into before "where you're located", so keeping it
means a splice inside connected speech. **Built instead (cleanest, silence-only):** b ends after "Put
your name," (silence 27.82–28.50), c starts in the 100 ms gap after "located," (31.945–32.045) at
"and more importantly". The list now reads "Put your name, and more importantly, what are you
building…". The "Introduce yourself" graphic becomes **3 items**: Your name / What you're building /
One thing you're stuck on. The alternative splice ("Put your name, | where you're located, and more
importantly…", 30 ms crossfade at the 30.835 s energy dip) is in `v2/audio/address-ab.wav` (A = built,
B = alternative, 1.2 s apart) for a listen.


### Checkpoint 3b + grade APPROVED, cut LOCKED (2026-10-22)
- **5641 = zoom version A** (continuous pulse) + the shared-object matched grade (LUT + clarity 0.08 + glass panel at half saturation). **Address = version A** (clean cut, 3-item list).
- **The cut is LOCKED.** No timing changes from here; any change after the Auphonic export means rerunning Auphonic.
- Approved: pacing, eye-line fixes, the kept 0.62 s emphasis pause, and the 30.73 s join at 112 ms with the heavy-lid incoming frame (eyes on lens): clean eye line beats extra air.
- `gaze.py` (head-pose residual + blink-adjacency fixes) is the standard eye-line check; contact sheets are judged
  at full resolution only.

### FINAL (2026-10-22): Checkpoint 5c approved → delivered
Approved: cut, framing/zoom (version A), grade (shared-object LUT + clarity 0.08 + glass mask), captions, graphics, end
card (two-line tagline at 40 px, kept below the 70 % ceiling so it doesn't outweigh the lockup).
Rendered from the 4K conform at **2560×1440**, 30 fps CFR, SDR Rec.709 (bt709 primaries / transfer / matrix, tv range),
audio = `v2/audio/brent-unsearchable-5641_auphonic-synced.wav`. All in `v2/final/` (H.264 + .srt also in ~/Downloads):

| File | Format | Size | Duration | Loudness |
|---|---|---|---|---|
| `brent-unsearchable-5641_master_1440p.mov` | ProRes 422 HQ, yuv422p10le, PCM 48 kHz/24-bit mono, Auphonic audio untouched | 1,722 MB | 40.167 s (1,205 fr) | −14.8 LUFS, −0.9 dBTP |
| `brent-unsearchable-5641_skool_1440p.mp4` | H.264 High 31.4 Mbps (max 40), AAC 320k target (235 kbps avg: dual-mono), faststart | 158.9 MB | 40.167 s | −15.0 LUFS, −4.3 dBTP |
| `brent-unsearchable-5641_skool_1440p_nocaptions.mp4` | same, no burned-in captions | 158.8 MB | 40.167 s | −15.0 LUFS, −4.3 dBTP |
| `brent-unsearchable-5641.srt` | 30 cues, the final chunking and timing | | | |

Upload audio is dual-mono (the voice is mono): each channel 3 dB under the mono master, same integrated loudness; the
−1 dBTP limiter therefore never engages (peak −4.3). No upload gain applied (5641 is the series reference; 5648's upload landed at −14.8 LUFS, 0.2 LU away, so neither copy was adjusted).
QC (`workflows/final-qc.py`, stills in `v2/final/qc/`): duration ✓, colour tags ✓, no black frames and no frozen
stretches before the end card, no audio dropouts, grade vs the approved preview mean |ΔRGB| 1.0–1.8/255 with luma
shift ≤ 0.3 (no gamma/range shift). First render had primaries/transfer UNSET (ffmpeg 8 ignored the encoder
flags); fixed with `setparams` on the frames and re-rendered before delivery.

### Checkpoint 5b APPROVED → 5c (2026-10-22)
- Captions FINAL as delivered in 5b (52 px, ≤ 6 words, one line). Do not re-chunk.
- **Figures and titles CONFIRMED as spoken** by Brent: $12 million in sales, 24 staff, $500,000, the beach story,
  "Founder Perks", "Built the Hard Way", "Club Strategy". The PENDING flags are removed; nothing is blocked.
- Approved: phone sizes (eyebrow 30, supporting 38, captions 52), the expanded overflow check, the duplicate-word
  check, the "Your action" headline POST THE LESSON THAT HIT HARDEST.
- **End-card tagline: two lines**, "THE NEXT GENERATION" / "OF OPERATORS STARTS HERE", Inter 600, 0.28em tracking,
  40 px at 1080p, muted, centered under the lockup (centering compensates the trailing letter-space), 300 ms after the
  lockup. Wider line 850 px = 44 % of frame. BRAND-VIDEO.md updated.
- **Auphonic audio for 5641 is FINAL** (synced, 0-sample drift). Preview `v2/brent-unsearchable-5641_full-with-overlays_720p.mp4`
  is on it: −14.9 LUFS integrated, −0.9 dBTP, LRA 3.1 LU (the synced WAV itself: −14.8 LUFS, −0.9 dBTP).
- End-card audio: Auphonic delivered no end jingle (the file ends exactly at the cut; all 6.41 s of padding was at
  the start) and fades the tail itself: room tone −62…−72 dBFS after the last word, −87 dBFS in the final 50 ms,
  largest sample step in the last 0.1 s = 0.0003 (no click); digital silence under the card. No room-tone jump.

### Checkpoint 5 review → 5b (2026-10-22)
- **Sizes raised for phones** (brand.json + BRAND-VIDEO.md defaults): eyebrow 30, supporting line 38, captions 52,
  end-card tagline 30 (at 1080p). Captions re-chunked to ≤ 6 words, right edge ≤ ~900 px (measured in the font),
  titles/figures never split across lines (`keep_together`); supporting lines balanced over two lines.
- **Eyebrows final** (BRAND-VIDEO.md rule: makes sense with the sound off, not a sentence fragment, never repeats
  the headline). You found it: WELCOME TO UNSEARCHABLE · list: IN THE COMMENTS BELOW · Founder Perks: FREE PROGRAMS.
- Overflow check extended to eyebrows (one line) and list items; it stopped one render (an eyebrow at 666 vs 664 px)
  until the tracking estimate was corrected (letter-spacing counts between letters, not after the last): 658 px.
- "Club Strategy Strategy": not reproducible. The caption data, the rendered frame and the audio all have it once
  (WhisperX and a beam-5 re-transcription both hear one 0.52 s "strategy"). A duplicate-word check now runs on
  every caption line before render: none in either video.
- Phone (390 px) stills: `v2/stills/brent-unsearchable-5641_phone-390px-sheet.png`. Full preview with everything:
  `v2/brent-unsearchable-5641_full-with-overlays_720p.mp4` (preview audio).

### Auphonic file back #1 (2026-10-22): synced
`~/Downloads/brent-unsearchable-5641_for-auphonic (1).wav` (Auphonic output: mono, −14.8 LUFS, +6.41 s padding, title tag) →
`v2/audio/brent-unsearchable-5641_auphonic-output.wav` → `workflows/auphonic-sync.py` →
`v2/audio/brent-unsearchable-5641_auphonic-synced.wav` (+ `.sync.json`).
- Start jingle/padding: **307,618 samples = 6.4087 s** (found by cross-correlation, confidence 515); end jingle cut
  by the cut length (36.167 s exactly).
- Per-piece offsets vs global: all 7 pieces 0 samples. Drift start/middle/end 0 / 0 / 0 samples. Written at the constant offset (no rebuild).
- Lip check (p/b bursts in the synced audio vs frames, `v2/stills/lips-pb-check.jpg`): 'Put' (after a pause): lips closed 2 frames before the burst, opening on it ✓. Mid-phrase words ('building', 'programs') inconclusive (the burst detector caught a neighbouring sound), so the sample-exact correlation is the evidence.

### Checkpoint 4: Auphonic export (2026-10-22)
- `v2/audio/brent-unsearchable-5641_for-auphonic.wav` (+ copy in ~/Downloads): 48 kHz / 24-bit, **mono (source L/R correlation 0.99 on speech, side channel −23 dB: effectively mono)**, **36.167 s**
  (cut only, no end-card tail). RAW gain: every piece at its original level, only the 70 ms crossfades (and the
  L/J-cut audio tails), no leveling / normalization / limiter / EQ. Peak −11.1 dBFS.
- Mono because the two iPhone channels carry the same voice.
- Noise floor: constant by construction (one gain everywhere) and the room is steady: room tone in the source's own pauses holds within 2 dB across the whole recording.
- Sync reference for the returned file: `v2/audio/brent-unsearchable-5641_sync-reference.wav` (+ `.map.json` with every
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
| You found it | "…welcome to **Unsearchable**. You found it." 1.27 s | 4.5 s | WELCOME TO UNSEARCHABLE (his words) | YOU FOUND IT. | rule |
| Introduce yourself (list) | "**Put** your name," 10.37 s; items on "name" / "building" / "one thing" | 10.5 s | IN THE COMMENTS BELOW (his words). Alt: none | INTRODUCE / YOURSELF · Your name / What you're building / One thing you're stuck on | active marker |
| Founder Perks | "the **Founder** Perks section" 29.80 s | 3.9 s | FREE PROGRAMS (his words). Alt: YOUR FREEBIES | FOUNDER / PERKS | rule |

✅ CONFIRMED by Brent (2026-10-22), was pending: the section name "Founder Perks".
"You found it" triggers on "Unsearchable" (same breath) so the list keeps ≥ 4 s spacing; "FREE · JUST ABOVE" dropped.
Captions: `v2/captions.json` (chunking list in the report). Inter 600 44 px white, soft shadow, lower-left from x 96,
baseline ≈ y 960, ≤ 860 px wide (measured in the real font), 3–7 words per line chosen by a small line-breaker
(prefers breaks after commas / at pauses / before connectives; never ends a line on "the", "of", "my"…).
Captions follow the AUDIO across L/J-cuts. Never overlap a graphic: captions end by x ≈ 890, graphics start at
x 1040. Brand fixes: Unsearchable, Founder Perks (no "Skool"/"school" is said).
End card: from his last word, footage → brand-black over 500 ms, white lockup at 34 % width, tagline (eyebrow
style, muted) 300 ms later; ends at cut + 4 s. No CTA, no URL.
**Phone width (390 px):** headlines read (~15 pt); captions small but legible (~9 pt); supporting lines marginal
(~6.5 pt); eyebrows and the end-card tagline are NOT legible (~4.5 pt) unless the phone is turned sideways.
Clips: `v2/test/` (test-1 You found it, test-2 list, test-3 Founder Perks, test-4 captions with graphic, test-5 end card), `v2/test/*phone-width-390px.png`, full previews `*_full-with-overlays_720p.mp4`.

### Grade, round 3 (2026-10-22): full match to 5648 via a shared-object LUT
Ruling: option A matched 4 patches by the numbers but still read warmer/yellower, oranger in the face, hazier,
with a cyan glass slab. Match the whole look. 5648 does not change.

Method (`workflows/match-grade.py`, spec `v2/match.json`, LUT `v2/match/5641-to-5648.cube`, git-ignored and
rebuilt by `match-grade.py fit`): 5 frame pairs (5648 graded, 5641 bare conform), regions = skin (face-mesh:
forehead/cheeks/nose, no eyes/brows/mouth/beard), jacket and shirt (face-relative, hands removed), wall, chair,
spindles, door trim, teal cabinet, stairwell highlights. Each region binned by lightness quantiles (skin also by
chroma) → OKLab quadratic correction to identity, ridge 0.02, black/white anchors → 33³ LUT, applied at decode
(ffmpeg, 16-bit). Then the frosted-glass panel: static soft mask in source coords (edge measured at x≈1636 top
→ 1614 bottom, right after the white frame), saturation × 0.5, feather 10 px; clean at both zoom extremes.
Clarity 0.08 (radius 40) on luma: matches 5648's face texture (L* std 12.16 vs 12.12). Grade sliders neutral.

Down-weighted, and why: **spindles and cabinet** (weight 0.3): in 5648 they're seen THROUGH the glass French
doors (5648's spindles read L* 28 vs 5 direct in 5641): not a true correspondence; **chair** (0.5): 5641 samples
the window-lit top of the chair back. **Stairwell highlights**: colour-only match (5648 sees them through glass).

| Region ΔE2000 vs 5648 | before (conform) | old A | new |
|---|---|---|---|
| skin | 5.84 | 1.79 | **1.24** |
| jacket | 3.68 | 4.64 | **1.93** |
| shirt | 3.33 | 1.23 | **0.86** |
| wall | 3.47 | 0.69 | **1.75** |
| chair | 7.06 | 3.53 | 2.90 |
| trim | 3.33 | 4.31 | 3.69 |
| cabinet (through glass in 5648) | 8.37 | 3.17 | 4.84 |
| spindles (through glass in 5648) | 13.04 | 16.16 | 15.48 |
| stairwell highlights (colour only) | 4.14 | 4.71 | 1.42 |
| **median** | 4.14 | 3.53 | **1.93** |

| Whole-region means | mean L* | mean C* | neutral b* (trim, shirt, jacket) |
|---|---|---|---|
| 5648 reference | 38.38 | 7.13 | 2.37 |
| 5641 before | 42.14 | 8.12 | −0.83 |
| 5641 old A | 37.29 | 8.08 | 0.63 |
| 5641 new | 38.85 | 6.92 | 0.80 |

The yellow you saw wasn't in the neutrals (old A's were slightly cooler than 5648); it was in the window-lit
surfaces: skin b* 11.1 (old A) → 9.1 new vs 9.0; chair 13.0 → 9.7 vs 8.7; stair highlights 17.0 → 12.2 vs 10.1.
Skin redness spread now matches too (a* p90 22.4 vs 22.2): matching means only let 5641's redder nose/cheek
patches through, so skin is binned by chroma as well.
Trim stays ~1.6 b* cooler than 5648's and 3.7 ΔE: the trims are different doors lit from different angles.
Process slip (caught): one refit sampled 5641 with the previous LUT already applied (the render block pointed at
it); the tool now always samples the bare conform, and the report reads the old grade from match.json.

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

### 5641 specifics (Checkpoint 3b)
- **Runtime 36.17 s + 4 s black = 40.17 s** (was 37.93 s).
- Joins (both cut frames on-lens at every join): a→b 178 ms (L +125), b→c 185 ms (L +152), c→d 180 ms,
  d→e 177 ms, e→f 177 ms, **f→g 112 ms (L +298)**.
- **Conflict, f→g ("…Founder Perks section." → "They're free programs"):** blink at 68.067 (preceded by a
  look-away), and a blink at 70.2 on the way back. Eyes need picture-out ≤ 68.033 (last frame 68.000) and
  picture-in ≥ 70.267; with "section." ending at 68.29 and "They're" starting at 70.64 in the source, that caps
  the air at **112 ms**, under the ~150 floor. Chosen: 112 ms. Alternatives: 145 ms with a half-closed last frame
  (68.033), or a +665 ms L-cut (~0.4 s of visible lip-sync slip). 70.267 is on lens but his lids are still a
  little heavy after the blink; the next clean frame (70.300) would cut the air to ~79 ms.
- Correction logged: 68.033 was first marked "verified" from a small frame strip; at full resolution it is
  half-closed. The first 3b render used it; it was re-planned and re-rendered before delivery.
- Mid-piece: 0 glances. One 0.62 s pause inside d ("one thing ⏸ that you're stuck on"); eyes on the lens through
  it, so it reads as emphasis: kept, flagged.
- Address B (`pieces.addressB.json`) now has its own conflict at the splice (b→c); resolve only if B is chosen.

### 5641 regrade (option A baked into the previews; B and C in `picks.json` "grade_options")
Fitted to 5648's approved grade on measured patches: door-trim COLOUR (white-balance reference), wall RGB, shirt
black, skin over 24 face-tracked cheek patches. A = rgb_gain [0.937, 0.943, 0.937], black 0.0286, contrast 1.091
@ 0.48, saturation 1.152, shoulder 0.9, warm 0, shadow neutral 0.7. B = A + warm 2. C = A + contrast 0.04.

| Patch (8-bit RGB) | 5641 before | 5641 A | 5648 reference |
|---|---|---|---|
| Door trim | 199 190 184 | 187 179 171 | 202 192 179 |
| Wall | 168 176 175 | 155 166 165 | 155 166 166 |
| Skin (24 cheeks) | 176 132 129 (R/G 1.341, luma 141) | 169 122 120 (R/G 1.382, luma 132) | 167 121 121 (R/G 1.379, luma 131) |
| Black (shirt) | 15 15 17 | 12 12 15 | 12 12 14 |

Findings vs the brief: "flat/milky" confirmed (lifted blacks, brighter wall); overall ~7 % brighter than 5648.
"Ruddy skin" NOT confirmed: averaged over 24 patches 5641's skin was slightly LESS red than 5648 (a single cheek
patch in shadow said the opposite). "Cyan door trim" NOT the trim (it's a warm white): the cyan-gray surface is the
large frosted-glass door panel on the right of 5641's frame (118 132 132 before), real tinted glass that 5648 doesn't
have. A matches the trim's colour, so it leaves the glass cyan; a hue-targeted fix is possible if you want it.
The trim reads darker than 5648's (187 vs 202) at matched wall/skin: the two setups are lit differently.

### Checkpoint 2 rulings (2026-10-22)
- Approved as-is: HDR conform; grade (black 0.03, contrast 1.08 @ 0.48, shoulder 0.9, warm 1.5, shadow
  neutral 0.7); black panel as the bright-room graphics default; the eyes-open adjustments.
- **Grain: OFF, final** (Skool re-encodes; grain turns into compression noise).
- **Graphics stack from the TOP of the zone**: his hands own the lower right.
- **Number graphics: one line, never wrapped; number + panel inside the zone and the 96 px safe margin.**
  brand.json graphic-number is now 104 px at 1080p.
- Preview B = A + a deliberate ~5 % punch-in (straight cut to the tighter frame, pulse continues) at the joins
  where his hands pop in/out. Spec: `v2/pieces.B.json` (`make-pieces.py <job> B`), renders to `processed-B/`.
- **Address: version A** (clean cut on silence, 3-item list). Version B
  ("where you're located" kept via a splice in connected speech) stays reproducible: `make-pieces.py 5641
  addressB` → `v2/pieces.addressB.json` (c in 30.833, 30 ms crossfade at the join; runtime 39.10 s). Its first
  frame hasn't been eye-checked; do that if B is chosen. A/B audio: `v2/audio/address-ab.wav`.
- **Eyebrow "FREE · JUST ABOVE" rejected** ("just above" means a spot on the Skool page; meaningless out of
  context). Propose sound-off eyebrow copy from his words at Checkpoint 5.
- **Headroom fix.** Measured on source frames with a ruler: his curl tips reach y ≈ 25–45 px of the 2160 px
  source (1.2–2.1 % from the top edge before any crop; the dense hair outline is at y ≈ 130–180). The crop
  can't go above the source, so **3 % headroom above the curl tips is impossible at any zoom**. Done instead:
  `headroom: "max"` (per piece, the crop sits at the source's top edge at the piece's widest frame, face
  planted through the piece) and the **pulse cut from ±3 % to ±2.5 %** (1.077 ↔ 1.133) with a 5.2 % cap on any
  one piece's move (`max_move`). Result: the crop top stays within 0–31 px of the source top on every frame
  (A and B, incl. punch frames), so the curl tips are never cut (they touch at worst) and the hair outline
  has ≥ ~5 % headroom at the tightest point. Eye line now 29.4–31.5 % (A), 30.3–33.1 % (B) of height.
- B punch joins: 16.43 (c→d), 30.30 (e→f), 32.33 s (f→g). f and g are back to back, so g's punch compounds:
  B's tightest frame is zoom 1.211 (crop 3,172 px, still ≥ 2,560).

### The cut (`v2/pieces.json`, generated by `v2/make-pieces.py`)
In/out points are measured, not taken from Whisper: each cut sits 0.10 s before the measured acoustic
onset and 0.55 s after the measured offset (snapped to the 30 fps grid); every edge is ≥ 20 dB under
speech. Overrides, all measured on frames:
- c in = 32.000 (the only silence before "and").
- e out = 62.300: his head starts turning at ~62.3, after "amazing." (ends 61.995).
- **f: L-cut.** Blink 68.07–68.13 then a look-away from 68.17, but "section." ends 68.21. Picture
  ends 68.067 (last open-eyed frame 68.033); audio runs 233 ms on under g (`audio_tail`). g starts
  0.233 s earlier (70.300, eyes on lens) so timing is unchanged; that stretch is silence (speech at 70.64).
- Eyes checked open on every piece's first and last frame (c's first frame looks slightly below the
  lens, his normal eye line).

See `v2/cut-table.md` for every piece and join. **Runtime 37.93 s** (1,138 frames) + end card. Shorter than
the ~43 s estimate because the address ruling also removes "where you're calling from / located".

**Audio** (`v2/audio/brent-unsearchable-5641-voice-camera.wav`, preview only): −16 LUFS per piece,
levels matched at every join (all within 0.3 dB after matching, measured on speech either side), 70 ms
equal-power crossfades at all 6 joins.

### Framing / zoom / grade (`render` block)
- Face locked at **x 36.0 %**, eyes at 28.4 % of height on every frame of every piece (measured).
  His natural median position is 38.7 %. The extra 2.7 % left comes from keeping the light switch on
  the left wall out of the frame edge (`edge_objects` exclude, source x 0–160 incl. the sign at bottom
  left): at zoom 1.08 the crop got pinned and his face slid up to 2.2 % during the pulse, so base zoom
  went to **1.105**. Pulse 1.072 ↔ 1.138 (±3 %), alternating in/out piece to piece, continuous across
  joins, pivoting on his face. Crop 3,375–3,582 px wide (≥ 2,560 for 1440p delivery).
- At the tightest point (1.138) the top of his hair touches the top edge (he sits high in the original).
- **Grade** (identical both videos, `render` block): black point 3 %, contrast 1.08 pivoted at skin level
  (0.48), soft shoulder from 90 % (whites never clip; max ≈ 92–94 %), warm +1.5, shadow chroma pulled 70 %
  toward neutral (the conform's blacks leaned blue: shirt 19/25/30 → 7/9/10). Saturation 1.0. Skin measured
  before/after: 165/118/117 → 161/114/112 (5641), 169/125/122 → 167/122/119 (5648). No low-light faking
  (ruling below). Grain: shown on/off at 5 code values (luma only, ~1 px); **off** until you choose.
- Joins most likely to read as jumps (hands pop in/out, head tilt): 3 c→d, 5 e→f, 6 f→g. A continuous
  zoom doesn't hide a jump (no size change at the cut); the locked face is what does. Fix if wanted: a
  deliberate 4–6 % zoom step at those joins only.

### Graphics zone (checked on stills)
Panel at x 1040+ clears his head (head ends ≈ x 930 at 1080p). His raised hand ("just above", 1:07)
comes up into the lower half of the zone, so graphics stack from the top of the zone (y ≈ 160–470).
Captions in the lower-left zone sit over his jacket, never over the graphics.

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
