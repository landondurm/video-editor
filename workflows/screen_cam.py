# /// script
# requires-python = ">=3.10"
# dependencies = ["opencv-python-headless", "numpy", "pillow", "scipy"]
# ///
"""
screen_cam.py — two-source composite: a face cam + a screen recording, synced by audio, cut into
three layouts (see workflows/screen-plus-cam.md for the rules):

  A  full-frame face cam, centred, slow push-in 1.00 → 1.05 over the shot
  B  screen recording fills the frame, face cam in a PiP (top-left / top-right)
  C  B + an eased zoom toward a referenced UI element and/or a Remotion highlight

Everything is driven by projects/<job>/edl.json (times = TIMELINE seconds; t=0 is cam_in).

  uv run workflows/screen_cam.py check     <edl.json>          validate (3 s minimum, screen coverage, overlaps)
  uv run workflows/screen_cam.py highlights <edl.json>         render each annotation's highlight (Remotion, ProRes 4444)
  uv run workflows/screen_cam.py audio     <edl.json>          master audio trimmed to the timeline → audio/master_for_auphonic.wav
  uv run workflows/screen_cam.py render    <edl.json> [--final] [--workers N] [--t0 s --t1 s] [--audio wav] [--out mp4]
  uv run workflows/screen_cam.py stills    <edl.json>          contact sheet: one still per segment + every annotation peak
  uv run workflows/screen_cam.py report    <edl.json>          EDL report markdown (table + flags)

Preview renders decode the 4K cam at 1920 px (fast, slightly soft on the A push); --final decodes at
full 3840 px and encodes high-bitrate.
"""
import argparse, json, math, os, re, subprocess, sys, shutil
from fractions import Fraction
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVERLAY_APP = os.path.join(REPO, "workflows", "remotion-overlays")
OW, OH = 1920, 1080

DEF = {
    "fps": "60000/1001",
    "transition_frames": 9,          # A↔B: face scales into / out of the PiP, dashboard crossfades
    "corner_move_frames": 14,        # B(tl) ↔ B(tr)
    "min_shot_s": 3.0,
    "pip": {"w_frac": 0.24, "aspect": [4, 3], "margin": 40, "radius": 22, "border": 3, "border_color": "#6C5CE7",
            "shadow_alpha": 0.45, "shadow_blur": 18, "shadow_dy": 10, "face_h_mult": 3.4},
    "a_frame": {"zoom_min": 1.12, "zoom_max": 1.40, "push": 0.05, "punch": 1.1, "center_tol": 0.02, "eye_line": 0.36, "smooth_s": 2.5},
    "zoom": {"in_s": 0.6, "out_s": 0.6, "max": 1.6},
    "highlight": {"draw_s": 0.4, "fade_s": 0.3, "color": "#6C5CE7", "pad": 10},
    "bg": "#1E1633",
    "captions": {"font": "assets/fonts/Inter-Bold.otf", "size": 44, "max_chars": 34, "max_lines": 2, "pause_s": 0.45,
                 "max_page_s": 4.0, "box": [10, 10, 10, 225], "fg": [255, 255, 255], "active": "#6C5CE7",
                 "margin_bottom": 56, "margin_top": 48, "margin_side": 48, "min_scale": 0.8},
}


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def load(path):
    E = json.load(open(path))
    cfg = merge(DEF, E.get("config", {}))
    job = os.path.dirname(os.path.abspath(path))
    fps = Fraction(cfg["fps"])
    if "pieces" not in E:                                         # one continuous take
        E["pieces"] = [{"id": "p01", "in": E["cam_in"], "out": E["cam_in"] + E["duration"]}]
    t = 0
    for p in E["pieces"]:                                         # frame-snapped: timeline = Σ round(len × fps)
        p["n"] = round((p["out"] - p["in"]) * fps); p["f0"] = t; p["t0"] = float(t / fps); t += p["n"]
    E["duration"] = float(t / fps); E["cam_in"] = E["pieces"][0]["in"]
    return E, cfg, job


def cam_times(E, fps):
    """Cam time (s) of every timeline frame, through the pieces."""
    out = np.empty(sum(p["n"] for p in E["pieces"]))
    for p in E["pieces"]:
        out[p["f0"]:p["f0"] + p["n"]] = p["in"] + np.arange(p["n"]) / fps
    return out


def piece_at(E, f):
    for p in E["pieces"]:
        if p["f0"] <= f < p["f0"] + p["n"]:
            return p
    return E["pieces"][-1]


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def ease_io(u):   # cubic ease-in-out
    u = min(1.0, max(0.0, u)); return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


# ── geometry ─────────────────────────────────────────────────────────────────
def pip_rect(cfg, corner):
    p = cfg["pip"]; w = round(OW * p["w_frac"]); h = round(w * p["aspect"][1] / p["aspect"][0]); m = p["margin"]
    x = m if corner in ("tl", "bl") else OW - m - w; y = m if corner in ("tl", "tr") else OH - m - h
    return (x, y, w, h)


def lerp_rect(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(4))


class Face:
    """Smoothed face track (source px of the 4K cam), sampled at timeline frame times."""
    def __init__(self, job, E, cfg, nframes, fps):
        d = np.load(os.path.join(job, E["face_track"]))
        t, x, y, fw = d["t"], d["x"].copy(), d["ye"].copy(), d["fw"].copy()
        self.W, self.H = int(d["w"]), int(d["h"])
        hz = float(d["hz"])
        for a in (x, y, fw):
            good = np.isfinite(a); a[:] = np.interp(np.arange(len(a)), np.nonzero(good)[0], a[good])
            r = int(hz)                                            # 2 s median kills one-off detections
            a[:] = [np.median(a[max(0, i - r):i + r + 1]) for i in range(len(a))]
        sig = cfg["a_frame"]["smooth_s"] * hz; rad = int(3 * sig)
        ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2); ker /= ker.sum()
        sm = lambda a: np.convolve(np.pad(a, rad, mode="edge"), ker, mode="valid")
        x, y = sm(x), sm(y)
        cam_t = cam_times(E, fps) + 0.5 / fps
        self.x = np.interp(cam_t, t, x); self.y = np.interp(cam_t, t, y)
        self.fw = float(np.median(fw))


def a_crop(face, cfg, f, z):
    """A layout source rect (4K px) at frame f and zoom z: face centred, eyes on eye_line."""
    W, H = face.W, face.H; cw, ch = W / z, H / z
    x0 = min(max(face.x[f] - cw * cfg["a_frame"].get("face_x", 0.5), 0), W - cw)
    y0 = min(max(face.y[f] - ch * cfg["a_frame"]["eye_line"], 0), H - ch)
    return (x0, y0, cw, ch)


def pip_crop(face, cfg, f, aspect):
    """PiP source rect (4K px): head and shoulders, face centred."""
    W, H = face.W, face.H; ch = min(H, face.fw * cfg["pip"]["face_h_mult"]); cw = ch * aspect
    x0 = min(max(face.x[f] - cw / 2, 0), W - cw)
    y0 = min(max(face.y[f] + face.fw * 0.12 - ch / 2, 0), H - ch)   # eyes sit a touch above centre
    return (x0, y0, cw, ch)


# ── timeline model ───────────────────────────────────────────────────────────
class Timeline:
    def __init__(self, E, cfg, fps):
        self.E, self.cfg, self.fps = E, cfg, fps
        self.S = E["segments"]; self.N = round(E["duration"] * fps)
        self.A = E.get("annotations", [])
        # per-segment A zoom range is filled in by plan_a_zoom()

    def seg_at(self, t):
        for k, s in enumerate(self.S):
            if s["start"] <= t < s["end"]:
                return k
        return len(self.S) - 1

    def state(self, f):
        """→ dict(face_dst, face_src, radius_u, screen_a, seg, view_zoom, view_center)"""
        t = (f + 0.5) / self.fps; k = self.seg_at(t); s = self.S[k]; cfg = self.cfg
        tf = cfg["transition_frames"] / self.fps
        prev = self.S[k - 1] if k > 0 else None
        u = 1.0
        if prev and t - s["start"] < (tf if prev["layout"] != s["layout"] else cfg["corner_move_frames"] / self.fps):
            dur = tf if prev["layout"] != s["layout"] else cfg["corner_move_frames"] / self.fps
            if prev["layout"] != s["layout"] or prev.get("corner") != s.get("corner"):
                u = ease_io((t - s["start"]) / dur)
        return k, s, prev, u


