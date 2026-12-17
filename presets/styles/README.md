# Reference styles (named presets from a creator's videos)

Each folder is one creator's style, built from `references/<name>/links.txt` and kept separate — never blended, and never
written into the locked presets (`presets/*.md`, `presets/captions/`, `presets/tiktok-raw/`).
- `STYLE.md` — the brand sheet: **in every video** (the preset is built from these) / **in most** (used only where every-
  video leaves a choice open) / **only once** (listed so they aren't mistaken for the style), graphics and b-roll described,
  the measurements, and how the preset maps to them.
- `params.json` — what `apply.py` renders: captions (font, weight, size, case, words per caption, position, emphasis by
  weight / colour / box, shadow / stroke), topic label, split layout, screenshot cards, takeovers, zoom pattern, SFX, music.
  Grades are never copied from a reference (CLAUDE.md: grade to the room you have).
- Use on a job: `uv run presets/styles/apply.py <name> <clip.mp4> <words.json> <out.mp4> [--title "…"] [--panels a.png,…]
  [--cards "img:t0:t1;…"] [--takeover "t0:t1:WORD"] [--cutout matte.mkv]` — panels/cards/takeovers take the job's own
  real assets. `--cutout` (a matte from `workflows/cutout.py` for the takeover window) puts the takeover word BEHIND the
  speaker, who stays in place; without it the speaker sits below the word.
  `--panel-video panel.mov` (split layouts) plays an animated panel (panel_box size, frame-locked) instead of stills;
  with `--cutout` covering the clip, the speaker is cut out onto the page's grid. `--inserts "clip.mov:t0:t1;…"` puts
  full-frame graphic clips over the footage (captions stay on top). `--punch-at "t,…"` adds punch-in points (zoom
  only), e.g. at every graphic boundary. Pace targets per style: `references/pace.py <name>` → the sheet's Pace section.
- **Moves (graphic-heavy, nick-saraev look A `nick-cream`, look B `nick-grid`):** these render through the move engine in `presets/styles/moves/`
  instead of `apply.py`. Each style sheet's "Moves" table is the creator's design vocabulary (layout, visual, type,
  motion, when to use it). Per job, read the transcript beat by beat, pick a move per beat, and write
  `projects/<job>/styles/plan-<style>.json` (`base`, `words`, `matte` from `workflows/cutout.py` on a 1080×1920 copy,
  `face` from `workflows/face-frame.py`, `beats` with `t0/t1/move/why` + the move's params filled from that beat's own
  words and the job's own captures). Then `uv run --with numpy --with opencv-python-headless --with pillow python
  presets/styles/moves/render.py <graphic-heavy|nick-cream|nick-grid> <plan.json> <out.mp4>`. The engine frames the speaker from
  the clip's own face measurement (tight head-and-shoulders, above the hands), refuses the same move twice in a row,
  and fails the render if a head is cropped on any cut-out frame. Never reuse a previous job's graphics.
- Add references: put links in `references/<name>/links.txt` → `references/rebuild.sh <name>` → ask Claude to rebuild the
  preset. New creator: make the folder + links.txt the same way.
Presets (2026-12-09): `hormozi`, `nick-saraev`, `graphic-heavy`, `minolee`. 2026-12-16: `paid-social` (own engine:
`presets/styles/paid-social/build.py stills|render <plan.json>`, see its STYLE.md). Side-by-sides (reference | Ad C's opening in
the style): `~/Downloads/style-references/<name>-vs-my-clip.mp4`.
