# nick-saraev — reference style

Built from 5 reels (`references/nick-saraev/links.txt`, downloaded 2026-12-09): DgnPxSBIbso, DgsZu6ZhP1i, DgrqmAKhVZp,
DgmgLi8hCw-, DgjWcLvh2iY. One editor, one system: very consistent. Add links → `references/rebuild.sh nick-saraev`.

## In every video (5/5) — the preset
- **Split layout, graphic on top, Nick below.** The top ~45 % is a panel of real material — product UIs, GitHub/docs
  pages, tweets, terminals, game footage, phone screens — and the bottom ~40 % is Nick to camera (black hoodie, podcast
  mic, plain grey wall) in a **rounded-corner frame**. When there's nothing to show he goes full screen for a beat.
- **A textured backdrop behind both panels**, never flat: light graph-paper grid (3/5), navy blueprint with white corner
  ticks (1/5), warm paper (1/5) — the texture changes per video, the idea doesn't.
- **Captions sit in the gap between the panels** (y ≈ 0.54), bold geometric sans in sentence case, **1–2 words at a time**,
  dark on light backdrops / white on the blueprint, no box, no shadow. **One keyword per caption on a solid bright-blue
  highlight box** with white text ("now **BUILD**", "**jailbreak**", "**Open**").
- **Fast** (23–41 cuts/min); every cut either swaps the top panel or reframes Nick (punch-ins at cuts in 5/5).
- **A music bed** under the voice in all 5 (light, constant, never ducked hard).
- **Ends on "comment <WORD>"** with the word in the blue highlight box.

## In most videos (3–4 of 5)
- **Annotation on the panels**: blue outline rings round a word in a screenshot, blue highlight on a phrase, selection
  handles (design-tool squares) on the frames — the panels look *edited live*.
- **An orange pixel-art mascot** (the Claude Code critter) dropped in a corner of the panel (3/5), and cards with a thin
  orange border + soft shadow (product/UI cards, 3/5).

## Only once
- The blueprint navy backdrop with white corner ticks (DgrqmAKhVZp); the warm cream paper backdrop (DgnPxSBIbso); game
  footage clips with a "Real gameplay" stamp and a pixel-font keyword (DgjWcLvh2iY); a before/after grid ("Original /
  After Heretic", DgmgLi8hCw-).

## Graphics and b-roll, described
The graphics are **real screens, presented like a design file**: each panel is a screenshot or screen recording of the
actual thing he's talking about (a repo, a tweet, a CLI session, a phone UI, a game), cleaned up, scaled into a rounded
card with a soft shadow, sometimes with a short title bar ("The engine inside Horizon Forbidden West"). Emphasis is done
like a designer marking up a mock: blue selection boxes, blue outlined words, blue highlight bars — one accent colour
(bright blue ~#2D7BFF) plus the occasional orange from the product itself. Motion is small: panels slide/scale in on
the cut, the highlight box snaps on with the word. B-roll is never stock: it's the product, the code or the game. No
3D, no transitions beyond cuts.

## Measured (references/nick-saraev/analysis/style.json)
| | DgjWcLvh2iY | DgmgLi8hCw- | DgnPxSBIbso | DgrqmAKhVZp | DgsZu6ZhP1i |
|---|---|---|---|---|---|
| length | 52 s | 41 s | 48 s | 32 s | 39 s |
| cuts / min | 23 | 27 | 24 | 41 | 34 |
| face on screen | 80 % | 48 % | 72 % | 44 % | 49 % |
| caption centre (y) | 0.54 | 0.54 | 0.56 | 0.55 | 0.55 |
| words / caption | 2 | 1 | 2 | 2 | 1 |
| music bed | yes | yes | yes | yes | yes |
"face on screen" < 100 % = the moments the top panel goes full screen. SFX density not measured (see hormozi/STYLE.md).

## Two looks (checked frame by frame, 2026-12-10) — they don't mix
- **Look A, "cream card" (DgnPxSBIbso only):** warm cream page (RGB ~249,249,244, soft leaf shadows darkening the top
  corners to ~221); white **rounded cards with terracotta (~#D9775A) borders** and soft glow; **serif italic** accents
  in terracotta ("16", "3D", a terracotta label "for gorgeous AI videos") — the headline is up only for the opening
  ~4.5 s, after that each card carries its own heading; designed visuals: **fanned numbered cards with icons** (1.8 s),
  **flow diagram with icon nodes** that light up ("3D scene → Effects → Export", 7.5 s), **product UI as a card with a
  cursor doing the action** (remove-background, Export → MP4, 16 s / 37 s), **screens cropped tight** with a magnifier on
  the one thing named ("Frame upscale 4x", 31 s). Captions **bold dark sans between the card and the speaker, the
  current word dark and the coming words grey**. Speaker at the bottom in a **rounded box ~94 % wide with a thin
  terracotta border, his plain grey studio inside, his head breaking out over the top edge**; no handles. Cuts to
  full-face talking-head shots (grey studio, white captions, grey for coming words) between card sections. A pixel
  mascot rides the box edge (his brand character: not copied).
- **Look B, "grid / blueprint" (DgjWcLvh2iY, DgmgLi8hCw-, DgrqmAKhVZp, DgsZu6ZhP1i):** light grid paper (or a navy
  blueprint grid), dark or white product-screen cards, the speaker in a rounded box with a **blue selection frame and
  handles**, captions with a **blue keyword box** (a pixel/arcade display font in DgjWcLvh2iY). params.json is look B.

## User rulings (2026-12-10) — these win over the references where they differ
- Cards are on screen from the first frame of a card section, fill most of the width, and each does something about every
  half second (tick off, light up, type, click, zoom); no hold over ~1 s.
- No shrunk real screenshots: build the screen as a card (like "Build your website") or crop tight on one readable part.
- Icons are colorful 3D-style app icons (as the reference), never thin line icons.
- Speaker framing: a tight head-and-shoulders punch-in, no table or hands in frame.
- Build each beat from its own reference moment so the layouts change like his; keep his bordered speaker box and his
  full-face cuts where he cuts to full face (an earlier no-box / no-full-face ruling was withdrawn the same day).

## Pace — graphics per second (measured 2026-12-10, `uv run references/pace.py nick-saraev`)
5 videos, 3.5 min, 65 graphic appearances (a graphic = a panel or full page; a panel swap is a new one):
- **0.31 new graphics per second** (18.3/min; one every **3.27 s**). Per video 11.5–24.4/min.
- **Graphics are on screen 65 % of the time.** Each holds a **median 2.07 s** (middle half 1.16–2.84 s): longer than
  graphic-heavy, because a panel MOVES while it's up (scroll, zoom into the part he's naming, a cursor that clicks).
- Plain talking-head stretches between: **median 2.6 s**.
**Keep this pace:** for a clip of length L, plan ≈ 0.31 × L panel changes, each ~2 s, and animate inside each panel on
the words: a real capture scrolled/zoomed to the thing he names, a cursor that clicks on the beat
(`apply.py --panel-video`). The speaker is cut out onto the grid, never in his room (`workflows/cutout.py` →
`--cutout`): the references sit on a clean backdrop.

## The preset (params.json)
Split layout on a light grid (panel y 0.05–0.47, speaker frame y 0.58–0.98, 22 px corners, blue selection handles);
panels = the job's own real assets (screenshots / captures), swapped at every cut; captions Inter Bold 64 px, dark,
2 words, y 0.535, keyword on a #2D7BFF box with white text; punch-ins 1.00 ↔ 1.12 at cuts; music bed on (needs a track:
set `music.track`; the demo has none).
