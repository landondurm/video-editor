"""graphic-heavy's design vocabulary (De_rtGsTuH5 and its siblings): one function per MOVE. Each move takes the beat's own
spoken words (from the transcript) plus the plan's params (icons, labels, real images), never a previous job's graphics.
Look: flat off-white page (#FCFCFC), the speaker cut out in colour, tight head-and-shoulders; orange #E85416; grotesk set
tight (Inter); serif numerals (Playfair); italic serif (Instrument Serif); handwriting (Caveat); colourful 3D icons.
MOVES[name] = {"fn", "use"} — "use" is the when-to-use line (mirrored in presets/styles/graphic-heavy/STYLE.md)."""
import math, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PAGE, OR, ORL, INK, WHITE = (252, 252, 252), (232, 84, 22), (245, 150, 105), (22, 22, 22), (255, 255, 255)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
_F = {}
def FT(n, s, ax=None):
    k = (n, int(s), tuple(ax) if ax else None)
    if k not in _F:
        f = ImageFont.truetype(f"{REPO}/assets/fonts/{n}", int(s))
        if ax: f.set_variation_by_axes(ax)
        _F[k] = f
    return _F[k]
GB, GK, SERIF, ISERIF, HAND = "Inter-Bold.otf", "Inter-Black.otf", "PlayfairDisplay[wght].ttf", "InstrumentSerif-Italic.ttf", "Caveat[wght].ttf"
_I = {}
def ICON(n, s):
    k = (n, int(s))
    if k not in _I: _I[k] = Image.open(f"{REPO}/assets/icons3d/{n}_3d.png").convert("RGBA").resize((int(s), int(s)), Image.LANCZOS)
    return _I[k]
ease = lambda p: 1 - (1 - min(max(p, 0), 1)) ** 3

class Ctx:
    def __init__(s, words, job, spk, W, H): s.words, s.job, s.spk, s.W, s.H = words, job, spk, W, H
    def beat_words(s, b): return [w for w in s.words if b["t0"] - 0.02 <= w["s"] < b["t1"] - 0.02]
    def said(s, b, t): return [w for w in s.beat_words(b) if w["s"] <= t + 0.01]
    def img(s, p): return Image.open(p if os.path.isabs(p) else os.path.join(s.job, p)).convert("RGB")
    def page(s): return Image.new("RGB", (s.W, s.H), PAGE)
    def footage(s, t, hair_y, bw=False):                                          # the speaker's own shot, uncut (room kept)
        Mx = s.spk.M(hair_y); s.chin = s.spk.chin(Mx); fr, _ = s.spk.warp(Mx, bw); return Image.fromarray(fr.clip(0, 255).astype(np.uint8))
    def clip(s, path, at, fx=0.5):                                                # next frame of a b-roll clip (read in order, base fps)
        k = (path, at)
        if not hasattr(s, "_clips"): s._clips = {}
        if k not in s._clips:
            vf = f"scale=-2:{s.H},crop={s.W}:{s.H}:(iw-{s.W})*{fx}:0,fps={getattr(s, 'fps', 30)}"
            s._clips[k] = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(at), "-i", path if os.path.isabs(path) else os.path.join(s.job, path),
                                            "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            s._last = {}
        b = s._clips[k].stdout.read(s.W * s.H * 3)
        if len(b) == s.W * s.H * 3: s._last[k] = np.frombuffer(b, np.uint8).reshape(s.H, s.W, 3)
        return s._last.get(k, np.zeros((s.H, s.W, 3), np.uint8))
    def cutout(s, t, hair_y, bg_fn=None, bw=False):
        Mx = s.spk.M(hair_y); s.chin = s.spk.chin(Mx); fr, m = s.spk.warp(Mx, bw); s.spk.check(t, m); bg = s.page()
        if bg_fn: bg_fn(bg)
        return Image.fromarray((np.asarray(bg, np.float32) * (1 - m) + fr * m).clip(0, 255).astype(np.uint8))

up = lambda w: w["w"].upper().strip(",.?!")
def tight(d, xy, text, font, fill, track=-0.035):
    x, y = xy
    for ch in text: d.text((x, y), ch, font=font, fill=fill); x += d.textlength(ch, font=font) + track * font.size
    return x
