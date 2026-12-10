"""nick-saraev look A "cream card" (DgnPxSBIbso): one function per MOVE, filled per beat from the transcript and the plan's
params (icons, labels, real captures), never a previous job's graphics. Cream page with leaf shadows; white cards with
terracotta borders; serif-italic accents; colourful 3D icons; his bordered speaker box with the head breaking out over the
top; full-face cuts; captions dark with the coming words grey. MOVES[name] = {"fn", "use", "speaker"}."""
import math, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CREAM, TC, INK, GREYW, CARD, SOFT, GREEN, RED = (249, 249, 244), (217, 119, 90), (28, 28, 30), (178, 178, 172), (255, 255, 255), (253, 241, 236), (40, 170, 90), (230, 70, 60)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
_F, _I = {}, {}
def FT(n, s):
    k = (n, int(s))
    if k not in _F: _F[k] = ImageFont.truetype(f"{REPO}/assets/fonts/{n}", int(s))
    return _F[k]
def ICON(n, s):
    k = (n, int(s))
    if k not in _I: _I[k] = Image.open(f"{REPO}/assets/icons3d/{n}_3d.png").convert("RGBA").resize((int(s), int(s)), Image.LANCZOS)
    return _I[k]
SB, SR, IS = "Inter-Bold.otf", "Inter-Regular.otf", "InstrumentSerif-Italic.ttf"
ease = lambda p: 1 - (1 - min(max(p, 0), 1)) ** 3
W, H = 1080, 1920

def _bg():
    im = Image.new("RGB", (W, H), CREAM); sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh); rng = np.random.default_rng(3)
    for i in range(14):
        cx, cy, r = rng.integers(-100, W + 100), rng.integers(-80, 260), rng.integers(70, 170); d.ellipse([cx - r, cy - r * 0.45, cx + r, cy + r * 0.45], fill=40)
    sh = sh.filter(ImageFilter.GaussianBlur(38)); return np.asarray(im, np.float32) * (1 - np.asarray(sh, np.float32)[..., None] / 255 * 0.35)
BG = _bg(); STUDIO = np.linspace(np.array([172, 174, 177], np.float32), np.array([112, 114, 118], np.float32), H)[:, None, :].repeat(W, 1)
BX = (40, 1440, 1040, 1990)
_bm = np.zeros((H, W), np.uint8); cv2.rectangle(_bm, (BX[0] + 34, BX[1]), (BX[2] - 34, H), 255, -1); cv2.rectangle(_bm, (BX[0], BX[1] + 34), (BX[2], H), 255, -1)
for _x in (BX[0] + 34, BX[2] - 34): cv2.circle(_bm, (_x, BX[1] + 34), 34, 255, -1)
BOXM = _bm.astype(np.float32)[..., None] / 255
ABOVE = np.zeros((H, W, 1), np.float32); ABOVE[:BX[1] + 4] = 1                 # the head may break out anywhere above the box (never cropped)
REACH = np.clip(BOXM + ABOVE, 0, 1)
_g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(_g).rounded_rectangle(BX, 34, outline=TC + (150,), width=16)
BORDER = _g.filter(ImageFilter.GaussianBlur(10)); ImageDraw.Draw(BORDER).rounded_rectangle(BX, 34, outline=TC + (255,), width=5)

