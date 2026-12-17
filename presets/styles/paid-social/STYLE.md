# paid-social: brand sheet

Built 2026-12-16 from one reference: a phone screen recording of a Mr. Paid Social reel ("Editors should be worried. AI
edited this whole video", ~1:33), played on a monitor and filmed by hand. Only the reel's own picture was read, frame by
frame (1 fps contact sheets in `references/paid-social/frames/`). The TikTok UI, the hand, the monitor and the review-tool
chrome around the reel were ignored. His orange is replaced by **FirstGen purple `#8913EB`** everywhere.

Separate from every other preset: nothing here reads or writes `presets/*.md`, `presets/captions/`, `presets/tiktok-raw/`,
the other `presets/styles/*` folders or `brand/firstgen/`. Purple appears here as fills, glows and text, which the
FirstGen walkthrough kit (`brand/firstgen/BRAND-VIDEO.md`, hairline-only purple) doesn't allow. This preset is the
user's explicit exception for paid-social reels; the walkthrough kit is unchanged.

## In every video (the preset is built from these)

- **Split layout most of the time.** The top panel (y 0–880) is a dark ground `#0B0912` with soft blurred glow blobs
  (purple from the top, deep violet low), drifting so the panel never sits still. The **talking head fills the bottom
  panel** (y 880–1920), framed from the clip's own face measurement. **Graphics never cover the face**: every split
  graphic is clipped to the top panel.
- **Face punch-in with a numbered chapter pill.** Hard cut to a full-frame tight shot (×1.45 on the face) and a dark
  glass pill above the head: purple number + white title ("01 THE OLD WAY"). It floats gently while it holds.
- **Boxed word-chip captions, one accent word.** Uppercase, Sora 800 54 px, every word in its own near-black rounded
  chip, up to 3 words per phrase. Exactly one word per phrase is in purple (`#B46DFF`, the brand hue lifted for
  legibility on black, with a `#8913EB` glow). Words pop in on their own timestamps. On splits they sit on the seam,
  over the very top of the face panel, clear of the head; on punch-ins on the chest (y 1390); on the stack low (y 1560).
- **SFX on every pop.** A pop for chips, tiles, pills and tags; ticks under count-ups; a whoosh for entrances; a swipe for
  card fly-ins and layout cuts; a thud for stamps and collapses. The kit is synthesized (`sfx/make_sfx.py`), not sampled.
- **Constant motion.** A slow push-in on the face in every shot, drifting glows, floating cards and pills.

## In most (used where the beat calls for it)

| Move | When (from what's said) | What it is |
|---|---|---|
| `punch` | the hook, a new chapter, a direct-to-camera line | full-face punch-in + chapter pill `[num, title]`; optional `rec` frame (REC timecode + corner brackets) |
| `count` | a number is said | big white count-up (`from → to`, prefix/suffix) with a purple glow, a small-caps label, optional pop-in tiles (`chips`) |
| `phone` | a site/app/page the viewer should picture | a tilted 3D phone mockup with the real page scrolling, label pills popping on the left |
| `cards` | two or three things side by side | tilted 3D cards flying in on a carousel, label chip on each; `focus` brings one forward and dims the rest |
| `steps` | a numbered process | a 3-wide grid of glass tiles, big purple-gradient numerals, popping in on each step |
| `stack` | the outro / "here's everything" | **layer-stack outro**: the shot itself tilts back into an isometric card and peels into labelled layers beneath it (each tag pops); on beats > 1.6 s it collapses back |
| `stamp` (on any split beat) | a payoff line ("every step for free") | an outlined purple stamp slamming in at an angle |

No move twice in a row (the builder refuses).

## Seen only once (not the style)

The REC/4K·30 camera frame (his "film it" chapter), the 13→20 "cuts found" reference grid, the ElevenLabs music card,
the CapCut/Resolve app icons, the GitHub page captures. These are content, not style; the REC frame is available as a
`punch` option only.

## Measurements (1080×1920)

Seam y880 · top panel graphics inside y 200–860 · pill top y250 · chips 54 px, 12 px radius, 10 px gap · count-up 200 px ·
phone 320×640 at x640 · cards 420×560 · stack: rotateX 56°, rotateZ −34°, scale 0.58, layer gap 120 px.
All numbers live in `params.json`; colors are tokens there and in `style.css`.

## Use on a job

1. Measure the face: `uv run workflows/face-frame.py projects/<job>/outputs/<job>.mp4` (4K source: halve the numbers).
2. Read the transcript beat by beat and write `projects/<job>/styles/paid-social/plan.json` (example:
   `projects/hey-cleaners-most-website/styles/paid-social/plan.json`). Use the job's own real captures; blur phone numbers
   and emails first.
3. Stills before any render: `python3 presets/styles/paid-social/build.py stills <plan.json> [t,t,…]` → `stills/`.
4. After approval: `python3 presets/styles/paid-social/build.py render <plan.json>` → `outputs/<job>.paid-social.mp4`
   (the voice from the cut + every SFX event in `sfx.json`, limited at −1 dBFS).
