# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""transition.py — three transitions for VLOG and DOCUMENTARY jobs only (RULES.md).

  uv run workflows/transitions/transition.py <job> starfield <in.mp4> --at <cut s> --out <out.mp4>
  uv run workflows/transitions/transition.py <job> invert    <in.mp4> --at <peak s> --peak "why this is a peak" --out <out.mp4>
  uv run workflows/transitions/transition.py <job> burn      <in.mp4> --at <cut s> [--burn assets/overlays/burns/x.mov] --out <out.mp4>

starfield  between scenes/chapters: the outgoing shot shrinks into a soft-edged card on a dark starfield, the next scene
           slides in beside it as a card, then fills the frame (~1.0 s total: 0.4 s before the cut → 0.6 s after).
invert     a PEAK beat only: ≤ 6 frames where the background flips to negative while the person stays normal (person cut
           out with the local rembg model via workflows/cutout.py). At most 2 per video.
burn       a film-burn clip from assets/overlays/burns/ laid over the cut with a Screen blend, its brightest frame on the cut.

Every transition replaces picture only, inside its own window: the audio is stream-copied, the timeline never moves.
Refuses unless the job's type is vlog or documentary (workflows/project-type.py). A ledger
(projects/<job>/transitions.json) enforces: never the same transition twice in a row (by time, per output video), invert
≤ 2 per video and only with a --peak reason. Apply transitions one after another on the same video (each run's --out
is the next run's input); the ledger is keyed on the final video name (--video-key, default: the --out file name)."""
import argparse, importlib.util, json, os, subprocess, sys, tempfile
import numpy as np, cv2

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location("pt", os.path.join(REPO, "workflows", "project-type.py")); pt = importlib.util.module_from_spec(spec); spec.loader.exec_module(pt)
ap = argparse.ArgumentParser(); ap.add_argument("job"); ap.add_argument("kind", choices=["starfield", "invert", "burn"]); ap.add_argument("video")
ap.add_argument("--at", type=float, required=True); ap.add_argument("--out", required=True); ap.add_argument("--peak"); ap.add_argument("--burn")
ap.add_argument("--video-key"); ap.add_argument("--frames", type=int, default=6)
ap.add_argument("--reason", help="documentary jobs: why this is a section break / peak (required there)")
a = ap.parse_args()
J = pt.job_dir(a.job)
ok, why = pt.require_any(J, ["vlog", "documentary"])
if not ok: sys.exit(f"✗ these transitions are for vlog and documentary jobs only: {why}")

def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                   "-show_entries", "format=duration", "-of", "json", f], capture_output=True, text=True).stdout)
    v = j["streams"][0]; n, d = map(int, v["r_frame_rate"].split("/")); return v["width"], v["height"], n, d, float(j["format"]["duration"])
W, H, FN, FD, DUR = probe(a.video); FPS = FN / FD

# ---- the ledger: no same transition twice in a row, invert ≤ 2 per video, only on a stated peak
LP = os.path.join(J, "transitions.json"); L = json.load(open(LP)) if os.path.exists(LP) else []
key = a.video_key or os.path.basename(a.out)
mine = sorted([e for e in L if e["video"] == key], key=lambda e: e["at"])
prev = [e for e in mine if e["at"] < a.at]; nxt = [e for e in mine if e["at"] > a.at]
if (prev and prev[-1]["kind"] == a.kind) or (nxt and nxt[0]["kind"] == a.kind):
    sys.exit(f"✗ {a.kind} would sit next to another {a.kind} in {key}: never the same transition twice in a row")
if pt.read(J).get("type") == "documentary":                    # hard cuts are the default: these are for section breaks and peaks
    if len(mine) >= 3: sys.exit(f"✗ {key} already has {len(mine)} transitions: a documentary keeps hard cuts, never more than 3 of these")
    if a.kind != "invert" and not a.reason: sys.exit("✗ documentary: only at a section break or a peak; pass --reason \"<which break / why>\"")
