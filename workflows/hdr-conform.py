# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""
hdr-conform.py — turn phone footage (HLG / Dolby Vision 8.4 HDR, variable frame rate, rotation
flag) into a clean SDR Rec.709 constant-frame-rate working master that every later step reads.

  uv run workflows/hdr-conform.py lut  [out.cube]
      → the HLG BT.2020 → SDR BT.709 3D LUT (65³), default workflows/luts/hlg-to-sdr709.cube
  uv run workflows/hdr-conform.py conform projects/<job>/raw/<clip> [--fps 30] [--seconds N]
      → projects/<job>/conformed/<clip-stem>.mov  (ProRes 422 HQ, 10-bit 4:2:2, Rec.709 tags,
        CFR, rotation applied, first decodable audio track as 48 kHz 24-bit PCM)

Why a LUT and not zscale/tonemap: the Homebrew ffmpeg here is built without zscale and
libplacebo, and ffmpeg's `tonemap` needs zscale for linearisation. A LUT is exact enough at 65³
with tetrahedral interpolation, deterministic, and identical on every machine.

The transform (ITU-R BT.2100 / BT.2408, display-referred):
  1. HLG inverse OETF → scene linear, per channel.
  2. HLG OOTF at a 1000-nit nominal peak (system gamma 1.2) → display light in nits.
  3. BT.2020 → BT.709 primaries (linear 3×3); out-of-gamut negatives clipped.
  4. Tone curve on max(R,G,B) (hue kept): the curve MEASURED from Apple's own HDR→SDR rendering
     of this footage (see TONE_V/TONE_SDR). A first try with the textbook BT.2408 mapping
     (203 nits → SDR 100 %) blew a daylight room out to white and ran ~1 stop hot vs the phone.
  5. BT.1886 inverse EOTF (gamma 2.4) → Rec.709 code values.
Dolby Vision profile 8.4 carries an HLG base layer, so treating it as HLG is correct (the RPU
metadata is ignored, as every non-Dolby tool does).