class Ctx:
    def __init__(s, words, job, spk, W_, H_): s.words, s.job, s.spk = words, job, spk
    def beat_words(s, b): return [w for w in s.words if b["t0"] - 0.02 <= w["s"] < b["t1"] - 0.02]
    def img(s, p): return Image.open(p if os.path.isabs(p) else os.path.join(s.job, p)).convert("RGB")
    def boxed(s, t):                                                              # cream page + his bordered box, head out of the top
        fr, m = s.spk.warp(s.spk.M(1170, H + 60)); s.spk.check(t, m, REACH); base = BG * (1 - BOXM) + STUDIO * BOXM
        im = Image.fromarray(base.astype(np.uint8)); im.paste(BORDER, (0, 0), BORDER)
        return Image.fromarray((np.asarray(im, np.float32) * (1 - m * REACH) + fr * m * REACH).astype(np.uint8))
    def page(s): return Image.fromarray(BG.astype(np.uint8))
    def captions(s, im, t, y=990, light=False):
        pages, cur = [], []
        for w in s.words:
            cur.append(w)
            if len(cur) == 3 or w["w"][-1:] in ".,?!": pages.append(cur); cur = []
        if cur: pages.append(cur)
        pg = next((p for p in pages if p[0]["s"] - 0.05 <= t < p[-1]["e"] + 0.25), None)
        if not pg: return
        d = ImageDraw.Draw(im); f = FT(SB, 70); txt = [w["w"].strip(",.?!") for w in pg]; tw = sum(d.textlength(x, font=f) for x in txt) + 18 * (len(txt) - 1); x = (W - tw) / 2
        for w, s_ in zip(pg, txt):
            on = w["s"] <= t + 0.01
            if light: d.text((x, y + 3), s_, font=f, fill=(0, 0, 0), stroke_width=2, stroke_fill=(0, 0, 0))
            d.text((x, y), s_, font=f, fill=((255, 255, 255) if on else (205, 205, 205)) if light else (INK if on else GREYW)); x += d.textlength(s_, font=f) + 18