if a.kind == "invert":
    if not a.peak: sys.exit("✗ invert only goes on a PEAK beat: pass --peak \"<why this moment is a peak>\"")
    if sum(e["kind"] == "invert" for e in mine) >= 2: sys.exit(f"✗ {key} already has 2 inverted flickers (the max)")
    a.frames = min(a.frames, 6)

def frames(t0, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.6f}", "-i", a.video, "-map", "0:v:0", "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32) / 255
ease = lambda x: 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
snap = lambda t: round(t * FPS) / FPS

def card_mask(w, h, r, feather):
    m = np.zeros((h, w), np.float32); cv2.rectangle(m, (r, 0), (w - r, h), 1, -1); cv2.rectangle(m, (0, r), (w, h - r), 1, -1)
    for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)): cv2.circle(m, (cx, cy), r, 1, -1)
    m = cv2.erode(m, np.ones((feather, feather), np.uint8)); return cv2.GaussianBlur(m, (0, 0), feather / 2)

def paste(dst, img, cx, cy, s, alpha=1.0, radius=40, feather=22):
    """img scaled by s, centred at (cx, cy) px, soft rounded edge, onto dst (in place)"""
    w, h = max(2, int(W * s)), max(2, int(H * s)); sm = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    m = card_mask(w, h, max(4, int(radius * s / .45)), max(3, int(feather * min(1, s / .45))) | 1)[..., None] * alpha
    x0, y0 = int(cx - w / 2), int(cy - h / 2); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    sub, mm = sm[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0], m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    glow = cv2.GaussianBlur(np.ascontiguousarray(mm[..., 0]), (0, 0), 30)[..., None] * 0.35                     # soft light spill around the card
    dst[Y0:Y1, X0:X1] = dst[Y0:Y1, X0:X1] * (1 - mm) + sub * mm + glow * (1 - mm) * np.array([.55, .6, .9], np.float32)

rng = np.random.default_rng(11); NS = int(W * H / 2600)
SX, SY, SB, SR, SP = rng.uniform(0, W, NS), rng.uniform(0, H, NS), rng.uniform(.25, 1, NS) ** 2, rng.choice([1, 1, 1, 2, 2, 3], NS), rng.uniform(0, 6.28, NS)
def starfield(t):
    bg = np.zeros((H, W, 3), np.float32); bg[:] = (.012, .014, .028)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg += (np.exp(-(((xx - W * .7) / (W * .5)) ** 2 + ((yy - H * .3) / (H * .45)) ** 2)) * .05)[..., None] * np.array([.5, .3, 1], np.float32)
    for x, y, b, r, p in zip((SX + t * 14) % W, (SY - t * 6) % H, SB, SR, SP):
        cv2.circle(bg, (int(x), int(y)), int(r), (float(b) * (.75 + .25 * np.sin(p + t * 5)),) * 3, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(bg, (0, 0), .7)

def render_window(t0, imgs):
    """encode the replaced frames (ProRes, opaque) and lay them over the input at t0; audio copied"""
    seg = tempfile.mktemp(suffix=".mov", dir=os.path.dirname(os.path.abspath(a.out)) or ".")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{FN}/{FD}", "-i", "-",
                          "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", seg], stdin=subprocess.PIPE)
    for im in imgs: p.stdin.write((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    t1 = t0 + len(imgs) / FPS
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-itsoffset", f"{t0:.6f}", "-i", seg, "-filter_complex",
                    f"[0:v][1:v]overlay=0:0:enable='between(t,{t0:.6f},{t1 - .5 / FPS:.6f})':eof_action=pass,format=yuv420p,"
                    "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]", "-map", "[v]", "-map", "0:a?",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "copy", a.out], check=True)
    os.remove(seg); return t1

