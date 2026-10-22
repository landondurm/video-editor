# /// script
# requires-python = ">=3.10"
# dependencies = ["opencv-python-headless", "numpy", "pillow", "scipy"]
# ///
"""
checkpoint-stills.py — the framing/grade review sheets for a prerender.py job, rendered through
prerender.py's own crop + grade code (so a still is exactly what the render will show).

  uv run workflows/checkpoint-stills.py projects/<job>/v2/pieces.json [--mock <piece>:<src s>]
      [--hdr <src s>] [--fonts <dir>] [--grain 5]

→ projects/<job>/v2/stills/checkpoint2/
  1-hdr-<t>.jpg          Apple's own SDR rendering of the HDR original | our SDR conform (ungraded)
                         (needs --hdr and the AVFoundation grabber, built on first use; macOS only)
  2-grade-widest.jpg     ungraded | graded at the widest point of the zoom pulse
  2-grade-tightest.jpg   ungraded | graded at the tightest point
  2-grain.jpg            grain off | on: full frame + 100 % crops (grain is invisible downscaled)
  3-zones-<piece>.jpg    mock right-side graphic two ways (brand-black panel | right-edge fade),
                         the graphics zone and the lower-left caption zone outlined

The mock follows brand/unsearchable (brand.json): Audiowide headline, Inter 600 eyebrow / 500
body, 150×6 teal rule, panel = brand-black 85 % with a 12 px radius, fade = 0 → 70 % black from
the zone's left edge to the frame edge. Fonts: Audiowide + Inter variable TTFs from Google Fonts
(--fonts <dir> holding Audiowide-Regular.ttf and Inter-var.ttf).
"""
import importlib.util, json, os, subprocess, sys
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_s = importlib.util.spec_from_file_location("prerender", os.path.join(REPO, "workflows", "prerender.py"))
pr = importlib.util.module_from_spec(_s); _s.loader.exec_module(pr)
UNGRADED = {"black": 0.0, "contrast": 1.0, "saturation": 1.0, "warm": 0.0, "shoulder": 1.0, "shadow_neutral": 0.0, "grain": 0.0}


def label(im, text, size=30):
    d = ImageDraw.Draw(im); f = ImageFont.load_default(size=size)
    d.rectangle([0, 0, im.width, size + 18], fill=(0, 0, 0)); d.text((14, 8), text, fill=(255, 230, 0), font=f)
    return im


def side(a, b, gap=16):
    out = Image.new("RGB", (a.width + b.width + gap, max(a.height, b.height)), (16, 16, 16))
    out.paste(a, (0, 0)); out.paste(b, (a.width + gap, 0)); return out


def stack(*ims, gap=16):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + gap * (len(ims) - 1)), (16, 16, 16))
    y = 0
    for i in ims:
        out.paste(i, (0, y)); y += i.height + gap
    return out


def frame(src, t, info, crop, cfg, seed=None):
    buf = next(pr.decode_frames(src, t, 1, info, cfg))
    x0, y0, cw = crop
    yuv = pr.render_frame(buf, info, x0, y0, cw, cfg, seed=seed)
    return Image.fromarray(pr.to_rgb(yuv, cfg["out_w"], cfg["out_h"]))