def card(w, h, r=26, border=TC, bw=4, fill=CARD):
    c = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); s = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle([30, 40, 30 + w, 40 + h], r, fill=border + (80,)); c = Image.alpha_composite(c, s.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(c).rounded_rectangle([30, 30, 30 + w, 30 + h], r, fill=fill, outline=border, width=bw); return c, 30
def put(im, layer, x, y, k, zoom=0.03):
    a = ease(k / 0.2); s = 1 + zoom * min(max(k, 0), 2.0) / 2.0; l = layer.resize((int(layer.width * s), int(layer.height * s)), Image.BILINEAR)
    if a < 1: l.putalpha(Image.eval(l.getchannel("A"), lambda v: int(v * a)))
    im.paste(l, (int(x - (l.width - layer.width) / 2), int(y - (l.height - layer.height) / 2 + (1 - a) * 24)), l)
def cursor(d, x, y, press=False):
    s = 1.4 * (0.88 if press else 1); A = [(0, 0), (0, 34), (9, 26), (15, 40), (21, 37), (15, 24), (27, 24)]
    pts = [(x + px * s, y + py * s) for px, py in A]; d.polygon([(px + 2, py + 3) for px, py in pts], fill=(80, 80, 80)); d.polygon(pts, fill=(255, 255, 255), outline=INK, width=2)
def check(d, x, y, s, col): d.line([(x, y + s * 0.5), (x + s * 0.38, y + s * 0.85), (x + s, y)], fill=col, width=max(4, int(s / 6)))
def word_time(c, b, word, default):
    return next((w["s"] for w in c.beat_words(b) if w["w"].lower().strip(",.?!") == word.lower()), default)

# ── the moves ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def face(c, b, t):              # his full-face cut
    Mx = c.spk.M(270); fr, m = c.spk.warp(Mx); c.spk.check(t, m); im = Image.fromarray((STUDIO * (1 - m) + fr * m).astype(np.uint8))
    c.captions(im, t, int(min(max(1330, c.spk.chin(Mx) + 30), 1530)), True); return im                            # under the chin
def title_fan(c, b, t):         # params: headline, label, cards [[icon, label]] (4-6), chip (optional, lands on chip_word)
    im = c.boxed(t); d = ImageDraw.Draw(im); f = FT(SB, 74); fi = FT(IS, 96); k = t - b["t0"]
    l1 = b["headline"]; d.text(((W - d.textlength(l1, font=f)) / 2, 200), l1, font=f, fill=INK)
    lab = b["label"]; lw = d.textlength(lab, font=fi); x0 = (W - lw) / 2 - 28; d.rectangle([x0, 300, x0 + lw + 56, 418], fill=TC); d.text((x0 + 28, 304), lab, font=fi, fill=(255, 255, 255))
    cards = b["cards"]; n = len(cards); step = min(158, 960 / n)
    for i, (ic, cl) in enumerate(cards):
        lift = 22 * ease((k - 0.3 - i * 0.3) / 0.12) * (1 - ease((k - 0.6 - i * 0.3) / 0.2))
        cc, o = card(180, 270, 22, TC, 5); cd = ImageDraw.Draw(cc); cd.text((o + 16, o + 4), str(i + 1), font=FT(IS, 76), fill=TC)
        icn = ICON(ic, 120); cc.paste(icn, (o + 30, o + 82), icn); f3 = FT(SB, 30 if len(cl) < 8 else 24); cd.text((o + 90 - cd.textlength(cl, font=f3) / 2, o + 220), cl, font=f3, fill=INK)
        cc = cc.rotate((i - (n - 1) / 2) * 6, expand=True, resample=Image.BICUBIC); im.paste(cc, (int(540 - n * step / 2 + i * step - (cc.width - 240) / 2 - 20), int(470 + abs(i - (n - 1) / 2) * 16 - lift)), cc)
    if b.get("chip") and t >= word_time(c, b, b.get("chip_word", ""), b["t0"] + 0.6):
        f2 = FT(SB, 34); cw = d.textlength(b["chip"], font=f2) + 70; d.rounded_rectangle([(W - cw) / 2, 828, (W + cw) / 2, 888], 30, fill=INK)
        d.ellipse([(W - cw) / 2 + 22, 848, (W - cw) / 2 + 44, 870], fill=RED); d.text(((W - cw) / 2 + 54, 838), b["chip"], font=f2, fill=(255, 255, 255))
    c.captions(im, t); return im
def flow(c, b, t):              # params: header, accent, pill, icon, nodes [[icon, label, sub, lights-on-word]] (3)
    im = c.boxed(t); k = t - b["t0"]; cc, o = card(980, 700); cd = ImageDraw.Draw(cc); ic = ICON(b.get("icon", "sparkles"), 74); cc.paste(ic, (o + 40, o + 36), ic)
    f = FT(SB, 50); cd.text((o + 130, o + 48), b["header"], font=f, fill=INK); x = o + 130 + cd.textlength(b["header"] + " ", font=f); cd.text((x, o + 34), b.get("accent", ""), font=FT(IS, 68), fill=TC)
    if b.get("pill"): cd.rounded_rectangle([o + 790, o + 52, o + 950, o + 112], 30, fill=INK); cd.text((o + 810, o + 62), b["pill"], font=FT(SB, 34), fill=(255, 255, 255))
    for i, (icn_, lab, sub, on_w) in enumerate(b["nodes"]):
        on = t >= word_time(c, b, on_w, b["t0"] + 0.15 + i * 0.25); cx = o + 175 + i * 315; cy = o + 340
        if i: cd.line([(cx - 315 + 120, cy), (cx - 120, cy)], fill=TC if on else (225, 222, 216), width=6)
        cd.ellipse([cx - 115, cy - 115, cx + 115, cy + 115], fill=SOFT if on else (247, 246, 242), outline=TC if on else (222, 220, 214), width=6)
        cd.ellipse([cx - 109, cy - 120, cx - 51, cy - 62], fill=INK); cd.text((cx - 91, cy - 112), str(i + 1), font=FT(SB, 34), fill=(255, 255, 255))
        ii = ICON(icn_, 130 if on else 110); cc.paste(ii, (int(cx - ii.width / 2), int(cy - ii.height / 2)), ii)
        cd.text((cx - cd.textlength(lab, font=FT(SB, 46)) / 2, cy + 140), lab, font=FT(SB, 46), fill=INK if on else GREYW); cd.text((cx - cd.textlength(sub, font=FT(SR, 32)) / 2, cy + 196), sub, font=FT(SR, 32), fill=GREYW)
    put(im, cc, 20, 200, k + 0.3); c.captions(im, t); return im
def offset(c, b, t):            # params: small {icon, title, sub}, dark {title, rows, chip, chip_word}, corner_icon — no speaker
    im = c.page(); k = t - b["t0"]; s = b["small"]; c1, o = card(520, 420); c1d = ImageDraw.Draw(c1); ic = ICON(s["icon"], 200); c1.paste(ic, (o + 160, o + 60), ic)
    c1d.text((o + 40, o + 300), s["title"], font=FT(SB, 38), fill=INK); c1d.text((o + 40, o + 352), s.get("sub", ""), font=FT(SR, 32), fill=GREYW); put(im, c1, 60, 260, k, 0.02)
    dk = b["dark"]; c2, o2 = card(620, 520, 26, TC, 4, (30, 30, 34)); c2d = ImageDraw.Draw(c2); c2d.text((o2 + 600 - c2d.textlength(dk["title"], font=FT(SB, 34)), o2 + 24), dk["title"], font=FT(SB, 34), fill=(255, 255, 255))
    for j, r in enumerate(dk.get("rows", [])[:5]):
        a = ease((k - 0.2 - j * 0.12) / 0.15); c2d.rounded_rectangle([o2 + 40, o2 + 100 + j * 70, o2 + 580, o2 + 152 + j * 70], 14, fill=(52, 52, 58)); c2d.text((o2 + 60, o2 + 108 + j * 70), r, font=FT(SB, 32), fill=tuple(int(110 + 145 * a) for _ in range(3)))
    if dk.get("chip") and t >= word_time(c, b, dk.get("chip_word", ""), b["t1"] - 0.5):
        c2d.rounded_rectangle([o2 + 40, o2 + 460, o2 + 40 + c2d.textlength(dk["chip"], font=FT(SB, 30)) + 44, o2 + 506], 23, fill=(70, 30, 26)); c2d.text((o2 + 62, o2 + 466), dk["chip"], font=FT(SB, 30), fill=(255, 160, 140))
    put(im, c2, 380, 640, k - 0.15, 0.02)
    if b.get("corner_icon"): ci = ICON(b["corner_icon"], 150); im.paste(ci, (830, 220), ci)
    c.captions(im, t, 1330); return im
def app_dropdown(c, b, t):      # params: icon, name, button, button_word, items [[label, word]] (≤ 5)
    im = c.boxed(t); k = t - b["t0"]; cc, o = card(980, 700); cd = ImageDraw.Draw(cc); ic = ICON(b["icon"], 64); cc.paste(ic, (o + 36, o + 30), ic)
    cd.text((o + 120, o + 38), b["name"], font=FT(SB, 50), fill=INK); tb = word_time(c, b, b.get("button_word", ""), b["t0"] + 0.35); pressed = tb <= t < tb + 0.13
    cd.rounded_rectangle([o + 700, o + 30, o + 940, o + 104], 18, fill=(190, 98, 72) if pressed else TC); bf = FT(SB, 42); cd.text((o + 820 - cd.textlength(b["button"], font=bf) / 2, o + 44), b["button"], font=bf, fill=(255, 255, 255))
    cd.rounded_rectangle([o + 40, o + 150, o + 940, o + 660], 18, fill=(250, 249, 246), outline=(232, 228, 222), width=2); cd.rounded_rectangle([o + 80, o + 200, o + 560, o + 236], 12, fill=(40, 40, 44))
    for j in range(4): cd.rounded_rectangle([o + 80, o + 270 + j * 46, o + 900 - j * 90, o + 296 + j * 46], 10, fill=(225, 222, 216))
    for j, h_ in enumerate((70, 110, 90, 150, 200)):
        g = ease((k - 0.3 - j * 0.07) / 0.2) * h_; cd.rounded_rectangle([o + 80 + j * 90, o + 620 - g, o + 150 + j * 90, o + 620], 8, fill=TC if j == 4 else (240, 205, 192))
    if t >= tb + 0.05:
        dd, od = card(420, 74 * len(b["items"]) + 34, 18, (226, 222, 216), 2); ddd = ImageDraw.Draw(dd)
        for j, (lab, w_) in enumerate(b["items"]):
            at = word_time(c, b, w_, tb + 0.12 + j * 0.12); y = od + 26 + j * 74
            if t >= at: ddd.rounded_rectangle([od + 12, y - 8, od + 408, y + 58], 14, fill=SOFT); check(ddd, od + 30, y + 8, 36, TC)
            ddd.text((od + 90, y + 2), lab, font=FT(SB, 40), fill=INK if t >= at else GREYW)
        cc.paste(dd, (o + 520, o + 110), dd)
    put(im, cc, 20, 200, k + 0.3); d = ImageDraw.Draw(im); tx, ty = 20 + o + 820, 200 + o + 70; p = ease((k - 0.05) / 0.3); cx, cy = 900 + (tx - 900) * p, 1000 + (ty - 1000) * p
    if t >= tb + 0.15: p2 = ease((t - tb - 0.15) / 0.3); cx, cy = tx - 120 * p2, ty + 330 * p2
    cursor(d, cx, cy, pressed); c.captions(im, t); return im
def photo_card(c, b, t):        # params: name, chip, image (a real capture), crop [x0,y0,x1,y1] (tight, readable), footer, label
    im = c.boxed(t); k = t - b["t0"]; cc, o = card(980, 700); cd = ImageDraw.Draw(cc); cd.text((o + 40, o + 30), "▢ " + b["name"], font=FT(SB, 40), fill=INK)
    if b.get("chip"):
        cw = cd.textlength(b["chip"], font=FT(SB, 38)) + 90; cd.rounded_rectangle([o + 940 - cw, o + 24, o + 940, o + 88], 32, fill=(232, 246, 236)); cd.ellipse([o + 964 - cw, o + 46, o + 986 - cw, o + 68], fill=GREEN)
        cd.text((o + 1000 - cw, o + 32), b["chip"], font=FT(SB, 38), fill=(30, 120, 60))
    src = c.img(b["image"]); src = src.crop(tuple(b["crop"])) if b.get("crop") else src; z = 1 + 0.06 * ease(k / 0.5)
    hero = src.resize((int(900 * z), int(src.height * 900 / src.width * z)), Image.LANCZOS); ox = (hero.width - 900) // 2; hero = hero.crop((ox, 0, ox + 900, min(hero.height, 500)))
    m = Image.new("L", hero.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, hero.width - 1, hero.height - 1], 18, fill=255); cc.paste(hero, (o + 40, o + 110 + (500 - hero.height) // 2), m)   # short crops sit centred
    cd.text((o + 40, o + 636), b.get("footer", ""), font=FT(SR, 34), fill=GREYW); put(im, cc, 20, 200, k)
    d = ImageDraw.Draw(im); lab = b["label"]; fi = FT(IS, 110); d.text(((W - d.textlength(lab, font=fi)) / 2, 960), lab, font=fi, fill=TC); return im     # the label IS the words here
def repo_card(c, b, t):         # params: url, owner, name, star_word, desc [2 lines], chips [[label, colour]], icon, caption
    im = c.boxed(t); k = t - b["t0"]; cc, o = card(980, 720); cd = ImageDraw.Draw(cc)
    for i, col in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))): cd.ellipse([o + 24 + i * 30, o + 22, o + 44 + i * 30, o + 42], fill=col)
    cd.rounded_rectangle([o + 300, o + 16, o + 680, o + 48], 16, fill=(240, 238, 234)); cd.text((o + 330, o + 18), b["url"], font=FT(SR, 24), fill=GREYW)
    ic = ICON(b["icon"], 70); cc.paste(ic, (o + 36, o + 80), ic); cd.text((o + 120, o + 90), b["owner"], font=FT(SR, 46), fill=GREYW)
    cd.text((o + 120 + cd.textlength(b["owner"] + " ", font=FT(SR, 46)), o + 86), "/ " + b["name"], font=FT(SB, 50), fill=INK)
    starred = t >= word_time(c, b, b.get("star_word", ""), b["t0"] + 0.3); cd.rounded_rectangle([o + 770, o + 86, o + 940, o + 146], 14, fill=SOFT if starred else (248, 247, 244), outline=(222, 218, 210), width=2)
    cd.text((o + 792, o + 94), ("★" if starred else "☆") + " Star", font=FT(SB, 36), fill=TC if starred else INK)
    for j, ln in enumerate(b["desc"]): cd.text((o + 40, o + 180 + j * 52), ln, font=FT(SR, 40), fill=INK)
    for j, (lab, col) in enumerate(b["chips"]):
        x = o + 40 + j * 200; cd.rounded_rectangle([x, o + 300, x + 180, o + 356], 28, fill=(246, 244, 240)); cd.ellipse([x + 18, o + 318, x + 38, o + 338], fill=tuple(col)); cd.text((x + 50, o + 306), lab, font=FT(SB, 32), fill=INK)
    bounce = 1 + 0.1 * math.sin(k * 10) * max(0, 1 - k / 0.6); icn = ICON(b["icon"], 230 * bounce); cc.paste(icn, (int(o + 405 - icn.width / 2), int(o + 400 + (230 - icn.height) / 2)), icn)
    st = ICON("star", 120 if starred else 100); cc.paste(st, (o + 560, o + 470), st); cd.text((o + 490 - cd.textlength(b["caption"], font=FT(SB, 40)) / 2, o + 650), b["caption"], font=FT(SB, 40), fill=INK)
    put(im, cc, 20, 200, k); c.captions(im, t); return im
