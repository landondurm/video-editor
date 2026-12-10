"""
event/grade.py — shot-to-shot colour MATCH + one shared LOOK, baked per shot into a 33³ .cube that
ffmpeg's lut3d applies to the full-range R'G'B' frames coming out of the stabilizer.

Two layers, in order:
  1. match: bring the shot to the hero reference.
     - white balance: per-channel gains that move the shot's NEUTRAL pixels (low-chroma, mid-luma) to
       the hero's neutral, at 70 % strength, gains clamped to ±12 % (event rooms have warm walls; a full
       grey-world would fight them and cool the skin).
     - tone: luma remapped through the shot's p2/p50/p85/p98 → the hero's (monotone piecewise-linear,
       90 % strength), applied as a ratio on R'G'B' so hue/saturation hold. The p85 anchor is what pulls
       the window-lit walls down (v3 review: p98 alone left them untouched) and lifts the dim shots.
  2. look (identical for every shot): a touch warm (R ×1.015, B ×0.975), gentle S-curve around
     mid-grey (12 %), soft highlight shoulder above 0.88 (whites stay white, never clip), black floor
     lifted to 0.012 (no crushed blacks), saturation ×1.0 (v4 review: ×1.03 + warmer read orange on skin). No teal/orange split.
Event mode only.
"""
import numpy as np

Y = np.array([0.2126, 0.7152, 0.0722])
LOOK = {"warm_r": 1.015, "warm_b": 0.975, "s_curve": 0.12, "shoulder": 0.88, "floor": 0.012, "sat": 1.0}


def stats(frames):
    """frames: list of HxWx3 float32 R'G'B' in [0,1] (downscaled). → dict of tone + neutral stats."""
    x = np.concatenate([f.reshape(-1, 3) for f in frames])
    y = x @ Y
    mx, mn = x.max(1), x.min(1)
    chroma = (mx - mn) / np.maximum(mx, 1e-4)
    neu = (chroma < 0.12) & (y > 0.25) & (y < 0.85)
    if neu.sum() < 500:
        neu = (chroma < 0.2) & (y > 0.2) & (y < 0.9)
    n = x[neu].mean(0) if neu.sum() >= 200 else np.array([y.mean()] * 3)
    mid = (y > 0.2) & (y < 0.8)
    return {"p2": float(np.percentile(y, 2)), "p50": float(np.percentile(y, 50)), "p85": float(np.percentile(y, 85)),
            "p98": float(np.percentile(y, 98)), "p25": float(np.percentile(y, 25)), "p75": float(np.percentile(y, 75)),
            "sat": float(chroma[mid].mean()) if mid.any() else 0.0,
            "neutral": [float(v) for v in n], "neutral_n": int(neu.sum())}


# ---------- GROUP mode (v7, 2026-12-05): cut.json finish.mode = "group" ----------
# Every shot is graded from the ORIGINAL footage by its LIGHTING GROUP's single match to one hero shot (natural skin,
# no blown windows), plus a gentle per-shot exposure nudge toward its group, plus a very light shared look.
#   match (per group, from the group's pooled stats over all its shots):
#     WB      neutral gains group → hero, 85 %, clamped ±15 %
#     tone    luma through p2 (black point) / p50 (exposure) → hero's (80 %), top anchored at 1.0 → blown windows stay
#             white; p25/p75/p85/p98 NOT matched (they follow the hero's clothing / the windows, not the light)
#     sat     mid-tone saturation ratio group → hero, 80 %, clamped 0.8–1.2
#   per shot: luma gain moving the shot's p50 60 % of the way to its group's p50 (±0.35 stop)
LIGHT_LOOK = {"warm_r": 1.0, "warm_b": 1.0, "s_curve": 0.04, "shoulder": 0.93, "floor": 0.008, "sat": 1.0}


