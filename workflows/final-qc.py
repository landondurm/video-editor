# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow", "opencv-python-headless", "scipy"]
# ///
"""
final-qc.py — QC a finished deliverable before it's reported.

  uv run workflows/final-qc.py <pieces.json> <final.mp4|.mov> [--preview <approved preview.mp4>] [--expect <seconds>]

Checks and prints:
  • container: duration (vs --expect), frame count, fps, size, codecs, pixel format, COLOUR TAGS (bt709 ×3, tv range)
  • picture: black frames (blackdetect) and frozen stretches (freezedetect) OUTSIDE the end-card slot, where
    black/still is by design
  • audio: digital dropouts inside the cut (stretches < −90 dBFS for ≥ 50 ms; room tone is far above that),
    integrated loudness and true peak
  • stills at full resolution → v2/final/qc/<file>-<name>.jpg: first frame, the middle of every graphic, every
    punch-in frame, the end card; each also compared with the approved preview at the same time (both scaled to
    640×360): mean |ΔRGB| and the luma mean/spread difference, which catch a gamma or range shift from the encode.
"""
import json, os, re, subprocess, sys
from fractions import Fraction

import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import importlib.util
_s = importlib.util.spec_from_file_location("prerender", os.path.join(REPO, "workflows", "prerender.py"))
pr = importlib.util.module_from_spec(_s); _s.loader.exec_module(pr)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def frame(path, t, size=None):
    vf = ["-vf", f"scale={size[0]}:{size[1]}:flags=area"] if size else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", path, "-frames:v", "1", *vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    pr_ = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", path]).stdout)["streams"][0]
    w, h = size or (pr_["width"], pr_["height"])
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    pieces, f = a[0], a[1]
    prev = a[a.index("--preview") + 1] if "--preview" in a else None
    expect = float(a[a.index("--expect") + 1]) if "--expect" in a else None
    spec, cfg, job = pr.load(pieces)
    fps = float(Fraction(cfg["fps"]))
    P = spec["pieces"]; F0 = np.cumsum([0] + [round((p["out"] - p["in"]) * fps) for p in P])
    cut = F0[-1] / fps
    plan, _ = pr.overlay_plan(spec, cfg, job)
    endcard = next((o for o in plan if o["id"] == "end-card"), None)
    ec0 = endcard["start"] / fps if endcard else cut
    probe = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name,profile,width,height,pix_fmt,"
                            "r_frame_rate,nb_frames,bit_rate,color_primaries,color_transfer,color_space,color_range,channels,sample_rate,bits_per_sample",
                            "-of", "json", f]).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video"); au = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    dur = float(probe["format"]["duration"]); size = int(probe["format"]["size"])
    tags = (v.get("color_primaries"), v.get("color_transfer"), v.get("color_space"), v.get("color_range"))
    ok_tags = tags == ("bt709", "bt709", "bt709", "tv")
    print(f"{os.path.basename(f)}: {size / 1e6:.1f} MB, {dur:.3f} s" + (f" (expect {expect:.2f}: {'✓' if abs(dur - expect) < 0.04 else '✗'})" if expect else ""))
    print(f"  video {v['codec_name']} {v.get('profile', '')} {v['width']}×{v['height']} {v['pix_fmt']} {v['r_frame_rate']} fps, {v.get('nb_frames', '?')} frames"
          + (f", {int(v['bit_rate']) / 1e6:.1f} Mbps" if v.get("bit_rate") else "") + f"; colour {tags} {'✓' if ok_tags else '✗'}")
    print(f"  audio {au['codec_name']} {au.get('channels')} ch {au.get('sample_rate')} Hz" + (f" {au.get('bits_per_sample')}-bit" if au.get("bits_per_sample") else "")
          + (f", {int(au['bit_rate']) / 1e3:.0f} kbps" if au.get("bit_rate") else ""))
    # picture faults
    e = run(["ffmpeg", "-hide_banner", "-i", f, "-vf", "blackdetect=d=0.05:pix_th=0.10,freezedetect=n=0.001:d=0.5", "-an", "-f", "null", "-"]).stderr
    blacks = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", e)]
    fz = [float(m.group(1)) for m in re.finditer(r"freeze_start: ([\d.]+)", e)]
    bad_black = [b for b in blacks if b[0] < ec0 - 0.05]
    bad_freeze = [t for t in fz if t < ec0 - 0.05]
    print(f"  black frames before the end card: {bad_black or 'none'} (end-card black from {ec0:.2f} s is by design)")
    print(f"  frozen stretches ≥ 0.5 s before the end card: {bad_freeze or 'none'}")
    # audio: dropouts and loudness
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-map", "0:a", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    n = 2400; blk = 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-12)
    inside = blk[: int(min(cut, ec0) * 48000 / n)]
    runs, start = [], None
    for i, lv in enumerate(list(inside) + [0.0]):
        if lv < -90 and start is None:
            start = i
        elif lv >= -90 and start is not None:
            if (i - start) * n / 48000 >= 0.05:
                runs.append((round(start * n / 48000, 2), round(i * n / 48000, 2)))
            start = None
    l = run(["ffmpeg", "-hide_banner", "-i", f, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    l = l[l.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+) LUFS", l).group(1); tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", l).group(1)
    print(f"  audio dropouts (< −90 dBFS ≥ 50 ms) inside the cut: {runs or 'none'};  loudness {I} LUFS, true peak {tp} dBTP")
    # stills + grade comparison
    qd = os.path.join(job, "v2", "final", "qc"); os.makedirs(qd, exist_ok=True)
    shots = [("first-frame", 0.0)]
    for o in plan:
        if o["id"] not in ("captions", "end-card"):
            shots.append((o["id"], (o["start"] + o["frames"] / 2) / fps))
    for k, p in enumerate(P):
        if p.get("punch"):
            shots.append((f"punch-{p['id']}", F0[k] / fps + 0.5 / fps))
    if endcard:
        shots.append(("end-card", min(dur - 0.5, ec0 + 2.5)))
    base = os.path.splitext(os.path.basename(f))[0]
    for nm, t in shots:
        im = frame(f, t); Image.fromarray(im).save(os.path.join(qd, f"{base}-{nm}.jpg"), quality=92)
        line = f"  still {nm:24s} t={t:6.2f}s"
        if prev and nm != "end-card":
            A = frame(f, t, (640, 360)).astype(float); B = frame(prev, t, (640, 360)).astype(float)
            ya, yb = A @ [0.2126, 0.7152, 0.0722], B @ [0.2126, 0.7152, 0.0722]
            line += f"  vs approved preview: mean |ΔRGB| {np.abs(A - B).mean():.1f}/255, luma mean {ya.mean() - yb.mean():+.1f}, spread {ya.std() - yb.std():+.1f}"
        print(line)
    print(f"  stills → {qd}")


if __name__ == "__main__":
    main()
