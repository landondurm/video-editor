# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""apply_lut.py — apply a 3D LUT (Hald CLUT .png or .cube) to a frame at a given strength, in float.

Why not ffmpeg: the first grid fed `format=gbrp` into `haldclut`; on that planar input the filter mis-indexes the
channels (identity LUT → up to 139 levels off: teal → green, skin → purple). This does the lookup itself.

Both formats store the lattice red-fastest (index = r + g·N + b·N²) → reshape to [b, g, r, 3]. Trilinear interpolation.
Frames are decoded from Rec.709 limited-range YUV with the matrix set explicitly (never ffmpeg's implicit default).

  uv run workflows/luts/apply_lut.py frame <video> <t> <out.png>                 → Rec.709-decoded RGB frame
  uv run workflows/luts/apply_lut.py apply <in.png> <lut> <strength> <out.png>   → LUT blended at strength (0..1) over the input
"""
import subprocess, sys
import numpy as np
from PIL import Image

def load_lut(path):
    if path.lower().endswith(".cube"):
        n, dmin, dmax, rows = None, np.zeros(3), np.ones(3), []
        for ln in open(path, errors="ignore"):
            t = ln.split()
            if not t or t[0].startswith("#"): continue
            k = t[0].upper()
            if k == "LUT_3D_SIZE": n = int(t[1])
            elif k == "DOMAIN_MIN": dmin = np.array(t[1:4], float)
            elif k == "DOMAIN_MAX": dmax = np.array(t[1:4], float)
            elif k == "LUT_1D_SIZE": sys.exit(f"{path}: 1D LUT, not supported")
            elif k[0].isdigit() or k[0] in "-.": rows.append([float(v) for v in t[:3]])
        cube = np.array(rows, np.float64)
        assert n and len(cube) == n ** 3, f"{path}: {len(cube)} rows for size {n}"
        return cube.reshape(n, n, n, 3), dmin, dmax
    # read through ffmpeg as 16-bit RGB: Pillow silently drops 48-bit PNGs to 8 bit (identity Hald came back ±2 levels)
    w = Image.open(path).size[0]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
                         capture_output=True, check=True).stdout
    im = np.frombuffer(raw, "<u2").reshape(w, w, 3).astype(np.float64) / 65535.0
    lvl = round(im.shape[0] ** (1 / 3)); n = lvl * lvl
    assert im.shape[0] == im.shape[1] == lvl ** 3, f"{path}: not a Hald CLUT ({im.shape})"
    return im.reshape(n, n, n, 3), np.zeros(3), np.ones(3)

def apply(rgb, lut):
    """rgb float 0..1 (H,W,3) → LUT output, trilinear."""
    cube, dmin, dmax = lut; n = cube.shape[0]
    p = np.clip((rgb - dmin) / (dmax - dmin), 0, 1) * (n - 1)
    i0 = np.minimum(np.floor(p).astype(np.int32), n - 2); f = p - i0
    r, g, b = i0[..., 0], i0[..., 1], i0[..., 2]; fr, fg, fb = (f[..., k:k + 1] for k in range(3))
    c = lambda db, dg, dr: cube[b + db, g + dg, r + dr]
    c00 = c(0, 0, 0) * (1 - fr) + c(0, 0, 1) * fr; c01 = c(0, 1, 0) * (1 - fr) + c(0, 1, 1) * fr
    c10 = c(1, 0, 0) * (1 - fr) + c(1, 0, 1) * fr; c11 = c(1, 1, 0) * (1 - fr) + c(1, 1, 1) * fr
    c0 = c00 * (1 - fg) + c01 * fg; c1 = c10 * (1 - fg) + c11 * fg
    return c0 * (1 - fb) + c1 * fb

def frame(video, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf",
                    "scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=accurate_rnd+full_chroma_int,format=rgb24",
                    out], check=True)

if __name__ == "__main__":
    if sys.argv[1] == "frame": frame(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        src, lut, s, out = sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
        x = np.asarray(Image.open(src).convert("RGB"), np.float64) / 255
        y = x + (apply(x, load_lut(lut)) - x) * s
        Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)).save(out)
