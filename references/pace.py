# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""pace.py <name> — how often a new graphic appears in a creator's references, and how long each one stays.

  uv run references/pace.py graphic-heavy        → references/<name>/analysis/pace.json + a printed summary

Uses the shot lists analyze.py already wrote (analysis/<id>-shots/NNN_<start>.jpg; cut detection calibrated 12/12).
Every shot is sampled at 25/50/75 % and labelled:
  graphic      a light page (≥ 30 % near-white/cream pixels) or a strong accent page (≥ 8 % of the style's accent),
               incl. a cut-out speaker over a page, and split layouts (panel page above, speaker below)
  b-roll       no face and no page (stock, screens without a page)
  talking      a face on its own background
A graphic shot = one graphic appearance (a panel swap is a cut, so it is its own appearance).
Reported per video and pooled: graphic appearances per minute and per second, share of screen time, median/mean
graphic length, median talking stretch between graphics."""
import glob, json, os, re, statistics as st, subprocess, sys
import cv2, numpy as np

NAME = sys.argv[1]; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), NAME)
MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models", "face_detection_yunet_2023mar.onnx")
ACCENT = {"graphic-heavy": (255, 90, 31), "nick-saraev": (45, 123, 255)}.get(NAME, (255, 90, 31))


def frame(v, t, w=270):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={w}:-2", "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    h = len(raw) // (w * 3); return np.frombuffer(raw[: w * h * 3], np.uint8).reshape(h, w, 3) if h else None


def label(img, det):
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    light = ((r > 200) & (g > 195) & (b > 185)).mean()
    ar, ag, ab = ACCENT; acc = ((abs(r - ar) < 60) & (abs(g - ag) < 60) & (abs(b - ab) < 60)).mean()
    det.setInputSize((img.shape[1], img.shape[0])); _, faces = det.detect(img)
    face = faces is not None and len(faces) > 0
    if light >= 0.30 or acc >= 0.08: return "graphic"
    return "talking" if face else "b-roll"


det = cv2.FaceDetectorYN.create(MODEL, "", (270, 480), 0.7)
per, pooled = {}, {"graphic": [], "talking": [], "b-roll": [], "gaps": [], "dur": 0.0}
for v in sorted(glob.glob(os.path.join(ROOT, "*.mp4"))):
    vid = os.path.splitext(os.path.basename(v))[0]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True).stdout)
    starts = sorted(float(re.match(r"\d+_([\d.]+)\.jpg", os.path.basename(f)).group(1)) for f in glob.glob(os.path.join(ROOT, "analysis", f"{vid}-shots", "*.jpg")))
    if not starts: continue
    shots = [(a, b) for a, b in zip(starts, starts[1:] + [dur]) if b - a > 0.05]
    lab = []
    for a, b in shots:
        votes = [label(f, det) for f in (frame(v, a + (b - a) * k) for k in (0.25, 0.5, 0.75)) if f is not None]
        lab.append(max(set(votes), key=votes.count) if votes else "talking")
    G = [b - a for (a, b), l in zip(shots, lab) if l == "graphic"]
    gaps, cur = [], 0.0                                              # talking/b-roll time between two graphics
    for (a, b), l in zip(shots, lab):
        if l == "graphic":
            if cur: gaps.append(cur)
            cur = 0.0
        else: cur += b - a
    per[vid] = {"duration_s": round(dur, 1), "shots": len(shots), "graphics": len(G), "graphics_per_min": round(len(G) / dur * 60, 1),
                "graphic_share": round(sum(G) / dur, 2), "graphic_len_median_s": round(st.median(G), 2) if G else None,
                "graphic_len_mean_s": round(st.mean(G), 2) if G else None, "gap_median_s": round(st.median(gaps), 2) if gaps else None,
                "b_roll_shots": lab.count("b-roll")}
    pooled["graphic"] += G; pooled["gaps"] += gaps; pooled["dur"] += dur; pooled["b-roll"] += [1 for l in lab if l == "b-roll"]
G, D = pooled["graphic"], pooled["dur"]
summary = {"videos": len(per), "minutes": round(D / 60, 1), "graphics": len(G), "graphics_per_min": round(len(G) / D * 60, 1),
           "graphics_per_s": round(len(G) / D, 2), "seconds_between_new_graphics": round(D / max(len(G), 1), 2),
           "graphic_share": round(sum(G) / D, 2), "graphic_len_median_s": round(st.median(G), 2), "graphic_len_p25_p75_s":
           [round(float(np.percentile(G, 25)), 2), round(float(np.percentile(G, 75)), 2)], "gap_median_s": round(st.median(pooled["gaps"]), 2),
           "per_video_graphics_per_min": [p["graphics_per_min"] for p in per.values()]}
json.dump({"summary": summary, "per_video": per}, open(os.path.join(ROOT, "analysis", "pace.json"), "w"), indent=1)
print(json.dumps(summary, indent=1))
for k, p in per.items(): print(f"  {k}: {p['graphics']} graphics in {p['duration_s']} s → {p['graphics_per_min']}/min, {int(p['graphic_share']*100)} % of the time, median {p['graphic_len_median_s']} s")