def group_transform(rgb, g, ref, shot=None, look=LIGHT_LOOK):
    out = rgb.copy()
    gn = np.array(ref["neutral"]) / np.maximum(np.array(g["neutral"]), 1e-4)
    gn = gn / (gn @ Y)
    out = out * np.clip(1 + 0.85 * (gn - 1), 0.85, 1.15)
    if shot is not None:
        e = np.clip((g["p50"] / max(shot["p50"], 1e-3)) ** 0.6, 2 ** -0.35, 2 ** 0.35)
        out = out * e
    keys = ["p2", "p50"]          # black point + mid exposure only: the hero's CONTENT (dark clothes) must not set contrast
    xs = np.array([0.0] + [g[k] for k in keys] + [1.0]); ys = np.array([0.0] + [ref[k] for k in keys] + [1.0])
    for i in range(1, len(keys) + 1):
        ys[i] = np.clip(ys[i], xs[i] * 0.6, min(xs[i] * 1.6, 0.97))
    xs = np.maximum.accumulate(xs + np.arange(len(xs)) * 1e-4); ys = np.maximum.accumulate(ys)
    ys = xs + 0.8 * (ys - xs)
    y = np.clip(out @ Y, 1e-5, None)
    out = out * (np.interp(y, xs, ys) / y)[..., None]
    sr = float(np.clip(1 + 0.8 * (ref["sat"] / max(g["sat"], 1e-3) - 1), 0.8, 1.2))
    yy = (out @ Y)[..., None]
    out = yy + sr * (out - yy)
    # very light look
    out = out * np.array([look["warm_r"], 1.0, look["warm_b"]])
    y = np.clip(out @ Y, 1e-5, None)
    ys2 = y + look["s_curve"] * (y - 0.5) * (1 - np.abs(2 * y - 1)) * 2
    sh = look["shoulder"]
    ys2 = np.where(ys2 > sh, sh + (1 - sh) * np.tanh((ys2 - sh) / (1 - sh)), ys2)
    ys2 = look["floor"] + (1 - look["floor"]) * np.clip(ys2, 0, None)
    out = out * (ys2 / y)[..., None]
    return np.clip(out, 0, 1)


