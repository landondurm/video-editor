# Script → best takes → Resolve timeline (works on FREE Resolve)

A scripted shoot: you recorded the same lines several times across a folder of raw takes, and you
know exactly which lines you want, in which order. This path transcribes every take, finds every
place each line was said, picks the cleanest read, shows you the picks, and only then exports a
timeline file Resolve imports natively. **Nothing is installed into Resolve and no scripting API is
used**, so it works on the free edition. (The `davinci-resolve` MCP lane needs Studio, since
external scripting is a Studio feature.)

Tool: [`workflows/script-takes.py`](script-takes.py) (stdlib only; `uv run` or `python3`).

## The flow

```bash
# 0. Job folder, as usual: copy (never move) the takes into projects/<job>/raw/
# 1. Transcribe ONCE (the shared WhisperX large-v3 transcript, word-level timestamps)
bash .claude/skills/rough-cut/scripts/transcribe.sh projects/<job>

# 2. The script: projects/<job>/script.txt, one line per line, in order.
#    Blank lines and lines starting with # are ignored.
uv run workflows/script-takes.py match projects/<job>
#    → projects/<job>/takes/takes-plan.md   (the picks + every read found, for review)
#    → projects/<job>/takes/takes-plan.json (machine state)

#    Override any pick (letters are listed per line in the .md):
uv run workflows/script-takes.py pick projects/<job> 3 b

# 3. ONLY after the user approves the picks:
uv run workflows/script-takes.py build projects/<job> --approved
#    → projects/<job>/takes/<job>.fcpxml       (preferred)
#    → projects/<job>/takes/<job>.edl          (fallback)
#    → projects/<job>/takes/<job>.markers.edl  (markers for the EDL route)
```

**The review gate is real:** `build` refuses until the plan is approved, and any `pick` override
un-approves it. Show the user the table from `takes-plan.md` (pick, timecodes, and *why*) and wait
for a yes. Never pass `--approved` on your own judgement. Lines that were never said block the build
unless the user okays `--skip-missing`.

## How a pick is made

Each script line is aligned word-by-word against every take (fuzzy on contractions, digits vs
words, and spelling variants). Any stretch that says at least 70% of the line is a *read*. Each read
gets a penalty; the lowest wins:

| Issue | Penalty |
|---|---|
| Restart phrase inside the read ("let me start over", "sorry", "one more time") | 6 |
| Script word not said | 4 each |
| Repeated word / false start ("the the", "I- I") | 4 |
| Cut-off word ("th-") · WhisperX long-span word (a collapsed repeat) | 3 |
| Wrong word · filler (um, uh, like, you know…) · stutter or filler crowding the cut point | 2 |
| Mid-line pause > 0.6 s (hesitation, often an "um" Whisper didn't write) | 1.5 |
| Unscripted extra word | 1 |
| Low-confidence (mumbled) word · no air at the cut point | 0.5 |

**Ties go to the later take.** That's the house "last take is the warmest" rule (CLAUDE.md
Rules), demoted here to a tie-break because this path's whole point is choosing the cleanest
read. A restarted line still yields a clean read: the alignment starts at the attempt that
completes, so "The first thing you need to—okay, let me start over. The first thing you need to
know…" picks the second attempt.

**Honest limit:** Whisper tidies speech. It drops some ums and smooths some stutters, so
"clean" means clean *on paper*. The pause check catches most of what it hides, but listen to
the picks before approving.

In/out points keep a little air (0.12 s before, 0.25 s after) but never reach into the neighbouring
words: each side is clamped to halfway to the next word, then frame-snapped outward.

## Importing into Resolve (free or Studio)

### FCPXML (preferred: clips + markers in one file)

1. Open (or create) the project. If it's a new project, set **File ▸ Project Settings ▸ Master
   Settings ▸ Timeline frame rate** to the takes' rate *before* importing (the build prints it).
   Resolve can't change a project's rate once it has a timeline.
2. **File ▸ Import ▸ Timeline…** → pick `projects/<job>/takes/<job>.fcpxml`.
3. In the Load XML dialog, keep **Automatically import source clips into media pool** ticked.
   On a fresh project, **Automatically set project settings** (if offered) is also fine to leave on.
   Leave the rest at default and click OK. (Option names vary slightly between Resolve versions.)

### EDL (fallback, if the FCPXML import fails)

1. Import the takes first: drag `projects/<job>/raw/` into the Media Pool.
2. **File ▸ Import ▸ Timeline…** → pick `<job>.edl`, then point it at the Media Pool clips when
   asked. It matches on the clip name in the `* FROM CLIP NAME:` lines and the source timecode.
3. Markers: right-click the new timeline in the Media Pool ▸ **Timelines ▸ Import ▸ Timeline
   Markers from EDL…** → `<job>.markers.edl`.

The EDL only works when every take shares the timeline's frame rate. With mixed rates the build
warns; use the FCPXML.

### What to check first (in this order)

1. **Nothing offline.** No red "Media Offline" clips. If there are, the takes moved; relink
   (right-click ▸ Relink Selected Clips) to `projects/<job>/raw/`.
2. **Frame rate.** Project Settings shows the rate the build printed. A wrong rate plays choppy
   audio or drifts.
3. **Clip count and order.** One clip per script line, in script order. Each blue marker sits on
   its clip's first frame and is named `NN. <line text>`.
4. **First and last words.** Play across 2–3 joins. No clipped first syllable, no half-word at a
   tail. Trim by a frame or two if needed; the cut points come from word timestamps, which can run
   ~50–100 ms late on attacks.
5. **Audio present.** Linked audio came in under each clip (A1).
6. **iPhone / variable-frame-rate footage.** If clips land consistently a few frames early or late,
   the build was told the wrong rate. Rebuild with `--fps` set to the rate Resolve shows for the
   clip (Media Pool ▸ FPS column), e.g. `--fps 30` for iPhone footage that ffprobe calls 29.97.
   (Same trap as the `davinci-resolve` skill's VFR note.)

## Files

| Path | What |
|---|---|
| `projects/<job>/script.txt` | Your lines, in order |
| `projects/<job>/transcript/words.json` | The shared WhisperX transcript (transcribe once) |
| `projects/<job>/takes/takes-plan.{json,md}` | Every read found, the picks, why, approval state |
| `projects/<job>/takes/<job>.fcpxml` | FCPXML 1.9 timeline: clips butt-joined, a marker per line |
| `projects/<job>/takes/<job>.edl` / `.markers.edl` | CMX3600 fallback + Resolve marker EDL |

Tested 2026-10-21 on synthetic takes (macOS `say` speech with real fillers and restarts, 29.97 fps,
embedded source timecode) through the real WhisperX transcriber. The import itself has not yet been
verified inside Resolve; the first real job should confirm it and update this line.
