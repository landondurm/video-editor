# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""
event/pick.py — rank the best window inside each clip for EVENT-mode shot selection.

  uv run workflows/event/pick.py projects/<job> <dur> [ROOT/clip ...]   (no clips = every analysed clip)
      prints, per clip: steadiness grade, and the best <dur>-second window with its numbers.
  As a module: best_window(job, ref, dur) → dict.

Score per candidate window (0.1 s steps; first 0.8 s and last 0.5 s of a clip excluded: the camera
settles / swings away there):
  + activity   subject motion the camera doesn't explain (people moving, gesturing, laughing), z-scored
               against the whole shoot
  + 0.3·audio  ambient loudness bumps (laughs, applause), z-scored within the clip
  − shake      p75 high-frequency jitter (1080p px) / 10
  − pan        smoothed camera speed above 60 px/s, /60 (a slow drift is fine, a pan is not)
Steadiness grade (calibrated on this shoot: handheld 4K reads 7–12 px and stabilizes cleanly with a ~3 %
zoom): A < 6 px, B < 12, C < 20, D ≥ 20 px or a pan > 150 px/s (D = swap when an alternative exists).
"""
import json, os, sys

import numpy as np


def load(job, ref):
    root, clip = ref.split("/", 1)
    return json.load(open(os.path.join(job, "event", "analysis", f"{root}_{os.path.splitext(clip)[0]}.json")))


def grade(j, pan=0.0):
    return "D" if j >= 20 or pan > 150 else "A" if j < 6 else "B" if j < 12 else "C"


_ACT = None


def act_norm(job):
    global _ACT
    if _ACT is None:
        s = json.load(open(os.path.join(job, "event", "analysis", "summary.json")))
        v = np.array([x["act_p50"] for x in s.values()])
        _ACT = (float(np.median(v)), float(np.percentile(v, 90) - np.median(v) + 1e-6))
    return _ACT


def best_window(job, ref, dur, lo=None, hi=None):
    d = load(job, ref); fps = d["fps"]
    jit, pan, act = np.array(d["jitter"]), np.array(d["pan"]), np.array(d["act"])
    au = np.array(d["audio_db_100ms"]) if d["audio_db_100ms"] else np.zeros(1)
    total = len(jit) / fps
    a0, a1 = max(0.8, lo or 0), min(total - 0.5 - dur, (hi or total) - dur)
    if a1 < a0:
        a0, a1 = 0.2, max(0.2, total - dur - 0.1)
    m, sd = act_norm(job)
    aus = (au - au.mean()) / (au.std() + 1e-6)
    best = None
    for t in np.arange(a0, a1 + 1e-6, 0.1):
        i, j = int(t * fps), int((t + dur) * fps)
        if j <= i:
            continue
        sh = float(np.percentile(jit[i:j], 75)); pn = float(np.percentile(pan[i:j], 75))
        ac = float(np.mean(act[i:j]))
        k0, k1 = int(t * 10), max(int((t + dur) * 10), int(t * 10) + 1)
        sc = (ac - m) / sd + 0.3 * float(aus[k0:k1].mean() if k1 <= len(aus) else 0) - sh / 10 - max(0, pn - 60) / 60
        if best is None or sc > best["score"]:
            best = {"ref": ref, "in": round(float(t), 2), "dur": dur, "score": round(sc, 2), "shake": round(sh, 2),
                    "pan": round(pn, 1), "act": round(ac, 2), "grade": grade(sh, pn)}
    return best


if __name__ == "__main__":
    job = os.path.abspath(sys.argv[1]); dur = float(sys.argv[2])
    refs = sys.argv[3:] or [k.replace("_", "/", 1) for k in
                            (os.path.splitext(f)[0] for f in sorted(os.listdir(os.path.join(job, "event", "analysis")))
                             if f != "summary.json")]
    for r in refs:
        b = best_window(job, r, dur)
        if b:
            print(f"{r:14s} in {b['in']:6.2f}  grade {b['grade']}  shake {b['shake']:5.2f}px  pan {b['pan']:6.1f}  "
                  f"act {b['act']:5.2f}  score {b['score']:6.2f}")
