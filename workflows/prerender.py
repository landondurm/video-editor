# /// script
# requires-python = ">=3.10"
# dependencies = ["opencv-python-headless", "numpy", "pillow", "scipy"]
# ///
"""
prerender.py — bake framing, a slow push-in, a grade and loudness into every piece of a cut, so
the editing app (free Resolve) only has to lay finished clips end to end.

Input: a pieces file (projects/<job>/v2/pieces.json): an ordered list of
  {"id", "part", "clip", "in", "out", "text", optional "fade_in"/"fade_out" (s), "pickup": true}
with source seconds into projects/<job>/raw/<clip>.MP4, plus an optional "render" block
overriding the defaults below.

  uv run workflows/prerender.py stills projects/<job>/v2/pieces.json a g n
      → v2/stills/<id>-before-after.jpg   (original | processed, at the piece's start / middle / end)
  uv run workflows/prerender.py render projects/<job>/v2/pieces.json [ids…]
      → v2/processed/<NN>-<id>.mov   (ProRes 422, 1080p, source timecode, −16 LUFS)
  uv run workflows/prerender.py preview projects/<job>/v2/pieces.json [--audio <cut-length.wav>]
      → v2/<job>-v2.preview.mp4      (720p H.264 of all processed pieces in order; --audio swaps in
                                      a replacement voice track for the clips' own audio)
  uv run workflows/prerender.py voice projects/<job>/v2/pieces.json [--raw [--mono]]
      --raw → v2/audio/<job>_for-auphonic.wav: the AUPHONIC hand-off. Every piece at its ORIGINAL
        level, crossfades only: no per-piece leveling, join matching, normalization or limiter, and
        exactly the cut's length. (Per-piece leveling is preview-only: it made a noisy room's floor
        jump at the joins.) --mono when the source voice is effectively mono (L+R); --channel L|R to
        take one mic when the two differ (a sum comb-filters: measure SNR per channel and pick).
      → v2/audio/<job>-voice-camera.wav (+ .map.json): the whole cut's voice track built straight
        from the camera audio: −16 LUFS per piece, join-matched levels, crossfades at every join
  uv run workflows/prerender.py overlays projects/<job>/v2/pieces.json
      → v2/overlays/<id>.mov (ProRes 4444 + alpha, at out_w×out_h) for each card in v2/overlays.json,
        rendered with workflows/remotion-overlays; preview --overlays composites them
  uv run workflows/prerender.py measure projects/<job>/v2/pieces.json
      → face offset from centre per piece, measured on the RENDERED files (mean + worst frame),
        and v2/stills/centre/<NN>-<id>.jpg at each piece's tightest frame

Per piece:
  • Framing: YuNet face detection ~20×/s on a downscaled decode, outliers removed with a median,
    then a heavy Gaussian smooth (σ ≈ 1.5 s): it follows slow drifts and ignores small
    movements. The face is horizontally centred, with the eyes on the upper third, clamped so no
    frame edge ever shows.
  • Zoom: a pulse that rotates across pieces (`zoom_pattern`, default in → out → hold). Each
    move spans `push` (6.5%) above the piece's lowest allowed zoom; an out starts where the
    previous in ended, so in → out reads as one breath across the cut; a hold sits mid-range.
    The lowest allowed zoom is zoom_start, raised where needed so that the face stays within
    `center_tol` of horizontal centre on every frame without the crop crossing the frame edge
    or an `edge_objects` box. Never above max_zoom (1.4× keeps the crop ≥ 2743 px wide, i.e.
    sharper than the 1920 px output); where the move would cross it, the move is compressed.
  • Resample: sub-pixel affine warp (no integer stepping, so no zoom jitter) on 10-bit planes,
    with a Gaussian anti-alias pre-filter sized to the downscale.
  • Grade (10-bit, Rec.709 limited range, identical for every piece). Luma contrast is
    pivoted at `pivot`; chroma saturation is scaled; warmth shifts Cb down and Cr up by
    `warm` code values.
  • Audio: original track, static gain to `lufs` integrated (measured per piece with ebur128),
    tiny fades at the cut points (default 8 ms, longer where the pieces file says so).

Render-block options added for phone footage / graphics-side layouts (brent-unsearchable, 2026-10-22):
  • source_dir / source_ext: read a conformed working master (conformed/<clip>.mov from
    workflows/hdr-conform.py) instead of raw/<clip>.MP4.
  • face_x / eye_line: where the locked face sits in the output (fractions of width / height).
    0.5 centres it; a graphics-side layout keeps the talent's natural off-centre position. The zoom
    pivots on that point, so the face stays planted while the frame breathes. If an edge_objects
    exclusion would push the crop (and so the face) around, raise base_zoom until it doesn't.
  • rgb_gain [r, g, b]: white balance in R'G'B' (per-channel gains around black), applied before the
    rest of the grade; set by matching a measured neutral (door trim) to the reference clip.
  • source_lut: a .cube applied at decode (ffmpeg, 16-bit) — e.g. a same-shoot match LUT from
    workflows/match-grade.py; use it with a neutral grade (the LUT already carries the look).
  • chroma_mask {poly, feather, saturation}: static soft saturation cut in source coordinates.
  • clarity / clarity_radius: large-radius local contrast on luma (de-haze).
  • skin {center, width, deg, sat}: hue-selective chroma move on the skin sector only (UV angle, degrees;
    + deg rotates toward yellow): less red skin without tinting walls / whites.
  • face_highlight {knee, strength, cx, cy, rx, ry}: highlight roll-off (luma above `knee`, compressed by `strength`)
    only inside a soft ellipse at the LOCKED face position (output fractions) — sun on the face, walls untouched.
  • vignette: soft luma falloff in OUTPUT space (fraction darker in the far corners, e.g. 0.18).
  • black / shoulder / shadow_neutral / grain: black point, soft highlight roll-off (whites stay
    white, never clip), chroma pulled out of deep shadows (clean neutral blacks), fine luma grain.
  • headroom: "max" → per-piece vertical lock with the most headroom the source allows (crop at the
    source's top edge at the piece's widest frame; face planted through the piece).
  • zoom_floor / zoom_ceiling: the range a punch may land in (light-switch floor, headroom ceiling).
  • per piece "punch": a deliberate punch-in (> 0) or punch-out (< 0) at that join (cut straight to a frame that much tighter;
    the pulse continues from there). A top-level "variant": "B" renders to processed-B/.
  • preview --tail <s>: black after the cut where the end card will go, so the runtime is final.
  • per piece "audio_tail": an L-cut. The piece's audio runs on under the next piece's picture (a
    word that ends after the last usable frame: blink / look-away); the next piece needs that much
    silence before its first word. Picture timing is unchanged.
  • voice_limiter: true → peaks over −1 dBFS are caught by a lookahead limiter instead of turning the
    whole voice track down (which left previews 3–4 dB under the −16 LUFS target). Preview track only:
    the Auphonic hand-off is exported unprocessed.
  • xfade_speech_db: how far above room tone counts as speech when sizing join crossfades (default
    6; noisy rooms need ~20 or every crossfade collapses to a few ms). Join levels are measured on
    the nearest SPEECH either side, never on a pause left at the join.

The settings actually used are written next to the output (v2/processed/render-settings.json)
so a pickup shot later can be run through the exact same chain.
"""
import json, math, os, re, subprocess, sys
from fractions import Fraction

import cv2
import numpy as np

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

DEFAULTS = {
    "out_w": 1920, "out_h": 1080, "fps": "60000/1001",
    "zoom_start": 1.12, "push": 0.065, "max_zoom": 1.40,
    "zoom_pattern": ["in", "out", "hold"], "center_tol": 0.018, "edge_margin": 20,
    "framing": "lock", "pan_threshold": 0.04,   # lock = one aim per piece (or one slow pan); follow = track
    "eye_line": 1 / 3,            # eyes this far down the output frame
    "track_hz": 20, "smooth_s": 1.5,
    "face_x": 0.5,                # face centre this far across the output frame (0.5 = centred)
    "contrast": 1.06, "pivot": 0.42, "saturation": 1.10, "warm": 5.0,
    "black": 0.0, "shoulder": 1.0, "grain": 0.0, "shadow_neutral": 0.0,   # off by default (see grade_planes / add_grain)
    "lufs": -16.0, "fade_s": 0.008,
    "prores_profile": 2,          # 2 = ProRes 422
}
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(REPO, "assets", "models", "face_detection_yunet_2023mar.onnx")


SIZE = None          # --size WxH (e.g. 2560x1440): render at that size into processed-<h>p/ and overlays-<h>p/
HQ = False           # --hq: ProRes 422 HQ pieces


def load(pieces_path):
    with open(pieces_path, encoding="utf-8") as f:
        spec = json.load(f)
    cfg = {**DEFAULTS, **spec.get("render", {})}
    cfg["_suffix"] = ""
    if SIZE:
        cfg["out_w"], cfg["out_h"] = SIZE; cfg["_suffix"] = f"-{SIZE[1]}p"
    if HQ:
        cfg["prores_profile"] = 3
    if spec.get("variant"):                                # an alternative edit of the same job (e.g. "B"):
        cfg["_suffix"] += f"-{spec['variant']}"            # its pieces render to processed-<variant>/
    job_dir = os.path.dirname(os.path.dirname(os.path.abspath(pieces_path)))
    return spec, cfg, job_dir


def vdir(job, cfg, name):
    """v2/<name>, or v2/<name>-<h>p for a --size render (keeps the working 1080p set intact)."""
    return os.path.join(job, "v2", name + cfg.get("_suffix", ""))


def src_path(job, cfg, clip):
    """The piece's source file: raw/<clip>.MP4 by default; `source_dir` / `source_ext` in the render
    block point at a conformed working master instead (phone HDR/VFR footage → conformed/<clip>.mov,
    made by workflows/hdr-conform.py)."""
    return os.path.join(job, cfg.get("source_dir", "raw"), clip + cfg.get("source_ext", ".MP4"))


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    tc = next(((s.get("tags") or {}).get("timecode") for s in d["streams"] if (s.get("tags") or {}).get("timecode")), None)
    w, h = int(v["width"]), int(v["height"])
    rot = next((int(float(sd.get("rotation", 0))) for sd in v.get("side_data_list", []) if "rotation" in sd), 0)
    if abs(rot) % 180 == 90:       # phone-style rotation flag: ffmpeg auto-rotates on decode, so the frames are h×w
        w, h = h, w
    return {"w": w, "h": h, "fps": Fraction(v["r_frame_rate"]), "tc": tc}


def tc_add(tc, frames, fps):
    """'HH:MM:SS:FF' (NDF) + frames → timecode string, at the clip's rate."""
    base = round(fps)
    h, m, s, f = (int(x) for x in re.split(r"[:;.]", tc))
    n = ((h * 60 + m) * 60 + s) * base + f + frames
    f = n % base; n //= base
    return f"{n // 3600 % 24:02d}:{n // 60 % 60:02d}:{n % 60:02d}:{f:02d}"


# ── tracking ─────────────────────────────────────────────────────────────────
def pick_face(faces, prev):
    """The talent's face: nearest the previous detection (a one-frame false positive elsewhere in
    shot is ignored), else the largest."""
    if prev is not None:
        return min(faces, key=lambda r: abs(r[0] + r[2] / 2 - prev[0] - prev[2] / 2) + abs(r[1] - prev[1]))
    return max(faces, key=lambda r: r[2] * r[3])


