# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""
event/edges.py — set every bite's audio in/out from the AUDIO, not just the WhisperX word times.

  uv run workflows/event/edges.py projects/<job> [--write]
      prints, per bite: measured speech onset/offset, the new in/out, lead/tail, first/last words,
      and whether the out lands on a complete thought; --write stores apre/apost/vpre/vpost in cut.json.

Rules (user spec 2026-11-19):
  in  = measured onset − 0.18 s (never back into the previous word: ≥ prev word end + 0.03 s)
  out = measured offset + 0.40 s of natural tail/breath, tail ≤ 0.50 s past the last word, never into the next
        word (≤ its ACOUSTIC onset − 0.06 s: WhisperX starts run late, and a 40 ms or a >1 s "word" right after
        is an alignment artefact, so the measured onset wins), never past the clip end − 0.02 s
  Onset/offset: 10 ms RMS envelope; threshold = max(room floor + 6 dB, speech p90 − 30 dB); onset = first point
  ≥ 30 ms above threshold within 0.35 s before the first word; offset = last such point within 0.7 s after the
  last word (WhisperX starts run late and ends run early, so the real edges sit outside its timestamps).
  Picture covers the audio: vpre ≥ apre + 0.05, vpost ≥ apost + 0.05 (clip-limited).
  Edge fades (2–3 frames) are applied by build.py (mix.bite_fade_in / bite_fade_out).
