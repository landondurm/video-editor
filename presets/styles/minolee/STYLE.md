# minolee — reference style

Built from 5 reels (`references/minolee/links.txt`, downloaded 2026-12-09): DegXneUNOip, DgsUYkCTw9j, Df2a2YkCTBh,
Dfhm9hFHAl8, DflcLspiT9H. One creator, one consistent "native app" look. Add links → `references/rebuild.sh minolee`.

## In every video (5/5) — the preset
- **It looks native to the app, not produced.** Selfie-close or desk-camera framing, handheld or propped phone, natural
  room light (a sunny high-rise apartment, a dark room lit by RGB strips, a night street), wired earbuds in, a drink can
  in hand. No grade beyond the phone's own (measured L 23–50, warmth all over the place = whatever the room was).
- **Captions in the app's own type** (TikTok Sans / the in-app "Classic" style): small (text ≈ 2.7–3.3 % of the
  height), white, a soft drop shadow, **sentence case, 2–3 words**, centred around the chest (y ≈ 0.50–0.77), **no box,
  no colour, no emphasis** — the analyser's "solid box" is wrong again (white text over bright rooms).
- **Talking head carries it**: face on screen 67–100 % of the time; plain **jump cuts** between takes with a small punch
  (punch-ins at cuts 5/5), and a slow creep-in inside shots (5/5).
- **Medium pace** (12–21 cuts/min) — slower than the other three presets; he lets sentences run.
- **A quiet music bed** under the voice (5/5).

## In most videos (3–4 of 5)
- **Real screenshot cards of the proof**, floating in the top half for a second or two: YouTube search results with view
  counts, a TikTok video card ("12.4M views · 1.8M likes"), his profile card ("272.7K followers"), Claude Code screens —
  rounded corners, no border, no shadow, exactly as captured (4/5).
- **A hook line at the top in the same native font**, white, no box: "POV: Claude is editing 7 REELS while i sleep (idek
  how to code) 😭", "How I'd Build a Personal Brand in 2027 (If I Had to Start Over)", "19 years old:" (3/5).

## Only once
- The night street walk-and-talk (Df2a2YkCTBh): handheld outdoors, a top line ("You're not authentic.") held for the
  opening ~10 s of 58 s, then gone (an earlier version of this sheet said "the whole video"; measured 2026-12-10, it
  isn't); across the references the top line is gone a sixth to a quarter of the way in (the "POV" line ~10 s of 42 s); the RGB-lit room with Claude Code screen recordings (DegXneUNOip) — the only video that cuts away from his face
  for long stretches (b-roll/graphics 33 %); a "19 → 23 years old" age counter that ticks up at the top (DgsUYkCTw9j).

## Graphics and b-roll, described
Almost none, on purpose. The only graphics are **screenshots of real numbers and real screens**, pasted in like a
story sticker — no frames, no animation beyond appearing, no brand colour, no icons, no motion design. The "b-roll" is
the screen he's talking about, or a different room/time of the same person (the age montage). The edit's job is to keep
the native-phone authenticity: no zoom effects beyond the jump-cut punch, no transitions, no SFX, nothing that looks
designed.

## Measured (references/minolee/analysis/style.json)
| | DegXneUNOip | Df2a2YkCTBh | Dfhm9hFHAl8 | DflcLspiT9H | DgsUYkCTw9j |
|---|---|---|---|---|---|
| length | 42 s | 58 s | 117 s | 78 s | 133 s |
| cuts / min | 13 | 13 | 19 | 21 | 18 |
| face on screen | 67 % | 100 % | 100 % | 100 % | 100 % |
| face size (height share) | 0.23 | 0.49 | 0.17 | 0.29 | 0.22 |
| caption centre (y) | 0.55 | 0.77 | 0.50 | 0.55 | 0.65 |
| words / caption | 2 | 2 | 3 | 3 | 2 |
| music bed | yes | yes | yes | yes | yes |

## The preset (params.json)
Captions TikTok Sans semibold (wght 600) 50 px, white, soft shadow, sentence case, 3 words, y 0.56, no box. A top hook
line in the same font (no box) for the first quarter of the clip (minimum 2 s, so a short clip can still read it; capped at 10 s, which is what both
references with a timed top line hold regardless of length). Real screenshot cards (the job's own captures) top-left for ~1.5 s
where the line names the thing. Jump-cut punch 1.00 ↔ 1.08, slow creep 0.5 %/s. No grade, no SFX; music bed (needs a track).