def compare(c, b, t):           # params: icon, header, chip, left {head, big, tag}, right {head, big, tag}, mark_word, label
    im = c.boxed(t); k = t - b["t0"]; d = ImageDraw.Draw(im); ic = ICON(b["icon"], 120); im.paste(ic, (150, 190), ic)
    d.text((290, 196), b["header"], font=FT(SB, 64), fill=INK)
    if b.get("chip"): cw = d.textlength(b["chip"], font=FT(SB, 32)) + 44; d.rounded_rectangle([290, 276, 290 + cw, 330], 27, fill=INK); d.text((312, 282), b["chip"], font=FT(SB, 32), fill=(255, 255, 255))
    tm = word_time(c, b, b.get("mark_word", ""), b["t1"] - 0.3)
    for j, (side, ok, x, rot) in enumerate(((b["left"], False, 40, 3), (b["right"], True, 545, -3))):
        cc, o = card(470, 520, 22, (226, 222, 216) if not ok else TC, 4); cd = ImageDraw.Draw(cc); cd.text((o + 30, o + 30), side["head"], font=FT(SB, 38), fill=INK)
        cd.text((o + 30, o + 110), side["big"], font=FT(IS, 120), fill=INK if ok else GREYW)
        for r_ in range(3): cd.rounded_rectangle([o + 30, o + 290 + r_ * 50, o + 440 - r_ * 80, o + 318 + r_ * 50], 10, fill=(236, 232, 226))
        cd.rounded_rectangle([o + 30, o + 440, o + 220, o + 492], 26, fill=(250, 232, 226) if not ok else (232, 246, 236)); cd.text((o + 52, o + 446), side["tag"], font=FT(SB, 32), fill=RED if not ok else (30, 120, 60))
        cc = cc.rotate(rot, expand=True, resample=Image.BICUBIC); put(im, cc, x, 400, k - j * 0.15, 0.02)
        if (ok and t >= tm) or (not ok and t >= b["t0"] + 0.25): mk = ICON("check_mark_button" if ok else "cross_mark", 120); im.paste(mk, (x + (360 if ok else 380), 400), mk)
    lab = b["label"]; fi = FT(IS, 108); d.text(((W - d.textlength(lab, font=fi)) / 2, 980), lab, font=fi, fill=TC); return im          # the label IS the words here

