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

## Moves — the design vocabulary, look A "cream card" (engine: `presets/styles/moves/nick_cream.py`)
The preset is his vocabulary, **not** a previous job's graphics with new text. On every new video: read the transcript
beat by beat, decide what each beat IS (a process, a comparison, a product action, a count…), pick the move made for
that, and fill it with that beat's own words, 3D icons and the job's own real captures. Never reuse a previous job's
graphics or copy. Vary the layout the way he does: card moves change every beat, a full-face cut every 2–3 cards, the
same move never twice in a row (the engine refuses it).

| Move | Layout · visual · type · motion | Use it when the beat is… | Reference moment |
|---|---|---|---|
| `title_fan` | card zone above his bordered box: headline + terracotta label, fanned numbered cards with 3D icons that lift in turn, optional chip | the opening hook, or a count / list of N | fanned cards 1.8 s / 3.75 s |
| `flow` | one wide card: three numbered icon nodes joined by a line, each lights up on its word; serif-italic accent | a process, sequence or steps | flow card 8.25 s |
| `app_dropdown` | a built app card (sidebar-free UI, rising bars); the cursor travels and clicks the button on the word, a dropdown ticks off | an action in a product (build, export, choose) | app card + cursor 44.0 s |
| `photo_card` | one card with a real capture cropped tight on the readable part, slow push, status chip; big serif-italic label | one real result or screen | photo card 17.3 s |
| `repo_card` | browser card: owner / name, Star on the word, tag chips, a big bouncing 3D icon | introducing a product, feature or tool by name | repo card 23.25 s |
| `compare` | two tilted cards side by side, ✗ on the old one, ✓ on the word; serif-italic label | a comparison: old vs new, slow vs fast | ✗ / ✓ cards 29.25 s |
| `offset` | no speaker: a small white card and a dark card offset across the cream page, rows filling in, a chip on the word | a pairing: before/after, input → output, something missing | offset cards 20.25 s |
| `magnifier` | one card with a real capture; a white/terracotta loupe travels to the detail and magnifies it, footer name + a dashed chip that fills terracotta on the word | one detail inside a real screen: a column, a number, a setting | "Frame upscale / 4x" loupe 41.5 s |
| `face` | full-face cut on his grey studio, white captions, coming words grey | an opinion, an emphasis, a turn; 0.5–1.2 s between card sections | full-face cuts between sections |

Captions on card moves: dark under the card, coming words grey.

## Moves — look B "grid / blueprint" (engine: `presets/styles/moves/nick_grid.py`, style `nick-grid`)
One video is ONE look: pick look A (cream card) or look B (grid) for the whole video and never mix their moves. Look B:
light grid paper with ruler ticks and faint arcs, a coordinate chip and a 100 % pill in the bottom band (filler only),
his speaker box as a thin dark frame with white selection handles (head breaking out over the top), headline and
captions bold dark sans with the key word on a blue (#2D7BFF) box in a pixel font (Silkscreen, OFL). Plan param
`keywords` = the words that get the blue box.

| Move | Layout · visual · type · motion | Use it when the beat is… | Reference moment |
|---|---|---|---|
| `grid_card` | headline (small line + big line, key word boxed blue) over one dark card with a real capture, white selection handles; the frame turns blue on the word | introducing a product, repo or screen | "AAA-style games / 10 GitHub repos" card, DgjWcLvh2iY 2 s; "Terrain3D" 14 s |
| `grid_tiles` | headline with a boxed word; 2×2 dark tiles, each ticks its checkbox on its word; the picked one gets the blue frame + handles | options, features or sources: a list of four | "Sculpt, paint, plant" tiles, DgjWcLvh2iY 18 s |
| `grid_face` | full-face cut on his grey studio, white captions with the blue keyword box | an opinion, an emphasis or a turn | full-face cut "so EVERYTHING in", DgjWcLvh2iY 10 s |

params.json + `apply.py` still render the older look B split layout; the move engine is the one that follows the
references.
Run: write `projects/<job>/styles/plan-nick-cream.json`, then
`uv run --with numpy --with opencv-python-headless --with pillow python presets/styles/moves/render.py nick-cream <plan> <out.mp4>`.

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
