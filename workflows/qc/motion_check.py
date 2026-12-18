# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile", "pillow"]
# ///
"""motion_check.py — motion QA on a FINISHED long-form render (Remotion overlays; anim_qa.mjs covers HyperFrames shorts).

  uv run workflows/qc/motion_check.py <job> <render>      → projects/<job>/review/motion-<render>.jpg (+ exit 1 on STILL)

For every graphic layer in the engine plan (layers.py): four frames across its first 2.5 s go into one strip per graphic
(motion judged across frames, never one still), and full-screen graphics are tested for movement: the mean pixel change
between +1.5 s and +2.3 s; under 0.4 levels → STILL ("nothing going on in them"). Side panels sit over moving footage,
so they're judged on the strip only."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
job, render = sys.argv[1], os.path.abspath(sys.argv[2])
JD = job if os.path.isdir(job) else os.path.join(REPO, "projects", job)
sys.path.insert(0, os.path.join(REPO, "workflows", "longform")); argv = sys.argv; sys.argv = ["x"]
import engine; sys.argv = argv
E = engine.Ctx(JD); X = engine.load_layers(E)

def frame(t, w=480):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.3f}", "-i", render, "-frames:v", "1", "-vf", f"scale={w}:-2",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    h = len(raw) // (w * 3); return np.frombuffer(raw, np.uint8)[:w * h * 3].reshape(h, w, 3)

rows, still = [], []
for k, l in enumerate(X[:-1]):
    t0, d = l["from"], l["dur"]
    if d < 1.2: continue
    ts = [t0 + x for x in (0.15, 0.6, 1.2, min(d - 0.1, 2.3))]
    fr = [frame(t) for t in ts]; rows.append((l, ts, fr))
    if l.get("_full") and d > 2.6:
        a, b = frame(t0 + 1.5).astype(float), frame(t0 + 2.3).astype(float)
        if np.abs(a - b).mean() < 0.4: still.append((t0, l["comp"]))
h, w = rows[0][2][0].shape[:2] if rows else (270, 480)
sheet = Image.new("RGB", (w * 4, (h + 36) * len(rows)), (16, 16, 20)); d = ImageDraw.Draw(sheet)
for r, (l, ts, fr) in enumerate(rows):
    d.text((8, r * (h + 36) + 10), f"{int(l['from'] // 60)}:{l['from'] % 60:05.2f}  {l['comp']}{'  (full)' if l.get('_full') else ''}", fill=(230, 230, 230))
    for c, (t, f) in enumerate(zip(ts, fr)): sheet.paste(Image.fromarray(f), (c * w, r * (h + 36) + 36))
os.makedirs(os.path.join(JD, "review"), exist_ok=True)
out = os.path.join(JD, "review", f"motion-{os.path.splitext(os.path.basename(render))[0]}.jpg"); sheet.save(out, quality=80)
print(f"motion-check · {os.path.basename(JD)}: {len(rows)} graphics, {len(still)} STILL → {out}")
for t0, comp in still: print(f"  STILL  {int(t0 // 60)}:{t0 % 60:05.2f}  {comp}: nothing moves between +1.5 s and +2.3 s")
sys.exit(1 if still else 0)
