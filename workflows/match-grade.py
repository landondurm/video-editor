# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mediapipe==0.10.14", "opencv-python-headless", "numpy", "scipy", "pillow"]
# ///
"""
match-grade.py — make one clip look like another from the SAME shoot: fit a smooth colour transform
on shared objects across the whole frame (skin, clothes, wall, furniture, neutrals), bake it into a
3D LUT, and measure the result with ΔE2000 per region. Judge the result by a flicker test, never by
a few patch averages.

  uv run workflows/match-grade.py regions <match.json>     → v2/match/regions-<clip>.jpg overlays (check them!)
  uv run workflows/match-grade.py fit     <match.json>     → v2/match/<name>.cube + fit report
  uv run workflows/match-grade.py report  <match.json>     → ΔE / L* / chroma / warmth table (before, old, new)

match.json (one per job being matched):
  {"name": "5641-to-5648",
   "ref":  {"pieces": "projects/<ref job>/v2/pieces.json", "times": [5 source times]},   # graded by ITS render block
   "src":  {"pieces": "projects/<this job>/v2/pieces.json", "times": [5 source times]},  # conform, UNgraded
   "regions": {"<name>": {"weight": w, "ref": box|"face"|rel, "src": box|"face"|rel}, ...},
   "old": {...render-block grade keys of the grade being replaced, for the report}}
  box = [x0, x1, y0, y1] in 1920×1080 frame coordinates of the full SOURCE frame (static, locked-off
  camera); "skin" = face-mesh mask (face oval minus eyes, brows, mouth and everything below the nose
  tip, i.e. the beard); rel = {"rel": [dx0, dx1, dy0, dy1]} in face widths from the face centre
  (clothes, which move with him).

Fit: colours in OKLab. Every region in every frame pair is split into 5 lightness quantile bins;
bin k of the source is paired with bin k of the reference (so the fit sees the tone curve, not just
means). Model: OKLab → OKLab, full quadratic (10 terms/channel) as a correction to identity, weighted
ridge regression (λ pulls toward identity, which keeps the LUT smooth outside the sampled colours).
Baked into a 33³ .cube over the conform's full-range R'G'B' (what ffmpeg's lut3d sees), clipped
to [0, 1]; checked for monotonic grey ramp and hue flips before it's written.
"""
import json, os, subprocess, sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "workflows"))
import importlib.util
_s = importlib.util.spec_from_file_location("prerender", os.path.join(REPO, "workflows", "prerender.py"))
pr = importlib.util.module_from_spec(_s); _s.loader.exec_module(pr)

# ── colour maths (BT.709 / BT.1886 display, D65) ─────────────────────────────
M709 = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
def lin(v): return np.clip(v, 0, 1) ** 2.4
def unlin(v): return np.clip(v, 0, 1) ** (1 / 2.4)
def rgb_to_oklab(rgb):
    l = lin(rgb)
    lms = l @ np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                        [0.0883024619, 0.2817188376, 0.6299787005]]).T
    lms = np.cbrt(lms)
    return lms @ np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                           [0.0259040371, 0.7827717662, -0.8086757660]]).T
def oklab_to_rgb(lab):
    lms = lab @ np.array([[1, 0.3963377774, 0.2158037573], [1, -0.1055613458, -0.0638541728], [1, -0.0894841775, -1.2914855480]]).T
    lms = lms ** 3
    l = lms @ np.array([[4.0767416621, -3.3077115913, 0.2309699292], [-1.2684380046, 2.6097574011, -0.3413193965],
                        [-0.0041960863, -0.7034186147, 1.7076147010]]).T
    return unlin(l)
def rgb_to_lab(rgb):
    xyz = lin(rgb) @ M709.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def de2000(a, b):
    L1, a1, b1 = a; L2, a2, b2 = b
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dhp = h2p - h1p
    if C1p * C2p == 0: dhp = 0
    elif dhp > 180: dhp -= 360
    elif dhp < -180: dhp += 360
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hbp = (h1p + h2p) / 2 if abs(h1p - h2p) <= 180 else (h1p + h2p + 360) / 2
    if C1p * C2p == 0: hbp = h1p + h2p
    T = 1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp)) + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63))
    dth = 30 * np.exp(-((hbp - 275) / 25) ** 2); Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2); Sc = 1 + 0.045 * Cbp; Sh = 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return float(np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh)))