A bite whose last word doesn't end a sentence (. ! ?) is flagged INCOMPLETE.
"""
import json, os, subprocess, sys

import numpy as np

SR = 16000


def env_db(path, a, b):
    a = max(a, 0.0)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-t", f"{b - a:.4f}", "-i", path, "-map", "0:a:0",
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    w = SR // 100
    n = len(x) // w
    e = 20 * np.log10(np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
    return a, e                                            # e[k] covers a + k*0.01


def words_for(job, src):
    root, clip = src.split("/", 1)
    tj = {"AM": "transcript/words.json", "BR": "broll-check/transcript/words.json", "TM": "testimonials/transcript/words.json"}[root]
    for c in json.load(open(os.path.join(job, tj)))["clips"]:
        if os.path.splitext(c["clip"])[0] == os.path.splitext(clip)[0]:
            return c["words"], c["duration"]
    raise SystemExit(f"no transcript for {src}")


def measure(path, w_in, w_out, prev_end, next_start, clip_dur, next_dur=None, next_next_dur=None):
    a0 = max(0.0, min(w_in - 1.2, prev_end if prev_end is not None else w_in - 1.2))
    b0 = min(clip_dur, w_out + 1.2)
    a, e = env_db(path, a0, b0)
    t = a + np.arange(len(e)) * 0.01
    speech = e[(t >= w_in) & (t <= w_out)]
    floor = np.percentile(e, 10)
    thr = max(floor + 6, np.percentile(speech, 90) - 30 if len(speech) else floor + 6)
    above = e > thr
    run3 = np.convolve(above.astype(int), np.ones(3, int), mode="same") >= 3
    lo = max(w_in - 0.35, (prev_end or 0) + 0.02)
    cand = np.where(run3 & (t >= lo) & (t <= w_in + 0.05))[0]
    onset = float(t[cand[0]]) if len(cand) else w_in
    # next word's ACOUSTIC onset: first ≥30 ms rise after a ≥120 ms dip below threshold, after the last word
    nxt = None
    k = np.where(t >= w_out)[0]
    quiet = 0
    for i in k:
        quiet = quiet + 1 if not above[i] else (0 if quiet < 12 else quiet)
        if quiet >= 12 and run3[i]:
            nxt = float(t[i]); break
    if next_start is not None:
        # transcript next word is an artefact only if it is >1 s long, or a <80 ms blip followed by a >1 s "word"
        wd = next_dur if next_dur is not None else 0.2
        artefact = wd > 1.0 or (wd < 0.08 and next_next_dur is not None and next_next_dur > 1.0)
        if not artefact:
            nxt = min(nxt, next_start) if nxt is not None else next_start
    hi = min(w_out + 0.7, (nxt if nxt is not None else 1e9) - 0.04, clip_dur)
    cand = np.where(run3 & (t >= w_out - 0.05) & (t <= hi))[0]
    offset = float(t[cand[-1]] + 0.01) if len(cand) else w_out
    return onset, offset, float(floor), float(thr), nxt


def main():
    job = os.path.abspath(sys.argv[1])
    cp = os.path.join(job, "event", "cut.json")
    cut = json.load(open(cp))
    roots = {k: (v if os.path.isabs(v) else os.path.join(job, v)) for k, v in cut["roots"].items()}
    rows = []
    for it in cut["items"]:
        if "bite" not in it:
            continue
        root, clip = it["src"].split("/", 1)
        d = roots[root]
        path = next(os.path.join(d, f) for f in os.listdir(d) if os.path.splitext(f)[0] == os.path.splitext(clip)[0])
        ws, cdur = words_for(job, it["src"])
        i0 = min(range(len(ws)), key=lambda k: abs(ws[k]["start"] - it["in"]))
        i1 = min(range(len(ws)), key=lambda k: abs(ws[k]["end"] - it["out"]))
        prev_end = ws[i0 - 1]["end"] if i0 > 0 else None
        next_start = ws[i1 + 1]["start"] if i1 + 1 < len(ws) else None
        next_dur = (ws[i1 + 1]["end"] - ws[i1 + 1]["start"]) if i1 + 1 < len(ws) else None
        nn_dur = (ws[i1 + 2]["end"] - ws[i1 + 2]["start"]) if i1 + 2 < len(ws) else None
        onset, offset, floor, thr, nxt = measure(path, ws[i0]["start"], ws[i1]["end"], prev_end, next_start, cdur,
                                                 next_dur, nn_dur)
        a_in = max(onset - 0.18, (prev_end + 0.03) if prev_end is not None else 0.0, 0.0)
        junction = nxt is not None and nxt - ws[i1]["end"] < 0.12      # no pause: speaker runs straight on
        a_out = (ws[i1]["end"] + (nxt - ws[i1]["end"]) / 2) if junction else \
            min(offset + 0.40, ws[i1]["end"] + 0.50, (nxt - 0.06) if nxt is not None else 1e9, cdur - 0.02)
        next_start = nxt
        apre, apost = round(ws[i0]["start"] - a_in, 3), round(a_out - ws[i1]["end"], 3)
        it["in"], it["out"] = ws[i0]["start"], ws[i1]["end"]
        it["apre"], it["apost"] = apre, apost
        it["vpre"] = round(min(max(it.get("vpre", 0.3), apre + 0.05), ws[i0]["start"]), 3)
        it["vpost"] = round(max(min(max(it.get("vpost", 0.4), apost + 0.05), cdur - ws[i1]["end"] - 0.02), apost), 3)
        last = ws[i1]["w"]
        rows.append({"id": it["bite"], "src": it["src"], "in": round(a_in, 2), "out": round(a_out, 2),
                     "lead": round(ws[i0]["start"] - a_in, 2), "onset_lead": round(ws[i0]["start"] - onset, 2),
                     "tail": round(a_out - ws[i1]["end"], 2), "speech_tail": round(offset - ws[i1]["end"], 2),
                     "first": " ".join(w["w"] for w in ws[i0:i0 + 3]), "last": " ".join(w["w"] for w in ws[max(i1 - 2, i0):i1 + 1]),
                     "complete": last.rstrip()[-1:] in ".!?",
                     "limit": "NO PAUSE: junction cut" if junction else "next word" if next_start is not None and a_out >= next_start - 0.061 else
                              "clip end" if a_out >= cdur - 0.021 else "",
                     "len": round(a_out - a_in, 2)})
    for r in rows:
        print(f"{r['id']:4s} {r['src']:16s} in {r['in']:7.2f} → out {r['out']:7.2f} ({r['len']:5.2f}s)  lead {r['lead']:.2f} "
              f"tail {r['tail']:.2f}{' [' + r['limit'] + ']' if r['limit'] else ''}  "
              f"{'OK ' if r['complete'] else 'INCOMPLETE '}| \"{r['first']} …\" … \"… {r['last']}\"")
    if "--write" in sys.argv:
        json.dump(cut, open(cp, "w"), indent=1)
        json.dump(rows, open(os.path.join(job, "event", "bite-edges.json"), "w"), indent=1)
        print("cut.json updated")


if __name__ == "__main__":
    main()