VFR: iPhones stamp a few frames ±1–2 ms off the grid. `-fps_mode cfr -r <fps>` maps each frame to
the nearest slot; the run reports dup/drop counts, which must be 0 for a 1:1 conform.
"""
import os, re, subprocess, sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LUT = os.path.join(REPO, "workflows", "luts", "hlg-to-sdr709.cube")
N = 65
LW, GAMMA, REF_WHITE, SAT = 1000.0, 1.2, 203.0, 0.85   # SAT: best fit to Apple renders (0.8–0.9)
A, B, C = 0.17883277, 0.28466892, 0.55991073
M2020_709 = np.array([[1.6605, -0.5876, -0.0728],
                      [-0.1246, 1.1329, -0.0083],
                      [-0.0182, -0.1006, 1.1187]])
# Tone curve, MEASURED (2026-10-22): HLG signal → SDR code value of Apple's own HDR→SDR rendering
# (AVAssetImageGenerator, which applies the Dolby Vision mapping) on iPhone 16 Pro Max footage,
# median per 0.05 signal bin over three frames of two clips (all channels agreed within ±0.01).
# Matching it means the SDR conversion looks like the phone's own SDR view: HLG reference white
# (75 %) lands at ~60 %, highlights roll off to ~90 %, nothing clips. Exposure/contrast for the
# look come from the grade afterwards, not from here.
TONE_V = [0.0, 0.025, 0.075, 0.125, 0.175, 0.225, 0.275, 0.325, 0.375, 0.425, 0.475, 0.525,
          0.575, 0.625, 0.675, 0.725, 0.775, 0.825, 0.875, 0.925, 0.975, 1.0]
TONE_SDR = [0.0, 0.025, 0.076, 0.104, 0.140, 0.174, 0.208, 0.239, 0.267, 0.298, 0.326, 0.358,
            0.392, 0.432, 0.480, 0.534, 0.603, 0.671, 0.741, 0.832, 0.906, 0.943]


def hlg_inv_oetf(e):
    return np.where(e <= 0.5, e * e / 3.0, (np.exp((e - C) / A) + B) / 12.0)


def display_light(e):
    """Scene linear (…, 3) BT.2020 → display light relative to reference white (1.0 = 203 nits)."""
    ys = e @ np.array([0.2627, 0.6780, 0.0593])
    return LW * np.power(np.maximum(ys, 1e-9), GAMMA - 1)[..., None] * e / REF_WHITE


_v = np.array(TONE_V[1:])
_X = np.log(display_light(hlg_inv_oetf(np.repeat(_v[:, None], 3, 1)))[:, 0])   # neutral input
_Y = np.log(np.array(TONE_SDR[1:]) ** 2.4)                                         # SDR display light


def tone(x):
    """Relative display light → SDR display light (0–1), along the measured curve (log-log)."""
    lx = np.log(np.maximum(x, 1e-12))
    y = np.exp(np.interp(lx, _X, _Y))
    lo = lx < _X[0]
    y = np.where(lo, x * np.exp(_Y[0] - _X[0]), y)                                 # proportional toe
    hi = lx > _X[-1]
    return np.where(hi, np.exp(_Y[-1]), y)


def transform(rgb, sat=None):
    """rgb: (..., 3) HLG R'G'B' in [0, 1] → SDR Rec.709 R'G'B' in [0, 1]."""
    sat = SAT if sat is None else sat
    lin = np.maximum(display_light(hlg_inv_oetf(np.clip(rgb, 0, 1))) @ M2020_709.T, 0)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    lin = np.maximum(y[..., None] + sat * (lin - y[..., None]), 0)
    m = lin.max(axis=-1, keepdims=True)                                             # hue-preserving
    lin = lin * np.where(m > 1e-12, tone(m) / np.maximum(m, 1e-12), 0.0)
    return np.clip(lin, 0, 1) ** (1 / 2.4)


def write_lut(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    g = np.linspace(0, 1, N)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")                 # .cube: red varies fastest
    out = transform(np.stack([r, gg, b], -1).reshape(-1, 3))
    with open(path, "w") as f:
        f.write(f'TITLE "HLG BT.2020 to SDR BT.709 (measured iPhone SDR tone curve, sat {SAT})"\n')
        f.write(f"LUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n")
        f.writelines(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n" for v in out)
    return path


def sdr_filter(lut):
    """ffmpeg -vf chain: HLG Y'CbCr (BT.2020 NCL, limited) → LUT → Rec.709 Y'CbCr limited 10-bit."""
    esc = lut.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return (f"scale=in_color_matrix=bt2020:in_range=tv,format=gbrp16le,"
            f"lut3d=file='{esc}':interp=tetrahedral,"
            f"scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le,"
            f"setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")   # else HLG tags carry through


def conform(src, fps="30", seconds=None):
    job = os.path.dirname(os.path.dirname(os.path.abspath(src)))
    out_dir = os.path.join(job, "conformed"); os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, os.path.splitext(os.path.basename(src))[0] + ".mov")
    lut = DEFAULT_LUT if os.path.exists(DEFAULT_LUT) else write_lut(DEFAULT_LUT)
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", src, *(["-t", str(seconds)] if seconds else []),
           "-map", "0:v:0", "-map", "0:a:0", "-vf", sdr_filter(lut), "-fps_mode", "cfr", "-r", fps,
           "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-pix_fmt", "yuv422p10le",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
           "-c:a", "pcm_s24le", "-ar", "48000", "-map_metadata", "-1", "-stats_period", "5", out]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stderr[-2000:])
    last = [l for l in re.split(r"[\r\n]", p.stderr) if "dup=" in l or "drop=" in l]
    print(out); print(last[-1].strip() if last else "(no dup/drop stats: 0 dup, 0 drop)")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("lut", "conform"):
        sys.exit(__doc__)
    if sys.argv[1] == "lut":
        print(write_lut(sys.argv[2] if len(sys.argv) > 2 else DEFAULT_LUT))
    else:
        a = sys.argv[2:]; fps = "30"; secs = None
        if "--fps" in a: fps = a[a.index("--fps") + 1]
        if "--seconds" in a: secs = a[a.index("--seconds") + 1]
        conform(a[0], fps, secs)
