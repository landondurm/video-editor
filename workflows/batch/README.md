# Batch mode — a folder of raw clips → 3 storyboarded variations each

**Never started by Claude unless the user says so.** Off by default; the normal pipeline is unchanged.

```
python3 workflows/batch/batch.py              # every clip in projects/_batch/raw/
python3 workflows/batch/batch.py --dry-run    # list what would run, touch nothing
python3 workflows/batch/batch.py --inbox <dir>
```

Runs every clip back to back, no questions. A clip that fails is logged and skipped. **It stops at the
storyboard:** nothing is exported, no Auphonic, nothing is posted or shared, nothing is committed, source
footage is copied (SHA-256 verified) and never touched, locked presets are never written to.

## Per clip

1. **Intake** — copy into `projects/_batch-intake-…/raw/`, verify, probe; HDR/VFR → `hdr-conform.py`.
2. **Transcribe** — `transcribe.sh`, then a **chunked re-read** (`verify.py`): speech regions are found with a
   silence threshold set from the clip's own level (mean − 6 dB) and each region (≤ 15 s; longer ones in 12 s
   chunks with 1.5 s overlap) is transcribed on its own. WhisperX's long-file pass skipped the final 15 s of a
   55 s test clip (the only complete take) — the long-file words are kept as `words.longfile.json`.
3. **Speakers** — `speakers.py` (voice fingerprints). Main speaker = most labelled speech.
4. **Auto rough cut** (`auto_cut`), every decision logged in `batch-log.json → cut`:
   - sentences split on end punctuation, a pause ≥ 0.7 s, or a confident change of voice;
   - the other voice (a producer feeding lines, crew chatter) is dropped; a low-confidence call is dropped
     **and listed under checks**;
   - direction talk ("Ready? Do it again", "Nope", "hold on"…) of ≤ 8 words is dropped;
   - **every reading of the same line is one line** (similar text, or a false start that's the beginning of a
     later reading): the **last complete take** is kept whole, words are never mixed across takes. Complete =
     covers ≥ 90 % of the fullest clean reading, no "nope/again/sorry…", ends on punctuation or a real pause.
     No complete take → best pick kept **and flagged**;
   - a word stamped over 1 s (WhisperX merging "First… First gen") is re-read alone; said twice → the last one;
   - a 1–2 word scrap nobody repeats, with no confident main voice → dropped and listed under checks;
   - a pause > 0.3 s inside a kept take becomes a cut. Then `splice.sh` (refine, frame-snap, J-cut crossfades).
5. **Three variations** (`variations/v1…v3/`), each scaled to 1080×1920 for short-form (BT.709 tagged):

   | | hook arrangement | captions | music |
   |---|---|---|---|
   | v1 | as shot | locked TikTok/raw preset (hook card over the opening line only) | always dry |
   | v2 | strongest number/claim line from the first half moved first, when one qualifies | `hormozi` reference style | from `music/` if it has tracks |
   | v3 | a question line moved first, else the second-strongest claim line | `minolee` reference style | from `music/` if it has tracks |

   Long-form (horizontal) gets no burned captions. Hook reorders move whole lines only; when no line qualifies,
   the variation keeps the as-shot order and differs in captions/music only (logged).
6. **Storyboard** per variation (`storyboard/v1…v3/index.html`) with every flag on its beat and a
   "Dropped — check these" list. Serve all of them with `workflows/storyboard/serve.py <job>/storyboard`.

Uncertain calls are never guessed silently: the best pick is kept and flagged. The job is named from the first
kept line. A summary of the whole batch goes to `projects/_batch/summary-<time>.md`.

## After the batch

The user reviews the storyboards and picks a variation. Only then: Auphonic on that one variation, any music
change, export (`finalize.sh`). Auphonic is never run inside the batch.

## Known limits

- Hook card copy is auto-picked from the opening line (≤ 60 characters, else its first phrase) and flagged —
  the preset expects written copy.
- The TikTok/raw caption chunker can join the end of one line and the start of the next on one caption
  ("anything First gen builds") when the hook has no full stop — that's the locked preset's behaviour.
- Speaker calls on very short words are weak; those land in checks.
