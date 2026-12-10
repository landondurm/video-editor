# /// script
# requires-python = ">=3.10"
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""
screen_activity.py — measure what happens on a screen recording, so layout calls (face vs dashboard)
and PiP corners are driven by evidence, not guesses.

  uv run workflows/screen_activity.py <screen.mp4> <out.npz> [--hz 5] [--tpl widget.png]

Per sample (default 5/s, decoded at 640 px wide):
  act   — fraction of content pixels that changed vs the previous sample (> 12 code values)
  cx,cy — centroid of the changed pixels (source px; NaN when nothing changed)
  bbox  — bounding box of the changed pixels (source px)
  cur   — best guess at the mouse cursor: the small, compact change blob (NaN if none)
  wid   — top-left of a recorder widget found by template match (if --tpl), with its score
"""
import sys, subprocess, json, argparse
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--hz", type=float, default=5); ap.add_argument("--tpl")
a = ap.parse_args()

pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height", "-of", "json", a.src], capture_output=True, text=True).stdout)
W, H = pr["streams"][0]["width"], pr["streams"][0]["height"]
sw = 640; sh = round(H * sw / W); k = W / sw
tpl = cv2.imread(a.tpl, cv2.IMREAD_GRAYSCALE) if a.tpl else None
if tpl is not None:
    tpl = cv2.resize(tpl, (round(tpl.shape[1] / k), round(tpl.shape[0] / k)))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-vf", f"fps={a.hz},scale={sw}:{sh}", "-f", "rawvideo",
                      "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
size = sw * sh
prev = None; rows = []
while True:
    buf = p.stdout.read(size)
    if len(buf) < size:
        break
    g = np.frombuffer(buf, np.uint8).reshape(sh, sw)
    wx = wy = ws = np.nan
    mask_w = None
    if tpl is not None:
        r = cv2.matchTemplate(g, tpl, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r)
        ws = mv
        if mv > 0.6:
            wx, wy = ml[0] * k, ml[1] * k
            mask_w = (ml[0] - 4, ml[1] - 4, ml[0] + round(190 / k), ml[1] + round(85 / k))
    act = 0.0; cx = cy = np.nan; bb = [np.nan] * 4; cur = [np.nan, np.nan]
    if prev is not None:
        d = cv2.absdiff(g, prev) > 12
        if mask_w:
            x0, y0, x1, y1 = mask_w; d[max(0, y0):y1, max(0, x0):x1] = False
        d[:round(30 / k)] = False                         # the menu-bar clock ticks every minute
        n = int(d.sum()); act = n / d.size
        if n:
            ys, xs = np.nonzero(d)
            cx, cy = xs.mean() * k, ys.mean() * k
            bb = [xs.min() * k, ys.min() * k, xs.max() * k, ys.max() * k]
            nl, lab, st, cen = cv2.connectedComponentsWithStats(d.astype(np.uint8), 8)
            small = [i for i in range(1, nl) if 4 <= st[i, cv2.CC_STAT_AREA] <= 400
                     and st[i, cv2.CC_STAT_WIDTH] <= 30 and st[i, cv2.CC_STAT_HEIGHT] <= 30]
            if small:
                i = max(small, key=lambda i: st[i, cv2.CC_STAT_AREA])
                cur = [cen[i][0] * k, cen[i][1] * k]
    rows.append([act, cx, cy, *bb, *cur, wx, wy, ws])
    prev = g
p.wait()
A = np.array(rows, dtype=np.float64)
np.savez(a.out, hz=a.hz, w=W, h=H, act=A[:, 0], cx=A[:, 1], cy=A[:, 2], bbox=A[:, 3:7], cur=A[:, 7:9], wid=A[:, 9:12])
print(f"{len(A)} samples at {a.hz}/s → {a.out}")