def zoom_track(tl, f):
    """Screen view at frame f: (zoom, centre_x, centre_y) in screen px, from the annotations."""
    E, cfg = tl.E, tl.cfg; t = (f + 0.5) / tl.fps
    vx, vy, vw, vh = E["screen_view"]; cx0, cy0 = vx + vw / 2, vy + vh / 2
    for a in tl.A:
        z = a.get("zoom", 1.0)
        if z <= 1.0001 or not (a["start"] <= t < a["end"] + cfg["zoom"]["out_s"]):
            continue
        if t < a["start"] + cfg["zoom"]["in_s"]:
            u = ease_io((t - a["start"]) / cfg["zoom"]["in_s"])
        elif t < a["end"]:
            u = 1.0
        else:
            u = 1 - ease_io((t - a["end"]) / cfg["zoom"]["out_s"])
        tx, ty = zoom_target(E, a)
        return 1 + (z - 1) * u, cx0 + (tx - cx0) * u, cy0 + (ty - cy0) * u
    return 1.0, cx0, cy0


def zoom_target(E, a):
    """Centre the zoomed view on the bbox, clamped so the view stays inside the screen content."""
    vx, vy, vw, vh = E["screen_view"]; z = a["zoom"]; bx, by, bw, bh = a["bbox"]
    cw, ch = vw / z, vh / z
    cx = min(max(bx + bw / 2, vx + cw / 2), vx + vw - cw / 2); cy = min(max(by + bh / 2, vy + ch / 2), vy + vh - ch / 2)
    return cx, cy


def view_rect(E, z, cx, cy):
    vx, vy, vw, vh = E["screen_view"]; cw, ch = vw / z, vh / z
    return (cx - cw / 2, cy - ch / 2, cw, ch)


def screen_to_out(rect, view):
    x, y, w, h = rect; vx, vy, vw, vh = view; s = OW / vw
    return ((x - vx) * s, (y - vy) * OH / vh, w * s, h * OH / vh)


def pip_box_at(tl, f):
    """Output-space PiP rect if a PiP is fully up at frame f, else None."""
    k, s, prev, u = tl.state(f)
    if s["layout"] != "B" or u < 1:
        return None
    return pip_rect(tl.cfg, s["corner"])


# ── checks ───────────────────────────────────────────────────────────────────
def check(E, cfg):
    issues = []; S = E["segments"]; fps = float(Fraction(cfg["fps"])); ct = cam_times(E, fps)
    st = (ct - E["sync"]["screen_at_cam"]) / (1 + E["sync"].get("drift_ppm", 0) * 1e-6)
    if abs(S[0]["start"]) > 1e-6 or abs(S[-1]["end"] - E["duration"]) > 1e-3:
        issues.append("segments must span 0 → duration")
    for a, b in zip(S, S[1:]):
        if abs(a["end"] - b["start"]) > 1e-6:
            issues.append(f"gap/overlap at {a['end']:.2f}/{b['start']:.2f}")
    for s in S:
        if s["end"] - s["start"] < cfg["min_shot_s"] - 1e-6:
            issues.append(f"shot under {cfg['min_shot_s']} s: {s['start']:.2f}–{s['end']:.2f} ({s['layout']})")
        seg = st[int(round(s["start"] * fps)):int(round(s["end"] * fps))]
        if s["layout"] == "B" and (seg.min() < 0 or seg.max() >= E["screen_duration"]):
            issues.append(f"B outside the screen recording: {s['start']:.2f}–{s['end']:.2f}")
        if s["layout"] == "B" and s.get("corner") not in ("tl", "tr", "bl", "br"):
            issues.append(f"B needs corner tl|tr|bl|br at {s['start']:.2f}")
    for a in E.get("annotations", []):
        segs = [s for s in S if s["start"] <= a["start"] < s["end"]]
        tail = cfg["zoom"]["out_s"] if a.get("zoom", 1) > 1.0001 else 0
        if not segs or segs[0]["layout"] != "B" or a["end"] + tail > segs[0]["end"] + 1e-6:
            issues.append(f"annotation '{a['what']}' {a['start']:.2f}–{a['end']:.2f} must sit inside one B segment (incl. zoom-out)")
        if a.get("zoom", 1) > cfg["zoom"]["max"] + 1e-6:
            issues.append(f"annotation '{a['what']}' zoom {a['zoom']} > cap {cfg['zoom']['max']}")
        if segs and segs[0]["layout"] == "B":
            k = S.index(segs[0]); tf = cfg["transition_frames"] / Fraction(cfg["fps"]) if k else 0
            if a["start"] < segs[0]["start"] + float(tf) + 0.05:
                issues.append(f"annotation '{a['what']}' starts inside the transition")
    return issues


# ── frame sources ────────────────────────────────────────────────────────────
def _ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