def magnifier(c, b, t):         # params: image, crop, target [x,y] in the crop (the thing named), zoom, name, sub, chip, chip_word, label
    im = c.boxed(t); k = t - b["t0"]; cc, o = card(980, 700); cd = ImageDraw.Draw(cc)
    src = c.img(b["image"]); src = src.crop(tuple(b["crop"])) if b.get("crop") else src; sc = 900 / src.width
    hero = src.resize((900, int(src.height * sc)), Image.LANCZOS).crop((0, 0, 900, 520)); m = Image.new("L", hero.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 899, 519], 18, fill=255); cc.paste(hero, (o + 40, o + 30), m)
    tx, ty = b["target"][0] * sc, b["target"][1] * sc; p = ease((k - 0.1) / 0.6); lx, ly = 450 + (tx - 450) * p, 260 + (ty - 260) * p   # the loupe travels to it
    lx += 8 * math.sin(k * 3) * p; R = 120; z = b.get("zoom", 2.2)
    big = src.resize((int(src.width * sc * z), int(src.height * sc * z)), Image.LANCZOS); bx, by = int(lx * z - R), int(ly * z - R)
    lens = big.crop((bx, by, bx + 2 * R, by + 2 * R)); lm = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(lm).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
    X, Y = o + 40 + lx, o + 30 + ly; cd.line([(X + R * 0.7, Y + R * 0.7), (X + R * 1.35, Y + R * 1.35)], fill=TC, width=26); cd.line([(X + R * 0.7, Y + R * 0.7), (X + R * 1.35, Y + R * 1.35)], fill=(255, 255, 255), width=14)
    cc.paste(lens, (int(X - R), int(Y - R)), lm); cd.ellipse([X - R - 8, Y - R - 8, X + R + 8, Y + R + 8], outline=TC, width=5); cd.ellipse([X - R - 3, Y - R - 3, X + R + 3, Y + R + 3], outline=(255, 255, 255), width=6)
    cd.rectangle([o, o + 560, o + 980, o + 700], fill=CARD); cd.text((o + 40, o + 585), b["name"], font=FT(SB, 46), fill=INK); cd.text((o + 40, o + 640), b.get("sub", ""), font=FT(SR, 34), fill=GREYW)
    on = t >= word_time(c, b, b.get("chip_word", ""), b["t1"] - 0.4); f2 = FT(SB, 46); cw = cd.textlength(b["chip"], font=f2) + 60; x1 = o + 940 - cw
    if on: cd.rounded_rectangle([x1, o + 586, o + 940, o + 666], 16, fill=TC); cd.text((x1 + 30, o + 596), b["chip"], font=f2, fill=(255, 255, 255))
    else:
        for xx in range(int(x1), o + 940, 18): cd.line([(xx, o + 586), (min(xx + 9, o + 940), o + 586)], fill=GREYW, width=3); cd.line([(xx, o + 666), (min(xx + 9, o + 940), o + 666)], fill=GREYW, width=3)
        cd.line([(x1, o + 586), (x1, o + 666)], fill=GREYW, width=3); cd.line([(o + 940, o + 586), (o + 940, o + 666)], fill=GREYW, width=3); cd.text((x1 + 30, o + 596), b["chip"], font=f2, fill=GREYW)
    put(im, cc, 20, 200, k + 0.3)
    if b.get("label"): d = ImageDraw.Draw(im); fi = FT(IS, 100); d.text(((W - d.textlength(b["label"], font=fi)) / 2, 975), b["label"], font=fi, fill=TC)
    else: c.captions(im, t)
    return im

