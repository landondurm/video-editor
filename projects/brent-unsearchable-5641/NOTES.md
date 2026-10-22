# brent-unsearchable-5641 — job notes

Brent Engelman, talking to camera, freestyle (no script). A Skool lesson for the Unsearchable
community, delivered 16:9. One of two separate videos shot 2026-10-22 (the other is
`brent-unsearchable-5648`). Look, motion, captions, end card: `brand/unsearchable/BRAND-VIDEO.md`.

## Status

- ✅ Steps 1–3 · ✅ Checkpoint 1 approved (2026-10-22) · ✅ step 4 cut · ✅ step 5 framing/zoom/grade
- ✅ Checkpoint 2 approved with fixes (2026-10-22) · ⏸ **Checkpoint 3: 720p previews A and B sent** (`v2/brent-unsearchable-5641_preview-{A,B}_720p.mp4`), waiting for notes.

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
  "Your action" card. **"Founder Perks" is PENDING CONFIRMATION** of the exact section name (title case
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