def skin_lift(bgr, lift=10.0, chroma=1.22, warm=1.12, hue=(1, 18), soft=6, sat=(0.2, 0.62), lmin=(28, 42), amin=(4, 9), sigma=3.0):
    """Colour-qualified skin grade (config "cam_skin"): a soft key on hue × saturation × lightness × red (a*), no shapes,
    lightly smoothed; L* lifted (tapering toward white) and chroma raised, b* a bit more (warmer). Dark brown hair, navy,
    grey walls and the window fall outside the key."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    h = hsv[..., 0]; h = np.where(h > 150, h - 180, h); s = hsv[..., 1] / 255
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32); L = lab[..., 0] / 2.55
    m = np.minimum(_ramp(h, hue[0] - soft, hue[0]), _ramp(h, hue[1] + soft, hue[1]))
    m *= np.minimum(_ramp(s, sat[0] - 0.08, sat[0]), _ramp(s, sat[1] + 0.15, sat[1]))
    m *= _ramp(L, lmin[0], lmin[1]) * _ramp(lab[..., 1] - 128, amin[0], amin[1])
    m = cv2.GaussianBlur(m, (0, 0), sigma)
    lab[..., 0] = np.clip(lab[..., 0] + lift * m * np.clip((100 - L) / 45, 0, 1) * 2.55, 0, 255)
    lab[..., 1] = np.clip(128 + (lab[..., 1] - 128) * (1 + (chroma - 1) * m), 0, 255)
    lab[..., 2] = np.clip(128 + (lab[..., 2] - 128) * (1 + (chroma * warm - 1) * m), 0, 255)
    return cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR)


def grade_post(bgr, clarity=0.6, radius=18, side=0.07, angle=-12):
    """Frame-wide finishing (config "cam_post"; no masks): midtone clarity (large-radius local contrast on L, weighted to
    midtones, blacks/highlights untouched) and an edgeless linear light gradient across the frame (±side, brighter right)."""
    H, W = bgr.shape[:2]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB); L = lab[..., 0].astype(np.float32)
    det = L - cv2.GaussianBlur(L, (0, 0), radius)
    w = np.clip(1 - np.abs(L - 128) / 100, 0, 1) ** 1.5
    L = L + clarity * det * w
    a = np.deg2rad(angle); xx = (np.arange(W) / W - 0.5)[None, :]; yy = (np.arange(H) / H - 0.5)[:, None]
    g = 1 + side * 2 * (xx * np.cos(a) + yy * np.sin(a))
    lab[..., 0] = np.clip(L * g, 0, 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def bg_grade(bgr, dark=0.86, da=-1.8, db=-0.9, sat=(0.22, 0.34), lmin=(16, 26), warm=(1.5, 5.0), sigma=5.0, ret_mask=False):
    """(config "cam_bg") Colour-qualified background grade: keys the low-saturation neutral / blue-grey colours of the room (wall, glass,
    whiteboard, window) — warm hues (skin, hair, lips) and saturated colours (navy sweater) fall outside — then darkens
    the key and nudges it green-teal. The key is read from a lightly smoothed copy so eye whites / teeth (tiny neutrals
    inside warm skin) stay out; the grade itself is applied at full resolution."""
    def key(img):
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32); L = lab[..., 0] / 2.55; a = lab[..., 1] - 128; b = lab[..., 2] - 128
        s = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1].astype(np.float32) / 255
        warmness = np.maximum(a, 0) + np.maximum(b, 0) * 0.6                 # skin/hair/wood: red-yellow
        return _ramp(s, sat[1], sat[0]) * _ramp(L, lmin[0], lmin[1]) * _ramp(warmness, warm[1], warm[0])
    m = key(cv2.GaussianBlur(bgr, (0, 0), sigma)) * key(bgr)               # both: no edge halos, no eye whites / teeth
    m = cv2.GaussianBlur(m, (0, 0), 2.0)                                    # soften the key's texture (no hard transitions)
    if ret_mask: return m
    out = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    out[..., 0] *= 1 - (1 - dark) * m
    out[..., 1] += da * m; out[..., 2] += db * m
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


class CamReader:
    def __init__(self, path, t0, size, vf=None, skin=None, post=None, bg=None):
        self.skin = skin; self.post = post; self.bg = bg
        self.w, self.h = size
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-ss", f"{t0:.6f}", "-i", path,
                                   "-vf", f"scale={self.w}:{self.h}:flags=area" + (f",{vf}" if vf else ""), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                                  stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self.last = None

    def read(self):
        b = self.p.stdout.read(self.w * self.h * 3)
        if len(b) == self.w * self.h * 3:
            self.last = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
            if self.skin is not None: self.last = skin_lift(self.last, **self.skin)
            if self.post is not None: self.last = grade_post(self.last, **self.post)
            if self.bg is not None: self.last = bg_grade(self.last, **self.bg)
        return self.last

    def close(self):
        self.p.stdout.close(); self.p.kill()


class ScreenReader:
    """Sequential screen frames, addressed by screen time (handles its 29.97 vs the 59.94 output)."""
    def __init__(self, path, s0, fps_s, mask, blurs=None):
        self.fps_s = fps_s; self.i = math.floor(max(0, s0) * fps_s + 1e-6) - 1; self.blurs = blurs or {}
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{(self.i + 1) / fps_s:.6f}", "-i", path, "-f", "rawvideo",
                                   "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self.cur = None; self.mask = mask

    def at(self, s):
        want = math.floor(s * self.fps_s + 1e-6)
        while self.i < want:
            b = self.p.stdout.read(1280 * 720 * 3)
            if len(b) < 1280 * 720 * 3:
                break
            self.i += 1
            self.cur = blur_boxes(patch(np.frombuffer(b, np.uint8).reshape(720, 1280, 3).copy(), self.mask), self.blurs.get(self.i, ()))
        return self.cur

    def close(self):
        self.p.stdout.close(); self.p.kill()


def blur_boxes(img, boxes):
    """Privacy blur: heavy pixelate + blur, so no digit survives even at the 1.6× zoom."""
    for x, y, w, h in boxes:
        x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(img.shape[1], int(x + w)), min(img.shape[0], int(y + h))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        r = img[y0:y1, x0:x1]
        sm = cv2.resize(r, (max(1, (x1 - x0) // 12), max(1, (y1 - y0) // 12)), interpolation=cv2.INTER_AREA)
        img[y0:y1, x0:x1] = cv2.GaussianBlur(cv2.resize(sm, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR), (0, 0), 3)
    return img


def patch(img, masks):
    """Cover the recorder widget: fill with the median colour of a ring around it, feathered.
    A mask with a 5th entry "inpaint" is rebuilt from its surroundings instead (cv2 Telea; for widgets over photos)."""
    for m in masks:
        x, y, w, h = m[:4]
        x1, y1 = min(img.shape[1], x + w), min(img.shape[0], y + h)
        if len(m) > 4 and m[4] == "inpaint":
            pad = 12; X0, Y0, X1, Y1 = max(0, x - pad), max(0, y - pad), min(img.shape[1], x1 + pad), min(img.shape[0], y1 + pad)
            roi = img[Y0:Y1, X0:X1]; mk = np.zeros(roi.shape[:2], np.uint8); mk[y - Y0:y1 - Y0, x - X0:x1 - X0] = 255
            if len(m) > 5:                                         # [x1, y1]: pixels past the app viewport are never a source
                mk[:, max(0, m[5][0] - X0):] = 255; mk[max(0, m[5][1] - Y0):, :] = 255
            small = cv2.inpaint(cv2.resize(roi, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA),
                                cv2.resize(mk, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST), 4, cv2.INPAINT_TELEA)
            fill = cv2.resize(small, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_LINEAR)
            roi[mk > 0] = fill[mk > 0]
            continue
        ring = np.concatenate([img[max(0, y - 6):y, x:x1].reshape(-1, 3), img[y:y1, max(0, x - 6):x].reshape(-1, 3)])
        c = np.median(ring, axis=0) if len(ring) else np.array([255, 255, 255])
        roi = img[y:y1, x:x1].astype(np.float32)
        fx = np.minimum(np.arange(x1 - x) + 1, 6) / 6.0; fy = np.minimum(np.arange(y1 - y) + 1, 6) / 6.0
        a = np.minimum.outer(fy, fx)[..., None]                    # feather the top/left edges in
        img[y:y1, x:x1] = (roi * (1 - a) + c * a).astype(np.uint8)
    return img


# ── drawing ──────────────────────────────────────────────────────────────────
def rr_alpha(w, h, r):
    w, h = max(1, int(round(w))), max(1, int(round(h))); r = max(0.0, min(r, w / 2, h / 2))
    a = np.ones((h, w), np.float32)
    if r < 0.5:
        return a
    R = int(math.ceil(r)); yy, xx = np.mgrid[0:R, 0:R].astype(np.float32) + 0.5
    d = np.sqrt((r - xx).clip(0) ** 2 + (r - yy).clip(0) ** 2)
    c = np.clip(r - d + 0.5, 0, 1)
    a[:R, :R] = np.minimum(a[:R, :R], c); a[:R, -R:] = np.minimum(a[:R, -R:], c[:, ::-1])
    a[-R:, :R] = np.minimum(a[-R:, :R], c[::-1]); a[-R:, -R:] = np.minimum(a[-R:, -R:], c[::-1, ::-1])
    return a


def blend(dst, src, alpha, x, y):
    """Alpha-blend src (h,w,3 uint8) with alpha (h,w float 0..1) into dst at integer x,y (clipped)."""
    h, w = alpha.shape; X0, Y0 = max(0, x), max(0, y); X1, Y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    sa = alpha[Y0 - y:Y1 - y, X0 - x:X1 - x, None]
    s = src[Y0 - y:Y1 - y, X0 - x:X1 - x].astype(np.float32) if src.ndim == 3 else np.float32(src)
    d = dst[Y0:Y1, X0:X1].astype(np.float32)
    dst[Y0:Y1, X0:X1] = (d + (s - d) * sa).astype(np.uint8)


def warp_into(src, srect, drect, size):
    """Sample src rect (sx,sy,sw,sh) into a dst-rect-sized image (sub-pixel)."""
    sx, sy, sw, sh = srect; dx, dy, dw, dh = drect
    W, H = max(1, int(math.ceil(dx + dw)) - int(math.floor(dx))), max(1, int(math.ceil(dy + dh)) - int(math.floor(dy)))
    ox, oy = math.floor(dx), math.floor(dy); kx, ky = dw / sw, dh / sh
    M = np.float32([[kx, 0, (dx - ox) - sx * kx], [0, ky, (dy - oy) - sy * ky]])
    flags = cv2.INTER_AREA if kx < 1 else cv2.INTER_CUBIC
    if kx < 0.6:                                                   # big downscale (PiP): pre-shrink for anti-aliasing
        f = max(1, int(1 / kx / 1.5))
        small = cv2.resize(src, (src.shape[1] // f, src.shape[0] // f), interpolation=cv2.INTER_AREA)
        M = np.float32([[kx * f, 0, M[0, 2]], [0, ky * f, M[1, 2]]]); src = small; flags = cv2.INTER_LINEAR
    return cv2.warpAffine(src, M, (W, H), flags=flags, borderMode=cv2.BORDER_REPLICATE), ox, oy


class CaptionArt:
    def __init__(self, cfg):
        c = cfg["captions"]; self.c = c
        self.fonts = {}
        self.cache = {}

    def font(self, scale):
        sz = round(self.c["size"] * scale)
        if sz not in self.fonts:
            self.fonts[sz] = ImageFont.truetype(os.path.join(REPO, self.c["font"]), sz)
        return self.fonts[sz]

    def measure(self, page, scale):
        f = self.font(scale); sp = f.getlength(" "); padx, pady = 22 * scale, 12 * scale
        lh = round(self.c["size"] * scale * 1.32)
        widths = [sum(f.getlength(w["w"]) for w in ln) + sp * (len(ln) - 1) for ln in page["lines"]]
        return int(max(widths) + 2 * padx + 16 * scale), int(lh * len(page["lines"]) + 2 * pady)

    def render(self, page, active, scale):
        key = (id(page), active, scale)
        if key in self.cache:
            return self.cache[key]
        f = self.font(scale); sp = f.getlength(" "); padx, pady = 22 * scale, 12 * scale
        lh = round(self.c["size"] * scale * 1.32); W, H = self.measure(page, scale)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, W - 1, H - 1], radius=round(12 * scale), fill=tuple(self.c["box"]))
        n = 0; act = hexrgb(self.c["active"])
        asc = f.getmetrics()[0]
        for li, ln in enumerate(page["lines"]):
            lw = sum(f.getlength(w["w"]) for w in ln) + sp * (len(ln) - 1)
            x = (W - lw) / 2; y = pady + li * lh + (lh - self.c["size"] * scale * 1.0) / 2 - 2 * scale
            for w in ln:
                ww = f.getlength(w["w"])
                if n == active:
                    d.rounded_rectangle([x - 7 * scale, y - 3 * scale, x + ww + 7 * scale, y + self.c["size"] * scale * 1.12],
                                        radius=round(8 * scale), fill=act + (255,))
                d.text((x, y + self.c["size"] * scale * 0.92), w["w"], font=f, fill=tuple(self.c["fg"]) + (255,), anchor="ls")
                x += ww + sp; n += 1
        a = np.asarray(im)
        out = (a[..., 2::-1].copy(), a[..., 3].astype(np.float32) / 255)
        self.cache[key] = out
        return out


# ── captions: pages + placement ──────────────────────────────────────────────
def caption_pages(E, cfg, job):
    """Phrase-chunked pages (1–2 lines) in timeline seconds, from the canonical transcript."""
    c = cfg["captions"]
    W = json.load(open(os.path.join(job, "transcript", "words.json")))["clips"][0]["words"]
    corr = json.load(open(os.path.join(REPO, "presets", "caption-corrections.json"))).get("auto", {})
    corr = {k.lower(): v for k, v in corr.items()}; corr.update({k.lower(): v for k, v in E.get("caption_fixes", {}).items()})
    T = E["duration"]
    ws = []
    for w in W:
        if "start" not in w:
            continue
        mid = (w["start"] + w["end"]) / 2
        p = next((p for p in E["pieces"] if p["in"] <= mid <= p["out"]), None)
        if p is None:
            continue
        s = p["t0"] + max(w["start"], p["in"]) - p["in"]; e = p["t0"] + min(w["end"], p["out"]) - p["in"]
        txt = w.get("word", w.get("w", "")).strip()
        core = txt.strip(".,;:!?\"'")
        if core.lower() in corr:
            txt = txt.replace(core, corr[core.lower()])
        ws.append({"w": txt, "s": max(0, s), "e": min(T, e), "end": txt.rstrip("\"'").endswith((".", "?", "!"))})
    ws.sort(key=lambda x: x["s"])                                 # timeline order (pieces aren't in cam order)
    # phrase fixes: [["forty", "one", "hundred", "dollars"], "$4,100"] → one caption word spanning the phrase
    norm = lambda t: t.lower().strip(".,;:!?\"'")
    for frm, to in E.get("caption_phrase_fixes", []):
        frm = [norm(x) for x in frm]; out = []; i = 0
        while i < len(ws):
            if [norm(x["w"]) for x in ws[i:i + len(frm)]] == frm:
                last = ws[i + len(frm) - 1]; tail = last["w"][len(last["w"].rstrip(".,;:!?")):]
                out.append({**ws[i], "w": to + tail, "e": last["e"], "end": last["end"]}); i += len(frm)
            else:
                out.append(ws[i]); i += 1
        ws = out
    firsts = {id(next((x for x in ws if x["s"] >= p["t0"] - 0.05), None)) for p in E["pieces"]}
    for k, x in enumerate(ws):                                    # sentence case + standalone "i"
        x["w"] = re.sub(r"^i(?=$|'|\W)", "I", x["w"])
        if k == 0 or ws[k - 1]["end"] or id(x) in firsts:
            x["w"] = x["w"][:1].upper() + x["w"][1:]
    for x in ws:
        x["w"] = x["w"].rstrip(".,;:")
    pages, cur = [], []
    cut = sorted(p["t0"] for p in E["pieces"][1:])               # pages never straddle an edit (layout changes are fine)
    def flush():
        if cur: pages.append(list(cur)); cur.clear()
    for w in ws:
        if cur:
            text = " ".join(x["w"] for x in cur + [w])
            crosses = any(cur[0]["s"] < b <= w["s"] for b in cut)
            if (cur[-1]["end"] or w["s"] - cur[-1]["e"] > c["pause_s"] or len(text) > c["max_chars"] * c["max_lines"]
                    or w["e"] - cur[0]["s"] > c["max_page_s"] or crosses):
                flush()
        cur.append(w)
    flush()
    # orphans: a one-word page joins its neighbour (previous if it finishes that thought, else next) when the
    # gap is short, both sit in the same piece, and the result still fits two lines
    fits = lambda ws_: len(" ".join(x["w"] for x in ws_)) <= c["max_chars"] * c["max_lines"] + 4
    same = lambda a_, b_: not any(a_["s"] < t <= b_["s"] for t in cut)
    k = 0
    while k < len(pages):
        pg = pages[k]
        if len(pg) == 1:
            prv = pages[k - 1] if k else None; nxt = pages[k + 1] if k + 1 < len(pages) else None
            if prv and not prv[-1]["end"] and pg[0]["s"] - prv[-1]["e"] < 1.0 and same(prv[-1], pg[0]) and fits(prv + pg):
                prv.extend(pg); pages.pop(k); continue
            if nxt and not pg[0]["end"] and nxt[0]["s"] - pg[0]["e"] < 1.0 and same(pg[0], nxt[0]) and fits(pg + nxt):
                nxt[:0] = pg; pages.pop(k); continue
        k += 1
    out = []
    for n, pg in enumerate(pages):
        txt = " ".join(x["w"] for x in pg)
        if len(txt) <= c["max_chars"]:
            lines = [pg]
        else:                                                     # balanced 2-line split
            best = None
            for i in range(1, len(pg)):
                a = len(" ".join(x["w"] for x in pg[:i])); b = len(" ".join(x["w"] for x in pg[i:]))
                sc = max(a, b)
                if best is None or sc < best[0]:
                    best = (sc, i)
            lines = [pg[:best[1]], pg[best[1]:]]
        s0 = pg[0]["s"] - 0.05; nxt = pages[n + 1][0]["s"] - 0.05 if n + 1 < len(pages) else T
        out.append({"s": round(s0, 3), "e": round(min(nxt, pg[-1]["e"] + 0.5), 3), "lines": lines, "words": pg})
    return out


def rect_hit(a, b, pad=12):
    return not (a[0] + a[2] + pad <= b[0] or b[0] + b[2] + pad <= a[0] or a[1] + a[3] + pad <= b[1] or b[1] + b[3] + pad <= a[1])


def highlight_out_boxes(tl):
    """Annotation boxes in output px at their hold (zoomed) view: [(start, end, box, ann)]."""
    E = tl.E; out = []
    for a in tl.A:
        z = a.get("zoom", 1.0)
        cx, cy = zoom_target(E, a) if z > 1.0001 else (E["screen_view"][0] + E["screen_view"][2] / 2, E["screen_view"][1] + E["screen_view"][3] / 2)
        box = screen_to_out(a["bbox"], view_rect(E, z, cx, cy))
        out.append((a["start"], a["end"], box, a))
    return out


def place_captions(tl, pages, art):
    """Per page: (x, y, scale) or None (dropped), plus a log of every non-standard placement."""
    cfg = tl.cfg; c = cfg["captions"]; fps = tl.fps; H = highlight_out_boxes(tl); log = []
    for pg in pages:
        f0, f1 = int(pg["s"] * fps), max(int(pg["s"] * fps) + 1, int(pg["e"] * fps))
        mid = (f0 + f1) // 2
        k, s, prev, u = tl.state(mid)
        obst = []
        pips = {pip_rect(cfg, tl.S[j]["corner"]) for j in {tl.seg_at(f / fps) for f in range(f0, f1, 6)} | {tl.seg_at((f1 - 1) / fps)}
                if tl.S[j]["layout"] == "B"}
        obst += [(p, "PiP") for p in pips]
        for hs, he, box, a in H:
            if hs < pg["e"] and he + cfg["zoom"]["out_s"] > pg["s"]:
                obst.append((box, f"highlight '{a['what']}'"))
        corner = s.get("corner") if s["layout"] == "B" else None
        cands = [("bottom", "center")]
        if s["layout"] == "B" or pips:
            top_side = "right" if corner == "tl" else "left"
            cands += [("top", top_side), ("bottom", "left"), ("bottom", "right"), ("top", "right" if top_side == "left" else "left")]
        placed = None
        for scale in (1.0, 0.9, c["min_scale"]):
            w, h = art.measure(pg, scale)
            for band, side in cands:
                y = OH - c["margin_bottom"] - h if band == "bottom" else c["margin_top"]
                x = (OW - w) // 2 if side == "center" else (c["margin_side"] if side == "left" else OW - c["margin_side"] - w)
                if not any(rect_hit((x, y, w, h), o) for o, _ in obst):
                    placed = (x, y, scale, band, side); break
            if placed:
                break
        pg["place"] = placed
        if placed is None:
            log.append({"t": pg["s"], "text": " ".join(w["w"] for w in pg["words"]), "action": "dropped",
                        "why": "collides with " + ", ".join(n for _, n in obst) + " in every placement"})
        elif (placed[3], placed[4]) != ("bottom", "center") or placed[2] < 1:
            hit = [n for o, n in obst if rect_hit(((OW - art.measure(pg, 1.0)[0]) // 2, OH - c["margin_bottom"] - art.measure(pg, 1.0)[1], *art.measure(pg, 1.0)), o)]
            log.append({"t": pg["s"], "text": " ".join(w["w"] for w in pg["words"]),
                        "action": f"{placed[3]}-{placed[4]}" + (f" at {placed[2]:.0%}" if placed[2] < 1 else ""),
                        "why": "bottom-centre would cover " + (", ".join(hit) or "?")})
    return log


# ── frame compositor ─────────────────────────────────────────────────────────
class Comp:
    def __init__(self, E, cfg, job, final=False):
        self.E, self.cfg, self.job = E, cfg, job
        self.fps = float(Fraction(cfg["fps"]))
        self.tl = Timeline(E, cfg, self.fps)
        self.cam_t = cam_times(E, self.fps)
        self.face = Face(job, E, cfg, self.tl.N, self.fps)
        self.cs = (3840, 2160) if final else (1920, 1080)
        self.k = self.cs[0] / self.face.W
        self.bg = np.array(hexrgb(cfg["bg"])[::-1], np.uint8)
        self.plan_a()
        self.pages = caption_pages(E, cfg, job) if cfg["captions"].get("enabled", True) else []
        self.art = CaptionArt(cfg)
        self.cap_log = place_captions(self.tl, self.pages, self.art)
        self.hl = []
        for n, (hs, he, box, a) in enumerate(highlight_out_boxes(self.tl)):
            if a.get("highlight"):
                z = a.get("zoom", 1.0)
                start = hs + (cfg["zoom"]["in_s"] if z > 1.0001 else 0)
                self.hl.append({"n": n, "start": start, "end": he, "box": box, "a": a,
                                "file": os.path.join(job, "work", "highlights", f"hl{n:02d}.mov")})
        sh = self.sync()
        self.s_off, self.s_k = sh
        bp = os.path.join(job, "work", "analysis", "blur_track.json")
        self.blurs = {int(k): v for k, v in json.load(open(bp)).items()} if os.path.exists(bp) and E.get("screen_blurs") else {}

    def sync(self):
        s = self.E["sync"]; return s["screen_at_cam"], 1 + s.get("drift_ppm", 0) * 1e-6

    def screen_time(self, f):
        return (self.cam_t[min(f, len(self.cam_t) - 1)] - self.s_off) / self.s_k

    def plan_a(self):
        """Per A segment: zoom floor that keeps the face within center_tol, then base → base×1.05."""
        a = self.cfg["a_frame"]; W = self.face.W
        for s in self.tl.S:
            if s["layout"] != "A":
                continue
            f0, f1 = int(s["start"] * self.fps), min(self.tl.N, int(s["end"] * self.fps))
            xs = self.face.x[f0:f1]
            fx = a.get("face_x", 0.5)                               # the crop must reach fx of its width left of the face, 1−fx right
            floor = float(np.max(np.maximum(W * (fx - a["center_tol"]) / np.maximum(xs, 1),
                                            W * (1 - fx - a["center_tol"]) / np.maximum(W - xs, 1))))
            base = min(a["zoom_max"] / (1 + a["push"]), max(a["zoom_min"], floor))
            k = self.tl.S.index(s); prev = self.tl.S[k - 1] if k else None
            s["_punch"] = bool(prev and prev["layout"] == "A" and not prev.get("_punch"))   # alternate at A→A cuts
            if s["_punch"]:
                base = min(a["zoom_max"] / (1 + a["push"]), base * a.get("punch", 1.1))
            s["_z"] = (base, base * (1 + a["push"])); s["_floor"] = floor

    def a_zoom(self, s, f):
        f0, f1 = s["start"] * self.fps, s["end"] * self.fps
        u = (f - f0) / max(1, f1 - f0); z0, z1 = s["_z"]
        return z0 + (z1 - z0) * u

    def face_geom(self, f):
        """(dst_rect, src_rect in 4K px, radius, chrome alpha, screen alpha)"""
        k, s, prev, u = self.tl.state(f)
        aspect = self.cfg["pip"]["aspect"][0] / self.cfg["pip"]["aspect"][1]
        def geom(seg):
            if seg["layout"] == "A":
                z = self.a_zoom(seg, f) if "_z" in seg else 1.15
                return (0, 0, OW, OH), a_crop(self.face, self.cfg, f, z), 0.0, 0.0, 0.0
            d = pip_rect(self.cfg, seg["corner"])
            return d, pip_crop(self.face, self.cfg, f, aspect), 1.0, 1.0, 1.0
        cur = geom(s)
        if u >= 1 or prev is None:
            return cur
        p = geom(prev)
        if prev["layout"] == "A" and s["layout"] == "A":
            return cur
        return (lerp_rect(p[0], cur[0], u), lerp_rect(p[1], cur[1], u), p[2] + (cur[2] - p[2]) * u,
                p[3] + (cur[3] - p[3]) * u, p[4] + (cur[4] - p[4]) * u)

    def frame(self, f, cam, scr, hl_frames):
        cfg = self.cfg; P = cfg["pip"]
        dst, src, rad_u, chrome, scr_a = self.face_geom(f)
        out = np.empty((OH, OW, 3), np.uint8); out[:] = self.bg
        if scr_a > 0 and scr is not None:
            z, cx, cy = zoom_track(self.tl, f)
            vr = view_rect(self.E, z, cx, cy)
            img, _, _ = warp_into(scr, vr, (0, 0, OW, OH), None)
            img = img[:OH, :OW]
            if scr_a >= 1:
                out[:] = img
            else:
                out[:] = (out.astype(np.float32) * (1 - scr_a) + img.astype(np.float32) * scr_a).astype(np.uint8)
            for h in hl_frames:
                rgb, al, x, y = h
                blend(out, rgb, al, x, y)
        full = dst[2] >= OW - 0.5
        k = self.k; srect = (src[0] * k, src[1] * k, src[2] * k, src[3] * k)
        img, ox, oy = warp_into(cam, srect, dst, None)
        if full and rad_u == 0:
            out[:] = img[:OH, :OW]
        else:
            r = P["radius"] * rad_u; bw = P["border"] * chrome; h, w = img.shape[:2]
            if chrome > 0 and dst[2] < 1100:                      # soft drop shadow
                pad = P["shadow_blur"] * 3
                sh = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
                sh[pad:pad + h, pad:pad + w] = rr_alpha(w, h, r)
                sh = cv2.GaussianBlur(sh, (0, 0), P["shadow_blur"]) * P["shadow_alpha"] * chrome
                blend(out, np.zeros(3, np.float32), sh, ox - pad, oy - pad + P["shadow_dy"])
            if bw > 0.05:
                bwi = int(math.ceil(bw))
                ba = rr_alpha(w + 2 * bwi, h + 2 * bwi, r + bwi) * chrome
                blend(out, np.array(hexrgb(P["border_color"])[::-1], np.float32), ba, ox - bwi, oy - bwi)
            blend(out, img, rr_alpha(w, h, r), ox, oy)
        t = (f + 0.5) / self.fps
        for pg in self.pages:
            if pg["s"] <= t < pg["e"] and pg.get("place"):
                x, y, scale = pg["place"][:3]
                act = None
                for i, w in enumerate(pg["words"]):
                    nxt = pg["words"][i + 1]["s"] if i + 1 < len(pg["words"]) else max(w["e"], pg["e"])
                    if w["s"] <= t < nxt:
                        act = i
                rgb, al = self.art.render(pg, act, scale)
                blend(out, rgb, al, x, y)
                break
        return out


class HLReader:
    def __init__(self, h, fps):
        self.h = h; self.f0 = round(h["start"] * fps); self.n = 0
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", h["file"], "-f", "rawvideo", "-pix_fmt", "bgra", "-"],
                                  stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        x, y, w, b = h["box"]; m = 80
        self.roi = (max(0, int(x - m)), max(0, int(y - m)), min(OW, int(x + w + m)), min(OH, int(y + b + m)))

    def read(self):
        b = self.p.stdout.read(OW * OH * 4)
        if len(b) < OW * OH * 4:
            return None
        a = np.frombuffer(b, np.uint8).reshape(OH, OW, 4); x0, y0, x1, y1 = self.roi
        r = a[y0:y1, x0:x1]
        return (r[..., :3], r[..., 3].astype(np.float32) / 255, x0, y0)

    def close(self):
        self.p.stdout.close(); self.p.kill()


def render_range(C, f0, f1, out, final):
    fps = C.fps; E = C.E; job = C.job
    cam = scr = None
    starts = {p["f0"] for p in E["pieces"]}
    enc = ["-c:v", "h264_videotoolbox", "-b:v", "40M", "-profile:v", "high"] if final else ["-c:v", "h264_videotoolbox", "-b:v", "7M"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", C.cfg["fps"],
                          "-i", "-", *enc, "-fps_mode", "passthrough", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    open_hl = {}
    for f in range(f0, f1):
        if f == f0 or f in starts:                                # a cut: re-seek both sources
            if cam: cam.close()
            if scr: scr.close()
            cam = CamReader(os.path.join(job, E["cam"]), C.cam_t[f], C.cs, C.cfg.get("cam_vf"), C.cfg.get("cam_skin"), C.cfg.get("cam_post"), C.cfg.get("cam_bg"))
            s0 = C.screen_time(f)
            scr = ScreenReader(os.path.join(job, E["screen"]), max(0, s0), float(Fraction(E.get("screen_fps", "30000/1001"))), E["screen_masks"], C.blurs) \
                if s0 < E["screen_duration"] else None
        c = cam.read()
        st = C.screen_time(f)
        s = scr.at(st) if scr is not None and 0 <= st < E["screen_duration"] else None
        hlf = []
        for h in C.hl:
            hf0 = round(h["start"] * fps); hf1 = round(h["end"] * fps)
            if hf0 <= f < hf1:
                if h["n"] not in open_hl:
                    r = HLReader(h, fps)
                    for _ in range(f - hf0):
                        r.read()
                    open_hl[h["n"]] = r
                fr = open_hl[h["n"]].read()
                if fr is not None:
                    hlf.append(fr)
            elif h["n"] in open_hl and f >= hf1:
                open_hl.pop(h["n"]).close()
        p.stdin.write(C.frame(f, c, s, hlf).tobytes())
    p.stdin.close(); p.wait(); cam.close()
    if scr: scr.close()
    for r in open_hl.values(): r.close()


# ── commands ─────────────────────────────────────────────────────────────────
def cmd_render(path, final, workers, t0, t1, audio, outp):
    E, cfg, job = load(path)
    issues = check(E, cfg)
    if issues:
        sys.exit("EDL check failed:\n  " + "\n  ".join(issues))
    C = Comp(E, cfg, job, final)
    for h in C.hl:
        if (t1 is None or h["start"] < t1) and h["end"] > (t0 or 0) and not os.path.exists(h["file"]):
            sys.exit(f"highlight not rendered: {h['file']} (run: screen_cam.py highlights)")
    fps = C.fps; F0 = round((t0 or 0) * fps); F1 = round(t1 * fps) if t1 else C.tl.N
    tmp = os.path.join(job, "work", "render-final" if final else "render"); os.makedirs(tmp, exist_ok=True)
    n = max(1, workers); bounds = [F0 + (F1 - F0) * i // n for i in range(n + 1)]
    procs = []
    for i in range(n):
        part = os.path.join(tmp, f"part{i:02d}.mp4")
        procs.append(subprocess.Popen([sys.executable, __file__, "_part", path, str(bounds[i]), str(bounds[i + 1]), part] + (["--final"] if final else [])))
    bad = [i for i, pr in enumerate(procs) if pr.wait()]
    if bad:
        sys.exit(f"parts failed: {bad}")
    def frames(f):
        return int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                                   "stream=nb_read_frames", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip() or 0)
    for i in range(n):                                            # the HW encoder can drop a frame under load: verify, redo
        part = os.path.join(tmp, f"part{i:02d}.mp4"); want = bounds[i + 1] - bounds[i]
        for attempt in range(3):
            got = frames(part)
            if got == want:
                break
            print(f"part{i:02d}: {got} frames, want {want}; re-rendering (attempt {attempt + 1})")
            subprocess.run([sys.executable, __file__, "_part", path, str(bounds[i]), str(bounds[i + 1]), part] + (["--final"] if final else []), check=True)
        else:
            sys.exit(f"part{i:02d} still has the wrong frame count")
    lst = os.path.join(tmp, "parts.txt")
    open(lst, "w").write("".join(f"file 'part{i:02d}.mp4'\n" for i in range(n)))
    audio = bleeped(job, E, audio or os.path.join(job, "audio", "master_for_auphonic.wav"))
    outp = outp or os.path.join(job, "preview", "preview_v1.mp4")
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    a0 = F0 / fps
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{a0:.6f}", "-t", f"{(F1 - F0) / fps:.6f}",
                    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k" if final else "192k",
                    "-movflags", "+faststart", outp], check=True)
    with open(os.path.join(job, "work", "caption-log.json"), "w") as f:
        json.dump(C.cap_log, f, indent=1)
    print(f"→ {outp} ({(F1 - F0) / fps:.2f}s, {F1 - F0} frames)")


def bleeped(job, E, audio):
    """Censor bleeps (`bleeps`: [{"t": timeline s, "dur": s, "word": …}]) on top of any audio track: the
    word's samples are replaced by a 1 kHz tone at −16 dBFS with 5 ms ramps. Returns the path to use.
    The source file (e.g. the Auphonic master) is never modified."""
    B = E.get("bleeps") or []
    if not B:
        return audio
    from scipy.io import wavfile
    sr, a = wavfile.read(audio); x = a.astype(np.float64); full = float(np.iinfo(a.dtype).max) if a.dtype.kind == "i" else 1.0
    r = int(0.005 * sr)
    for b in B:
        i0, i1 = int(b["t"] * sr), int((b["t"] + b["dur"]) * sr); n = i1 - i0
        env = np.ones(n); env[:r] = np.linspace(0, 1, r); env[-r:] = np.linspace(1, 0, r)
        tone = np.sin(2 * np.pi * 1000 * np.arange(n) / sr) * 10 ** (-16 / 20) * full * env
        x[i0:i1] = (x[i0:i1] * (1 - env)[:, None] if x.ndim == 2 else x[i0:i1] * (1 - env)) + (tone[:, None] if x.ndim == 2 else tone)
    out = os.path.join(job, "work", "audio-bleeped.wav")
    wavfile.write(out, sr, np.clip(np.rint(x), np.iinfo(a.dtype).min, np.iinfo(a.dtype).max).astype(a.dtype) if a.dtype.kind == "i" else x.astype(a.dtype))
    print(f"bleeps: {len(B)} → {out}")
    return out


def cmd_part(path, f0, f1, out, final):
    E, cfg, job = load(path)
    C = Comp(E, cfg, job, final)
    render_range(C, int(f0), int(f1), out, final)


def cmd_highlights(path, only=None):
    E, cfg, job = load(path)
    C = Comp(E, cfg, job)
    d = os.path.join(job, "work", "highlights"); os.makedirs(d, exist_ok=True)
    H = cfg["highlight"]
    for h in C.hl:
        if only and h["n"] not in only:
            continue
        frames = max(2, round((h["end"] - h["start"]) * C.fps))
        props = {"box": [round(v, 1) for v in h["box"]], "shape": h["a"].get("highlight", "circle"), "seed": h["n"] + 1,
                 "color": H["color"], "drawS": H["draw_s"], "fadeS": H["fade_s"],
                 "width": OW, "height": OH, "fps": C.fps, "durationInFrames": frames}
        pf = os.path.join(d, f"hl{h['n']:02d}.props.json"); json.dump(props, open(pf, "w"))
        subprocess.run(["npx", "remotion", "render", "src/index.ts", "Highlight", os.path.abspath(h["file"]), f"--props={os.path.abspath(pf)}",
                        "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png", "--log=error"],
                       cwd=OVERLAY_APP, check=True)
        print(f"hl{h['n']:02d} {h['a']['what']}: {frames} frames at {h['start']:.2f}s")


def cmd_audio(path):
    """Master audio on the cut timeline: each piece from the cam track, sample-exact to the frame
    grid, joined with short equal-power crossfades over each side's real continuation (no clicks,
    no gaps, length unchanged). Raw levels, no processing: this is what goes to Auphonic."""
    E, cfg, job = load(path)
    fps = Fraction(cfg["fps"]); SR = 48000; X = cfg.get("xfade_s", 0.010)     # half-width of each join
    B = [round(p["f0"] * SR / fps) for p in E["pieces"]] + [round(sum(p["n"] for p in E["pieces"]) * SR / fps)]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(job, E["cam"]), "-map", "0:a:0", "-f", "s32le", "-ac", "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    A = np.frombuffer(raw, np.int32).reshape(-1, 2).astype(np.float64)
    out = np.zeros((B[-1], 2)); h = int(X * SR)
    for k, p in enumerate(E["pieces"]):
        n = B[k + 1] - B[k]; a0 = round(p["in"] * SR)
        lo = h if k else 0; hi = h if k < len(E["pieces"]) - 1 else 0
        seg = A[a0 - lo:a0 + n + hi].copy(); w = np.ones(len(seg))
        if lo: w[:2 * lo] = np.sin(np.linspace(0, np.pi / 2, 2 * lo))
        if hi: w[-2 * hi:] = np.cos(np.linspace(0, np.pi / 2, 2 * hi))
        out[B[k] - lo:B[k] - lo + len(seg)] += seg * w[:, None]
    o = os.path.join(job, "audio", "master_for_auphonic.wav"); os.makedirs(os.path.dirname(o), exist_ok=True)
    pcm = np.clip(np.rint(out / 256), -2 ** 23, 2 ** 23 - 1).astype(np.int32)               # → 24-bit
    b = (pcm.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3]).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s24le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", o],
                   input=b, check=True)
    N = sum(p["n"] for p in E["pieces"])
    print(f"→ {o}: {B[-1]} samples = {B[-1] / SR:.4f}s = {N} frames at {float(fps):.3f} fps, {len(E['pieces'])} pieces, "
          f"{len(E['pieces']) - 1} joins ({2 * X * 1000:.0f} ms equal-power crossfades)")


def still(C, t, extra=""):
    """One composited frame at timeline t (random access)."""
    E, job = C.E, C.job; f = round(t * C.fps)
    cam = CamReader(os.path.join(job, E["cam"]), C.cam_t[f], C.cs, C.cfg.get("cam_vf"), C.cfg.get("cam_skin"), C.cfg.get("cam_post"), C.cfg.get("cam_bg")); c = cam.read(); cam.close()
    st = C.screen_time(f); s = None
    if 0 <= st < E["screen_duration"]:
        sr = ScreenReader(os.path.join(job, E["screen"]), st, 30000 / 1001, E["screen_masks"], C.blurs); s = sr.at(st); sr.close()
    hlf = []
    for h in C.hl:
        hf0 = round(h["start"] * C.fps); hf1 = round(h["end"] * C.fps)
        if hf0 <= f < hf1:
            r = HLReader(h, C.fps)
            for _ in range(f - hf0):
                r.read()
            fr = r.read(); r.close()
            if fr is not None: hlf.append(fr)
    return C.frame(f, c, s, hlf)


def cmd_blurtrack(path):
    """Track each privacy blur: find its anchor (a field label) by template match in every screen
    frame of its range, place the blur box at the anchor's offset → work/analysis/blur_track.json."""
    E, cfg, job = load(path)
    src = os.path.join(job, E["screen"]); fs = float(Fraction(E.get("screen_fps", "30000/1001"))); out = {}
    for b in E.get("screen_blurs", []):
        if "static" in b:                                         # fixed box for a fixed time window (no tracking)
            for i in range(math.floor(b["range"][0] * fs), math.ceil(b["range"][1] * fs)):
                out.setdefault(i, []).append(b["static"])
            print(f"{b['what']}: fixed box {b['range'][0]:.1f}–{b['range'][1]:.1f}s"); continue
        ref = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{b['ref_t']}", "-i", src, "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "gray", "-"], capture_output=True).stdout
        g = np.frombuffer(ref, np.uint8).reshape(720, 1280)
        x, y, w, h = b["anchor"]; tpl = g[y:y + h, x:x + w].copy(); sx0, sx1 = b.get("search_x", [0, 1280])
        i0 = math.floor(b["range"][0] * fs)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{i0 / fs:.6f}", "-i", src, "-t", f"{b['range'][1] - b['range'][0]:.3f}",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
        i = i0; hits = 0; last = None; miss = 0
        while True:
            buf = p.stdout.read(1280 * 720)
            if len(buf) < 1280 * 720:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(720, 1280)[:, sx0:sx1]
            r = cv2.matchTemplate(fr, tpl, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r)
            if mv >= b.get("thresh", 0.75):
                last = (ml[0] + sx0, ml[1]); miss = 0
            else:
                miss += 1
                if miss > 3: last = None                          # label gone (page changed): stop blurring
            if last:
                ox, oy, bw, bh = b["box"]                         # box relative to the anchor's top-left
                out.setdefault(i, []).append([last[0] + ox, last[1] + oy, bw, bh]); hits += 1
            i += 1
        p.wait()
        print(f"{b['what']}: blurred in {hits} of {i - i0} screen frames ({b['range'][0]:.1f}–{b['range'][1]:.1f}s)")
    with open(os.path.join(job, "work", "analysis", "blur_track.json"), "w") as f:
        json.dump(out, f)


