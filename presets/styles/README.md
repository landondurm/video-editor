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
- Add references: put links in `references/<name>/links.txt` → `references/rebuild.sh <name>` → ask Claude to rebuild the
  preset. New creator: make the folder + links.txt the same way.
Presets (2026-12-09): `hormozi`, `nick-saraev`, `graphic-heavy`, `minolee`. Side-by-sides (reference | Ad C's opening in
the style): `~/Downloads/style-references/<name>-vs-my-clip.mp4`.
