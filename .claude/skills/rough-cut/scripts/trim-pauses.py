# /// script
# dependencies = ["numpy"]
# ///
"""trim-pauses.py <job_dir> <in.json> <out.json> — split every kept piece at internal silences >= MIN_GAP, measured on the raw audio's energy
(not word timestamps: WhisperX hides pauses inside long words). Each side keeps PAD of air; the refiner then
measures the edges as usual. <in.json> = the refiner-measured AUTHORED edges (run refine ONCE on the authored cut, never on
split pieces); <out.json> = the EDL to splice (run it with REFINE=0 or the pieces get re-measured).
Fixed on meta-ads-ai-customers-2027 (2026-12-12): the silence floor is the WHOLE clip's room tone (a per-piece percentile
dropped 291 real words), and no gap is cut if a normal-length word's midpoint sits in it. 175 → 213 pieces, 0 words lost."""
import json, subprocess, sys, numpy as np, os
if len(sys.argv) < 4: sys.exit(__doc__)
J, IN, OUT = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
MIN_GAP, PAD_IN, PAD_OUT, SR, HOP = 0.40, 0.06, 0.09, 16000, 80
audio, floor = {}, {}
WORDS = {c["clip"]: c["words"] for c in json.load(open(os.path.join(J, "transcript", "words.json")))["clips"]}
def clip_floor(clip):
    """Room tone of the WHOLE clip (5th percentile of 5 ms energy): a per-piece percentile reads quiet speech as
    silence on pieces that are nearly all speech (it dropped 291 real words in the first pass)."""
    if clip not in floor:
        x = pcm(clip); e = np.sqrt(np.add.reduceat(x ** 2, np.arange(0, len(x), HOP)) / HOP + 1e-12)
        floor[clip] = float(np.percentile(20 * np.log10(e), 5))
    return floor[clip]
def word_in(clip, a, b):
    """Any normal-length word whose midpoint falls in [a, b]? (long-span >1 s words are WhisperX hiding a pause)"""
    return any(a <= (w["start"] + w["end"]) / 2 <= b for w in WORDS[clip] if w["end"] - w["start"] <= 1.0 and w["end"] > a - 1 and w["start"] < b + 1)
def pcm(clip):
    if clip not in audio:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", clip), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
        audio[clip] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return audio[clip]
# input = the refiner-measured authored edges (refine runs ONCE, on the authored cut; never on split pieces)
segs = json.load(open(IN))["segments"]; out = []; cut_s = 0.0; n_split = 0; skipped = 0
for s in segs:
    x = pcm(s["clip"])[int(s["start"] * SR):int(s["end"] * SR)]
    e = np.sqrt(np.add.reduceat(x ** 2, np.arange(0, len(x), HOP)) / HOP + 1e-12); db = 20 * np.log10(e)
    on = db > clip_floor(s["clip"]) + 12
    idx = np.flatnonzero(on)
    if len(idx) == 0: out.append(s); continue
    pieces, start = [], 0; gaps = []
    run_start = None
    for k in range(len(on)):                                # silent runs strictly inside the speech
        if not on[k] and run_start is None and k > idx[0]: run_start = k
        if on[k] and run_start is not None:
            if (k - run_start) * HOP / SR >= MIN_GAP: gaps.append((run_start, k))
            run_start = None
    bounds = [s["start"]]
    for g0, g1 in gaps:
        a, b = s["start"] + g0 * HOP / SR, s["start"] + g1 * HOP / SR
        if word_in(s["clip"], a, b): skipped += 1; continue      # a real word lives here: never cut it
        bounds += [a + PAD_OUT, b - PAD_IN]; cut_s += (b - a) - PAD_OUT - PAD_IN; n_split += 1
    bounds.append(s["end"])
    gaps_kept = (len(bounds) - 2) // 2
    for i in range(0, len(bounds), 2):
        p = dict(s); p["start"], p["end"] = round(bounds[i], 3), round(bounds[i + 1], 3)
        if gaps_kept: p["split_from"] = s["line"]
        out.append(p)
json.dump({"segments": out}, open(OUT, "w"), indent=1)
spoken = sum(p["end"] - p["start"] for p in out)
print(f"{len(segs)} pieces → {len(out)} after splitting {n_split} internal pauses (≥{MIN_GAP}s); removed {cut_s:.1f}s; "
      f"{skipped} quiet gaps left alone because a word sits in them; cut length ≈ {spoken/60:.2f} min")