def fmt(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def cmd_stills(path):
    E, cfg, job = load(path)
    C = Comp(E, cfg, job)
    d = os.path.join(job, "preview", "stills"); os.makedirs(d, exist_ok=True)
    items = []
    for k, s in enumerate(C.tl.S):
        t = s.get("still_t", (s["start"] + s["end"]) / 2)
        items.append((t, f"S{k + 1:02d} {s['layout']}{'/' + s['corner'] if s['layout'] == 'B' else ''} @ {fmt(t)}", f"seg{k + 1:02d}"))
    for n, a in enumerate(C.tl.A):
        z = a.get("zoom", 1.0)
        t = min(a["end"] - 0.05, a["start"] + (cfg["zoom"]["in_s"] if z > 1.0001 else 0) + cfg["highlight"]["draw_s"] + 0.3)
        items.append((t, f"C{n + 1:02d} {a['what'][:38]} · zoom {z:.2f} @ {fmt(t)}", f"ann{n + 1:02d}"))
    font = ImageFont.truetype(os.path.join(REPO, "assets/fonts/Inter-Bold.otf"), 30)
    tiles = []
    for t, label, name in items:
        img = still(C, t)[..., ::-1]
        Image.fromarray(img).save(os.path.join(d, f"{name}.jpg"), quality=88)
        im = Image.fromarray(img).resize((960, 540), Image.LANCZOS)
        tile = Image.new("RGB", (960, 590), (20, 20, 24)); tile.paste(im, (0, 50))
        ImageDraw.Draw(tile).text((14, 10), label, font=font, fill=(255, 255, 255)); tiles.append(tile)
        print(label)
    cols = 3; per = 24
    for sheet_i in range(0, len(tiles), per):
        chunk = tiles[sheet_i:sheet_i + per]; rows = -(-len(chunk) // cols)
        sheet = Image.new("RGB", (cols * 960 + (cols + 1) * 10, rows * 590 + (rows + 1) * 10), (8, 8, 10))
        for i, tl_ in enumerate(chunk):
            sheet.paste(tl_, (10 + (i % cols) * 970, 10 + (i // cols) * 600))
        out = os.path.join(job, "preview", f"contact_sheet_{sheet_i // per + 1}.jpg"); sheet.save(out, quality=85)
        print("→", out)


def cmd_report(path):
    E, cfg, job = load(path)
    C = Comp(E, cfg, job)
    L = ["# Xtimates — Landon dashboard walkthrough · EDL report (preview v1)", ""]
    L += E.get("report_intro", [])
    L += ["", "## Edit decision list", "",
          "| # | start | end | layout | PiP | annotation (what · bbox in screen px · zoom) | caption position | reason |",
          "|---|---|---|---|---|---|---|---|"]
    caps = {}
    for pg in C.pages:
        k = C.tl.seg_at(pg["s"] + 0.01)
        pl = pg.get("place"); key = "dropped" if not pl else f"{pl[3]}-{pl[4]}" + (f" {pl[2]:.0%}" if pl[2] < 1 else "")
        caps.setdefault(k, {}).setdefault(key, 0); caps[k][key] += 1
    for k, s in enumerate(C.tl.S):
        anns = [a for a in C.tl.A if s["start"] <= a["start"] < s["end"]]
        at = "<br>".join(f"C: {fmt(a['start'])} {a['what']} · [{', '.join(str(round(v)) for v in a['bbox'])}] · "
                         f"{'zoom ' + format(a.get('zoom', 1), '.2f') if a.get('zoom', 1) > 1 else 'no zoom'}"
                         f"{' + ' + a['highlight'] if a.get('highlight') else ''}" for a in anns) or "—"
        cp = ", ".join(f"{v}× {k2}" for k2, v in sorted(caps.get(k, {}).items(), key=lambda x: -x[1])) or "—"
        extra = f" (A zoom {s['_z'][0]:.2f}→{s['_z'][1]:.2f})" if "_z" in s else ""
        L.append(f"| {k + 1} | {fmt(s['start'])} | {fmt(s['end'])} | {s['layout']}{'+C' if anns else ''} | {s.get('corner', '—') if s['layout'] == 'B' else '—'} "
                 f"| {at} | {cp} | {s.get('reason', '')}{extra} |")
    L += ["", "## Caption placements off the default (bottom-centre) and drops", ""]
    if C.cap_log:
        L += ["| time | caption | placed | why |", "|---|---|---|---|"]
        L += [f"| {fmt(c['t'])} | {c['text']} | {c['action']} | {c['why']} |" for c in C.cap_log]
    else:
        L.append("None: every caption sits bottom-centre. The collision check ran on all pages against the PiP and every highlight/zoom target; no target reaches the bottom caption band, so nothing had to move, shrink or drop.")
    L += ["", "## Flags, skips and uncertainties", ""] + E.get("flags", [])
    out = os.path.join(job, "preview", "edl_report.md"); open(out, "w").write("\n".join(L) + "\n"); print("→", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd"); ap.add_argument("edl"); ap.add_argument("rest", nargs="*")
    ap.add_argument("--final", action="store_true"); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--t0", type=float); ap.add_argument("--t1", type=float); ap.add_argument("--audio"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "check":
        E, cfg, _ = load(a.edl); i = check(E, cfg); print("\n".join(i) if i else "OK")
    elif a.cmd == "render":
        cmd_render(a.edl, a.final, a.workers, a.t0, a.t1, a.audio, a.out)
    elif a.cmd == "_part":
        cmd_part(a.edl, *a.rest[:3], a.final)
    elif a.cmd == "highlights":
        cmd_highlights(a.edl, [int(x) for x in a.rest] or None)
    elif a.cmd == "blurtrack":
        cmd_blurtrack(a.edl)
    elif a.cmd == "audio":
        cmd_audio(a.edl)
    elif a.cmd == "stills":
        cmd_stills(a.edl)
    elif a.cmd == "report":
        cmd_report(a.edl)
    else:
        sys.exit(__doc__)
