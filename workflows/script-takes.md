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
words: each side is clamped to halfway to the next word, then frame-snapped outward. A neighbour
that is a WhisperX **long-span word** (> 1 s) has a fake edge, so only its last half-second is
trusted. On founder-video the producer's "That's" was stamped 2 s before she actually spoke, and
trusting it clipped the tail of the talent's word.

## Before trusting picks: who is speaking?

On a scripted shoot an off-camera producer often reads lines, bullet points and notes aloud.
In a transcript those reads look exactly like takes, and the matcher can't tell voices apart.
(founder-video: the matcher's best "Most contractors can't." was the producer feeding the line.)

```bash
uv run workflows/speakers.py projects/<job>      # → transcript/speakers.json (words.json untouched)
```

It needs no Hugging Face token (`transcribe.sh --diarize` uses gated pyannote; this uses
SpeechBrain's public ECAPA voice model). Name the clusters from the sample lines it prints, then
check every pick's words are the talent's. Cross-check any doubtful pick by **loudness**: on one
track the lav-miked talent sits around −12 dB speech level, the off-mic producer at −15 to −22 dB.

## Real edits: edit specs (`build --edit`)

A finished cut is rarely just "every script line in order". A spec JSON mixes matched lines with
hand-timed takes (interview answers, pickups, two-piece lines) and adds markers:

```json
{
  "name": "Founder video — main", "output": "founder-video-main", "approved": false,
  "gap": 0,
  "items": [
    {"line": 1},
    {"line": 3, "label": "03+04. …", "out_at": 135.18},
    {"clip": "C0131", "from": "0:13.0", "to": "0:25.9", "label": "Q1 (1a) …"},
    {"clip": "C0130", "exact": true, "from": 130.06, "to": 130.94, "said": "we've built", "label": "10. …"},
    {"clip": "C0130", "from": "2:11.70", "to": "2:19.34", "in_at": 131.62, "marker": null}
  ],
  "markers": [
    {"item": "Q1 (1a) …", "offset": 0, "duration": 4, "text": "TEXT: Who's behind this?"},
    {"item": "10. …", "offset": 0, "color": "Purple", "text": "PICKUP: line 10 — placeholder"},
    {"at_end": true, "color": "Yellow", "text": "END CARD: See if your area's open, or talk to our team."}
  ],
  "join_markers": {"punch_in": 1.18}
}
```

- **`{"line": n}`** uses that line's pick from `takes-plan.json`.
- **`{"clip", "from", "to"}`** is a hand-timed take, snapped to words that *start* inside the range
  (so a hand-picked out-point that lands mid-word keeps the word) and padded like a line.
- **`in_at` / `out_at`** override either edge with a measured source time.
- **`"exact": true`** uses `from`/`to` verbatim. Use it when Whisper merged words (a hidden
  restart) and there is no word to snap to.
- **`"marker": null`** suppresses the label marker. Use it on the second piece of a split line.
- **`markers`** anchor to an item by `at` (source time) or `offset` (seconds into the item), or
  to `at_end`. Colors only reach Resolve through the markers EDL; FCPXML markers all import alike,
  so **prefix the text with its type** (TEXT / PICKUP / JOIN / END CARD).
- **`gap`** puts seconds of gap between items. Use it for selects reels.
- **`join_markers`** puts a marker at every join; alternate clips get a punch-in note with Resolve
  Inspector values (Zoom, Position X/Y in timeline pixels, Y up) centred on the detected face and
  clamped so no frame edge shows. Run with OpenCV for the face measurement:
  `uv run --with opencv-python-headless workflows/script-takes.py build …`. Punch-ins stay
  **markers, not FCPXML transforms**, until someone confirms Resolve keeps imported scale.
- **Resolve keeps one marker per frame** (a second marker on the same frame is lost on import),
  so the build nudges collisions forward a frame at a time.

```bash
uv run workflows/script-takes.py build projects/<job> --edit projects/<job>/takes/main.edit.json --dry-run
```

`--dry-run` prints the layout, runtime, per-take listen flags, and **every join** with the speech
level either side (⚠ at ≥ 2 dB steps). It writes nothing and needs no approval. Show that to the
user; on their yes, re-run with `--approved` (it approves the plan and the spec, then writes
`takes/<output>.fcpxml/.edl/.markers.edl`).

## Pickups after finishing has started: hand drop-in, never a re-export

Once the user has done finishing work in Resolve (clip gain, punch-ins, text), that work exists
only in their project. A re-exported timeline would arrive without it. So pickups are **dropped in
by hand**, and Claude's job is to tell them exactly what to drop where:

1. Copy (never move, verify checksums) the pickup clips into `projects/<job>/pickups/<date>/raw/`,
   not the job's `raw/`. The main `words.json` and `takes-plan.json` must stay as exported.
2. Transcribe just those: `transcribe.sh projects/<job>/pickups/<date>` (its own `transcript/`).
3. Put the pickup lines in `pickups/<date>/script.txt` and run `match` on that folder. Run
   `speakers.py` on it if anyone else talked. Hold each pick to the job's constraints (required
   wording, pace against the neighbours).
4. For each pickup, give the user:
   - **source in/out timecode:** embedded file TC + the padded in/out, frame-accurate at the
     clip's rate. That's what Resolve's source viewer shows.
   - **the placeholder it replaces, by record timecode:** read it from the exported FCPXML, not a
     dry run, and keep it in the job's `NOTES.md`. Include the length difference in frames;
     everything downstream shifts by that much if it's ripple-inserted.
   - **clip gain:** if the user normalizes the finished timeline to one target (house default:
     **−16 LUFS** via Normalize Audio Levels, ITU-R BS.1770, independent), just tell them to
     normalize the pickup to that same target. Only when they hand-set gains, measure integrated
     loudness (`ffmpeg … -af ebur128`) of the pickup against its neighbours' source ranges and give
     the difference.
5. Log in the job's `NOTES.md` which read went where and the gain given.

## Measuring what you can't hear

Claude can't listen, so these checks stand in. Say that's what they are when reporting.
- **Pace:** syllables per second against the neighbouring lines in the cut. On founder-video,
  line 8 measured 6.2 against 4.3–4.6, which flagged a rushed read.
- **Hidden restarts:** a long-span word is a suspect. Re-transcribe just that window (whisperx,
  optionally with a disfluent `initial_prompt` such as "Um, uh, we- we've…"); it exposed "We've
  built the business— we've built" behind one 1.1 s "built".
- **Clean cut points:** a 10–20 ms RMS envelope around the cut shows where the silence really is.
  WhisperX word starts ran ~80–90 ms late against the acoustic onset here.
- **Finished or mid-sentence:** pitch at the end of the word. A clear fall plus a real pause reads
  as finished; level or rising reads as continuing. A simple autocorrelation tracker makes octave
  errors, so treat it as a hint and ask the user to listen.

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

### Setting up the project (do this BEFORE importing)

Resolve can't change a project's frame rate once it has a timeline.
1. New project → **File ▸ Project Settings ▸ Master Settings**. Set **Timeline resolution** to the
   resolution the build printed (e.g. 3840×2160 UHD), and both **Timeline frame rate** and
   **Playback frame rate** to the printed rate (e.g. 59.94). Save.
2. Then import the FCPXML as above.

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
| `projects/<job>/takes/<name>.edit.json` | An edit spec (see "Real edits"); outputs land as `takes/<output>.*` |
| `projects/<job>/transcript/speakers.json` | Per-word speaker labels from `workflows/speakers.py` |

Tested 2026-10-21 on synthetic takes (macOS `say` speech with real fillers and restarts, 29.97 fps,
embedded source timecode) through the real WhisperX transcriber. First real job:
`projects/founder-video` (4K 59.94 Sony, five takes, 31 min, edit spec + selects reel; see its
`NOTES.md`). The exported files validate (paths, butt-joins, one marker per frame), but **the
import itself has not yet been confirmed inside Resolve**. Update this line once it has, and say
whether imported markers keep their durations.
