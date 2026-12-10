# Storyboard review (optional, before export)

A local page with every beat of a finished cut, so the user approves each one or flags it with a note **before** step 7
(export). Only flagged beats get redone. Notes can become permanent rules (`RULES.md`, read before every edit).

## Run it
```bash
J=projects/<job>
python3 workflows/storyboard/beats_from_plan.py $J/v2/out/<ad>/plan.json /tmp/beats.json --pieces $J/v2/pieces.json
python3 workflows/storyboard/build.py $J <ad> <render.mp4> /tmp/beats.json   # → $J/storyboard/<ad>/index.html + frames/
python3 workflows/storyboard/serve.py $J/storyboard/<ad> 8765              # → http://localhost:8765/  (Ctrl-C to stop)
python3 workflows/storyboard/flagged.py $J/storyboard/<ad>                 # → REDO list; exit 1 while beats are unreviewed
```
- **A beat** = one spoken line (piece) on the final timeline: its middle frame (+ first frame inset), time range, what's
  said, the caption phrases, the graphic(s) on screen with their cue times, the SFX cues and the music cue.
  `beats_from_plan.py` reads this editor's ad-engine plan; any other engine only has to write the same `beats.json`
  (`{"beats": [{"id", "t0", "t1", "said", "caption", "graphic", "sound", "music"}]}`) and `build.py` works unchanged.
- **The page**: Approve, or Flag + a note + "one-time fix" / "permanent rule" (asked right on the page, per note).
  Save → `review.json` in the storyboard folder (earlier saves kept as `review.<n>.json`); reloading shows the saved state.
- **Permanent rules** are appended to `RULES.md` (repo root) with the job, beat and date; duplicates are skipped.
  One-time fixes stay in `review.json` and the job's NOTES.md.

## After a review
1. `flagged.py` → the REDO list. Redo **only** those beats; approved beats are not touched (same cut, same graphics,
   same timing). Where the engine renders parts (incremental graphics / per-layer), re-render only those parts.
2. Before acting on a note, confirm with the user whether it's one-time or a rule if the page choice looks wrong for it
   (e.g. a rule-sounding note saved as one-time).
3. Rebuild the storyboard from the new render for the redone beats and serve it again; export only when every beat is
   approved (`flagged.py` exits 0 with no REDO lines).

Tested 2026-12-09 on brent-cleaning-ads Ad A (11 beats): page built from the final, a review driven through the real UI
(approve all, flag one one-time, one rule) saved through the server, rule written (to a test file via
`STORYBOARD_RULES`), `flagged.py` listed exactly the 2 flagged beats, reload restored the state. Test data removed.