def pulse_extremes(spec, cfg, job):
    """(piece, frame index, zoom) at the widest and the tightest point of the whole pulse."""
    F = pr.framing(spec, cfg, job); best = {}
    for p in spec["pieces"]:
        xs, ys, info, pl = F[p["id"]]
        x0, y0, cw, z = pr.crops(xs, ys, info, cfg, p, pl["z0"], pl["z1"])
        for kind, i in (("widest", int(np.argmin(z))), ("tightest", int(np.argmax(z)))):
            i = min(max(i, 1), len(z) - 2)
            v = z[i]
            if kind not in best or (v < best[kind][2] if kind == "widest" else v > best[kind][2]):
                best[kind] = (p, i, float(v), (x0[i], y0[i], cw[i]), info)
    return best, F


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    pieces = a[0]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    spec, cfg, job = pr.load(pieces)
    out = os.path.join(job, "v2", "stills", "checkpoint2"); os.makedirs(out, exist_ok=True)
    fps = float(Fraction(cfg["fps"])); src = pr.src_path(job, cfg, spec["pieces"][0]["clip"])
    raw = next((os.path.join(job, "raw", f) for f in os.listdir(os.path.join(job, "raw"))), None)
    ug = {**cfg, **UNGRADED}
    W, H = cfg["out_w"], cfg["out_h"]

    # 1 — HDR conversion: Apple's SDR rendering vs our conform
    if opt("--hdr"):
        t = float(opt("--hdr")); grab = os.path.join(out, ".grab")
        if not os.path.exists(grab):
            sw = os.path.join(out, ".grab.swift")
            open(sw, "w").write('''import AVFoundation
import ImageIO
import UniformTypeIdentifiers
let a = CommandLine.arguments
let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: a[1])))
g.appliesPreferredTrackTransform = true; g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
g.maximumSize = CGSize(width: 1920, height: 1920)
let img = try! g.copyCGImage(at: CMTime(seconds: Double(a[2])!, preferredTimescale: 600), actualTime: nil)
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, img, nil); CGImageDestinationFinalize(d)
''')
            subprocess.run(["swiftc", "-O", sw, "-o", grab], check=True, capture_output=True)
        png = os.path.join(out, ".apple.png")
        subprocess.run([grab, os.path.abspath(raw), str(t), png], check=True, capture_output=True)
        apple = Image.open(png).convert("RGB").resize((W, H), Image.LANCZOS)
        info = pr.probe(src); buf = next(pr.decode_frames(src, t, 1, info))
        ours = Image.fromarray(pr.to_rgb(pr.full_frame(buf, info, ug, graded=False), W, H))
        side(label(apple, f"APPLE's own SDR rendering of the HDR original (AVFoundation, Dolby Vision mapping)  t={t:.2f}s"),
             label(ours, "OUR SDR CONFORM (hdr-conform.py LUT, ungraded) - what every later step reads")).save(
            os.path.join(out, f"1-hdr-{t:.1f}.jpg"), quality=90)

    # 2 — graded vs ungraded at the widest / tightest point of the pulse, + grain
    best, F = pulse_extremes(spec, cfg, job)
    for kind in ("widest", "tightest"):
        p, i, z, crop, info = best[kind]; t = p["in"] + i / fps
        g0 = frame(src, t, info, crop, ug); g1 = frame(src, t, info, crop, cfg)
        side(label(g0, f"{kind.upper()} point of the pulse  piece {p['id']}  zoom {z:.3f}  crop {crop[2]:.0f} px  UNGRADED"),
             label(g1, f"GRADED  (black {cfg['black']}, contrast {cfg['contrast']} @ {cfg['pivot']}, shoulder {cfg['shoulder']}, warm {cfg['warm']}, shadow neutral {cfg['shadow_neutral']})")
             ).save(os.path.join(out, f"2-grade-{kind}.jpg"), quality=90)
    p, i, z, crop, info = best["tightest"]; t = p["in"] + i / fps; amt = float(opt("--grain", 5))
    n0 = frame(src, t, info, crop, cfg); n1 = frame(src, t, info, crop, {**cfg, "grain": amt}, seed=12345)
    fx = int(cfg.get("face_x", 0.5) * W)
    boxes = [(max(0, fx - 320), 120, max(0, fx - 320) + 640, 480), (W - 700, 80, W - 60, 440)]   # face, wall
    crops = lambda im: stack(*[im.crop(b).resize((1280, 720), Image.NEAREST) for b in boxes])
    side(stack(label(n0.copy(), "GRAIN OFF"), label(crops(n0), "100 % crops ×2 (face, wall) - grain off")),
         stack(label(n1.copy(), f"GRAIN ON (very fine, {amt:g} code values, luma only)"), label(crops(n1), "100 % crops ×2 (face, wall) - grain on"))
         ).save(os.path.join(out, "2-grain.jpg"), quality=95)

    # 3 — graphics zone mock: panel vs fade, caption zone
    if opt("--mock"):
        pid, ts = opt("--mock").split(":"); ts = float(ts)
        p = next(x for x in spec["pieces"] if x["id"] == pid)
        xs, ys, info, pl = F[pid]; x0, y0, cw, zz = pr.crops(xs, ys, info, cfg, p, pl["z0"], pl["z1"])
        i = min(int(round((ts - p["in"]) * fps)), len(zz) - 1)
        base = frame(src, ts, info, (x0[i], y0[i], cw[i]), cfg)
        brand = json.load(open(os.path.join(REPO, "brand", "unsearchable", "brand.json")))
        fd = opt("--fonts")
        aw = lambda s: ImageFont.truetype(os.path.join(fd, "Audiowide-Regular.ttf"), s)
        def inter(s, w):
            f = ImageFont.truetype(os.path.join(fd, "Inter-var.ttf"), s); f.set_variation_by_axes([14, w]); return f
        mock = json.loads(opt("--mock-text", '{"eyebrow": "FREE · JUST ABOVE", "head": ["FOUNDER", "PERKS"], "body": ""}'))
        zx0, zx1 = 1040, 1824; ytop = int(opt("--mock-y", 200))
        def draw(kind):
            im = base.copy().convert("RGBA"); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            ef, hf, bf = inter(22, 600), aw(76), inter(32, 500)
            y = ytop; items = []
            if mock.get("eyebrow"):
                items.append(("eyebrow", y)); y += 22 + 26
            for ln in mock["head"]:
                items.append(("head:" + ln, y)); y += int(76 * 1.06)
            if mock.get("number"):                          # Number type: 132 px Audiowide figure
                items.append(("num", y)); y += 132
            y += 22; items.append(("rule", y)); y += 6 + 24
            if mock.get("body"):
                items.append(("body", y)); y += int(32 * 1.4)
            bottom = y
            nf = aw(132)
            if mock.get("number"):
                print(f"  number '{mock['number']}' at 132 px: {d.textlength(mock['number'], font=nf):.0f} px wide (zone {zx1 - zx0} px)")
            wmax = max([d.textlength(ln, font=hf) for ln in mock["head"]] + [d.textlength(mock.get("number", ""), font=nf), d.textlength(mock.get("body", ""), font=bf),
                       d.textlength(mock.get("eyebrow", ""), font=ef) * 1.28, 150])
            pad = 40; px0, py0 = zx0, ytop - pad; px1, py1 = zx0 + 2 * pad + wmax, bottom + pad - 24
            if kind == "panel":
                d.rounded_rectangle([px0, py0, px1, py1], radius=12, fill=(0, 0, 0, int(255 * 0.85)))
            else:
                g = np.zeros((H, W), np.float32); g[:, zx0:] = np.linspace(0, 0.70, W - zx0)[None, :]
                ov = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (g * 255).astype(np.uint8)]), "RGBA"); d = ImageDraw.Draw(ov)
            tx = (zx0 + pad) if kind == "panel" else zx0 + pad
            for what, yy in items:
                if what == "eyebrow":
                    x = tx
                    for ch in mock["eyebrow"]:
                        d.text((x, yy), ch, font=ef, fill=brand["color"]["muted"]); x += d.textlength(ch, font=ef) + 22 * 0.28
                elif what.startswith("head:"):
                    d.text((tx, yy), what[5:], font=hf, fill="#FFFFFF")
                elif what == "num":
                    d.text((tx, yy), mock["number"], font=nf, fill="#FFFFFF")
                elif what == "rule":
                    d.rounded_rectangle([tx, yy, tx + 150, yy + 6], radius=3, fill=brand["color"]["brand-teal"])   # the one teal use
                elif what == "body":
                    d.text((tx, yy), mock["body"], font=bf, fill=brand["color"]["caption-body"])
            # caption sample, lower-left (Inter 600 44, soft shadow)
            cap = mock.get("caption", "They're free programs, hundreds")
            cf = inter(44, 600); sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
            sd.text((96, 960 - 44), cap, font=cf, fill=(0, 0, 0, 153)); sh = sh.filter(ImageFilter.GaussianBlur(4))
            sh = Image.fromarray(np.roll(np.asarray(sh), 2, axis=0))
            im = Image.alpha_composite(im, sh); im = Image.alpha_composite(im, ov)
            ImageDraw.Draw(im).text((96, 960 - 44), cap, font=cf, fill="#FFFFFF")
            # zone outlines
            o = ImageDraw.Draw(im)
            for xx in range(zx0, zx1, 24):
                o.line([(xx, 96), (min(xx + 12, zx1), 96)], fill=(255, 220, 0), width=2); o.line([(xx, H - 96), (min(xx + 12, zx1), H - 96)], fill=(255, 220, 0), width=2)
            for yy in range(96, H - 96, 24):
                o.line([(zx0, yy), (zx0, yy + 12)], fill=(255, 220, 0), width=2); o.line([(zx1, yy), (zx1, yy + 12)], fill=(255, 220, 0), width=2)
            o.text((zx0 + 6, 100), "graphics zone x 1040-1824", fill=(255, 220, 0), font=ImageFont.load_default(size=22))
            o.rectangle([96, 960 - 44 - 14, 96 + 860, 960 + 22], outline=(0, 230, 255), width=3)
            o.text((96, 960 + 26), "caption zone: x 96-956, baseline ~y 960", fill=(0, 230, 255), font=ImageFont.load_default(size=22))
            return im.convert("RGB")
        side(label(draw("panel"), "A  brand-black panel, 85 %, 12 px radius (proposed default for bright rooms)"),
             label(draw("fade"), "B  right-edge black fade, 0 -> 70 %")).save(os.path.join(out, f"3-zones-{pid}.jpg"), quality=90)
    # 4 — every join: last frame out | first frame in, as rendered (crop + zoom + grade)
    P = spec["pieces"]; rows = []; t_cut = 0
    for k, p in enumerate(P):
        n = round((p["out"] - p["in"]) * fps)
        if k:
            q = P[k - 1]
            def at(pc, i):
                xs, ys, info, pl = F[pc["id"]]; x0, y0, cw, z = pr.crops(xs, ys, info, cfg, pc, pl["z0"], pl["z1"])
                i = i % len(z)
                return frame(src, pc["in"] + i / fps, info, (x0[i], y0[i], cw[i]), cfg).resize((640, 360), Image.LANCZOS), z[i]
            a, za = at(q, -1); b, zb = at(p, 0)
            row = side(a, b, gap=6); d = ImageDraw.Draw(row); f = ImageFont.load_default(size=20)
            d.rectangle([0, 0, row.width, 28], fill=(0, 0, 0))
            d.text((8, 4), f"join {k}  {q['id']}|{p['id']}  at {t_cut / fps:6.2f}s (frame {t_cut})   zoom {za:.3f} | {zb:.3f}", fill=(255, 230, 0), font=f)
            rows.append(row)
        t_cut += n
    if rows:
        stack(*rows, gap=8).save(os.path.join(out, "4-joins.jpg"), quality=88)
    print(f"→ {out}")
    for k, v in best.items():
        print(f"  {k}: piece {v[0]['id']} frame {v[1]} zoom {v[2]:.3f} crop {v[3][2]:.0f} px")


if __name__ == "__main__":
    main()