MOVES = {
 "magnifier":    {"fn": magnifier,    "use": "one detail inside a real screen (a column, a number, a setting): a loupe travels to it, a chip lights on the word"},
 "face":         {"fn": face,         "use": "an opinion, an emphasis or a turn in the argument; short beats (0.5-1.2 s) between card sections, every 2-3 cards"},
 "title_fan":    {"fn": title_fan,    "use": "the opening hook, or a count / list of N items (fanned numbered cards with 3D icons)"},
 "flow":         {"fn": flow,         "use": "a process, sequence or steps (3 icon nodes light up on the words)"},
 "offset":       {"fn": offset,       "use": "a pairing: before/after, input → output, a state that's missing ('not built yet'); no speaker"},
 "app_dropdown": {"fn": app_dropdown, "use": "an action in a product (build, export, choose): a built app card, the cursor clicks, a dropdown ticks off"},
 "photo_card":   {"fn": photo_card,   "use": "one real result or screen, cropped tight on the readable part, named by a serif label"},
 "repo_card":    {"fn": repo_card,    "use": "introducing a product, feature or tool by name: what it is, its tags, a big 3D icon"},
 "compare":      {"fn": compare,      "use": "a comparison: old vs new, slow vs fast, cheap vs good (two cards, ✗ then ✓ on the word)"},
}
