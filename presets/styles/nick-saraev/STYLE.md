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

## The preset (params.json)
Split layout on a light grid (panel y 0.05–0.47, speaker frame y 0.58–0.98, 22 px corners, blue selection handles);
panels = the job's own real assets (screenshots / captures), swapped at every cut; captions Inter Bold 64 px, dark,
2 words, y 0.535, keyword on a #2D7BFF box with white text; punch-ins 1.00 ↔ 1.12 at cuts; music bed on (needs a track:
set `music.track`; the demo has none).