def write_cube_group(path, g, ref, shot=None, n=33, trim=None):
    gg = np.linspace(0, 1, n)
    b, g2, r = np.meshgrid(gg, gg, gg, indexing="ij")
    rgb = np.stack([r, g2, b], -1).reshape(-1, 3)
    o = group_transform(rgb, g, ref, shot)
    for t in (trim if isinstance(trim, list) else [trim]):   # optional group trim, then shot trim (tone_trim keys)
        if t:
            o = tone_trim(o, t)
    with open(path, "w") as f:
        f.write(f"LUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n")
        f.writelines(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n" for v in o)
    return path


def _tone_curve(src, ref, strength=0.9):
    keys = ["p2", "p50", "p85", "p98"]
    xs = np.array([0.0] + [src[k] for k in keys] + [1.0])
    ys = np.array([0.0] + [ref[k] for k in keys] + [1.0])
    # keep it monotone + sane: never move a percentile more than ~1 stop-ish
    for i in range(1, len(keys) + 1):
        ys[i] = np.clip(ys[i], xs[i] * 0.6, min(xs[i] * 1.6, 0.97))
    ys = np.maximum.accumulate(ys); xs = np.maximum.accumulate(xs + np.arange(len(xs)) * 1e-4)
    ys = xs + strength * (ys - xs)
    return xs, ys


def transform(rgb, src, ref, look=LOOK, trim=None):
    """rgb: (...,3) float R'G'B' → graded R'G'B'. trim = {"gain": g, "wb": [r, g, b]} post-look outlier fix
    from colorcheck.py (measured on the render against the reference)."""
    out = rgb.copy()
    if src is not None and ref is not None:
        g = np.array(ref["neutral"]) / np.maximum(np.array(src["neutral"]), 1e-4)
        g = g / (g @ Y)                                  # WB only, no exposure change here
        g = np.clip(1 + 0.7 * (g - 1), 0.88, 1.12)
        out = out * g
        xs, ys = _tone_curve(src, ref)
        y = np.clip(out @ Y, 1e-5, None)
        yn = np.interp(y, xs, ys)
        out = out * (yn / y)[..., None]
    # look
    out = out * np.array([look["warm_r"], 1.0, look["warm_b"]])
    y = np.clip(out @ Y, 1e-5, None)
    s = look["s_curve"]
    ys = y + s * (y - 0.5) * (1 - np.abs(2 * y - 1)) * 2 * (y > 0)        # gentle S around mid grey
    sh = look["shoulder"]
    ys = np.where(ys > sh, sh + (1 - sh) * np.tanh((ys - sh) / (1 - sh)), ys)
    ys = look["floor"] + (1 - look["floor"]) * np.clip(ys, 0, None)
    out = out * (ys / y)[..., None]
    yy = (out @ Y)[..., None]
    out = yy + look["sat"] * (out - yy)
    if trim:
        out = out * trim.get("gain", 1.0) * np.array(trim.get("wb", [1.0, 1.0, 1.0]))
        if trim.get("skin_rot"):
            # secondary: rotate ONLY skin-coloured chroma (YCbCr hue 115° ± 35°, soft cosine window, weighted up
            # with chroma so greys are untouched) by skin_rot degrees; luma is kept
            yy = out @ Y
            cb, cr = (out[..., 2] - yy) / 1.8556, (out[..., 0] - yy) / 1.5748
            ang = np.degrees(np.arctan2(cr, cb)); chroma = np.hypot(cb, cr)
            w = np.clip(np.cos(np.radians(np.clip((ang - 115) / 35, -1, 1) * 90)), 0, 1) * np.clip(chroma / 0.04, 0, 1)
            th = np.radians(trim["skin_rot"]) * w
            cb2, cr2 = cb * np.cos(th) - cr * np.sin(th), cb * np.sin(th) + cr * np.cos(th)
            r = yy + 1.5748 * cr2; b = yy + 1.8556 * cb2
            g = (yy - 0.2126 * r - 0.0722 * b) / 0.7152
            out = np.stack([r, g, b], -1)
        out = tone_trim(np.clip(out, 0, 1), trim)
    return np.clip(out, 0, 1)


def tone_trim(out, trim):
    """Optional per-shot TONE trims (tone_match.py, v6 2026-12-05), applied last so they can be fitted directly on
    rendered pixels. All keys optional; absent = identity, so older jobs/trims render unchanged.
      black  b: pull the black point (out - b)/(1 - b): lifts veiling glare / haze from blown windows
      mid    g: luma gamma (>1 darkens mids)
      sat    s: saturation around luma
      warm   w: ln(R/B) shift (R × e^(w/2), B × e^(-w/2))"""
    b, g, s, w = trim.get("black", 0.0), trim.get("mid", 1.0), trim.get("sat", 1.0), trim.get("warm", 0.0)
    if not (b or g != 1.0 or s != 1.0 or w):
        return out
    if b:
        out = np.clip((out - b) / (1 - b), 0, 1)
    if g != 1.0:
        y = np.clip(out @ Y, 1e-5, None)
        out = out * ((y ** g) / y)[..., None]
    if w:
        out = out * np.array([np.exp(w / 2), 1.0, np.exp(-w / 2)])
    if s != 1.0:
        yy = (out @ Y)[..., None]
        out = yy + s * (out - yy)
    return np.clip(out, 0, 1)


def write_cube(path, src, ref, n=33, trim=None):
    g = np.linspace(0, 1, n)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")      # .cube order: R fastest
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    o = transform(rgb, src, ref, trim=trim)
    with open(path, "w") as f:
        f.write(f"LUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n")
        f.writelines(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n" for v in o)
    return path