def tw(d, text, font, track=-0.035): return sum(d.textlength(c, font=font) for c in text) + track * font.size * len(text)
def row(d, words, y, size, col, W=1080):                                         # the word row: a centred phrase
    if not words: return
    f = FT(GB, size); sp = size * 0.45; total = sum(tw(d, w, f) for w in words) + sp * (len(words) - 1); x = (W - total) / 2
    for w in words: x = tight(d, (x, y), w, f, col) + sp
def giant(im, text, y, size, col=OR, W=1080):
    d = ImageDraw.Draw(im)
    while tw(d, text, FT(GK, size), -0.05) > 1040 and size > 80: size -= 6
    f = FT(GK, size); bb = d.textbbox((0, 0), text, font=f); tight(d, ((W - tw(d, text, f, -0.05)) / 2, y - bb[1]), text, f, col, -0.05)
def soft(im, draws):                                                             # captions on the chest: letters + soft shadow, no box
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); tx = Image.new("RGBA", im.size, (0, 0, 0, 0)); ds, dt = ImageDraw.Draw(sh), ImageDraw.Draw(tx)
    for (x, y, text, font, col, track) in draws: tight(ds, (x, y + 3), text, font, (0, 0, 0, 170), track); tight(dt, (x, y), text, font, col + (255,), track)
    sh = sh.filter(ImageFilter.GaussianBlur(10)); im.paste(sh, (0, 0), sh); im.paste(tx, (0, 0), tx)
def chest(c, im, lines, x=90):                                                   # [(text, font, size, colour, track)], under the chin
    need = sum(sz * 1.12 for _, _, sz, _, _ in lines); y0 = min(max(1090, c.chin + 24), 1620 - 0.75 * need)        # never below the safe line
    k = max(0.75, min(1, (1620 - y0) / need)) if need else 1
    dr, y = [], y0
    for text, fn, sz, col, tr in lines:
        if text: dr.append((x, y, text, FT(fn, sz * k), col, tr))
        y += sz * k * 1.12
    soft(im, dr)
