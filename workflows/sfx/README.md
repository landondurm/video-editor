# workflows/sfx — the sound-effects step

Real recorded SFX where texture matters, code-generated SFX where precision matters, every sound on its exact frame.
It touches nothing upstream: it reads the cue list a build already writes and remixes onto the existing silent render.

| Piece | What it is | Where |
|---|---|---|
| **earshot** | sound effects rendered from code (252-sound bank, no samples, no models); each take reports its measured peak, so a sound is aimed by its peak at the cue's frame | `tools/earshot/.venv` (pinned: `tools/earshot/PINNED_COMMIT`, from github.com/Leonxlnx/earshot; NOT the PyPI `earshot`) |
| **Real SFX** | Claude skill (Clipwing): swaps a typed cue list for REAL recordings from a library, whooshes on their measured peak, hits on their arrival, levelled per role | `.claude/skills/real-sfx` (vendored, `SOURCE.md` has the commit) |
| **Openverse** | the real recordings, searched by API, **CC0 and Public Domain Mark only**: no attribution owed, commercial use and edits allowed (these run as paid ads) | `assets/sfx/openverse/<role>/`, provenance + license of every file in `credits.json` |

## Use

```
uv run workflows/sfx/sfx.py fetch [--per-role 8]     # grow the library (whoosh, hit), reindex Real SFX
uv run workflows/sfx/sfx.py short <clip folder>      # e.g. projects/sales-call-four-steps/clips/proof-gets-bought
```

`short` reads `styles/paid-social/sfx.json` (every pop / tick / swipe / whoosh / thud the paid-social build emitted):

- **swipe, whoosh, thud → real recordings.** Real SFX `from_cues.py` + `mix.py`, from the Openverse library.
- **pop, tick → earshot.** The sound is `ui_pop/soft` or `hover_tick/mid`, its measured peak on the cue's video frame (fps-snapped). Measured on proof-gets-bought: 23 cues, max error 0.01 ms.
- **Level:** the new SFX layer is level-matched to the build's old synthesized layer (same integrated loudness under the voice). One gain covers the whole layer, so the real/code balance holds.
- **Mix:** the short's Auphonic voice, untouched, plus the SFX, through the build's own ×4-oversampled limiter at −2 dBFS.

Output: `outputs/<name>.sfx.mp4` (picture stream-copied from the silent render) + `outputs/<name>_sfx.wav` (SFX only).
Before/after: `outputs/<name>.paid-social.mp4` vs `outputs/<name>.sfx.mp4`.

Notes: Real SFX also lists picture moments with no sound near them; check those frames and add cues if they deserve one.
Its pitch-tuning step wants ffmpeg's `rubberband`, which this ffmpeg lacks; it isn't used for whoosh/hit placement.