def track(src, t_in, t_out, info, cfg):
    """Smoothed (x_face_centre, y_eyes) per output frame, in source pixels."""
    sw, sh = 960, round(960 * info["h"] / info["w"])
    k = info["w"] / sw
    hz = cfg["track_hz"]
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t_in:.4f}", "-i", src, "-t", f"{t_out - t_in:.4f}",
           "-vf", f"fps={hz},scale={sw}:{sh}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    det = cv2.FaceDetectorYN_create(MODEL, "", (sw, sh), score_threshold=0.6)
    n = len(raw) // (sw * sh * 3)
    xs, ys = np.full(n, np.nan), np.full(n, np.nan)
    prev = None
    for i in range(n):
        img = np.frombuffer(raw, np.uint8, sw * sh * 3, i * sw * sh * 3).reshape(sh, sw, 3)
        _, faces = det.detect(img)
        if faces is None or not len(faces):
            continue
        f = pick_face(faces, prev); prev = f
        xs[i] = (f[0] + f[2] / 2) * k                     # face box centre (x)
        ys[i] = (f[5] + f[7]) / 2 * k                     # eye height (mean of both eye landmarks)
    if np.isnan(xs).all():
        raise SystemExit(f"no face found in {os.path.basename(src)} {t_in:.2f}–{t_out:.2f}")
    idx = np.arange(n)
    for a in (xs, ys):                                     # fill gaps, kill one-off outliers, then smooth
        good = ~np.isnan(a)
        a[:] = np.interp(idx, idx[good], a[good])
        med = np.array([np.median(a[max(0, i - hz // 4):i + hz // 4 + 1]) for i in idx])
        a[:] = med
    sig = cfg["smooth_s"] * hz
    rad = int(3 * sig)
    ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2); ker /= ker.sum()
    def smooth(a):
        p = np.pad(a, rad, mode="reflect") if n > rad else np.pad(a, rad, mode="edge")
        return np.convolve(p, ker, mode="valid")
    xs, ys = smooth(xs), smooth(ys)
    fps = float(Fraction(cfg["fps"]))
    nf = round((t_out - t_in) * fps)
    t_track = (idx + 0.5) / hz
    t_frames = (np.arange(nf) + 0.5) / fps
    return np.interp(t_frames, t_track, xs), np.interp(t_frames, t_track, ys)


def edge_object(cfg, piece):
    """The piece's edge object: the clip's `edge_objects` entry, with the piece's own `edge_box` /
    `edge_mode` (if any) replacing it: objects get moved between takes of one long clip."""
    obj = (cfg.get("edge_objects") or {}).get(piece["clip"])
    if obj:
        obj = {**obj, "box": piece.get("edge_box", obj["box"]), "mode": piece.get("edge_mode", obj["mode"])}
    return obj


def crops(xs, ys, info, cfg, piece, z0, z1):
    """Per frame (x0, y0, crop_w, zoom): the source rectangle that becomes the output frame.
    Zoom runs linearly z0 → z1. `edge_objects` ({clip: {"box": [x_left, x_right], "mode":
    "exclude"|"include"}}, source px) keeps the frame edge from slicing an object at the left of
    shot (a cup): "exclude" keeps the crop clear of it, "include" keeps it wholly in frame."""
    W, H = info["w"], info["h"]
    z = np.linspace(z0, z1, len(xs))
    cw, ch = W / z, H / z
    ar = cfg["out_w"] / cfg["out_h"]
    if ar < W / H - 1e-6:                                  # narrower output than the source (9:16 from 16:9): zoom is
        cw = ch * ar                                        # defined on the HEIGHT, the width follows the output aspect
    x0 = np.clip(xs - cw * cfg.get("face_x", 0.5), 0, W - cw)   # zoom pivots on the face, not frame centre
    obj = edge_object(cfg, piece)
    if obj and obj["mode"] == "exclude":
        x0 = np.minimum(np.maximum(x0, obj["box"][1] + cfg["edge_margin"]), W - cw)
    elif obj and obj["mode"] == "include":
        x0 = np.maximum(np.minimum(x0, obj["box"][0] - cfg["edge_margin"]), 0)
    if cfg.get("headroom") == "max":
        # vertical lock with the most headroom the source allows: the crop touches the source's top
        # edge at the piece's widest frame and the face stays planted through the piece (the eye line
        # is the piece's own, so pieces where he sits higher in the source don't lose their hair)
        el = float(np.min(ys)) * float(np.min(z)) / H
    else:
        el = cfg["eye_line"]
    y0 = np.clip(ys - ch * el, 0, H - ch)
    return x0, y0, cw, z


def zoom_limits(xs, info, cfg, piece):
    """(floor, ceiling): the zoom range in which every frame keeps the face within center_tol of
    centre. The crop has to fit between the left limit (frame edge, or past an excluded object)
    and the right frame edge → a floor. An included object pins the crop's left edge at or left
    of it, and a tighter crop then pulls the face right of centre → a ceiling."""
    W = info["w"]; tol = cfg["center_tol"]; fx = cfg.get("face_x", 0.5)
    obj = edge_object(cfg, piece)
    left = obj["box"][1] + cfg["edge_margin"] if obj and obj["mode"] == "exclude" else 0.0
    floor = max(W / (W - left),
                float(np.max(W * (fx - tol) / np.maximum(xs - left, 1.0))),
                float(np.max(W * (1 - fx - tol) / np.maximum(W - xs, 1.0))))
    ceil = piece.get("max_zoom", cfg["max_zoom"])
    if obj and obj["mode"] == "include":
        ceil = min(ceil, float(np.min(W * (fx + tol) / np.maximum(xs - (obj["box"][0] - cfg["edge_margin"]), 1.0))))
    return floor, ceil


def plan_pulse(spec, cfg, floors):
    """One base zoom for the whole video: a small continuous pulse within base × (1 ± pulse).
    Every piece starts where the previous one ended (no reset at cuts) and moves the other way,
    at no more than pulse_rate per second; pieces under 1.5 s hold."""
    base, amp, rate = cfg["base_zoom"], cfg.get("pulse", 0.03), cfg.get("pulse_rate", 0.012)
    lo, hi = base * (1 - amp), base * (1 + amp)
    plan, z, d = [], lo, +1
    fps = float(Fraction(cfg["fps"]))
    for p in spec["pieces"]:
        dur = (round((p["out"] - p["in"]) * fps)) / fps
        f, c = floors[p["id"]]; notes = []
        if f > lo + 1e-6:
            notes.append(f"needs ≥{f:.3f} to keep the face within {cfg['center_tol'] * 100:g}% with the cup out")
        if p.get("punch"):                                 # deliberate punch-in AT this join: cut straight
            z = min(max(z * (1 + p["punch"]), cfg.get("zoom_floor", 0.0)), cfg.get("zoom_ceiling", 9.0))   # (or out), clamped
            notes.append(f"punch {'in' if p['punch'] > 0 else 'out'} {p['punch'] * 100:+.1f}% at the join → {z:.3f}")       # to the allowed range
        if dur < 1.5:
            mv, z1 = "hold", z
        else:
            if (d > 0 and z >= hi - 1e-6) or (d < 0 and z <= lo + 1e-6):
                d = -d
            step = min(rate * dur, (hi / z - 1) if d > 0 else (1 - lo / z))
            if cfg.get("max_move"):     # cap one piece's travel: with headroom=max the crop top moves
                mm = cfg["max_move"]    # ys·(1 − z_lo/z_hi) within a piece, so this bounds the headroom
                step = min(step, mm if d > 0 else 1 - 1 / (1 + mm))
            z1 = z * (1 + step) if d > 0 else z * (1 - step)
            mv = "in" if d > 0 else "out"; d = -d
        plan.append({"id": p["id"], "move": mv, "z0": z, "z1": z1, "floor": f, "ceiling": c, "note": "; ".join(notes)})
        z = z1
    return plan


def plan_zoom(spec, cfg, floors):
    """Per piece {move, z0, z1, floor, note}: the rotating pulse, chained across cuts."""
    if cfg.get("base_zoom"):
        return plan_pulse(spec, cfg, floors)
    pat, r = cfg["zoom_pattern"], 1 + cfg["push"]
    plan, prev = [], None
    for k, p in enumerate(spec["pieces"]):
        mv = p.get("zoom", pat[k % len(pat)])
        cap = p.get("max_zoom", cfg["max_zoom"])      # per-piece override of the zoom cap
        f, c = floors[p["id"]]; notes = []
        top = min(cap, c)
        lo = max(cfg["zoom_start"], f); hi = lo * r
        if hi > top:
            hi = top; lo = max(f, top / r)
            if lo < cfg["zoom_start"]:
                notes.append(f"range lowered to {lo:.3f}–{hi:.3f} to keep the face centred")
            if hi / lo < r - 1e-6:
                notes.append(f"move compressed to {(hi / lo - 1) * 100:.1f}%")
        if lo > hi:
            notes.append(f"no zoom keeps the face within {cfg['center_tol'] * 100:.1f}% (needs ≥{f:.3f}, ≤{top:.3f})")
            lo = hi = min(max(f, cfg["zoom_start"]), cap)
        if mv == "in":
            z0, z1 = lo, hi
        elif mv == "out":
            start = prev["z1"] if prev and prev["move"] == "in" else hi
            z0 = min(hi, max(start, min(f * r, hi)))
            z1 = max(z0 / r, lo)
            if prev and abs(z0 - prev["z1"]) > 0.002:
                notes.append(f"starts at {z0:.3f}, not the previous end {prev['z1']:.3f}")
        elif mv == "hold":
            z0 = z1 = (lo + hi) / 2
        else:
            sys.exit(f"{p['id']}: unknown zoom move {mv!r}")
        prev = {"id": p["id"], "move": mv, "z0": z0, "z1": z1, "floor": f, "ceiling": c, "note": "; ".join(notes)}
        plan.append(prev)
    return plan


def tracks(spec, cfg, job):
    """Smoothed face track of every piece, cached in v2/processed/.tracks/ (keyed by its inputs)."""
    d = os.path.join(job, "v2", "processed", ".tracks"); os.makedirs(d, exist_ok=True)
    out = {}
    for p in spec["pieces"]:
        src = src_path(job, cfg, p["clip"]); info = probe(src)
        key = f"{p['clip']}|{p['in']}|{p['out']}|{cfg['track_hz']}|{cfg['smooth_s']}|{cfg['fps']}"
        f = os.path.join(d, f"{p['id']}.npz")
        if os.path.exists(f):
            c = np.load(f)
            if str(c["key"]) == key:
                out[p["id"]] = (c["xs"], c["ys"], info); continue
        xs, ys = track(src, p["in"], p["out"], info, cfg)
        np.savez(f, xs=xs, ys=ys, key=key)
        out[p["id"]] = (xs, ys, info)
    return out


def lock_path(xs, ys, info, cfg):
    """Replace the frame-by-frame track with one aim per piece: his median face position. If he
    drifts further than pan_threshold of the frame width over the piece (judged on a very heavy
    smooth, so sways don't count), use ONE slow eased pan from where he sits early to where he
    sits late instead. Never follows small head movements."""
    n = len(xs); W = info["w"]
    k = max(1, n // 3)
    if n > 2 * k and abs(np.median(xs[-k:]) - np.median(xs[:k])) > cfg["pan_threshold"] * W / cfg["zoom_start"]:
        u = np.linspace(0, 1, n); e = u * u * (3 - 2 * u)            # smoothstep: eases in and out
        x = np.median(xs[:k]) + (np.median(xs[-k:]) - np.median(xs[:k])) * e
        y = np.median(ys[:k]) + (np.median(ys[-k:]) - np.median(ys[:k])) * e
        return x, y, True
    return np.full(n, np.median(xs)), np.full(n, np.median(ys)), False


def framing(spec, cfg, job):
    """Tracks + zoom plan for every piece → {id: (xs, ys, info, plan_entry)}. With framing=lock
    the returned xs/ys are the locked aim (or slow pan), not the raw track."""
    T = tracks(spec, cfg, job)
    if cfg.get("framing", "lock") == "lock":
        L = {}
        for pid, (xs, ys, info) in T.items():
            x, y, pan = lock_path(xs, ys, info, cfg)
            L[pid] = (x, y, info); print(f"  {pid}: {'slow pan' if pan else 'locked'} at x {x[0]:.0f}" + (f"→{x[-1]:.0f}" if pan else "")
                                        + f" (his face ranges {xs.min():.0f}–{xs.max():.0f})", file=sys.stderr)
        T = L
    floors = {pid: zoom_limits(xs, info, cfg, next(p for p in spec["pieces"] if p["id"] == pid))
              for pid, (xs, ys, info) in T.items()}
    plan = {e["id"]: e for e in plan_zoom(spec, cfg, floors)}
    return {pid: (*T[pid], plan[pid]) for pid in T}


# ── grade ────────────────────────────────────────────────────────────────────
def rgb_balance(Y, U, V, gains):
    """White balance in R'G'B': per-channel gains (around black), done at chroma resolution so it
    stays cheap; the luma change is carried back to full-res Y as an offset (detail untouched)."""
    lo = 64.0; g = np.asarray(gains, np.float32)
    Yc = Y if U.shape == Y.shape else cv2.resize(Y, (U.shape[1], U.shape[0]), interpolation=cv2.INTER_AREA)
    y = (Yc - lo) / 876; u = (U - 512) / 896; v = (V - 512) / 896
    r = y + 1.5748 * v; gg = y - 0.1873 * u - 0.4681 * v; b = y + 1.8556 * u
    r, gg, b = r * g[0], gg * g[1], b * g[2]
    y2 = 0.2126 * r + 0.7152 * gg + 0.0722 * b
    U2 = (b - y2) / 1.8556 * 896 + 512; V2 = (r - y2) / 1.5748 * 896 + 512
    dY = (y2 - y) * 876
    if dY.shape != Y.shape:
        dY = cv2.resize(dY, (Y.shape[1], Y.shape[0]), interpolation=cv2.INTER_LINEAR)
    return Y + dY, U2.astype(np.float32), V2.astype(np.float32)


def lift_planes(Y, U, V, stops, white=4.0, chroma=0.6):
    """Exposure in LINEAR light (a per-piece "grade": {"exposure": stops}, e.g. a ramp that follows fading daylight):
    Y' → linear (BT.709 OETF inverse) × 2^stops → soft highlight shoulder (extended Reinhard, white point `white` × the
    old peak) → Y'; chroma scales with the luma change so colours keep their saturation. 0 = untouched."""
    lo, hi = 64.0, 940.0
    y = np.clip((Y - lo) / (hi - lo), 0, 1)
    L = np.where(y < 0.081, y / 4.5, ((y + 0.099) / 1.099) ** (1 / 0.45)) * (2.0 ** stops)
    L = L * (1 + L / (white * white)) / (1 + L)                                   # rolls the blown range off smoothly
    y2 = np.where(L < 0.018, 4.5 * L, 1.099 * np.power(np.maximum(L, 0.018), 0.45) - 0.099)
    Y2 = lo + np.clip(y2, 0, 1) * (hi - lo)
    g = cv2.resize(((np.maximum(Y2 - lo, 0) + 1) / (np.maximum(Y - lo, 0) + 1)).astype(np.float32), (U.shape[1], U.shape[0]), interpolation=cv2.INTER_AREA)
    g = np.clip(g, 0, 8) ** chroma                                                # chroma follows luma only partly: a big lift
                                                                                  # at full chroma turned warm skin red (measured)
    return Y2, 512.0 + (U - 512.0) * g, 512.0 + (V - 512.0) * g

def denoise_vf(stops, scale=1.0):
    """ffmpeg filter prefix for a lifted piece: none below +1 stop; hqdn3d growing with the lift above it."""
    k = max(0.0, stops - 1.0) * scale
    if k <= 0: return ""
    return f"hqdn3d=luma_spatial={0.9 * k:.2f}:chroma_spatial={1.1 * k:.2f}:luma_tmp={1.8 * k:.2f}:chroma_tmp={2.2 * k:.2f},"

def grade_planes(Y, U, V, cfg):
    """10-bit limited-range planes (float32) → graded, clipped."""
    if cfg.get("exposure"):                                # per-piece linear-light lift (see lift_planes)
        Y, U, V = lift_planes(Y, U, V, float(cfg["exposure"]), cfg.get("exposure_white", 4.0), cfg.get("exposure_chroma", 0.6))
    if cfg.get("rgb_gain"):                                # white balance first, on the conform
        Y, U, V = rgb_balance(Y, U, V, cfg["rgb_gain"])
    lo, hi = 64.0, 940.0
    b = cfg.get("black", 0.0)                              # black point: this fraction of range → black
    if b:
        Y = lo + (Y - lo - b * (hi - lo)) / (1 - b)
    p = lo + cfg["pivot"] * (hi - lo)
    Y = (Y - p) * cfg["contrast"] + p
    k = cfg.get("shoulder", 1.0)                           # soft highlight roll-off above k: whites stay
    if k < 1.0:                                            # white without clipping (slope 1 at the knee)
        kc = lo + k * (hi - lo); r = hi - kc
        Y = np.where(Y > kc, kc + r * (1 - np.exp(-(Y - kc) / r)), Y)
    sat = cfg["saturation"]
    sn = cfg.get("shadow_neutral", 0.0)                   # clean blacks: pull chroma out of deep shadows
    if sn:                                                  # (full strength at black, gone by 20 % luma)
        Yc = Y if U.shape == Y.shape else cv2.resize(Y, (U.shape[1], U.shape[0]), interpolation=cv2.INTER_AREA)
        u = np.clip((Yc - lo) / (0.20 * (hi - lo)), 0, 1)
        sat = sat * (1 - sn * (1 - u * u * (3 - 2 * u)))
    if cfg.get("clarity"):                                 # local contrast: large-radius unsharp on luma only
        r = cfg.get("clarity_radius", 40) * Y.shape[1] / 1920     # (lifts haze; no halo at this radius/amount)
        Y = np.clip(Y + cfg["clarity"] * (Y - cv2.GaussianBlur(Y, (0, 0), r)), lo, hi)
    U = (U - 512.0) * sat + 512.0 - cfg["warm"]
    V = (V - 512.0) * sat + 512.0 + cfg["warm"]
    sk = cfg.get("skin")                                   # hue-selective: only the skin sector of the UV plane
    if sk:                                                  # is rotated toward yellow and its saturation eased
        u, v = U - 512.0, V - 512.0
        ang = np.degrees(np.arctan2(v, u)); c = np.hypot(u, v)
        d = (ang - sk.get("center", 125.0) + 180) % 360 - 180
        wgt = np.clip(1 - np.abs(d) / sk.get("width", 35.0), 0, 1) ** 2 * np.clip(c / 12.0, 0, 1)   # ignore near-neutrals
        a = np.radians(ang + sk.get("deg", 0.0) * wgt); c = c * (1 - (1 - sk.get("sat", 1.0)) * wgt)
        U, V = 512.0 + c * np.cos(a), 512.0 + c * np.sin(a)
    return np.clip(Y, 64, 940), np.clip(U, 64, 960), np.clip(V, 64, 960)


def warp(plane, x0, y0, s, out_w, out_h):
    """Sub-pixel scale+translate of one plane with an anti-alias pre-blur."""
    sigma = max(0.0, 0.45 / s - 0.3)
    # only blur the region we sample from (plus a margin): much cheaper than the whole 4K plane
    m = int(3 * sigma) + 3
    xa, ya = max(0, int(x0) - m), max(0, int(y0) - m)
    xb = min(plane.shape[1], int(x0 + out_w / s) + m + 2); yb = min(plane.shape[0], int(y0 + out_h / s) + m + 2)
    roi = plane[ya:yb, xa:xb]
    if sigma > 0.05:
        roi = cv2.GaussianBlur(roi, (0, 0), sigma)
    M = np.float32([[s, 0, -(x0 - xa) * s], [0, s, -(y0 - ya) * s]])
    return cv2.warpAffine(roi, M, (out_w, out_h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


_FM = {}
def face_mask(w, h, fh):
    """soft ellipse (1 inside, feathered to 0) at the locked face position, fractions of the output frame."""
    k = (w, h, tuple(sorted((a, b) for a, b in fh.items() if a in ("cx", "cy", "rx", "ry", "top"))))
    if k not in _FM:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx / w - fh.get("cx", 0.4)) / fh.get("rx", 0.14)) ** 2 + ((yy / h - fh.get("cy", 0.42)) / fh.get("ry", 0.3)) ** 2)
        t = np.clip((r - 0.7) / 0.6, 0, 1)
        top = np.clip((yy / h - fh.get("top", 0.0)) / 0.05, 0, 1)          # soft upper edge (keeps the hair out)
        _FM[k] = ((1 - t * t * (3 - 2 * t)) * top * top * (3 - 2 * top)).astype(np.float32)
    return _FM[k]


_VIG = {}
def vignette_mask(w, h, amount):
    """Soft elliptical luma falloff: 1.0 across the middle, down to (1 − amount) in the far corners."""
    k = (w, h, amount)
    if k not in _VIG:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
        t = np.clip((r - 0.45) / 0.55, 0, 1)
        _VIG[k] = (1 - amount * t * t * (3 - 2 * t)).astype(np.float32)
    return _VIG[k]


def add_grain(Y, amount, seed):
    """Very fine luma grain: Gaussian noise (std = `amount` 10-bit code values), softened to ~1 px so
    it reads as film texture rather than digital noise, strongest in the mids (less in deep blacks
    and near white). Seeded per frame, so renders are deterministic."""
    rng = np.random.default_rng(seed)
    n = cv2.GaussianBlur(rng.standard_normal(Y.shape).astype(np.float32), (0, 0), 0.6) * 1.9
    m = (Y - 64.0) / 876.0; w = np.clip(4 * m * (1 - m), 0.25, 1.0)
    return np.clip(Y + n * amount * w, 64, 940)


_MASKS = {}
def chroma_mask(spec, w, h):
    """Saturation multiplier at chroma resolution: 1 outside, spec["saturation"] inside a polygon given
    in 1920×1080 source-frame coordinates, feathered by spec["feather"] px (at 1080)."""
    key = (json.dumps(spec, sort_keys=True), w, h)
    if key not in _MASKS:
        k = w / 1920; m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.round(np.array(spec["poly"], np.float32) * k).astype(np.int32)], 1.0)
        f = spec.get("feather", 24) * k
        if f > 0: m = cv2.GaussianBlur(m, (0, 0), f / 2)
        _MASKS[key] = (1 - m * (1 - spec.get("saturation", 0.5))).astype(np.float32)
    return _MASKS[key]


def render_frame(buf, info, x0, y0, cw, cfg, seed=None):
    """yuv420p10le source frame bytes → graded yuv420p10le output bytes."""
    W, H = info["w"], info["h"]; ow, oh = cfg["out_w"], cfg["out_h"]
    a = np.frombuffer(buf, np.uint16)
    Ys = a[:W * H].reshape(H, W).astype(np.float32)
    Us = a[W * H:W * H + W * H // 4].reshape(H // 2, W // 2).astype(np.float32)
    Vs = a[W * H + W * H // 4:].reshape(H // 2, W // 2).astype(np.float32)
    if cfg.get("chroma_mask"):                             # static soft mask in SOURCE coords (locked-off camera)
        m = chroma_mask(cfg["chroma_mask"], W // 2, H // 2)
        Us = 512 + (Us - 512) * m; Vs = 512 + (Vs - 512) * m
    s = ow / cw
    Y = warp(Ys, x0, y0, s, ow, oh)
    U = warp(Us, x0 / 2, y0 / 2, s, ow // 2, oh // 2)
    V = warp(Vs, x0 / 2, y0 / 2, s, ow // 2, oh // 2)
    Y, U, V = grade_planes(Y, U, V, cfg)
    if cfg.get("face_highlight"):                          # sun on the face: soft roll-off of the hottest SKIN luma, only inside a
        fh = cfg["face_highlight"]                         # soft ellipse where the LOCKED face sits (output space); hair / whites
        kn = 64.0 + fh.get("knee", 0.62) * 876.0           # (neutral chroma) are untouched; chroma follows luma down so the
        u, v = U - 512.0, V - 512.0                        # streak stays skin-coloured instead of turning pink
        d = (np.degrees(np.arctan2(v, u)) - fh.get("hue", 106.0) + 180) % 360 - 180
        sk = np.clip(1 - np.abs(d) / fh.get("hue_width", 40.0), 0, 1) * np.clip((np.hypot(u, v) - 3) / 8.0, 0, 1)
        m = face_mask(ow, oh, fh) * cv2.resize(sk.astype(np.float32), (ow, oh), interpolation=cv2.INTER_LINEAR)
        Y2 = np.where(Y > kn, kn + (Y - kn) * (1 - fh.get("strength", 0.5) * m), Y)
        g = cv2.resize(((Y2 - 64.0) / np.maximum(Y - 64.0, 1.0)).astype(np.float32), (U.shape[1], U.shape[0]), interpolation=cv2.INTER_AREA)
        g = g ** fh.get("chroma_follow", 1.0)              # > 1: chroma drops a bit more than luma (sunlit skin reads less orange)
        U = 512.0 + u * g; V = 512.0 + v * g; Y = Y2
    if cfg.get("vignette"):                                # output-space (stays put through punch-ins)
        Y = 64.0 + (Y - 64.0) * vignette_mask(ow, oh, cfg["vignette"])
    if cfg.get("grain") and seed is not None:
        Y = add_grain(Y, cfg["grain"], seed)
    return b"".join(np.rint(p).astype(np.uint16).tobytes() for p in (Y, U, V))


def full_frame(buf, info, cfg, graded):
    """Whole source frame scaled to the output size (for 'before' stills)."""
    return render_frame(buf, info, 0.0, 0.0, float(info["w"]), {**cfg, **({} if graded else NEUTRAL_GRADE)})


def to_rgb(yuv, w, h):
    """10-bit limited-range BT.709 → 8-bit RGB for stills: converted in float from the 10-bit codes,
    then TPDF-dithered to 8 bits (truncating 10 → 8 bits first made smooth walls look blotchy)."""
    a = np.frombuffer(yuv, np.uint16).astype(np.float32)
    Y = a[:w * h].reshape(h, w)
    U = cv2.resize(a[w * h:w * h + w * h // 4].reshape(h // 2, w // 2), (w, h), interpolation=cv2.INTER_LINEAR)
    V = cv2.resize(a[w * h + w * h // 4:].reshape(h // 2, w // 2), (w, h), interpolation=cv2.INTER_LINEAR)
    y = (Y - 64) * 255 / 876; u = (U - 512) * 255 / 896; v = (V - 512) * 255 / 896
    r = y + 1.5748 * v; g = y - 0.1873 * u - 0.4681 * v; b = y + 1.8556 * u
    rgb = np.dstack([r, g, b]); rng = np.random.default_rng(0)
    rgb += rng.random(rgb.shape, dtype=np.float32) - rng.random(rgb.shape, dtype=np.float32)
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


NEUTRAL_GRADE = {"black": 0.0, "contrast": 1.0, "saturation": 1.0, "warm": 0.0, "shoulder": 1.0, "shadow_neutral": 0.0,
                 "grain": 0.0, "rgb_gain": None, "clarity": 0.0, "chroma_mask": None, "skin": None, "vignette": 0.0, "face_highlight": None}


def decode_frames(src, t_in, nf, info, cfg=None):
    """Source frames as yuv420p10le. With cfg["source_lut"] (a .cube, e.g. a same-shoot match from
    workflows/match-grade.py) the LUT is applied by ffmpeg on 16-bit full-range R'G'B' first."""
    vf = []
    if cfg and cfg.get("source_lut"):
        lut = os.path.join(REPO, cfg["source_lut"]) if not os.path.isabs(cfg["source_lut"]) else cfg["source_lut"]
        esc = lut.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vf = ["-vf", f"scale=in_color_matrix=bt709:in_range=tv,format=gbrp16le,lut3d=file='{esc}':interp=tetrahedral,"
                     f"scale=out_color_matrix=bt709:out_range=tv"]
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t_in:.4f}", "-i", src, *vf, "-frames:v", str(nf),
           "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    size = info["w"] * info["h"] * 3 // 2 * 2
    for _ in range(nf):
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield buf
    p.stdout.close(); p.wait()


# ── audio ────────────────────────────────────────────────────────────────────
def loudness(src, t_in, t_out):
    err = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", f"{t_in:.4f}", "-t", f"{t_out - t_in:.4f}",
                          "-i", src, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    summ = err[err.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    return I, (float(tp.group(1)) if tp and tp.group(1) != "-inf" else -99.0)


# ── commands ─────────────────────────────────────────────────────────────────
def pieces_by_id(spec, ids):
    P = spec["pieces"]
    if not ids:
        return list(enumerate(P, 1))
    out = [(k, p) for k, p in enumerate(P, 1) if p["id"] in ids]
    if len(out) != len(ids):
        sys.exit(f"unknown piece id(s): {set(ids) - {p['id'] for _, p in out}}")
    return out


def cmd_stills(pieces_path, ids):
    from PIL import Image, ImageDraw, ImageFont
    spec, cfg, job = load(pieces_path)
    os.makedirs(os.path.join(job, "v2", "stills"), exist_ok=True)
    font = ImageFont.load_default(size=26)
    F = framing(spec, cfg, job)
    for k, p in pieces_by_id(spec, ids):
        src = src_path(job, cfg, p["clip"])
        xs, ys, info, pl = F[p["id"]]
        x0, y0, cw, z = crops(xs, ys, info, cfg, p, pl["z0"], pl["z1"])
        nf = len(xs); fps = float(Fraction(cfg["fps"]))
        rows = []
        for lab, i in (("start", 2), ("middle", nf // 2), ("end", nf - 3)):
            buf = next(decode_frames(src, p["in"] + i / fps, 1, info, cfg))
            ow, oh = cfg["out_w"], cfg["out_h"]
            before = to_rgb(full_frame(buf, info, cfg, graded=False), ow, oh)
            after = to_rgb(render_frame(buf, info, x0[i], y0[i], cw[i], cfg), ow, oh)
            pair = Image.new("RGB", (ow * 2 + 20, oh + 50), (16, 16, 16)); pair.paste(Image.fromarray(before), (0, 50))
            pair.paste(Image.fromarray(after), (ow + 20, 50)); d = ImageDraw.Draw(pair)
            t = p["in"] + i / fps
            d.text((10, 10), f"{p['id']} {lab}  {p['clip']} {int(t // 60)}:{t % 60:04.1f}  BEFORE (original 4K, ungraded)", fill=(255, 230, 0), font=font)
            d.text((ow + 30, 10), f"AFTER  zoom {z[i]:.3f}×  crop {cw[i]:.0f} px wide  graded", fill=(255, 230, 0), font=font)
            rows.append(pair)
        sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)))
        y = 0
        for r in rows:
            sheet.paste(r, (0, y)); y += r.height
        out = os.path.join(job, "v2", "stills", f"{p['id']}-before-after.jpg")
        sheet.save(out, quality=88)
        off = (xs - x0 - cw / 2) / cw * 100
        print(f"{p['id']}: face off-centre {off.min():+.1f}…{off.max():+.1f}% of width, zoom {z[0]:.3f}→{z[-1]:.3f}, face x drift {xs.max() - xs.min():.0f} px, eye y drift {ys.max() - ys.min():.0f} px → {out}")


def cmd_render(pieces_path, ids):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "status")); import status
    if subprocess.run(["python3", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")   # ≥ 30 GB free before rendering
    spec, cfg, job = load(pieces_path)
    outdir = vdir(job, cfg, "processed"); os.makedirs(outdir, exist_ok=True)
    fps = Fraction(cfg["fps"])
    log = []
    F = framing(spec, cfg, job)
    for k, p in pieces_by_id(spec, ids):
        src = src_path(job, cfg, p["clip"])
        xs, ys, info, pl = F[p["id"]]
        x0, y0, cw, z = crops(xs, ys, info, cfg, p, pl["z0"], pl["z1"])
        pcfg = {**cfg, **p.get("grade", {})}                # per-piece grade overrides (e.g. an exposure ramp)
        nf = len(xs); dur = nf / float(fps); ns = round(nf * 48000 / fps)
        I, tp = loudness(src, p["in"], p["out"])
        gain = cfg["lufs"] - I
        fi = max(cfg["fade_s"], p.get("fade_in", 0)); fo = max(cfg["fade_s"], p.get("fade_out", 0))
        src_frames = round(p["in"] * float(info["fps"]))
        tc = tc_add(info["tc"], src_frames, info["fps"]) if info["tc"] else "00:00:00:00"
        out = os.path.join(outdir, f"{k:02d}-{p['id']}.mov")
        status.tick(pieces_path, "prerender", len(log), note=p["id"])
        enc = subprocess.Popen([
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{cfg['out_w']}x{cfg['out_h']}", "-r", str(fps), "-i", "-",
            "-ss", f"{p['in']:.4f}", "-t", f"{dur + 0.2:.4f}", "-i", src,
            "-map", "0:v", "-map", "1:a:0",
            # a lifted piece (grade.exposure) also lifts the sensor noise: hqdn3d scaled to the lift (measured: wall σ_Y 0.14
            # sunlit vs 1.97 at +4.4 stops), spatial light, temporal stronger (a locked-off talking head barely moves)
            "-vf", (denoise_vf(float(pcfg.get("exposure", 0)), pcfg.get("exposure_denoise", 1.0)) +
                    "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"),
            # "piece_codec": "hevc" (opt-in, for tight disks): 10-bit HEVC on the media engine at a high bitrate, ~1/4 of ProRes
            *(["-c:v", "hevc_videotoolbox", "-profile:v", "main10", "-pix_fmt", "p010le", "-b:v", f"{cfg.get('piece_mbps', 60)}M", "-tag:v", "hvc1"]
              if cfg.get("piece_codec") == "hevc" else
              ["-c:v", "prores_ks", "-profile:v", str(cfg["prores_profile"]), "-pix_fmt", "yuv422p10le", "-vendor", "apl0"]),
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
            # audio is trimmed/padded to exactly the video's length (never -shortest: it cut the last
            # video frame on some pieces and left audio up to 19 ms short on others)
            "-af", f"aresample=48000,atrim=end_sample={ns},apad=whole_len={ns},volume={gain:.2f}dB,"
                   f"afade=t=in:d={fi},afade=t=out:st={max(0, dur - fo):.4f}:d={fo}",
            "-c:a", "pcm_s16le", "-ar", "48000", "-timecode", tc, "-metadata", f"comment={p['clip']} {p['in']:.3f}-{p['out']:.3f} :: {p['text'][:80]}",
            out], stdin=subprocess.PIPE)
        n = 0
        for i, buf in enumerate(decode_frames(src, p["in"], nf, info, cfg)):
            enc.stdin.write(render_frame(buf, info, x0[i], y0[i], cw[i], pcfg, seed=k * 100000 + i)); n += 1
        enc.stdin.close(); enc.wait()
        if enc.returncode:
            sys.exit(f"encode failed for {p['id']}")
        log.append({"n": k, "id": p["id"], "file": os.path.relpath(out, job), "clip": p["clip"], "in": p["in"], "out": p["out"],
                    "frames": n, "source_tc": tc, "lufs_before": I, "gain_db": round(gain, 2), "true_peak_after": round(tp + gain, 1),
                    "move": pl["move"], "zoom": [round(float(z[0]), 3), round(float(z[-1]), 3)],
                    "zoom_limits": [round(pl["floor"], 3), round(pl["ceiling"], 3)], "zoom_note": pl["note"], "min_crop_px": round(float(cw.min()))})
        print(f"{k:02d}-{p['id']}: {n} frames ({n / float(fps):.2f}s) · {I:.1f} → {cfg['lufs']:.0f} LUFS ({gain:+.1f} dB, peak {tp + gain:.1f}) · {pl['move']} {z[0]:.3f}→{z[-1]:.3f} · TC {tc}" + (f" · {pl['note']}" if pl["note"] else ""))
    sp = os.path.join(outdir, "render-settings.json")
    if ids and os.path.exists(sp):                       # partial re-render: keep the other pieces' entries
        with open(sp, encoding="utf-8") as f:
            old = {e["id"]: e for e in json.load(f)["pieces"]}
        old.update({e["id"]: e for e in log}); log = sorted(old.values(), key=lambda e: e["n"])
    with open(sp, "w", encoding="utf-8") as f:
        json.dump({"settings": cfg, "pieces": log}, f, indent=2)


# ── on-screen text (Remotion) ────────────────────────────────────────────────
OVERLAY_APP = os.path.join(REPO, "workflows", "remotion-overlays")


def overlay_plan(spec, cfg, job):
    """Timeline placement of every overlay in v2/overlays.json → [{id, comp, start, frames, props}]
    plus the end-card tail length in frames.

    Times anywhere in an entry can be anchors: {"@": piece, "src": source s} | {"@": piece, "t": s
    into the piece} | {"@": piece, "t": "end"}. The entry's `start` / `until` are anchors; any
    anchor inside `props` becomes seconds from the overlay's own start. Without `until`, a text
    card lasts long enough to read every word twice at reading_wpm (plus entrance and exit)."""
    path = os.path.join(job, "v2", "overlays.json")
    if not os.path.exists(path):
        return [], 0
    with open(path, encoding="utf-8") as f:
        O = json.load(f)
    fps = float(Fraction(cfg["fps"])); P = spec["pieces"]
    nfs = [round((p["out"] - p["in"]) * fps) for p in P]; F0 = np.cumsum([0] + nfs)
    idx = {p["id"]: k for k, p in enumerate(P)}
    wps = O.get("reading_wpm", 250) / 60

    def at(a):                                            # anchor → timeline seconds
        k = idx[a["@"]]; p = P[k]
        if a.get("t") == "end":
            return F0[k + 1] / fps
        return F0[k] / fps + (a["src"] - p["in"] if "src" in a else a.get("t", 0.0))

    def resolve(v, t0):
        if isinstance(v, dict) and "@" in v:
            return round(at(v) - t0, 4)
        if isinstance(v, dict):
            return {k: resolve(x, t0) for k, x in v.items()}
        if isinstance(v, list):
            return [resolve(x, t0) for x in v]
        return v

    plan, tail = [], 0
    for o in O["overlays"]:
        if o.get("captions"):
            pages = caption_pages(spec, cfg, job, O.get("caption_fixes", {}), F0, fps)
            plan.append({"id": o["id"], "comp": o["comp"], "start": 0, "frames": int(F0[-1]), "props": {"pages": pages}})
            continue
        if o.get("after_last"):
            start = int(F0[-1]); frames = round(o["duration_s"] * fps); tail = max(tail, frames)
            plan.append({"id": o["id"], "comp": o["comp"], "start": start, "frames": frames, "props": o["props"]}); continue
        if "start" in o:
            t0 = at(o["start"])
        else:                                             # legacy: piece + at_src / offset_s
            k = idx[o["piece"]]; p = P[k]
            t0 = F0[k] / fps + ((o["at_src"] - p["in"]) if "at_src" in o else o.get("offset_s", 0.0))
        start = int(round(t0 * fps)); t0 = start / fps
        pr = resolve(o["props"], t0)
        if "until" in o:
            dur = at(o["until"]) - t0
        elif o.get("duration_s"):
            dur = o["duration_s"]
        else:
            words = len(pr.get("main", "").split()) + len(pr.get("sub", "").split())
            entrance = 0.1 + (len(pr.get("main", "").split()) - 1) * 0.075 + 0.4 + (0.3 if pr.get("sub") else 0)
            dur = entrance + 2 * words / wps + 0.35
        plan.append({"id": o["id"], "comp": o["comp"], "start": start, "frames": round(dur * fps), "props": pr})
    return plan, tail


def caption_pages(spec, cfg, job, fixes, F0, fps):
    """Caption pages in timeline seconds, from the canonical transcript (no re-transcribing): every
    word whose midpoint is inside a piece, remapped through the cut, with the house corrections
    (presets/caption-corrections.json) and the job's caption_fixes (replace / merge / insert / drop)."""
    with open(os.path.join(job, "transcript", "words.json"), encoding="utf-8") as f:
        W = {c["clip"].split(".")[0]: c["words"] for c in json.load(f)["clips"]}
    with open(os.path.join(REPO, "presets", "caption-corrections.json"), encoding="utf-8") as f:
        auto = {k.lower(): v for k, v in json.load(f).get("auto", {}).items()}
    auto.update({k.lower(): v for k, v in fixes.get("replace", {}).items()})
    drops = {(d["@"], round(d["src"], 2)) for d in fixes.get("drop", [])}
    words = []
    P_ = spec["pieces"]
    for k, p in enumerate(P_):
        # a word belongs to the piece whose AUDIO plays it: with L/J-cuts (audio_tail) the audio span is
        # [in + previous tail, out + own tail], which is where the word is heard on the timeline
        a_in = p["in"] + (P_[k - 1].get("audio_tail", 0.0) if k else 0.0)
        a_out = p["out"] + p.get("audio_tail", 0.0)
        ws = [dict(w) for w in W[p["clip"]] if a_in <= (w["start"] + w["end"]) / 2 <= a_out
              and (p["id"], round(w["start"], 2)) not in drops
              and w["w"].lower().strip(".,?!") not in ("um", "uh", "uhm", "erm", "hmm")]
        ws += [{"w": i["w"], "start": i["src"], "end": i["end"]} for i in fixes.get("insert", []) if i["@"] == p["id"]]
        for w in sorted(ws, key=lambda w: w["start"]):
            t = F0[k] / fps; a = max(a_in, w["start"]); b = min(a_out, w["end"])
            words.append({"w": w["w"], "s": round(t + a - p["in"], 3), "e": round(t + b - p["in"], 3), "piece": k})
    for a, b2, joined in fixes.get("merge", []):        # e.g. ["door", "dash", "DoorDash"]
        out = []
        for w in words:
            if out and out[-1]["w"].lower().strip(".,") == a and w["w"].lower().strip(".,?") == b2:
                out[-1] = {**out[-1], "w": joined + w["w"][len(w["w"].rstrip(".,?!")):], "e": w["e"]}
            else:
                out.append(w)
        words = out
    maxw_ = fixes.get("max_words")
    for a_, b_ in zip(words, words[1:]):                  # WhisperX capitalises a clause after a comma as if it
        if a_["w"].endswith(",") and b_["w"] in ("What", "And", "But", "So", "Or", "Then", "The", "That", "Where"):
            b_["w"] = b_["w"].lower()                      # were a new sentence: "importantly, What are" → "what"
    for w in words:
        w["sent_end"] = w["w"].rstrip("\"'").endswith((".", "?", "!"))
        w["comma"] = w["w"].rstrip("\"'").endswith((",", ";", ":"))
        core = w["w"].strip(".,;:!?\"'")
        if core.lower() in auto:
            w["w"] = w["w"].replace(core, auto[core.lower()])
        if not maxw_:
            w["w"] = w["w"].rstrip(".,;:")                 # captions drop periods and commas; keep ? and !
    # phrases: break at sentence ends, real pauses (> 0.35 s) and cuts between pieces; a phrase too
    # long for one line splits into evenly sized lines, so no line is a lone leftover word
    maxc = fixes.get("max_chars", 38)
    phrases, cur = [], []
    for w in words:
        if cur and (cur[-1]["sent_end"] or w["s"] - cur[-1]["e"] > 0.35 or w["piece"] != cur[-1]["piece"]):
            phrases.append(cur); cur = []
        cur.append(w)
    if cur:
        phrases.append(cur)
    maxw = fixes.get("max_words")
    pages = []
    if maxw:
        # DP line-breaker (one line of ~5–7 words): sentences are hard breaks, so are pauses > 0.7 s;
        # inside a sentence choose breaks that keep lines 3–maxw words and ≤ max chars, prefer a break
        # after a comma, at a pause, or before a connective, and never end a line on a function word.
        END_BAD = {"the", "a", "an", "of", "to", "my", "your", "in", "on", "at", "and", "or", "but", "for", "with", "i",
                   "that", "this", "is", "was", "are", "just", "very", "so", "then", "it's", "you", "one", "did", "best"}
        START_GOOD = {"and", "but", "or", "so", "that", "because", "then", "in", "on", "for", "with", "just", "which", "if"}
        sents, cur = [], []
        for w in words:
            if cur and (w["s"] - cur[-1]["e"] > 0.7):
                sents.append(cur); cur = []
            cur.append(w)
            if w["sent_end"]:
                sents.append(cur); cur = []
        if cur:
            sents.append(cur)
        meas = None
        if fixes.get("max_px"):                            # real width in the caption font, if we have it
            try:
                from PIL import ImageFont
                ft = ImageFont.truetype(os.path.join(REPO, fixes["font"]), fixes.get("font_px", 44))
                if fixes.get("font_axes"): ft.set_variation_by_axes(fixes["font_axes"])
                meas = lambda txt: ft.getlength(txt) <= fixes["max_px"]
            except Exception as e:
                print(f"  (caption width: falling back to max_chars: {e})", file=sys.stderr)
        def cost(line, nxt):
            n = len(line); txt = " ".join(x["w"] for x in line)
            lw = [x["w"].lower().strip(".,?!;:") for x in line]
            holds = any(lw[i:i + len(kt)] == kt for kt in keep for i in range(n - len(kt) + 1))
            if n > maxw + (1 if holds else 0) or (meas(txt.rstrip(".,;:")) is False if meas else len(txt) > maxc):
                return 1e9
            c = 3.0 + (n - 5.5) ** 2 * 0.4 + (14 if n == 1 else 8 if n == 2 else 1.5 if n == 3 else 0)   # +3/line: fewer, fuller lines
            last = line[-1]["w"].lower().strip(".,?!;:")
            if nxt is not None:                            # a break after this line
                if line[-1]["comma"]: c -= 2.0
                gap = nxt["s"] - line[-1]["e"]
                if gap > 0.25: c -= 1.5
                if nxt["w"].lower().strip(".,?!;:") in START_GOOD: c -= 1.5
                if last in END_BAD: c += 9
            return c
        keep = [k_.lower().split() for k_ in fixes.get("keep_together", [])]
        for sw in sents:
            N = len(sw); best = [0.0] + [1e18] * N; back = [0] * (N + 1)
            low = [x["w"].lower().strip(".,?!;:") for x in sw]
            nobreak = set()                                # no line break inside a title / figure
            for kt in keep:
                for i0 in range(N - len(kt) + 1):
                    if low[i0:i0 + len(kt)] == kt:
                        nobreak.update(range(i0 + 1, i0 + len(kt)))
            for b in range(1, N + 1):
                if b in nobreak:
                    continue
                for a in range(max(0, b - maxw), b):
                    if a in nobreak:
                        continue
                    v = best[a] + cost(sw[a:b], sw[b] if b < N else None)
                    if v < best[b]:
                        best[b], back[b] = v, a
            cuts, b = [], N
            while b > 0:
                cuts.append((back[b], b)); b = back[b]
            for a, b in reversed(cuts):
                pages.append(sw[a:b])
    for ph in (phrases if not maxw else []):
        L = len(" ".join(x["w"] for x in ph)); n = -(-L // maxc)
        target = L / n; line, acc = [], 0
        for i, w in enumerate(ph):
            if line and acc + len(w["w"]) > target * 1.08 and len(pages) >= 0 and (len(ph) - i) >= 2:
                pages.append(line); line, acc = [], 0
            line.append(w); acc += len(w["w"]) + 1
        pages.append(line)
    if maxw_:                                              # punctuation stays inside a line; a line's own
        for pg in pages:                                   # trailing period / comma goes (? and ! stay)
            pg[-1]["w"] = pg[-1]["w"].rstrip(".,;:")
    # sentence case: a line that starts a piece or follows a sentence end starts with a capital
    prev_end = True
    for pg in pages:
        first = pg[0]
        if prev_end or first is next((w for w in words if w["piece"] == first["piece"]), None):
            first["w"] = first["w"][:1].upper() + first["w"][1:]
        prev_end = pg[-1]["sent_end"]
    out = []
    for n, pg in enumerate(pages):
        s0 = pg[0]["s"] - 0.05
        nxt = pages[n + 1][0]["s"] - 0.05 if n + 1 < len(pages) else F0[-1] / fps
        e0 = min(nxt, pg[-1]["e"] + 0.6)
        out.append({"s": round(s0, 3), "e": round(e0, 3), "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in pg]})
    return out


def cmd_overlays(pieces_path, ids=()):
    spec, cfg, job = load(pieces_path)
    plan, _ = overlay_plan(spec, cfg, job)
    outdir = vdir(job, cfg, "overlays"); os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(job, "v2", "overlays.json"), encoding="utf-8") as f:
        OJ = json.load(f)
    assets = OJ.get("public_assets", {}); entry = OJ.get("entry", "src/index.ts")   # a brand's own composition set
    os.makedirs(os.path.join(OVERLAY_APP, "public"), exist_ok=True)
    for name, src in assets.items():                      # brand files live with the brand, not in this repo
        dst = os.path.join(OVERLAY_APP, "public", name)
        if not os.path.exists(dst):
            import shutil; shutil.copy2(os.path.join(REPO, os.path.expanduser(src)), dst)
    fps = float(Fraction(cfg["fps"]))
    lint = OJ.get("lint")                                  # measure display lines with the real fonts before rendering:
    if lint:                                               # a line that would break out of its panel / the safe margin stops the render
        from PIL import ImageFont
        bad = []
        for o in plan:
            pr_ = o["props"]
            if o["comp"] != lint["comp"]:
                continue
            room = 1920 - lint["safe"] - pr_.get("x", 1040) - 2 * lint["pad"]
            fd = ImageFont.truetype(os.path.join(REPO, lint["display_font"]), lint["headline_px"])
            for line in pr_.get("head", []):
                w = fd.getlength(line.upper()) + 0.01 * lint["headline_px"] * len(line)
                if w > room: bad.append(f"{o['id']}: headline line {line!r} is {w:.0f} px, room {room} px")
            if lint.get("text_font"):
                ft = ImageFont.truetype(os.path.join(REPO, lint["text_font"]), lint["eyebrow_px"]); ft.set_variation_by_axes([14, 600])
                if pr_.get("eyebrow"):
                    t_ = pr_["eyebrow"].upper(); w = ft.getlength(t_) + 0.28 * lint["eyebrow_px"] * (len(t_) - 1)   # tracking between letters
                    if w > room: bad.append(f"{o['id']}: eyebrow {pr_['eyebrow']!r} is {w:.0f} px, room {room} px (must stay one line)")
                fl = ImageFont.truetype(os.path.join(REPO, lint["text_font"]), lint["list_px"]); fl.set_variation_by_axes([14, 600])
                for it in pr_.get("list", []):
                    w = fl.getlength(it["text"]) + 34
                    if w > room: bad.append(f"{o['id']}: list item {it['text']!r} is {w:.0f} px, room {room} px")
            if pr_.get("number"):
                fn = ImageFont.truetype(os.path.join(REPO, lint["display_font"]), pr_.get("numberSize", lint["number_px"]))
                w = fn.getlength(pr_["number"])
                if w > room: bad.append(f"{o['id']}: number {pr_['number']!r} is {w:.0f} px, room {room} px (shrink the type, one line)")
        for o in plan:                                     # captions: no word printed twice in a row
            for pg in (o["props"].get("pages", []) if o["id"] == "captions" else []):
                ws_ = [w["w"].lower().strip(".,?!") for w in pg["words"]]
                for a_, b_ in zip(ws_, ws_[1:]):
                    if a_ == b_ and a_ not in ("one",): bad.append(f"captions: '{a_} {b_}' at {pg['s']:.2f}s, check it against the audio")
        if bad:
            sys.exit("overlay lint failed:\n  " + "\n  ".join(bad))
    for o in plan:
        if ids and o["id"] not in ids:
            continue
        props = {**o["props"], "width": cfg["out_w"], "height": cfg["out_h"], "fps": fps, "durationInFrames": o["frames"]}
        pf = os.path.join(outdir, f"{o['id']}.props.json")
        with open(pf, "w", encoding="utf-8") as f:
            json.dump(props, f)
        out = os.path.abspath(os.path.join(outdir, f"{o['id']}.mov"))
        subprocess.run(["npx", "remotion", "render", entry, o["comp"], out, f"--props={os.path.abspath(pf)}",
                        "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png",
                        "--log=error"], cwd=OVERLAY_APP, check=True)
        print(f"{o['id']}: {o['frames']} frames ({o['frames'] / fps:.2f}s) at timeline {o['start'] / fps:.2f}s → {out}")
    with open(os.path.join(outdir, "overlays-timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"fps": cfg["fps"], "size": [cfg["out_w"], cfg["out_h"]], "overlays": plan}, f, indent=2)


def cmd_preview(pieces_path, audio=None, with_overlays=False, t0=None, t1=None, out=None, tail_s=0.0):
    spec, cfg, job = load(pieces_path)
    files = [os.path.join(vdir(job, cfg, "processed"), f"{k:02d}-{p['id']}.mov") for k, p in enumerate(spec["pieces"], 1)]
    missing = [f for f in files if not os.path.exists(f)]
    if missing:
        sys.exit(f"not rendered yet: {', '.join(os.path.basename(m) for m in missing)}")
    lst = os.path.join(vdir(job, cfg, "processed"), "concat.txt")
    with open(lst, "w") as f:
        f.write("".join(f"file '{os.path.basename(x)}'\n" for x in files))
    out = out or os.path.join(job, "v2", f"{os.path.basename(job)}-v2.preview.mp4")
    fps = Fraction(cfg["fps"])
    plan, tail = overlay_plan(spec, cfg, job) if with_overlays else ([], 0)
    black = 0
    if tail_s and not tail:                               # --tail: black where the end card will go
        black = tail = round(tail_s * float(fps))
    total = sum(round((p["out"] - p["in"]) * float(fps)) for p in spec["pieces"]) + tail   # frames
    a0 = round((t0 or 0) * float(fps)); a1 = round(t1 * float(fps)) if t1 else total
    ins = ["-f", "concat", "-safe", "0", "-i", lst]
    mode = "add:color=black" if black else "clone"
    fc = [f"[0:v]tpad=stop_mode={mode}:stop_duration={tail / float(fps):.6f}[base]" if tail else "[0:v]null[base]"]
    last = "base"
    for n, o in enumerate(plan, 1):
        if o["start"] + o["frames"] < a0 or o["start"] > a1:
            continue
        ins += ["-i", os.path.join(vdir(job, cfg, "overlays"), f"{o['id']}.mov")]
        k = ins.count("-i") - 1
        fc.append(f"[{k}:v]setpts=PTS-STARTPTS+{o['start']}/({fps.numerator}/{fps.denominator})/TB[o{n}];"
                  f"[{last}][o{n}]overlay=eof_action=pass:format=auto[v{n}]")
        last = f"v{n}"
    if audio:
        ins += ["-i", audio]; ak = ins.count("-i") - 1
        fc.append(f"[{ak}:a]apad=whole_len={round(total * 48000 / fps)}[aud]")   # silence under the end card
        amap = "[aud]"
    else:
        amap = "[0:a]"
    fc.append(f"[{last}]trim=start_frame={a0}:end_frame={a1},setpts=PTS-STARTPTS,scale=1280:720,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]")
    fc.append(f"{amap if audio else '[0:a]'}atrim=start={a0 / float(fps):.6f}:end={a1 / float(fps):.6f},asetpts=PTS-STARTPTS[aout]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
                    # libx264 at high quality with aq-mode 3 (keeps flat walls smooth): the old 6 Mbps
                    # VideoToolbox encode turned the camera's faint wall blocking into visible steps
                    "-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-x264-params", "aq-mode=3",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    print(f"→ {out}  ({(a1 - a0) / float(fps):.2f}s)")


# ── voice track (whole cut, from the camera audio) ──────────────────────────
def k_weight(x):
    """ITU-R BS.1770 K-weighting at 48 kHz (pre-filter shelf + RLB high-pass)."""
    from scipy.signal import lfilter
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
    return lfilter([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621], x)


def speech_lufs(kx):
    """Gated loudness of a K-weighted mono stretch: 100 ms blocks, absolute gate −50 LUFS and a
    relative gate 10 dB under the ungated mean, so pauses don't drag it down."""
    n = len(kx) // 4800
    if n == 0:
        return -70.0
    b = (kx[:n * 4800].reshape(n, 4800) ** 2).mean(1)
    L = -0.691 + 10 * np.log10(b + 1e-12)
    keep = L > -50
    if not keep.any():
        return -70.0
    rel = -0.691 + 10 * np.log10(b[keep].mean()) - 10
    keep &= L > rel
    return float(-0.691 + 10 * np.log10(b[keep].mean())) if keep.any() else -70.0


def cmd_voice(pieces_path, raw=False, mono=False, channel=None):
    """Build the cut's voice track from the raw camera audio. Each piece is gain-matched to `lufs`;
    then, at every join, a smooth gain ramp (over up to 1.5 s) brings the last second of the
    outgoing piece and the first second of the incoming one to the same level; each join is an
    equal-power crossfade of up to `xfade_s`, centred on the cut and made of each side's real
    continuation audio, shortened where that continuation would carry speech (another word)."""
    from scipy.signal import lfilter  # noqa: F401  (k_weight needs scipy)
    spec, cfg, job = load(pieces_path)
    SR = 48000; fps = Fraction(cfg["fps"]); P = spec["pieces"]
    X = cfg.get("xfade_s", 0.07); H = X / 2; ramp = cfg.get("join_ramp_s", 1.5); win = cfg.get("join_window_s", 1.0)
    nfs = [round((p["out"] - p["in"]) * float(fps)) for p in P]
    F = np.cumsum([0] + nfs); B = [int(v) for v in np.rint(F * SR / float(fps))]
    # L-cuts: a piece's "audio_tail" (s) lets its audio run on under the start of the next piece's
    # picture (for a word that ends after the last usable frame: a blink or a look-away). The next
    # piece's own audio starts that much later, so the next piece needs at least that much silence
    # before its first word. Audio boundaries move; picture boundaries and total length don't.
    tails = [float(p.get("audio_tail", 0.0)) for p in P]
    B = [B[0]] + [B[k] + int(round(tails[k - 1] * SR)) for k in range(1, len(P))] + [B[-1] + int(round(max(0.0, tails[-1]) * SR))]
    # (a last piece's audio_tail runs on into the end-card black: the voice track is that much longer than the cut)
    def grab(p, a, b):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.5f}", "-t", f"{b - a:.5f}", "-i", src_path(job, cfg, p["clip"]),
                              "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    def env_db(x):
        m = x.mean(1); n = len(m) // 240
        return 20 * np.log10(np.sqrt((m[:n * 240].reshape(n, 240) ** 2).mean(1)) + 1e-9)
    segs, hin, hout, gains = [], [], [], []
    for k, p in enumerate(P):
        n = B[k + 1] - B[k]; pad = int(0.25 * SR)
        ain = p["in"] + (tails[k - 1] if k else 0.0)
        a = grab(p, ain - 0.25, ain + n / SR + 0.25)
        a = a[:pad + n + pad] if len(a) >= pad + n + pad else np.pad(a, ((0, pad + n + pad - len(a)), (0, 0)))
        I, _ = loudness(src_path(job, cfg, p["clip"]), p["in"], p["out"]); g = 10 ** ((cfg["lufs"] - I) / 20)
        e = env_db(a); room = np.percentile(e, 10); thr = room + cfg.get("xfade_speech_db", 6)   # anything above this counts as speech
        def free(blocks):                                  # ms of non-speech next to the cut, outward
            c = 0
            for v in blocks:
                if v > thr: break
                c += 5
            return c / 1000
        before = e[:pad // 240][::-1]; after = e[(pad + n) // 240:]
        hin.append(max(0.004, min(H, free(before), p.get("xfade_in_max", H))))     # per-piece caps for known
        hout.append(max(0.004, min(H, free(after), p.get("xfade_out_max", H))))    # bad neighbours (half-width)
        if raw:
            g = 1.0                                        # Auphonic hand-off: every piece at its original level
        segs.append(a * g); gains.append(0.0 if raw else round(cfg["lufs"] - I, 2))
    # join-level matching: per-piece dB corrections at its start and end, iterated on the real result
    cs = [0.0] * len(P); ce = [0.0] * len(P)
    def curve(k, n):
        t = np.arange(n) / SR; T = min(ramp, n / SR / 2)
        u1 = np.clip(t / T, 0, 1); u2 = np.clip((t - (n / SR - T)) / T, 0, 1)
        sm = lambda u: u * u * (3 - 2 * u)
        return 10 ** ((cs[k] * (1 - sm(u1)) + ce[k] * sm(u2)) / 20)
    def assemble():
        out = np.zeros((B[-1], 2)); pad = int(0.25 * SR)
        for k in range(len(P)):
            n = B[k + 1] - B[k]; lo = 0 if k == 0 else int(min(hin[k], hout[k - 1]) * SR)
            hi = 0 if k == len(P) - 1 else int(min(hout[k], hin[k + 1]) * SR)
            g = curve(k, n); gl = np.concatenate([np.full(lo, g[0]), g, np.full(hi, g[-1])])
            piece = segs[k][pad - lo: pad + n + hi] * gl[:, None]
            w = np.ones(len(piece))
            if lo: w[:2 * lo] = np.sin(np.linspace(0, np.pi / 2, 2 * lo)) if 2 * lo <= len(w) else 1
            if hi: w[-2 * hi:] = np.cos(np.linspace(0, np.pi / 2, 2 * hi))
            a0 = B[k] - lo; out[a0: a0 + len(piece)] += (piece * w[:, None])[: B[-1] - a0]
        return out
    def joins(out):
        """Level of the last `win` s of SPEECH before each join and the first after it: windows anchor
        on the nearest speech, not on the cut, so a pause left at a join (a dramatic beat) is never
        measured as the piece's level (that would ramp the room tone up instead of the voice)."""
        m = out.mean(1); nb = len(m) // 480
        e = 20 * np.log10(np.sqrt((m[:nb * 480].reshape(nb, 480) ** 2).mean(1)) + 1e-9)   # 10 ms blocks
        sp = e > max(np.percentile(e, 10) + 20, e.max() - 35)
        r = []
        for k in range(1, len(P)):
            kb = B[k] // 480
            before = np.where(sp[:kb])[0]; after = np.where(sp[kb:])[0]
            ea = (before[-1] + 1) * 480 if len(before) else B[k]; sb = (kb + after[0]) * 480 if len(after) else B[k]
            a = k_weight(m[max(0, ea - int(win * SR)):ea]); b = k_weight(m[sb:sb + int(win * SR)])
            r.append((speech_lufs(a), speech_lufs(b)))
        return r
    out = assemble(); first = joins(out)
    for _ in range(0 if raw else 4):                      # raw: no join matching (Auphonic levels the voice)
        for k, (la, lb) in enumerate(joins(out), 1):
            d = lb - la
            ce[k - 1] += d / 2; cs[k] -= d / 2
        out = assemble()
    final = joins(out)
    def limit(x):
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                            "-af", "aresample=192000,alimiter=limit=0.8913:level=disabled:attack=5:release=50:latency=1,aresample=48000",
                            "-f", "f64le", "-ar", str(SR), "-ac", "2", "-"], input=x.astype("<f8").tobytes(), capture_output=True, check=True).stdout
        y = np.frombuffer(r, "<f8").reshape(-1, 2); o = np.zeros_like(x); n = min(len(x), len(y)); o[:n] = y[:n]; return o
    def integrated(x):
        e = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128",
                            "-f", "null", "-"], input=x.astype("<f8").tobytes(), capture_output=True).stderr.decode()
        return float(re.search(r"I:\s+(-?[\d.]+) LUFS", e[e.rfind("Summary:"):]).group(1))
    if cfg.get("voice_limiter") and not raw:
        # whole-track make-up gain to the target (join matching shifts the total a little), then a
        # transparent lookahead limiter at −1 dBFS for the few peaks; twice, since limiting costs a bit
        base = out.copy(); g = 0.0
        for _ in range(3):
            out = limit(base * 10 ** (g / 20)); I = integrated(out)
            if abs(I - cfg["lufs"]) < 0.2:
                break
            g += cfg["lufs"] - I
        print(f"  whole track {g:+.1f} dB make-up → {I:.1f} LUFS integrated, peaks limited at −1 dBFS")
    peak = 20 * np.log10(np.abs(out).max())
    if raw:
        # the Auphonic export: exactly the cut's length (no end-card tail), untouched gain, optional mono
        out = out[:int(np.rint(F[-1] * SR / float(fps)))]
        if peak > -0.01:
            print(f"  ⚠ raw export clips: peak {peak:+.2f} dBFS")
        if channel:                                        # one mic of a pair (when the two differ, a sum
            out = out[:, ["L", "R"].index(channel)][:, None]   # comb-filters; pick the cleaner one)
        elif mono:
            out = out.mean(1, keepdims=True)
    elif peak > -1.0:
        out *= 10 ** ((-1.0 - peak) / 20)
    os.makedirs(os.path.join(job, "v2", "audio"), exist_ok=True)
    name = os.path.join(job, "v2", "audio", f"{os.path.basename(job)}_for-auphonic" if raw else f"{os.path.basename(job)}-voice-camera")
    import wave
    with wave.open(name + ".wav", "wb") as wv:
        wv.setnchannels(out.shape[1]); wv.setsampwidth(3); wv.setframerate(SR)
        q = np.clip(np.rint(out * 8388607), -8388608, 8388607).astype(np.int32)
        wv.writeframes(q.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes())   # 24-bit PCM
    rows = []
    for k in range(1, len(P)):
        xf = 2 * min(hout[k - 1], hin[k]) * 1000
        rows.append({"join": f"{P[k-1]['id']}|{P[k]['id']}", "at_s": round(B[k] / SR, 3), "crossfade_ms": round(xf),
                     "level_before": [round(first[k-1][0], 1), round(first[k-1][1], 1)], "level_after": [round(final[k-1][0], 1), round(final[k-1][1], 1)]})
        print(f"{rows[-1]['join']:>8}  {B[k] / SR:7.2f}s  crossfade {xf:3.0f} ms   last/first second {first[k-1][0]:6.1f}/{first[k-1][1]:6.1f} "
              f"(step {first[k-1][1] - first[k-1][0]:+.1f}) → {final[k-1][0]:6.1f}/{final[k-1][1]:6.1f} (step {final[k-1][1] - final[k-1][0]:+.1f}) LUFS")
    with open(name + ".map.json", "w", encoding="utf-8") as f:
        json.dump({"length_samples": B[-1], "sample_rate": SR, "pieces": [
            {"id": p["id"], "cut_start_sample": B[k], "static_gain_db": gains[k], "start_correction_db": round(cs[k], 2),
             "end_correction_db": round(ce[k], 2)} for k, p in enumerate(P)], "joins": rows}, f, indent=2)
    print(f"→ {name}.wav  ({B[-1]} samples = {B[-1] / SR:.6f} s, {F[-1]} frames; peak {min(peak, -1.0):.1f} dBFS)")


def cmd_master(pieces_path, audio, tp_target=-1.0, tail_s=0.0, upload_gain_db=0.0, nocaptions=True):
    """Final deliverables from the --size render: the cut + every overlay (+ an end-card tail).
    1) <job>_master_<h>p.mov: ProRes 422 HQ, the voice WAV UNTOUCHED as 48 kHz 24-bit PCM (silence padded
       under the end card), channels as delivered.
    2) <job>_skool_<h>p.mp4: H.264 High ~35 Mbps (max 40), AAC 320 kbps (dual-mono if the voice is mono, so no
       player can put it in one ear) through a gentle true-peak limiter (192 kHz oversampled), re-run lower
       until the ENCODED file's true peak is ≤ tp_target; `upload_gain_db` (upload copies only, never the
       master) matches loudness across a series. faststart.
    3) <job>_skool_<h>p_nocaptions.mp4: the same without the captions overlay (for a platform's own captions).
    tail_s: seconds of black after the cut where the end-card overlay sits (as in preview --tail)."""
    spec, cfg, job = load(pieces_path)
    fps = Fraction(cfg["fps"]); name = os.path.basename(job); h = cfg["out_h"]
    outdir = os.path.join(job, "v2", "final"); os.makedirs(outdir, exist_ok=True)
    files = [os.path.join(vdir(job, cfg, "processed"), f"{k:02d}-{p['id']}.mov") for k, p in enumerate(spec["pieces"], 1)]
    lst = os.path.join(vdir(job, cfg, "processed"), "concat.txt")
    with open(lst, "w") as f:
        f.write("".join(f"file '{os.path.basename(x)}'\n" for x in files))
    plan, tail = overlay_plan(spec, cfg, job)
    black = 0
    if tail_s and not tail:
        black = tail = round(tail_s * float(fps))
    total = sum(round((p["out"] - p["in"]) * float(fps)) for p in spec["pieces"]) + tail
    ns = round(total * 48000 / fps)
    def graph(exclude=()):
        ins = ["-f", "concat", "-safe", "0", "-i", lst]
        mode = "add:color=black" if black else "clone"
        fc = [f"[0:v]tpad=stop_mode={mode}:stop_duration={tail / float(fps):.6f}[base]" if tail else "[0:v]null[base]"]; last = "base"
        for n, o in enumerate([o for o in plan if o["id"] not in exclude], 1):
            ins += ["-i", os.path.join(vdir(job, cfg, "overlays"), f"{o['id']}.mov")]; k = ins.count("-i") - 1
            fc.append(f"[{k}:v]setpts=PTS-STARTPTS+{o['start']}/({fps.numerator}/{fps.denominator})/TB[o{n}];"
                      f"[{last}][o{n}]overlay=eof_action=pass:format=auto[v{n}]"); last = f"v{n}"
        return ins, fc, last
    COLOR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]
    ins, fc, last = graph()
    ins += ["-i", audio]; ak = ins.count("-i") - 1
    fc.append(f"[{last}]trim=end_frame={total},setpts=PTS-STARTPTS,format=yuv422p10le,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]")   # tag the FRAMES:
    fc.append(f"[{ak}:a]apad=whole_len={ns},atrim=end_sample={ns}[aout]")                          # ffmpeg 8 ignores -color_* when frames say "unknown"
    master = os.path.join(outdir, f"{name}_master_{h}p.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
                    "-r", str(fps), "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-pix_fmt", "yuv422p10le",
                    *COLOR, "-c:a", "pcm_s24le", "-ar", "48000", master], check=True)
    print(f"→ {master}")
    # upload audio: gain (series match), limit, encode, measure; tighten if needed
    m4a = os.path.join(outdir, f"{name}-upload-audio.m4a"); limit_db = tp_target - 0.3
    for _ in range(6):
        lin = 10 ** (limit_db / 20)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", master, "-map", "0:a", "-af",
                        f"volume={upload_gain_db:.2f}dB,aresample=192000,alimiter=limit={lin:.5f}:level=disabled:attack=5:release=50:asc=1:latency=1,aresample=48000",
                        "-ac", "2", "-c:a", "aac", "-b:a", "320k", m4a], check=True)
        I, tp = loudness(m4a, 0, total / float(fps))
        print(f"  upload gain {upload_gain_db:+.2f} dB, limiter {limit_db:.1f} dBFS → encoded {I:.1f} LUFS, true peak {tp:.2f} dBTP")
        if tp <= tp_target:
            break
        limit_db -= 0.3
    H264 = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-x264-params", "aq-mode=3",
            "-b:v", "35M", "-maxrate", "40M", "-bufsize", "80M", "-r", str(fps), *COLOR, "-c:a", "copy", "-movflags", "+faststart"]
    upload = os.path.join(outdir, f"{name}_skool_{h}p.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", master, "-i", m4a, "-map", "0:v", "-map", "1:a", "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", *H264, upload], check=True)
    print(f"→ {upload}")
    if nocaptions:
        ins, fc, last = graph(exclude=("captions",))
        ins += ["-i", m4a]; ak = ins.count("-i") - 1
        fc.append(f"[{last}]trim=end_frame={total},setpts=PTS-STARTPTS,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]")
        nc = os.path.join(outdir, f"{name}_skool_{h}p_nocaptions.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", f"{ak}:a", *H264, nc], check=True)
        print(f"→ {nc}")
    os.remove(m4a)


def cmd_srt(pieces_path):
    """v2/final/<job>.srt from the burned-in caption pages (same chunking and timing as the video)."""
    spec, cfg, job = load(pieces_path)
    plan, _ = overlay_plan(spec, cfg, job)
    pages = next(o for o in plan if o["id"] == "captions")["props"]["pages"]
    ts = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round((t % 1) * 1000)) % 1000:03d}"
    out = os.path.join(job, "v2", "final", f"{os.path.basename(job)}.srt"); os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for i, pg in enumerate(pages, 1):
            f.write(f"{i}\n{ts(max(0, pg['s']))} --> {ts(pg['e'])}\n{' '.join(w['w'] for w in pg['words'])}\n\n")
    print(f"→ {out}  ({len(pages)} cues)")


def cmd_measure(pieces_path):
    """Face offset from horizontal centre, measured on the rendered pieces (YuNet, ~20×/s)."""
    from PIL import Image, ImageDraw, ImageFont
    spec, cfg, job = load(pieces_path)
    with open(os.path.join(vdir(job, cfg, "processed"), "render-settings.json"), encoding="utf-8") as f:
        R = {e["id"]: e for e in json.load(f)["pieces"]}
    sd = os.path.join(job, "v2", "stills", "centre"); os.makedirs(sd, exist_ok=True)
    sw, sh = 960, 540; hz = cfg["track_hz"]; tol = cfg.get("measure_tol", 0.02) * 100; fx = cfg.get("face_x", 0.5)
    det = cv2.FaceDetectorYN_create(MODEL, "", (sw, sh), score_threshold=0.6)
    font = ImageFont.load_default(size=30)
    rows = []
    for k, p in enumerate(spec["pieces"], 1):
        e = R[p["id"]]; mov = os.path.join(job, e["file"])
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mov, "-vf", f"fps={hz},scale={sw}:{sh}",
                              "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
        n = len(raw) // (sw * sh * 3); offs = []; fc = None
        for i in range(n):
            img = np.frombuffer(raw, np.uint8, sw * sh * 3, i * sw * sh * 3).reshape(sh, sw, 3)
            _, faces = det.detect(img)
            if faces is not None and len(faces):
                fc = pick_face(faces, fc)
                offs.append(((fc[0] + fc[2] / 2) / sw - fx) * 100)
        offs = np.array(offs)
        worst = offs[np.argmax(np.abs(offs))] if len(offs) else float("nan")
        over = float(np.mean(np.abs(offs) > tol) * 100) if len(offs) else 0.0
        rows.append((k, p["id"], e.get("move", "?"), e["zoom"], float(np.mean(offs)), float(worst), over))
        # still at the tightest frame
        ti = e["frames"] - 1 if e["zoom"][1] >= e["zoom"][0] else 0
        if e.get("move") == "hold":
            ti = e["frames"] // 2
        fr = subprocess.run(["ffmpeg", "-v", "error", "-i", mov, "-vf", f"select=eq(n\\,{ti})", "-frames:v", "1",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        im = Image.frombytes("RGB", (cfg["out_w"], cfg["out_h"]), fr); d = ImageDraw.Draw(im)
        W = cfg["out_w"]
        for x, c in ((W * fx, (0, 255, 255)), (W * (fx - tol / 100), (255, 255, 0)), (W * (fx + tol / 100), (255, 255, 0))):
            d.line([(x, 0), (x, cfg["out_h"])], fill=c, width=2)
        small = cv2.resize(np.asarray(im)[:, :, ::-1].copy(), (sw, sh)); _, faces = det.detect(small)
        txt = f"{k:02d}-{p['id']}  {e.get('move')}  tightest zoom {max(e['zoom']):.3f}"
        if faces is not None and len(faces):
            fc = max(faces, key=lambda r: r[2] * r[3]) * (W / sw)
            cx = fc[0] + fc[2] / 2
            d.line([(cx, fc[1]), (cx, fc[1] + fc[3])], fill=(255, 60, 60), width=4)
            txt += f"  face {(cx / W - fx) * 100:+.1f}% from target"
        d.rectangle([0, 0, W, 46], fill=(0, 0, 0)); d.text((12, 8), txt + f"   (cyan = face target, yellow = ±{tol:g}%)", fill=(255, 230, 0), font=font)
        im.save(os.path.join(sd, f"{k:02d}-{p['id']}.jpg"), quality=88)
    print(f"{'piece':<7}{'move':<6}{'zoom':<15}{'mean':>7}{'worst':>8}{f'>{tol:g}%':>8}")
    for k, pid, mv, z, m, w, over in rows:
        flag = f"  ⚠ over {tol:g}%" if abs(w) > tol else ""
        print(f"{k:02d}-{pid:<4}{mv:<6}{z[0]:.3f}→{z[1]:.3f}  {m:+6.1f}% {w:+6.1f}% {over:6.1f}%{flag}")
    print(f"stills → {sd}")


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("stills", "render", "preview", "measure", "voice", "overlays", "master", "srt"):
        sys.exit(__doc__)
    global SIZE, HQ
    argv = sys.argv[1:]
    if "--size" in argv:
        i = argv.index("--size"); SIZE = tuple(int(v) for v in argv[i + 1].lower().split("x")); del argv[i:i + 2]
    if "--hq" in argv:
        argv.remove("--hq"); HQ = True
    cmd, path, ids = argv[0], argv[1], argv[2:]
    if cmd == "master":
        g = lambda k, d: type(d)(ids[ids.index(k) + 1]) if k in ids else d
        return cmd_master(path, ids[ids.index("--audio") + 1], tail_s=g("--tail", 0.0), upload_gain_db=g("--upload-gain", 0.0))
    if cmd == "preview":
        import argparse
        ap = argparse.ArgumentParser(prog="prerender.py preview")
        ap.add_argument("--audio"); ap.add_argument("--overlays", action="store_true")
        ap.add_argument("--from", dest="t0", type=float); ap.add_argument("--to", dest="t1", type=float); ap.add_argument("--out")
        ap.add_argument("--tail", type=float, default=0.0, help="seconds of black after the cut (end-card slot)")
        a = ap.parse_args(ids)
        return cmd_preview(path, a.audio, a.overlays, a.t0, a.t1, a.out, a.tail)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "status")); import status   # the job dashboard
    if cmd == "render":
        n = len(ids) or len(json.load(open(path))["pieces"])
        with status.step(path, "render", "prerender", total=n, label=f"Rendering pieces ({os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(path))))})"):
            return cmd_render(path, ids)
    if cmd == "voice":
        with status.step(path, "auphonic", "auphonic-export", label="Exporting the voice for Auphonic" if "--raw" in ids else "Building the voice track"):
            cmd_voice(path, raw="--raw" in ids, mono="--mono" in ids, channel=ids[ids.index("--channel") + 1] if "--channel" in ids else None)
        if "--raw" in ids: status.stage(path, "auphonic", note="Waiting on Auphonic: upload the exported WAV, then hand back the cleaned file")
        return
    {"stills": lambda: cmd_stills(path, ids), "render": lambda: cmd_render(path, ids),
     "measure": lambda: cmd_measure(path), "srt": lambda: cmd_srt(path), "voice": lambda: cmd_voice(path, raw="--raw" in ids, mono="--mono" in ids,
                                      channel=ids[ids.index("--channel") + 1] if "--channel" in ids else None), "overlays": lambda: cmd_overlays(path, ids)}[cmd]()


if __name__ == "__main__":
    main()