def brush(text, size, rot=-2):
    f = FT(GK, size); dd = ImageDraw.Draw(Image.new("L", (1, 1))); w_ = int(tw(dd, text, f, -0.03)); bw, bh = w_ + 80, int(size * 1.3)
    m = Image.new("L", (bw, bh), 0); md = ImageDraw.Draw(m); rng = np.random.default_rng(len(text))
    for i in range(52):
        y = rng.integers(4, bh - 4); md.line([(rng.integers(0, 34), y), (bw - rng.integers(0, 34), y + rng.integers(-6, 6))], fill=255, width=int(rng.integers(6, 18)))
    m = m.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 90 else 0)
    im = Image.new("RGBA", (bw, bh), (205, 78, 20, 0)); im.putalpha(m); tight(ImageDraw.Draw(im), (40, (bh - size) / 2 - size * 0.12), text, f, WHITE + (255,), -0.03)
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)
def rimmed(img, w, radius=60, rim=12, col=OR):
    img = img.resize((w, int(img.height * w / img.width)), Image.LANCZOS); bw, bh = w + 2 * rim, img.height + 2 * rim
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); ImageDraw.Draw(out).rounded_rectangle([0, 0, bw - 1, bh - 1], radius, fill=col)
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius - rim, fill=255); out.paste(img, (rim, rim), m); return out
def phone_from(img, w=560, h=1180, bottom=False):                                # a real capture, fit to a phone screen (whole width)
    col = img.resize((w, int(img.height * w / img.width)), Image.LANCZOS); s = Image.new("RGB", (w, h), img.getpixel((img.width // 2, 2)))
    s.paste(col, (0, h - col.height - 40 if bottom else 70)); return s                                         # bottom: a message thread
def hand(d, text, x, y, size=64, col=INK): d.text((x, y), text, font=FT(HAND, size, [600]), fill=col)
def arrow(d, pts, col=INK, w=4):
    d.line(pts, fill=col, width=w, joint="curve"); (x1, y1), (x2, y2) = pts[-2], pts[-1]; a = math.atan2(y2 - y1, x2 - x1)
    for s in (2.5, -2.5): d.line([(x2, y2), (x2 - 26 * math.cos(a + s / 6), y2 - 26 * math.sin(a + s / 6))], fill=col, width=w)
def split(ws, n): return ws[:n], ws[n:]

# ── the moves ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def chest_italic(c, b, t):      # params: lead_n (words in the italic lead-in)
    im = c.cutout(t, 460); lead, main = split(c.said(b, t), b.get("lead_n", 2))
    chest(c, im, [(" ".join(w["w"].lower().strip(".") for w in lead), ISERIF, 104, WHITE, 0), (" ".join(up(w) for w in main), GB, 92, OR, -0.04)]); return im
def chest_caps(c, b, t):        # params: lead_n (words on the white line)
    im = c.cutout(t, 440); lead, main = split(c.said(b, t), b.get("lead_n", 3))
    chest(c, im, [(" ".join(up(w) for w in lead), GB, 76, WHITE, -0.04), (" ".join(up(w) for w in main), GB, 92, OR, -0.05)]); return im
def row_giant(c, b, t):         # params: giant (one spoken word)
    g = b["giant"].upper(); gw = next((w for w in c.beat_words(b) if up(w) == g), None)
    def bg(img):
        d = ImageDraw.Draw(img); row(d, [up(w) for w in c.said(b, t) if up(w) != g], 255, 46, OR)
        if gw is None or t >= gw["s"]: giant(img, g, 335, 300)
    return c.cutout(t, 470, bg)
def bw_corner_giant(c, b, t):   # params: corner (small word), giant (one word)
    def bg(img):
        d = ImageDraw.Draw(img); tight(d, (40, 255), b.get("corner", "").upper(), FT(GB, 44), OR)
        if t >= b["t0"] + 0.15: giant(img, b["giant"].upper(), 300, 320)
    return c.cutout(t, 480, bg, bw=True)
def icon_row(c, b, t):          # params: icons (2-4 Fluent names)
    im = c.cutout(t, 480); ics = b["icons"]; step = 1080 / len(ics)
    for j, n in enumerate(ics):
        a = ease((t - b["t0"] - j * 0.08) / 0.15)
        if a > 0: ic = ICON(n, 190 * (0.8 + 0.2 * a)); im.paste(ic, (int(j * step + (step - ic.width) / 2), int(220 + (190 - ic.height) / 2)), ic)
    lines, cur, f = [], [], FT(GB, 64); dd = ImageDraw.Draw(im)
    for w in c.said(b, t):
        if cur and tw(dd, " ".join(cur + [up(w)]), f, -0.04) > 880: lines.append(cur); cur = []
        cur.append(up(w))
    if cur: lines.append(cur)
    chest(c, im, [(" ".join(l), GB, 64, WHITE, -0.04) for l in lines[-2:]]); return im
def tiles(c, b, t):             # params: label, items (≤ 9)
    k = t - b["t0"]; im = c.page(); d = ImageDraw.Draw(im); f = FT(GB, 74); lab = b["label"]; w_ = tw(d, lab, f)
    tight(d, ((1080 - w_) / 2, 440), lab, f, OR); d.arc([(1080 - w_) / 2 - 70, 405, (1080 + w_) / 2 + 80, 545], 190, 520, fill=OR, width=4)
    items = b["items"]; n = len(items); cols = 2 if n in (2, 4) else 3; gap = 24; size = (1000 - gap * (cols - 1)) / cols   # tiles fill the width
    x0 = (1080 - cols * size - gap * (cols - 1)) / 2; step = min(0.12, 0.7 * (b["t1"] - b["t0"]) / max(n, 1))
    fs = int(size * 0.2)
    while max(tw(d, it, FT(GB, fs)) for it in items) > size * 0.86: fs -= 2                                        # one size for every tile
    f2 = FT(GB, fs)
    for i, it in enumerate(items):
        cc, r = i % cols, i // cols; a = ease((k - i * step) / 0.12); s_ = 0.8 + 0.2 * a
        if a <= 0: continue
        cx, cy = x0 + cc * (size + gap) + size / 2, 600 + r * (size + gap) + size / 2; h = size / 2 * s_
        d.rectangle([cx - h, cy - h, cx + h, cy + h], fill=OR); tight(d, (cx - tw(d, it, f2) / 2, cy - fs * 0.62), it, f2, WHITE)
    return im
def phone(c, b, t):             # params: image (a real capture; crop; or thread [header crop, bubble crop]) — or list: [[title, sub, right], …] revealed on the beat
    k = t - b["t0"]; im = c.page()
    if b.get("thread"):                                                            # a message thread: header crop on top, bubble crop at the bottom
        src = c.img(b["image"]); top, bub = (src.crop(tuple(r)) for r in b["thread"]); scr = Image.new("RGB", (560, 1180), src.getpixel((src.width // 2, src.height // 2)))
        top = top.resize((560, int(top.height * 560 / top.width)), Image.LANCZOS); bub = bub.resize((560, int(bub.height * 560 / bub.width)), Image.LANCZOS)
        scr.paste(top, (0, 70)); scr.paste(bub, (0, int(1180 - bub.height - 60 - (1 - ease((k - 0.15) / 0.2)) * -40)))
    elif b.get("image"): src = c.img(b["image"]); scr = phone_from(src.crop(tuple(b["crop"])) if b.get("crop") else src, bottom=b.get("align") == "bottom")
    else:
        scr = Image.new("RGB", (560, 1180), (18, 18, 20)); d = ImageDraw.Draw(scr); d.text((36, 110), b.get("title", ""), font=FT(GB, 60), fill=WHITE)
        for j, (ti, su, ri) in enumerate(b["list"]):
            a = ease((k - j * (b["t1"] - b["t0"]) / (len(b["list"]) + 1)) / 0.14)
            if a <= 0: continue
            y = 230 + j * 140 + (1 - a) * 40; d.ellipse([36, y, 116, y + 80], fill=(70, 70, 74)); d.text((60, y + 16), ti[:1], font=FT(GB, 42), fill=WHITE)
            d.text((140, y + 6), ti, font=FT(GB, 40), fill=WHITE); d.text((140, y + 54), su, font=FT(GB, 28), fill=(150, 150, 155)); d.text((420, y + 20), ri, font=FT(GB, 28), fill=(150, 150, 155))
    ph = rimmed(scr, 760, 90, 14); im.paste(ph, ((1080 - ph.width) // 2, int(150 + (1 - ease(k / 0.12)) * 80)), ph); return im
def brush_banner(c, b, t):      # params: kicker, lines [[text, word-it-lands-on]], note (handwriting), image (phone capture, optional)
    k = t - b["t0"]; im = c.page(); d = ImageDraw.Draw(im); tight(d, (90, 470), b.get("kicker", "").upper(), FT(GB, 54), OR); ws = c.beat_words(b)
    for j, (txt, on) in enumerate(b["lines"]):
        at = next((w["s"] for w in ws if up(w) == on.upper()), b["t0"] + j * 0.2)
        if t >= at: br = brush(txt.upper(), 150); im.paste(br, (70 + j * 40, 540 + j * 170), br)
    if b.get("note") and k > 0.4: hand(d, b["note"], 420, 900, 72, OR)
    if b.get("image"): ph = rimmed(phone_from(c.img(b["image"])), 760, 90, 14); im.paste(ph, (-40, int(1120 + (1 - ease(k / 0.25)) * 300)), ph)
    return im
def fanned_phones(c, b, t):     # params: images (2-3 real captures)
    imgs = [c.img(p) for p in b["images"]][:3]
    def bg(img):
        for j, (ang, x, y) in enumerate(((14, -150, 120), (0, 330, -80), (-14, 790, 120))[:len(imgs)]):
            cd = rimmed(phone_from(imgs[j], 420, 880), 420, 60, 10, (40, 40, 44)).rotate(ang, expand=True, resample=Image.BICUBIC)
            img.paste(cd, (x, int(y + (1 - ease((t - b["t0"]) / 0.2)) * 60)), cd)
    im = c.cutout(t, 480, bg); chest(c, im, [("   ".join(up(w) for w in c.said(b, t)[-4:]), GB, 54, WHITE, -0.03)]); return im
def ring(c, b, t):              # params: title (2 lines), nodes [[label, icon]] (4-6)
    k = t - b["t0"]; im = c.page(); d = ImageDraw.Draw(im); cx, cy, R = 540, 900, 400; nodes = b["nodes"]; n = len(nodes)
    pts = [(cx + R * math.cos(math.radians(-90 + i * 360 / n)), cy + R * math.sin(math.radians(-90 + i * 360 / n))) for i in range(n)]
    for i in range(1, n):
        if ease((k - 0.05 - i * 0.06) / 0.1) > 0: d.line([pts[i - 1], pts[i]], fill=INK, width=3)
    t1, t2 = b["title"]; f = FT(GB, 78); tight(d, (cx - tw(d, t1, f) / 2, cy - 90), t1, f, OR); tight(d, (cx - tw(d, t2, f) / 2, cy), t2, f, ORL)
    for i, ((lab, ic), (x, y)) in enumerate(zip(nodes, pts)):
        a = ease((k - 0.05 - i * 0.06) / 0.1)
        if a <= 0: continue
        s_ = 0.7 + 0.3 * a; w_, h_ = 270 * s_, 200 * s_; d.rounded_rectangle([x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2], 22, fill=OR)
        icn = ICON(ic, 70 * s_); im.paste(icn, (int(x - icn.width / 2), int(y - h_ / 2 + 18)), icn)
        f2 = FT(GB, 34 * s_); d.text((x - d.textlength(lab, font=f2) / 2, y + h_ / 2 - 58 * s_), lab, font=f2, fill=WHITE)
    return im
def numeral(c, b, t):           # params: number (string); the italic across it = the beat's spoken words
    k = t - b["t0"]; im = Image.new("RGB", (1080, 1920), OR); d = ImageDraw.Draw(im); num = b["number"]
    size = 1500
    while d.textlength(num, font=FT(SERIF, size, [800])) > 960: size -= 20                                         # fits the frame width
    f = FT(SERIF, size * (0.9 + 0.1 * ease(k / 0.3)), [800]); w_ = d.textlength(num, font=f); bb = d.textbbox((0, 0), num, font=f)
    d.text(((1080 - w_) / 2, 960 - (bb[1] + bb[3]) / 2), num, font=f, fill=WHITE)
    words = " ".join(w["w"].lower().strip(".,") for w in c.said(b, t) if w["w"].strip(".,") != num); fi = FT(ISERIF, 110)
    if words: d.text(((1080 - d.textlength(words, font=fi)) / 2 + (1 - ease(k / 0.3)) * 120, 900), words, font=fi, fill=(120, 30, 5))
    return im

def arrow_label(c, b, t):       # params: top (small white caps), label (orange block caps), label_word; arrow drawn to the head
    k = t - b["t0"]; im = c.footage(t, b.get("hair_y", 520)); d = ImageDraw.Draw(im); on = next((w["s"] for w in c.beat_words(b) if up(w) == b.get("label_word", "").upper()), b["t0"])
    if t < on - 0.05: return im
    a = ease((t - on) / 0.15); x0, y0 = 70, 330
    ft, fl = FT(GB, 64), FT(GK, 104); tight(d, (x0 + 6, y0 - 70 + (1 - a) * 20), b.get("top", "").upper(), ft, WHITE, -0.05)
    lw = tw(d, b["label"].upper(), fl, -0.05); d.rectangle([x0, y0, x0 + (lw + 24) * a, y0 + 112], fill=OR)
    if a > 0.6: tight(d, (x0 + 12, y0 - 8), b["label"].upper(), fl, WHITE, -0.05)
    hx, hy = c.spk.head_x, b.get("hair_y", 520) + 40; sx, sy = x0 + lw * 0.45, y0 + 140; p = ease((t - on - 0.15) / 0.35)   # the hand-drawn arrow
    if p > 0:
        pts = [(sx + (hx - 90 - sx) * u + 60 * math.sin(math.pi * u), sy + (hy - sy) * u) for u in np.linspace(0, p, 24)]
        d.line(pts, fill=WHITE, width=5, joint="curve")
        if p > 0.95: (x1, y1), (x2, y2) = pts[-2], pts[-1]; an = math.atan2(y2 - y1, x2 - x1); [d.line([(x2, y2), (x2 - 30 * math.cos(an + s_), y2 - 30 * math.sin(an + s_))], fill=WHITE, width=5) for s_ in (0.5, -0.5)]
    return im
def name_pill(c, b, t):         # params: name, name_word (the pill pops on it); the beat's words build in the word row above
    im = c.cutout(t, 470, lambda img: row(ImageDraw.Draw(img), [up(w) for w in c.said(b, t)], 255, 46, OR)); d = ImageDraw.Draw(im)
    on = next((w["s"] for w in c.beat_words(b) if up(w) == b.get("name_word", "").upper()), b["t0"] + 0.2)
    if t >= on:
        a = ease((t - on) / 0.12); f = FT(GB, 54 * (0.85 + 0.15 * a)); nm = b["name"].upper(); w_ = tw(d, nm, f, -0.03) + 70; y = min(max(1090, c.chin + 40), 1540)
        d.rounded_rectangle([540 - w_ / 2, y, 540 + w_ / 2, y + f.size * 1.5], f.size * 0.75, fill=OR); tight(d, (540 - w_ / 2 + 35, y + f.size * 0.2), nm, f, WHITE, -0.03)
    return im
TINT = {"teal": (np.array([0.55, 0.82, 0.88]), np.array([8, 36, 46]), (90, 150, 160)), "warm": (np.array([1.0, 0.72, 0.5]), np.array([40, 18, 6]), (250, 190, 150))}
def broll(c, b, t):             # params: video (the job's own footage), at (s), fx (crop 0-1), tint teal|warm, words (italic, 1-2 lines), tag, tag_word
    k = t - b["t0"]; mul, add, wc = TINT[b.get("tint", "teal")]; fr = c.clip(b["video"], b.get("at", 0), b.get("fx", 0.5)).astype(np.float32)
    g = fr.mean(2, keepdims=True); fr = (0.45 * g + 0.55 * fr) * mul * 0.92 + add; z = 1 + 0.04 * min(k, 2) / 2
    im = Image.fromarray(fr.clip(0, 255).astype(np.uint8)); im = im.resize((int(1080 * z), int(1920 * z)), Image.BILINEAR).crop((int(540 * z - 540), int(960 * z - 960), int(540 * z + 540), int(960 * z + 960)))
    d = ImageDraw.Draw(im); fi = FT(ISERIF, 170); lines = b["words"] if isinstance(b["words"], list) else [b["words"]]
    for j, l in enumerate(lines):
        a = ease((k - j * 0.12) / 0.25); lw_ = d.textlength(l, font=fi); d.text(((1080 - lw_) / 2 + (j - 0.5) * 60, 300 + j * 120 + (1 - a) * 30), l, font=fi, fill=wc)
    on = next((w["s"] for w in c.beat_words(b) if up(w) == b.get("tag_word", "").upper()), b["t0"] + 0.3)
    if b.get("tag") and t >= on:
        f = FT(GB, 64); tg = b["tag"].upper(); w_ = tw(d, tg, f, -0.04) + 50; y = 300 + len(lines) * 120 + 150
        d.rectangle([540 - w_ / 2, y, 540 + w_ / 2, y + 86], fill=OR); tight(d, (540 - w_ / 2 + 25, y + 4), tg, f, WHITE, -0.04)
    return im

MOVES = {
 "chest_italic":   {"fn": chest_italic,   "use": "a hook, an address to the viewer, or a line with one emphasis phrase (speaker)"},
 "chest_caps":     {"fn": chest_caps,     "use": "a setup or condition clause; a line that builds to its last words (speaker)"},
 "row_giant":      {"fn": row_giant,      "use": "a sentence with one key noun: the topic word goes giant behind the head (speaker)"},
 "bw_corner_giant": {"fn": bw_corner_giant, "use": "a declaration or identity line, a punchy short word or a number word (speaker, B&W)"},
 "icon_row":       {"fn": icon_row,       "use": "naming 2-4 tools, channels, services or features (speaker + icons)"},
 "tiles":          {"fn": tiles,          "use": "a count of equal units (days, weeks, steps, pages, cities) or a short list of equal items (full page)"},
 "phone":          {"fn": phone,          "use": "something that happens on a phone or a product screen: a real capture, calls, texts, a notification (full page)"},
 "brush_banner":   {"fn": brush_banner,   "use": "the product's claim or promise, a name or a slogan (full page; optional phone with a real capture)"},
 "fanned_phones":  {"fn": fanned_phones,  "use": "many outputs or examples (pages, posts, sites) shown as several real captures (speaker)"},
 "ring":           {"fn": ring,           "use": "a system or hub with parts (a dashboard, an ecosystem, channels feeding one thing) (full page)"},
 "numeral":        {"fn": numeral,        "use": "one key number (a time, a count, a price, a step number) (full page, solid orange)"},
 "arrow_label":    {"fn": arrow_label,    "use": "who someone is: a role, an age, a title, pointed at the speaker with a hand-drawn arrow (his own shot)"},
 "name_pill":      {"fn": name_pill,      "use": "a name the line is about (a person, a brand, a source) as an orange pill on the chest (speaker)"},
 "broll":          {"fn": broll,          "use": "a step or scene of the process, on graded b-roll of the job's own footage, italic words + an orange tag"},
}
