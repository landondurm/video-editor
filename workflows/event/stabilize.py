"""
event/stabilize.py — two-pass stabilizer + per-shot grade for EVENT-mode shots (this ffmpeg build has
no vidstab, and deshake is too crude, so it's OpenCV).

render(src, t_in, frames, out, fps, cube=None, smooth_s=0.5, max_zoom=1.25):
  pass 1  decode the shot window (+0.5 s context each side when the clip has it) at 2560×1440,
          track the camera on a 640×360 grey copy: sparse LK flow → RANSAC partial affine per frame
          → cumulative path (x, y, angle).
  pass 2  smooth the path with a Gaussian (σ = smooth_s: keeps the natural handheld drift, removes
          the jitter; not locked-off), correction = smooth − raw, then ONE fixed zoom for the whole
          shot = the smallest that hides every corrected edge (+1 %). The 2560 decode gives 1.33×
          headroom over 1080p, so zooms up to 1.25 never upscale. Each frame is warped straight to
          1920×1080 and piped to ffmpeg, which applies the shot's grade .cube and encodes ProRes LT.
ramp=(z0, z1): an eased (smoothstep) slow push-in / pull-out multiplied onto the fixed zoom over the shot
(both ≥ 1, so stabilization coverage is never lost); used only on static shots.
punch=(cx, cy, z): a native-resolution punch-in on a 4K source: the region around (cx, cy) in SOURCE px, z× tighter
than the full frame, is decoded at native resolution with a 12 % margin, so translation stabilization moves the
crop window inside real pixels (z = 2 on 3840×2160 is exactly 1920×1080: no upscale). Shake reads z× larger in a
punch, so it is measured and corrected in the region's own pixels.
Returns {"zoom", "jitter_in", "jitter_out", "too_shaky"}: jitter = RMS of the high-frequency camera path
in 1080p px before/after; too_shaky = the zoom needed exceeds max_zoom (the caller swaps the shot).
"""
import subprocess

import cv2, numpy as np

DW, DH = 2560, 1440          # decode size (1.33× over 1080p)
AW, AH = 640, 360            # analysis size


def _gauss(x, sigma):
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    return np.convolve(np.pad(x, r, mode="edge"), k, mode="same")[r:-r]