at = snap(a.at)
if a.kind == "starfield":
    PRE, MID, POST = .4, .25, .35; t0 = snap(at - PRE); n = round((PRE + MID + POST) * FPS); F = frames(t0, n); c = round((at - t0) * FPS)
    S, XA, XB = .42, .265, .735; out = []                         # a gap between the two cards
    for i in range(len(F)):
        t = (t0 + i / FPS) - at; bg = starfield(t0 + i / FPS)
        if t < 0:
            p = ease((t + PRE) / PRE); paste(bg, F[i], W * (.5 + (XA - .5) * p), H / 2, 1 + (S - 1) * p)
        elif t < MID:
            q = ease(t / MID); paste(bg, F[c - 1], W * XA, H / 2, S); paste(bg, F[i], W * (1.3 + (XB - 1.3) * q), H / 2, S)
        else:
            q = ease((t - MID) / POST); paste(bg, F[c - 1], W * (XA - .7 * q), H / 2, S, alpha=1 - q)
            paste(bg, F[i], W * (XB + (.5 - XB) * q), H / 2, S + (1.04 - S) * q, radius=int(40 * (1 - q)) + 1, feather=max(3, int(22 * (1 - q))))
            if q >= .999: bg = F[i]
        out.append(bg)
    out[-1] = F[-1]; t1 = render_window(t0, out); info = {"window": [t0, t1]}
elif a.kind == "invert":
    t0 = at; n = a.frames; seg = tempfile.mkdtemp(dir=J); matte = os.path.join(seg, "m.mkv")
    subprocess.run(["uv", "run", "-q", os.path.join(REPO, "workflows", "cutout.py"), a.video, matte, "--from", f"{t0:.4f}",
                    "--to", f"{t0 + (n + 1) / FPS:.4f}", "--smooth", "0"], check=True)
    mr = subprocess.run(["ffmpeg", "-v", "error", "-i", matte, "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-"], capture_output=True).stdout
    M = np.frombuffer(mr, np.uint8).reshape(-1, H, W).astype(np.float32) / 255
    F = frames(t0, n); pattern = [1, 1, 0, 1, 0, 1][:n]; out = []
    for i in range(len(F)):
        m = cv2.GaussianBlur(M[min(i, len(M) - 1)], (0, 0), 1.2)[..., None]
        neg = np.clip((1 - F[i] - .5) * 1.35 + .5, 0, 1)                     # true negative, contrast lifted so a flat wall still reads
        out.append(F[i] * m + neg * (1 - m) if pattern[i] else F[i])
    t1 = render_window(t0, out); info = {"window": [t0, t1], "inverted_frames": sum(pattern[:len(F)]), "peak": a.peak}
    import shutil; shutil.rmtree(seg, ignore_errors=True)
else:
    lib = os.path.join(REPO, "assets", "overlays", "burns")
    clips = sorted(f for f in os.listdir(lib) if f.lower().endswith((".mov", ".mp4", ".webm", ".m4v"))) if os.path.isdir(lib) else []
    if not a.burn:
        if not clips: sys.exit(f"✗ {lib} has no burn clips yet: add a film-burn pack there (see its README)")
        used = [e.get("burn") for e in L if e["kind"] == "burn"]; a.burn = os.path.join(lib, next((c for c in clips if c not in used), clips[0]))
    bw, bh, bfn, bfd, bdur = probe(a.burn); n = min(round(bdur * FPS), round(1.4 * FPS))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.burn, "-map", "0:v:0", "-vf", f"fps={FN}/{FD},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                          "-frames:v", str(round(bdur * FPS)), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    B = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32) / 255
    peak = int(np.argmax(B.reshape(len(B), -1).mean(1)))                # brightest burn frame lands on the cut
    s0 = max(0, min(len(B) - n, peak - n // 2)); B = B[s0:s0 + n]; t0 = max(0.0, snap(at - (peak - s0) / FPS))
    F = frames(t0, len(B)); out = [1 - (1 - f) * (1 - b) for f, b in zip(F, B)]
    t1 = render_window(t0, out); info = {"window": [t0, t1], "burn": os.path.basename(a.burn)}

L.append({"video": key, "kind": a.kind, "at": round(at, 3), **({"reason": a.reason} if a.reason else {}), **{k: (round(v[0], 3), round(v[1], 3)) if k == "window" else v for k, v in info.items()}})
json.dump(L, open(LP, "w"), indent=1)
print(f"✓ {a.kind} at {at:.3f}s → {a.out} (window {info['window'][0]:.3f}–{info['window'][1]:.3f}s, audio untouched)")
