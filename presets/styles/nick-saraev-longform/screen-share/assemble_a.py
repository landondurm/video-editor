#!/usr/bin/env python3
# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""assemble_a.py — ONE ffmpeg pass: graded base + LAYOUT A on every look-down + captions + the Auphonic voice.

Look-down (hf-graphics/parts.json, a hard cut in and out):
  1. backdrop  = the same footage, heavily blurred + dimmed (preset: soft, out-of-focus, low contrast), full frame
  2. window    = the part render (screen recording / animation in the big rounded window, left)
  3. face box  = the footage cropped close on his face (head + shoulders, head top ≈ 6 % down: preset), 241×434 at
                 x1633 y365, rounded r12 + soft shadow, overlapping the window's right edge
Looking up = the plain full-face base. A docked part (w08b) overlays the base directly (no backdrop, no face box).
Each backdrop/face box is its OWN seeked input (no split+trim buffering); every overlay eof_action=pass.
  python3 cut/assemble_a.py <job> [--only a-b]"""
import json, os, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); JOB = os.path.basename(J)
BASE = os.path.join(J, "outputs", f"{JOB}.mp4")
VOICE = os.path.join(J, "v2", "audio", f"{JOB}_auphonic-synced.wav")
CAP = os.path.join(J, "cut", "captions-band.mov")
HF = os.path.join(J, "hf-graphics"); P = json.load(open(os.path.join(HF, "parts.json")))["parts"]
EDL = json.load(open(os.path.join(J, "transcript", "cuts.json")))["segments"]
FACES = json.load(open(os.path.join(J, "transcript", "faces.json")))
FX, FY, FW, FH, FR = 1633, 365, 241, 434, 12
TOTAL = sum(s["end"] - s["start"] for s in EDL)
rng = tuple(map(float, sys.argv[sys.argv.index("--only") + 1].split("-"))) if "--only" in sys.argv else None
OUT = os.path.join(J, "outputs", f"{JOB}.assembled.mp4" if not rng else f"{JOB}.test-{int(rng[0])}-{int(rng[1])}.mp4")
ASSET = os.path.join(J, "cut", "layout-a"); os.makedirs(ASSET, exist_ok=True)

# rounded mask + shadow for the face box (made once)
mask, shadow = os.path.join(ASSET, "facebox-mask.png"), os.path.join(ASSET, "facebox-shadow.png")
if not os.path.exists(mask):
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", (FW, FH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, FW - 1, FH - 1), FR, fill=255); m.save(mask)
    s = Image.new("RGBA", (FW + 80, FH + 80), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle((40, 48, 40 + FW, 48 + FH), FR, fill=(0, 0, 0, 150))
    s.filter(ImageFilter.GaussianBlur(16)).save(shadow)

def src_times(a, b):
    """timeline [a,b) → [(clip, src_t), ...] sampled every 0.5 s"""
    out, pos = [], 0.0
    for s in EDL:
        d = s["end"] - s["start"]
        for t in np.arange(max(a, pos), min(b, pos + d), 0.5):
            out.append((s["clip"][:5], s["start"] + t - pos))
        pos += d
    return out

CROP_H = 900                                                  # head + shoulders, close (preset)
def clip_hair(c):
    """hair top (px) with his head UP: the 10th-percentile brow line of the whole clip minus half a face height.
    Per clip, not per window: while he reads, YuNet's box slides down his face and a per-window estimate crops
    to the eyes (tried: 2026-12-16)."""
    r = FACES[c]; top = sorted((x[2] - x[4] / 2) * 1080 for x in r); fh = float(np.median([x[4] for x in r])) * 1080
    return top[len(top) // 10] - 0.5 * fh

def face_crop(a, b):
    """crop (x, y, w, h) in the 1920×1080 base: face centred (median over the window), head top ≈ 6 % from the top."""
    st = src_times(a, b); c = max(set(x[0] for x in st), key=[x[0] for x in st].count) if st else "C0355"
    cx = []
    for cc, t in st:
        rows = FACES.get(cc, [])
        k = min(range(len(rows)), key=lambda i: abs(rows[i][0] - t)) if rows else None
        if k is not None and abs(rows[k][0] - t) < 1.0: cx.append(rows[k][1] * 1920)
    cx = float(np.median(cx)) if cx else 960.0
    h = CROP_H; w = h * FW / FH
    y = float(np.clip(clip_hair(c) - 0.06 * h, 0, 1080 - h)); x = float(np.clip(cx - w / 2, 0, 1920 - w))
    return round(x), round(y), round(w / 2) * 2, h

off = rng[0] if rng else 0.0
cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-stats", "-y"]
if rng: cmd += ["-ss", f"{rng[0]}", "-t", f"{rng[1] - rng[0]}"]
cmd += ["-i", BASE, "-loop", "1", "-i", mask, "-loop", "1", "-i", shadow]; n = 3; fc = []; cur = "[0:v]"
fc.append("[1:v]format=gray,split=64" + "".join(f"[m{i}]" for i in range(64)))
fc.append("[2:v]format=rgba,split=64" + "".join(f"[sh{i}]" for i in range(64)))
log = []; mi = 0
for p in P:
    a, d = p["start"], p["dur"]; b = a + d
    if rng and (b < rng[0] or a > rng[1]): continue
    mov = os.path.join(HF, "renders", "parts", f"{p['id']}.mov")
    if not os.path.exists(mov): sys.exit(f"missing render {mov}")
    at = a - off; en = f"between(t,{at:.4f},{at + d:.4f})"
    if not p.get("dock"):
        x, y, w, h = face_crop(a, b); log.append((p["id"], x, y, w, h))
        cmd += ["-ss", f"{a:.4f}", "-t", f"{d:.4f}", "-i", BASE]                        # backdrop
        fc.append(f"[{n}:v]setpts=PTS-STARTPTS+{at:.4f}/TB,scale=480:270,gblur=sigma=14,eq=brightness=-0.10:saturation=0.75,"
                  f"scale=1920:1080:flags=bicubic[bd{n}]")
        fc.append(f"{cur}[bd{n}]overlay=eof_action=pass:repeatlast=0[v{n}]"); cur = f"[v{n}]"; n += 1
        cmd += ["-itsoffset", f"{at:.4f}", "-i", mov]                                    # window
        fc.append(f"{cur}[{n}:v]overlay=eof_action=pass:repeatlast=0[v{n}]"); cur = f"[v{n}]"; n += 1
        cmd += ["-ss", f"{a:.4f}", "-t", f"{d:.4f}", "-i", BASE]                        # face box
        fc.append(f"[sh{mi}]trim=duration={d:.4f},setpts=PTS-STARTPTS+{at:.4f}/TB[shd{n}]")
        fc.append(f"{cur}[shd{n}]overlay=x={FX - 40}:y={FY - 40}:enable='{en}':eof_action=pass:repeatlast=0[vs{n}]"); cur = f"[vs{n}]"
        fc.append(f"[{n}:v]setpts=PTS-STARTPTS+{at:.4f}/TB,crop={w}:{h}:{x}:{y},scale={FW}:{FH}:flags=lanczos,format=yuva420p[fc{n}];"
                  f"[m{mi}]trim=duration={d:.4f},setpts=PTS-STARTPTS+{at:.4f}/TB,scale={FW}:{FH}[mk{n}];[fc{n}][mk{n}]alphamerge[fb{n}]")
        fc.append(f"{cur}[fb{n}]overlay=x={FX}:y={FY}:eof_action=pass:repeatlast=0[v{n}]"); cur = f"[v{n}]"; n += 1; mi += 1
    else:
        cmd += ["-itsoffset", f"{at:.4f}", "-i", mov]
        fc.append(f"{cur}[{n}:v]overlay=eof_action=pass:repeatlast=0[v{n}]"); cur = f"[v{n}]"; n += 1
for i in range(mi, 64): fc.append(f"[m{i}]nullsink;[sh{i}]nullsink")
if rng: cmd += ["-ss", f"{rng[0]}", "-t", f"{rng[1] - rng[0]}"]
cmd += ["-i", CAP]
fc.append(f"{cur}[{n}:v]overlay=x=0:y=960:eof_action=pass:repeatlast=0,"
          f"setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]"); n += 1
if rng: cmd += ["-ss", f"{rng[0]}", "-t", f"{rng[1] - rng[0]}"]
cmd += ["-i", VOICE]
cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", f"{n}:a", "-c:v", "h264_videotoolbox", "-b:v", "16M",
        "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
        "-t", f"{(rng[1] - rng[0]) if rng else TOTAL:.6f}", OUT]
json.dump(log, open(os.path.join(ASSET, "face-crops.json"), "w"))
print(f"{n} inputs → {OUT}", flush=True)
sys.exit(subprocess.run(cmd).returncode)
