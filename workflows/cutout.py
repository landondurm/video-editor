# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["rembg[cpu]>=2.0.60", "numpy", "pillow"]
# ///
"""
cutout.py — OPTIONAL step: cut the speaker out of a stretch of footage (rembg), so graphics can sit BEHIND them
(a giant word behind the head, a takeover page the speaker stands on). Off unless a graphic asks for it.

  uv run workflows/cutout.py <clip.mp4> <matte.mkv> --from <s> --to <s> [--model birefnet-portrait] [--smooth 0.35]

Writes a lossless grayscale matte video (white = person, FFV1 in .mkv) for <from>–<to> at the clip's own frame rate,
plus <matte>.json {clip, from, to, fps, frames, model}. Graphics read it frame by frame (presets/styles/apply.py
--cutout <matte.mkv>). Only the window is processed: rembg on CPU is ~0.3–1 s a frame, so never run a whole video.
First run downloads the model to ~/.u2net (one time, needs internet).

Models: birefnet-portrait (default: best hair and edge detail), u2net_human_seg (fast, softer edges).
--smooth blends each matte with the previous one (0 = off) to stop edge shimmer between frames.
"""
import argparse, json, os, subprocess, sys, time
import numpy as np
from PIL import Image


def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                   "-of", "json", f], capture_output=True, text=True).stdout)["streams"][0]
    n, d = map(int, j["r_frame_rate"].split("/")); return j["width"], j["height"], n / d, j["r_frame_rate"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clip"); ap.add_argument("out")
    ap.add_argument("--from", dest="t0", type=float, required=True); ap.add_argument("--to", dest="t1", type=float, required=True)
    ap.add_argument("--model", default="birefnet-portrait"); ap.add_argument("--smooth", type=float, default=0.35)
    a = ap.parse_args()
    from rembg import new_session, remove
    W, H, fps, rate = probe(a.clip); n = int(round((a.t1 - a.t0) * fps))
    sess = new_session(a.model)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a.t0:.4f}", "-i", a.clip, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", rate, "-i", "-",
                            "-c:v", "ffv1", "-pix_fmt", "gray", a.out], stdin=subprocess.PIPE)
    prev, k, t = None, 0, time.time()
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        m = np.asarray(remove(Image.fromarray(np.frombuffer(buf, np.uint8).reshape(H, W, 3)), session=sess, only_mask=True,
                              post_process_mask=False), np.float32)
        if prev is not None and a.smooth > 0: m = (1 - a.smooth) * m + a.smooth * prev
        prev = m; enc.stdin.write(np.clip(m, 0, 255).astype(np.uint8).tobytes()); k += 1
        if k % 20 == 0: print(f"  {k}/{n} frames ({(time.time() - t) / k:.2f} s/frame)", file=sys.stderr)
    enc.stdin.close(); enc.wait(); dec.wait()
    json.dump({"clip": os.path.abspath(a.clip), "from": a.t0, "to": a.t1, "fps": fps, "frames": k, "model": a.model, "smooth": a.smooth},
              open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
    print(f"→ {a.out}  ({k} frames, {a.model}, {(time.time() - t) / max(k, 1):.2f} s/frame)")


if __name__ == "__main__":
    main()