def decode(src, ss, n, region=None):
    """region=(x, y, w, h) in source px: native crop instead of the 2560 downscale."""
    hw = ["-hwaccel", "videotoolbox"] if src.upper().endswith(".MP4") else []
    dw, dh = (region[2], region[3]) if region else (DW, DH)
    geo = (f"crop={region[2]}:{region[3]}:{region[0]}:{region[1]}" if region else f"scale={DW}:{DH}:flags=lanczos")
    p = subprocess.Popen(["ffmpeg", "-v", "error", *hw, "-ss", f"{ss:.6f}", "-i", src, "-frames:v", str(n),
                          "-vf", f"{geo},scale=in_color_matrix=bt709:in_range=tv,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    fs = []
    sz = dw * dh * 3
    while True:
        b = p.stdout.read(sz)
        if len(b) < sz:
            break
        fs.append(np.frombuffer(b, np.uint8).reshape(dh, dw, 3))
    p.wait()
    return fs


def track(fs):
    prev = None; path = [(0.0, 0.0, 0.0)]
    s = fs[0].shape[1] / AW
    for f in fs:
        g = cv2.cvtColor(cv2.resize(f, (AW, AH), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        if prev is not None:
            dx = dy = da = 0.0
            p0 = cv2.goodFeaturesToTrack(prev, 400, 0.01, 8, blockSize=7)
            if p0 is not None and len(p0) >= 12:
                p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=3)
                ok = st.ravel() == 1
                if ok.sum() >= 12:
                    M, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=1.5)
                    if M is not None:
                        dx, dy, da = M[0, 2] * s, M[1, 2] * s, float(np.arctan2(M[1, 0], M[0, 0]))
            x, y, a = path[-1]
            path.append((x + dx, y + dy, a + da))
        prev = g
    return np.array(path[1:] if len(path) > len(fs) else path)


def render(src, t_in, frames, out, fps, cube=None, smooth_s=0.5, max_zoom=1.25, clip_dur=None, ramp=None,
           strength=1.0, rotate=False, punch=None):
    """strength: fraction of the high-frequency shake removed (v8: 0.5–0.8 keeps natural handheld, 1.0 = glide).
    rotate=False: translation-only (no roll correction). strength 0 = no stabilization (grade + ramp only)."""
    ctx = 0.5
    pre = min(ctx, max(t_in - 0.05, 0))
    post = ctx if clip_dur is None else max(0.0, min(ctx, clip_dur - (t_in + frames / fps) - 0.05))
    n_total = int(round((pre + post) * fps)) + frames
    region, margin = None, 1.0
    if punch:
        margin = 1.12
        w = int(round(3840 / punch[2] * margin / 2)) * 2; h = int(round(w * 9 / 16 / 2)) * 2
        x = int(min(max(punch[0] - w / 2, 0), 3840 - w)); y = int(min(max(punch[1] - h / 2, 0), 2160 - h))
        region = (x, y, w, h)
    fs = decode(src, max(t_in - pre - 0.25 / fps, 0), n_total, region)
    if not fs:
        raise RuntimeError(f"no frames decoded from {src} @ {t_in}")
    while len(fs) < n_total:
        fs.append(fs[-1])
    dh, dw = fs[0].shape[:2]
    path = track(fs)
    sig = smooth_s * fps
    sm = np.stack([_gauss(path[:, i], sig) for i in range(3)], 1)
    corr = (sm - path) * strength
    if not rotate:
        corr[:, 2] = 0.0
    i0 = int(round(pre * fps)); sl = slice(i0, i0 + frames)
    c = corr[sl]
    s = dw / margin / 1920.0                            # decode px per output px
    jitter_in = float(np.sqrt(np.mean((path[sl, :2] - sm[sl, :2]) ** 2)) / s)
    # zoom so every corrected frame covers the output (translation + rotation), in decode px
    need = 1.0
    for cx, cy, ca in c:
        hw_, hh_ = dw / 2 / margin, dh / 2 / margin
        ex = (abs(cx) + abs(np.sin(ca)) * hh_) / hw_
        ey = (abs(cy) + abs(np.sin(ca)) * hw_) / hh_
        need = max(need, 1 + max(ex, ey))
    zoom = need * 1.01 if strength > 0 else 1.0
    if punch:
        too_punch = zoom > margin
        zoom = max(zoom, 1.0)
    too = zoom > max_zoom
    zoom = min(zoom, max_zoom)
    vf = []
    if cube:
        esc = cube.replace(":", "\\:").replace("'", "\\'")
        vf.append(f"lut3d=file='{esc}':interp=tetrahedral")
    vf.append("scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le,"
              "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080",
                            "-r", "60000/1001", "-i", "-", "-vf", ",".join(vf), "-c:v", "prores_ks", "-profile:v", "1",
                            "-vendor", "apl0", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-color_range", "tv", out], stdin=subprocess.PIPE)
    k0 = (1920.0 * margin / dw) * zoom                  # decode px → output px
    for i in range(frames):
        cx, cy, ca = c[i]
        if ramp:
            u = i / max(frames - 1, 1); u = u * u * (3 - 2 * u)          # smoothstep ease in/out
            k = k0 * (ramp[0] + (ramp[1] - ramp[0]) * u)
        else:
            k = k0
        # output = k * R(ca) * (p - centre + corr) + out_centre
        R = np.array([[np.cos(ca), -np.sin(ca)], [np.sin(ca), np.cos(ca)]]) * k
        t = R @ np.array([cx - dw / 2, cy - dh / 2]) + np.array([960.0, 540.0])
        M = np.hstack([R, t[:, None]])
        o = cv2.warpAffine(fs[i0 + i], M, (1920, 1080), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        enc.stdin.write(o.tobytes())
    enc.stdin.close(); enc.wait()
    if enc.returncode:
        raise RuntimeError(f"encode failed for {out}")
    # residual jitter after stabilization (path smoothed → residual is what the fixed zoom can't hide)
    jitter_out = jitter_in * (1 - strength)
    return {"zoom": round(zoom, 3), "need": round(need, 3), "jitter_in": round(jitter_in, 2), "strength": strength,
            "jitter_out": round(abs(jitter_out), 2), "too_shaky": bool(too or (punch and too_punch)),
            "punch": list(punch) if punch else None, "region": list(region) if region else None}
