# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""
event/colorcheck.py — measure every shot of a render against the colour reference and fix outliers.

  uv run workflows/event/colorcheck.py projects/<job> <render.mp4> [--write]

Reference = the hero clip (cut.json finish.hero, BR/C0170) put through the same match + look the shots get.
Per shot (2 frames at 35 % / 65 %, bottom 15 % ignored: labels / watermark):
  luma    mean Y' (Rec.709 weights on the graded R'G'B')
  warmth  ln(mean R / mean B) over all mid-tone pixels (0.2 < Y' < 0.85): white balance proxy; + = warmer
  skin    hue angle (deg, atan2(Cr, Cb)) of the face centre patch, YuNet faces ≥ 70 px wide on a 960 px frame (smaller faces read noise, v8) (only where faces exist)
Tolerances (tight, set 2026-11-19 v8): luma ref ± 0.07 (detail shots on the black tablecloth exempt: their
darkness is the content), warmth ref ± 0.04 (≈ ±4 % R/B), skin ref ± 6°.
--write: shots outside tolerance get a post-look trim in cut.json finish.trims["<src>@<in>"] = {"gain", "wb"}
moving them to the band edge (+ margin); existing trims are compounded. Skin-only outliers (warmth in range) get a skin-hue rotation
(grade.py trim skin_rot, 80 % of the error, ±10° cap) that touches skin-coloured chroma only. Skin readings > 15° off
are face-detector false hits and are flagged "skin?", not corrected.
Writes event/check-<render>/color.txt and color-sheet.jpg (every shot in timeline order, outliers in red).
"""
import io, json, os, subprocess, sys

import cv2, numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade  # noqa: E402

Y = np.array([0.2126, 0.7152, 0.0722])
TOL = {"luma": 0.07, "warmth": 0.04, "skin": 6.0}
MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                     "assets", "models", "face_detection_yunet_2023mar.onnx")


def grab(path, t, w=960):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", path, "-frames:v", "1", "-vf",
                          f"scale={w}:{w * 9 // 16}:in_color_matrix=bt709:in_range=tv,format=rgb24", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(w * 9 // 16, w, 3).astype(np.float32) / 255


_det = None


def faces(img):
    global _det
    h, w = img.shape[:2]
    if _det is None:
        _det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), 0.8)
    _det.setInputSize((w, h))
    _, f = _det.detect(cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    return [] if f is None else [r[:4].astype(int) for r in f if r[2] >= 70]


def measure(frames):
    luma, warm, hues = [], [], []
    for f in frames:
        f = f[: int(f.shape[0] * 0.85)]
        x = f.reshape(-1, 3); y = x @ Y
        luma.append(float(y.mean()))
        mid = (y > 0.2) & (y < 0.85)            # all mid-tones: stable under correction (a neutral-pixel
        if mid.sum() > 400:                     # selection shifts as the shot is warmed and under-reads the fix)
            n = x[mid].mean(0); warm.append(float(np.log(n[0] / max(n[2], 1e-4))))
        for (fx, fy, fw, fh) in faces(f):
            p = f[fy + fh // 3: fy + 2 * fh // 3, fx + fw // 4: fx + 3 * fw // 4].reshape(-1, 3)
            if len(p) < 30:
                continue
            yy = p @ Y; cb = (p[:, 2] - yy) / 1.8556; cr = (p[:, 0] - yy) / 1.5748
            hues.append(float(np.degrees(np.arctan2(np.median(cr), np.median(cb)))))
    return {"luma": round(float(np.mean(luma)), 3),
            "warmth": round(float(np.mean(warm)), 3) if warm else None,
            "skin": round(float(np.median(hues)), 1) if hues else None, "faces": len(hues)}


def main():
    a = sys.argv[1:]
    job = os.path.abspath(a[0]); render = os.path.abspath(a[1])
    cp = os.path.join(job, "event", "cut.json"); cut = json.load(open(cp))
    tl = json.load(open(os.path.join(job, "event", "timeline.json")))
    tags = json.load(open(os.path.join(job, "event", "shot-tags.json")))
    fps = cut["fps"][0] / cut["fps"][1]
    out = os.path.join(job, "event", f"check-{os.path.splitext(os.path.basename(render))[0]}"); os.makedirs(out, exist_ok=True)
    # reference: the hero through the same match + look
    h = cut["finish"]["hero"]; root, clip = h["src"].split("/", 1)
    d = cut["roots"][root]; d = d if os.path.isabs(d) else os.path.join(job, d)
    hp = next(os.path.join(d, f) for f in os.listdir(d) if os.path.splitext(f)[0] == clip)
    raw = [grab(hp, t, 640) for t in h["times"]]
    hs = grade.stats(raw); hs.update(h.get("override", {}))
    ref = measure([grade.transform(f, grade.stats([f]), hs) for f in [grab(hp, t) for t in h["times"]]])
    rows, trims = [], cut["finish"].setdefault("trims", {})
    for sh in tl["shots"]:
        if sh["src"].split("/")[0] not in ("AM", "BR", "TM"):
            continue
        t0, du = sh["start_f"] / fps, sh["frames"] / fps
        m = measure([grab(render, t0 + du * k) for k in (0.35, 0.65)])
        typ = sh.get("type") or tags.get(sh["src"], {}).get("type", "")
        bad = []
        dl = m["luma"] - ref["luma"]
        if typ != "D" and abs(dl) > TOL["luma"]:
            bad.append("luma")
        dw = None if m["warmth"] is None or ref["warmth"] is None else m["warmth"] - ref["warmth"]
        if dw is not None and abs(dw) > TOL["warmth"]:
            bad.append("warmth")
        dh = None if m["skin"] is None or ref["skin"] is None else m["skin"] - ref["skin"]
        if dh is not None and abs(dh) > 15:
            bad.append("skin?")                 # > 15° off = a face-detector false hit (sign, poster, hand), not a grade issue
        elif dh is not None and abs(dh) > TOL["skin"]:
            bad.append("skin")
        rows.append({"t": round(t0, 2), "src": sh["src"], "in": sh["in"], "type": typ, **m,
                     "d_luma": round(dl, 3), "d_warmth": None if dw is None else round(dw, 3),
                     "d_skin": None if dh is None else round(dh, 1), "out": bad})
        if [b for b in bad if b != "skin?"] and "--write" in a:
            k = f"{sh['src']}@{sh['in']}"; tr = trims.get(k, {"gain": 1.0, "wb": [1.0, 1.0, 1.0]})
            if "luma" in bad:
                tgt = ref["luma"] + np.sign(dl) * (TOL["luma"] - 0.02)
                tr["gain"] = round(float(np.clip(tr["gain"] * tgt / max(m["luma"], 1e-3), 0.8, 1.25)), 4)
            corr = None
            if "warmth" in bad:
                corr = dw - np.sign(dw) * (TOL["warmth"] - 0.015)
            elif "skin" in bad and dw is None:
                corr = np.radians(dh) * 0.5
            if "skin" in bad and "warmth" not in bad:
                tr["skin_rot"] = round(float(np.clip(tr.get("skin_rot", 0.0) - dh * 0.8, -10, 10)), 2)
            if corr is not None:
                r, b = np.exp(-corr / 2), np.exp(corr / 2)
                wb = np.array(tr["wb"]) * np.array([r, 1.0, b]); wb = wb / (wb @ Y)
                tr["wb"] = [round(float(v), 4) for v in np.clip(wb, 0.85, 1.15)]
            trims[k] = tr
    lines = [f"REFERENCE {h['src']} (graded): luma {ref['luma']}  warmth {ref['warmth']}  skin {ref['skin']}°",
             f"tolerance: luma ±{TOL['luma']} (detail shots exempt)  warmth ±{TOL['warmth']}  skin ±{TOL['skin']}°", ""]
    fmt = lambda v, f, unit="": "n/a" if v is None else format(v, f) + unit
    for r in rows:
        lines.append(f"{r['t']:7.2f}s {r['src']:16s} {r['type'] or '-'}  luma {r['luma']:.3f} ({r['d_luma']:+.3f})  "
                     f"warmth {fmt(r['warmth'], '+.3f')} ({fmt(r['d_warmth'], '+.3f')})  "
                     f"skin {fmt(r['skin'], '.1f', '°')} ({fmt(r['d_skin'], '+.1f')})  "
                     f"{'OUT: ' + ','.join(r['out']) if r['out'] else 'ok'}")
    nb = sum(1 for r in rows if [b for b in r["out"] if b != "skin?"])
    lines.append(f"\n{nb} of {len(rows)} shots outside tolerance")
    open(os.path.join(out, "color.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:2] + [l for l in lines if "OUT" in l] + lines[-1:]))
    # contact sheet, timeline order
    W, H = 320, 180; cols = 8; rows_n = (len(rows) + cols - 1) // cols
    cv = Image.new("RGB", (cols * W, rows_n * (H + 30)), (14, 14, 14)); dr = ImageDraw.Draw(cv)
    for i, r in enumerate(rows):
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{r['t'] + 0.5:.3f}", "-i", render, "-frames:v", "1", "-vf",
                            f"scale={W}:{H}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        x, y = (i % cols) * W, (i // cols) * (H + 30)
        cv.paste(Image.open(io.BytesIO(b)).convert("RGB"), (x, y + 30))
        col = (255, 80, 80) if [b for b in r["out"] if b != "skin?"] else (255, 210, 0)
        dr.text((x + 3, y + 2), f"{r['t']:.1f}s {r['src'].split('/')[1][:8]}", fill=col)
        dr.text((x + 3, y + 15), f"L{r['luma']:.2f} W{'-' if r['warmth'] is None else format(r['warmth'], '+.2f')} "
                                 f"S{'-' if r['skin'] is None else int(r['skin'])}", fill=col)
    cv.save(os.path.join(out, "color-sheet.jpg"), quality=88)
    if "--write" in a:
        json.dump(cut, open(cp, "w"), indent=1)
        print(f"trims written: {len(trims)}")


if __name__ == "__main__":
    main()
