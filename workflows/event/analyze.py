# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""
event/analyze.py — per-clip camera-motion + activity analysis for EVENT-mode shot selection.

  uv run workflows/event/analyze.py projects/<job> [--jobs 6] [--force]
      analyses every clip under the cut.json roots AM / BR / TM
      → projects/<job>/event/analysis/<ROOT>_<clip>.json   (per-frame series, ~29.97 fps)
      → projects/<job>/event/analysis/summary.json          (per-clip shake / pan / activity stats)

Per frame pair (640×360, every 2nd frame of the 59.94 source): sparse LK flow → RANSAC partial affine
= the CAMERA move (dx, dy in 1080p px, rotation, scale). Everything the camera move doesn't explain is
SUBJECT activity: 75th-percentile residual of the tracked points (people moving, gesturing, hugging).
Shake = camera path minus its 0.5 s Gaussian-smoothed path (high-frequency jitter, 1080p px);
pan = speed of the smoothed path (px/s). Audio RMS per 0.1 s (laughs, applause) rides along.
Window scoring lives in pick.py; this file only measures.
"""
import concurrent.futures as cf, json, os, subprocess, sys

import cv2, numpy as np

W, H, K = 640, 360, 1920 / 640          # analysis size; K scales px → 1080p px


def frames(path):
    hw = ["-hwaccel", "videotoolbox"] if path.upper().endswith(".MP4") else []
    p = subprocess.Popen(["ffmpeg", "-v", "error", *hw, "-i", path, "-vf",
                          f"select='not(mod(n\\,2))',scale={W}:{H}:flags=area,format=gray", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H)
        if len(b) < W * H:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W)
    p.wait()


def audio_rms(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", "8000",
                          "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    n = len(x) // 800
    if n == 0:
        return []
    r = np.sqrt((x[:n * 800].reshape(n, 800) ** 2).mean(1))
    return [round(float(v), 1) for v in 20 * np.log10(r + 1e-9)]


def smooth(x, sigma):
    if len(x) < 3:
        return x.copy()
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    xp = np.pad(x, r, mode="edge")
    return np.convolve(xp, k, mode="same")[r:-r]


def analyse(path, out):
    prev, pts_prev = None, None
    rows = []
    for g in frames(path):
        if prev is None:
            prev = g; continue
        p0 = cv2.goodFeaturesToTrack(prev, 400, 0.01, 8, blockSize=7)
        dx = dy = da = 0.0; ds = 1.0; act = 0.0; ok = 0
        if p0 is not None and len(p0) >= 12:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=3)
            good = st.ravel() == 1
            a, b = p0[good].reshape(-1, 2), p1[good].reshape(-1, 2)
            if len(a) >= 12:
                M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.5)
                if M is not None:
                    dx, dy = float(M[0, 2]), float(M[1, 2])
                    da = float(np.arctan2(M[1, 0], M[0, 0])); ds = float(np.hypot(M[0, 0], M[1, 0]))
                    pred = a @ M[:, :2].T + M[:, 2]
                    act = float(np.percentile(np.linalg.norm(b - pred, axis=1), 75))
                    ok = int(inl.sum())
        rows.append((dx * K, dy * K, da, ds, act * K, ok))
        prev = g
    if not rows:
        return None
    r = np.array(rows)
    fps = 60000 / 1001 / 2
    cx, cy = np.cumsum(r[:, 0]), np.cumsum(r[:, 1]); ca = np.cumsum(r[:, 2])
    sig = 0.5 * fps
    jit = np.hypot(cx - smooth(cx, sig), cy - smooth(cy, sig)) + np.abs(ca - smooth(ca, sig)) * 1000
    sx, sy = smooth(cx, sig), smooth(cy, sig)
    pan = np.hypot(np.gradient(sx), np.gradient(sy)) * fps
    d = {"clip": os.path.basename(path), "path": path, "fps": fps, "n": len(r),
         "dx": np.round(r[:, 0], 3).tolist(), "dy": np.round(r[:, 1], 3).tolist(), "da": np.round(r[:, 2], 5).tolist(),
         "ds": np.round(r[:, 3], 5).tolist(), "act": np.round(r[:, 4], 3).tolist(), "inliers": r[:, 5].astype(int).tolist(),
         "jitter": np.round(jit, 3).tolist(), "pan": np.round(pan, 2).tolist(), "audio_db_100ms": audio_rms(path)}
    json.dump(d, open(out, "w"))
    return {"clip": d["clip"], "dur": round(len(r) / fps, 2), "jitter_p50": round(float(np.median(jit)), 2),
            "jitter_p90": round(float(np.percentile(jit, 90)), 2), "pan_p50": round(float(np.median(pan)), 1),
            "act_p50": round(float(np.median(r[:, 4])), 2), "act_p90": round(float(np.percentile(r[:, 4], 90)), 2)}


def main():
    a = sys.argv[1:]
    job = os.path.abspath(a[0]); jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 6
    cut = json.load(open(os.path.join(job, "event", "cut.json")))
    od = os.path.join(job, "event", "analysis"); os.makedirs(od, exist_ok=True)
    todo = []
    for root in ("AM", "BR", "TM"):
        d = cut["roots"][root]; d = d if os.path.isabs(d) else os.path.join(job, d)
        for f in sorted(os.listdir(d)):
            if f.startswith("._") or not f.lower().endswith((".mp4", ".mov")):
                continue
            out = os.path.join(od, f"{root}_{os.path.splitext(f)[0]}.json")
            if "--force" in a or not os.path.exists(out):
                todo.append((root, os.path.join(d, f), out))
    print(f"analysing {len(todo)} clips with {jobs} workers", flush=True)
    sp = os.path.join(od, "summary.json")
    summ = json.load(open(sp)) if os.path.exists(sp) else {}
    with cf.ProcessPoolExecutor(jobs) as ex:
        futs = {ex.submit(analyse, p, o): (root, p) for root, p, o in todo}
        for i, fu in enumerate(cf.as_completed(futs)):
            root, p = futs[fu]
            s = fu.result()
            if s:
                summ[f"{root}/{os.path.splitext(os.path.basename(p))[0]}"] = s
            if i % 10 == 0:
                print(f"  {i + 1}/{len(todo)}", flush=True)
    json.dump(summ, open(sp, "w"), indent=1)
    print(sp)


if __name__ == "__main__":
    main()