# ── frames ────────────────────────────────────────────────────────────────────
def full_frame_rgb(pieces, t, graded, override=None):
    """Full SOURCE frame (no crop), 1920×1080 float R'G'B' 0–1 (full range), from the job's conform,
    graded by its render block (or not); override = render-block keys to use instead (incl. source_lut)."""
    spec, cfg, job = pr.load(pieces)
    if override is not None:
        cfg = {**cfg, **override}
    if not graded:                                       # the bare conform: no LUT, mask or grade at all
        cfg = {**cfg, **pr.NEUTRAL_GRADE, "source_lut": None}
    src = pr.src_path(job, cfg, spec["pieces"][0]["clip"]); info = pr.probe(src)
    buf = next(pr.decode_frames(src, t, 1, info, cfg))
    ug = cfg
    yuv = pr.render_frame(buf, info, 0.0, 0.0, float(info["w"]), {**ug, "out_w": 1920, "out_h": 1080})
    a = np.frombuffer(yuv, np.uint16).astype(np.float32); W, H = 1920, 1080
    Y = a[:W * H].reshape(H, W); U = cv2.resize(a[W * H:W * H + W * H // 4].reshape(H // 2, W // 2), (W, H))
    V = cv2.resize(a[W * H + W * H // 4:].reshape(H // 2, W // 2), (W, H))
    y = (Y - 64) / 876; u = (U - 512) / 896; v = (V - 512) / 896
    return np.clip(np.dstack([y + 1.5748 * v, y - 0.1873 * u - 0.4681 * v, y + 1.8556 * u]), 0, 1)


_fm = None
def face_info(rgb):
    """(face centre x, y, face width) in px, and a skin mask (forehead, cheeks, nose; no eyes,
    brows, mouth or beard) from MediaPipe Face Mesh."""
    global _fm
    import mediapipe as mp
    if _fm is None:
        _fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)
    img = (rgb * 255).astype(np.uint8); H, W = img.shape[:2]
    r = _fm.process(img)
    L = np.array([(p.x * W, p.y * H) for p in r.multi_face_landmarks[0].landmark])
    FM = mp.solutions.face_mesh
    def poly(conns):
        idx = list({i for c in conns for i in c}); pts = L[idx]
        return cv2.convexHull(pts.astype(np.float32)).astype(np.int32)
    m = np.zeros((H, W), np.uint8)
    cv2.fillConvexPoly(m, poly(FM.FACEMESH_FACE_OVAL), 1)
    for c, k in ((FM.FACEMESH_LEFT_EYE, 1.7), (FM.FACEMESH_RIGHT_EYE, 1.7), (FM.FACEMESH_LEFT_EYEBROW, 1.25),
                 (FM.FACEMESH_RIGHT_EYEBROW, 1.25), (FM.FACEMESH_LIPS, 1.4)):
        h = poly(c); cen = h.mean(0); h = ((h - cen) * k + cen).astype(np.int32)      # margins around eyes/brows/mouth
        cv2.fillConvexPoly(m, h, 0)
    nose_tip_y = int(L[1][1]); m[nose_tip_y:, :] = 0                               # beard + mouth area
    top = int(L[10][1]); m[:top + int(0.08 * (L[152][1] - L[10][1])), :] = 0           # hairline margin
    ox = L[list({i for c in FM.FACEMESH_FACE_OVAL for i in c})]
    cx, cy = L[1][0], (L[10][1] + L[152][1]) / 2; fw = ox[:, 0].max() - ox[:, 0].min()
    return (cx, cy, fw), m.astype(bool)


def region_masks(rgb, regions, side):
    H, W = rgb.shape[:2]; (cx, cy, fw), skin = face_info(rgb); out = {}
    for name, r in regions.items():
        d = r[side]
        if d == "skin":
            m = skin
        else:
            if isinstance(d, dict):
                x0, x1, y0, y1 = cx + d["rel"][0] * fw, cx + d["rel"][1] * fw, cy + d["rel"][2] * fw, cy + d["rel"][3] * fw
            else:
                x0, x1, y0, y1 = d
            m = np.zeros((H, W), bool); m[int(max(0, y0)):int(min(H, y1)), int(max(0, x0)):int(min(W, x1))] = True
            m &= ~skin
            if r.get("neutral_only"):                       # clothes: drop hands/skin crossing the box
                lab = rgb_to_oklab(rgb[m]); keep = np.hypot(lab[:, 1], lab[:, 2]) < 0.035
                mm = np.zeros_like(m); mm[m] = keep; m = mm
        out[name] = m
    return out


def load_cfg(path):
    C = json.load(open(path)); job = os.path.dirname(os.path.dirname(os.path.abspath(C["src"]["pieces"])))
    wd = os.path.join(job, "v2", "match"); os.makedirs(wd, exist_ok=True)
    return C, wd


def cmd_regions(path):
    from PIL import Image, ImageDraw
    C, wd = load_cfg(path)
    cols = [(255, 60, 60), (60, 255, 60), (60, 160, 255), (255, 220, 0), (255, 0, 255), (0, 255, 255), (255, 140, 0), (180, 120, 255)]
    for side in ("ref", "src"):
        tiles = []
        for t in C[side]["times"]:
            rgb = full_frame_rgb(C[side]["pieces"], t, graded=(side == "ref"))
            M = region_masks(rgb, C["regions"], side); im = (rgb * 255).astype(np.uint8).copy()
            for k, (n, m) in enumerate(M.items()):
                col = np.array(cols[k % len(cols)]); im[m] = (0.45 * im[m] + 0.55 * col).astype(np.uint8)
            pi = Image.fromarray(im); d = ImageDraw.Draw(pi)
            for k, n in enumerate(M): d.text((10, 10 + 24 * k), n, fill=cols[k % len(cols)])
            tiles.append(pi.resize((960, 540)))
        sheet = Image.new("RGB", (960 * len(tiles), 540))
        for k, t in enumerate(tiles): sheet.paste(t, (960 * k, 0))
        sheet.save(os.path.join(wd, f"regions-{side}.jpg"), quality=85); print(os.path.join(wd, f"regions-{side}.jpg"))


def samples(C, side, override=None, graded=None):
    """{region: [OKLab pixels per frame]}"""
    out = {n: [] for n in C["regions"]}
    for t in C[side]["times"]:
        rgb = full_frame_rgb(C[side]["pieces"], t, graded=(side == "ref") if graded is None else graded, override=override)
        M = region_masks(rgb, C["regions"], side)
        for n, m in M.items():
            out[n].append(rgb[m])
    return out


def binned(lab_list, nb=5, by_chroma=False):
    """Quantile-bin means: by lightness (the tone curve) and, optionally, by chroma too (the spread of
    saturation inside a region: matching only means let 5641's redder nose/cheek patches through)."""
    pts = []
    for px in lab_list:
        lab = rgb_to_oklab(px)
        keys = [lab[:, 0]] + ([np.hypot(lab[:, 1], lab[:, 2])] if by_chroma else [])
        for key in keys:
            q = np.quantile(key, np.linspace(0, 1, nb + 1))
            for k in range(nb):
                s = (key >= q[k]) & (key <= q[k + 1]); pts.append(lab[s].mean(0))
    return np.array(pts)


def feats(lab):
    L, a, b = lab[:, 0], lab[:, 1], lab[:, 2]
    return np.stack([np.ones_like(L), L, a, b, L * L, a * a, b * b, L * a, L * b, a * b], 1)


def cmd_fit(path):
    C, wd = load_cfg(path)
    print("sampling …", file=sys.stderr)
    R = samples(C, "ref"); S = samples(C, "src")
    X, Y, Wt = [], [], []
    for n, r in C["regions"].items():
        bc = bool(r.get("chroma_bins"))
        xs, ys = binned(S[n], by_chroma=bc), binned(R[n], by_chroma=bc)
        if r.get("chroma_only"):                       # seen differently (e.g. through glass): match colour, not level
            ys = ys.copy(); ys[:, 0] = xs[:, 0]
        X.append(xs); Y.append(ys); Wt.append(np.full(len(xs), r.get("weight", 1.0)))
    # anchors: black stays black and white stays white (the fit only sees the shoot's colours; without
    # these the quadratic extrapolated pure black to a lifted, reddish (0.055, 0.03, 0))
    X.append(np.array([[0, 0, 0], [1, 0, 0]])); Y.append(np.array([[0, 0, 0], [1, 0, 0]])); Wt.append(np.array([20.0, 5.0]))
    X, Y, Wt = np.vstack(X), np.vstack(Y), np.concatenate(Wt)
    F = feats(X); lam = C.get("ridge", 0.02)
    D = Y - X                                          # correction to identity
    A = F.T @ (F * Wt[:, None]) + lam * np.eye(F.shape[1]); A[0, 0] -= lam * 0.999    # don't shrink the offset
    coef = np.linalg.solve(A, F.T @ (D * Wt[:, None]))
    apply_lab = lambda lab: lab + feats(lab) @ coef
    # bake 33³ LUT over full-range R'G'B'
    N = 33; g = np.linspace(0, 1, N); b_, g_, r_ = np.meshgrid(g, g, g, indexing="ij")
    rgb = np.stack([r_, g_, b_], -1).reshape(-1, 3)
    out = np.clip(oklab_to_rgb(apply_lab(rgb_to_oklab(rgb))), 0, 1)
    # sanity: grey ramp monotonic, no hue flips on the sampled colours
    grey = out.reshape(N, N, N, 3)[np.arange(N), np.arange(N), np.arange(N)]
    mono = bool(np.all(np.diff(grey.mean(1)) >= -1e-4))
    hx = rgb_to_oklab(np.clip(oklab_to_rgb(X), 0, 1)); hy = apply_lab(X)
    dh = np.degrees(np.abs(np.angle(np.exp(1j * (np.arctan2(hy[:, 2], hy[:, 1]) - np.arctan2(hx[:, 2], hx[:, 1]))))))
    chroma = np.hypot(X[:, 1], X[:, 2]); flips = int(np.sum((dh > 60) & (chroma > 0.03)))
    lut = os.path.join(wd, f"{C['name']}.cube")
    with open(lut, "w") as f:
        f.write(f'TITLE "{C["name"]} shared-object match (OKLab quadratic, ridge {lam})"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        f.writelines(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n" for v in out)
    json.dump({"coef": coef.tolist(), "ridge": lam, "points": len(X), "grey_monotonic": mono, "hue_flips": flips,
               "white_maps_to": out[-1].round(4).tolist(), "black_maps_to": out[0].round(4).tolist()},
              open(os.path.join(wd, f"{C['name']}.fit.json"), "w"), indent=1)
    print(f"→ {lut}  ({len(X)} paired points; grey ramp monotonic: {mono}; hue flips: {flips}; white → {out[-1].round(3)}, black → {out[0].round(3)})")


def stats(S, regions):
    res = {}
    for n in regions:
        px = np.vstack(S[n]); lab = rgb_to_lab(px); res[n] = lab.mean(0)
    return res


def cmd_report(path, variants):
    """variants: [(label, side, override, graded)]"""
    C, wd = load_cfg(path)
    ref = stats(samples(C, "ref"), C["regions"])
    rows = {}
    for lab, ov, gr in variants:
        rows[lab] = stats(samples(C, "src", override=ov, graded=gr), C["regions"])
    neutral = C.get("neutrals", [])
    print(f"{'region':24s}" + "".join(f"{l:>14s}" for l in rows))
    def de(l, n):                                         # colour-only regions: compare at equal L*
        a = rows[l][n].copy()
        if C["regions"][n].get("chroma_only"): a[0] = ref[n][0]
        return de2000(a, ref[n])
    table = {l: {n: round(de(l, n), 2) for n in C["regions"]} for l in rows}
    for n in C["regions"]:
        print(f"{n + (' (colour)' if C['regions'][n].get('chroma_only') else ''):24s}" + "".join(f"{table[l][n]:>14.2f}" for l in rows))
    for l in rows:
        d = list(table[l].values()); print(f"  {l}: median ΔE00 {np.median(d):.2f}, max {max(d):.2f}")
    json.dump({"deltaE2000": table, "ref_lab": {n: ref[n].round(2).tolist() for n in ref},
               "lab": {l: {n: rows[l][n].round(2).tolist() for n in rows[l]} for l in rows}}, open(os.path.join(wd, "report.json"), "w"), indent=1)
    def summ(st):
        Ls = np.mean([st[n][0] for n in C["regions"]]); Cs = np.mean([np.hypot(st[n][1], st[n][2]) for n in C["regions"]])
        wb = np.mean([st[n][2] for n in neutral]) if neutral else float("nan")
        return Ls, Cs, wb
    print(f"{'':14s}{'mean L*':>10s}{'mean C*':>10s}{'neutral b*':>12s}")
    for l, st in [("5648 ref", ref)] + list(rows.items()):
        print(f"{l:14s}" + "".join(f"{v:>10.2f}" for v in summ(st)))
    return ref, rows


def new_grade(C, wd):
    """Render-block keys of the matched grade: neutral grade + the LUT + match.json "apply" extras."""
    return {**pr.NEUTRAL_GRADE, "source_lut": os.path.relpath(os.path.join(wd, f"{C['name']}.cube"), REPO), **C.get("apply", {})}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == "report":
        C, wd = load_cfg(sys.argv[2])
        oldg = {**pr.NEUTRAL_GRADE, "source_lut": None, **C.get("old", {})}        # the grade being replaced
        cmd_report(sys.argv[2], [("before", None, False), ("old A", oldg, True), ("new", new_grade(C, wd), True)])
    else:
        {"regions": cmd_regions, "fit": cmd_fit}.get(sys.argv[1], lambda p: sys.exit(__doc__))(sys.argv[2])
