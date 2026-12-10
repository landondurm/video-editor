# Hook pass (optional, organic-style)

After transcribing, check the first 1–2 sentences for the three parts of an organic hook, **in this order**:
1. **Context** — what the video is about and who it's for, immediately (first ~2 s).
2. **Lean** — a stat, pain point or surprise that makes them want more.
3. **Snapback** — a line that pulls them the *opposite* way they were leaning.

If the footage has all three but out of order or padded, **reorder and trim what was said** so the opening hits context
→ lean → snapback, and put the context **on screen as text + a visual from frame 1**. If a part is missing from the
footage, **don't fake it**: no invented lines, no stitched words that change the meaning. Flag it in the storyboard with
a line the creator could re-record. Off unless asked for; the default pipeline is unchanged.

## Run it
```bash
python3 workflows/hook-pass/hook_pass.py sentences projects/<job>/transcript/words.json [--clip C0348] [--from 0 --to 120]
#   → timed sentences (S001 …). Classify the opening (judgement: Claude reads them, the script never guesses).
#   Write projects/<job>/hook/<deliverable>/hook.json (format in hook_pass.py's docstring): each part = sentence ids +
#   word times + the exact words, order 1/2/3; or {"missing": true, "rerecord": "<a line to record>", "why": "..."};
#   on_screen = {"text", "visual", "from": 0}. A better arrangement elsewhere in the footage goes in "footage_option".
python3 workflows/hook-pass/hook_pass.py check projects/<job>/hook/<d>/hook.json      # → hook-flags.json; exit 1 if anything's missing
python3 workflows/hook-pass/hook_pass.py edl  <hook.json> transcript/cuts.json transcript/cuts.hook.json   # rough-cut jobs
python3 workflows/storyboard/build.py <job> <d> <render> <beats.json> --hook projects/<job>/hook/<d>/hook-flags.json
```
- `check` refuses: a part out of order, a part with no real words/times behind it, context not on screen from frame 0,
  a missing part without a re-record suggestion.
- `edl` (rough-cut `cuts.json`) puts the hook segments first, in hook order, and removes those words from where they were
  (same clip only); slivers under 0.5 s left between parts are dropped. Splice as usual (`splice.sh`), keep the original
  `cuts.json` — the hook version is a separate file you opt into.
- Ad-engine jobs (pieces.json): the arrangement becomes the opening pieces of that deliverable; cards keep their frame-1
  context text.

## Tested 2026-12-09 on brent-cleaning-ads (the three shipped openings, nothing changed in the ads)
- Ad A: context "Hey, cleaners, most website companies," → lean "they take your money first and then you find out if it
  works." → snapback "We completely flipped that." ✓ · on screen from frame 1: FLIP "Most website companies".
- Ad C: "Hey cleaners, most website companies" → "take six weeks and three phone calls before you even see anything." →
  "FirstGen builds your website and your own dashboard in about an hour." ✓ · WAIT "Your new website".
- Ad B: context + lean ("Cleaners, what if your website fixed itself to get you more jobs?") but **no snapback** — the next
  line moves to the product → flagged in B's storyboard with a re-record line ("Right now, your site is the exact same as
  the day it went live."). The footage does hold a full arrangement (the alternate hook the user ruled out for the matched
  ad: "Cleaners, your website hasn't gotten any better since the day it went live. Ours gets better every single day."),
  recorded as `footage_option`, not applied. `edl` on that option put context/lean/snapback first and removed them from
  their old spot; negative tests (out of order, invented line, context not on screen) all exit 1.
