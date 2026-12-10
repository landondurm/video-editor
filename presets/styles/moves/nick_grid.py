"""nick-saraev look B "grid / blueprint" (DgjWcLvh2iY, DgmgLi8hCw-, DgrqmAKhVZp, DgsZu6ZhP1i): one function per MOVE. A whole
video is in ONE look (look A cream card = nick_cream.py); never mix moves from the two. Light grid paper with ruler ticks and
faint arcs, a design-tool feel: dark product cards with white selection handles, a blue selection frame on the picked item,
a coordinate chip and a zoom pill; headline and captions bold dark sans with the key word on a blue box in a pixel font.
His speaker box (thin dark frame + handles), head breaking out over the top; full-face cuts on his grey studio.
MOVES[name] = {"fn", "use"}; plan params: "keywords" (words that get the blue box in captions)."""
import math, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from nick_cream import ICON, ease, put, STUDIO, W, H

PAPER, LINE, INK, GREY, BLUE, DARK, WHITE = (238, 238, 234), (222, 222, 216), (20, 20, 22), (150, 150, 150), (45, 123, 255), (26, 27, 30), (255, 255, 255)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
_F = {}
def FT(n, s):
    k = (n, int(s))
    if k not in _F: _F[k] = ImageFont.truetype(f"{REPO}/assets/fonts/{n}", int(s))
    return _F[k]
SB, SR, PX = "Inter-Bold.otf", "Inter-Regular.otf", "Silkscreen-Bold.ttf"

def _paper():
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    for x in range(0, W, 54): d.line([(x, 0), (x, H)], fill=LINE, width=1)
    for y in range(0, H, 54): d.line([(0, y), (W, y)], fill=LINE, width=1)
    for y in range(0, H, 108): d.line([(0, y), (14, y)], fill=GREY, width=1); d.text((18, y - 7), str(y // 108 * 5), font=FT(SR, 14), fill=GREY)
    for cx, cy, r in ((-300, 2300, 1500), (1500, -200, 900)): d.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=(205, 205, 200), width=2)
    d.rounded_rectangle([40, 1560, 430, 1606], 23, outline=INK, width=2, fill=PAPER); d.text((62, 1570), "X 60   Y 392   W 960   H 1000", font=FT(SR, 22), fill=INK)
    d.rounded_rectangle([930, 1560, 1040, 1606], 23, fill=INK); d.text((950, 1570), "100%", font=FT(SB, 22), fill=WHITE); return np.asarray(im, np.float32)
PAPER_IM = _paper()
BX = (40, 1440, 1040, 1990)
BOXM = np.zeros((H, W, 1), np.float32); BOXM[BX[1]:, BX[0]:BX[2]] = 1
REACH = BOXM.copy(); REACH[:BX[1] + 4] = 1

def handles(d, box, col=WHITE, edge=INK, s=9):
    x0, y0, x1, y1 = box
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1), (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)):
        d.rectangle([x - s, y - s, x + s, y + s], fill=col, outline=edge, width=2)

class Ctx:
    def __init__(s, words, job, spk, W_, H_): s.words, s.job, s.spk = words, job, spk
    def beat_words(s, b): return [w for w in s.words if b["t0"] - 0.02 <= w["s"] < b["t1"] - 0.02]
    def img(s, p): return Image.open(p if os.path.isabs(p) else os.path.join(s.job, p)).convert("RGB")
    def boxed(s, t):                                                              # frame + handles drawn UNDER him: the head breaks out over it
        fr, m = s.spk.warp(s.spk.M(1170, H + 60)); s.spk.check(t, m, REACH)
        im = Image.fromarray((PAPER_IM * (1 - BOXM) + STUDIO * BOXM).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.rectangle([BX[0], BX[1], BX[2], H + 10], outline=INK, width=2); handles(d, (BX[0], BX[1], BX[2], H))
        return Image.fromarray((np.asarray(im, np.float32) * (1 - m * REACH) + fr * m * REACH).astype(np.uint8))
    def keyline(s, im, y, parts, size=64, light=False, center=True, x=None):
        """parts: [(text, is_key)]; key words on a blue box in the pixel font"""
        d = ImageDraw.Draw(im); f, fk = FT(SB, size), FT(PX, size * 0.86); sp = size * 0.3
        ws = [(tx, k, d.textlength(tx.upper() if k else tx, font=fk if k else f)) for tx, k in parts]; tot = sum(w for _, _, w in ws) + sp * (len(ws) - 1) + 24 * sum(k for _, k, _ in ws)
        x = (W - tot) / 2 if center else x
        for tx, k, w in ws:
            if k: d.rectangle([x, y - 4, x + w + 24, y + size * 1.12], fill=BLUE); d.text((x + 12, y + size * 0.1), tx.upper(), font=fk, fill=WHITE); x += w + 24 + sp
            else:
                if light: d.text((x, y + 3), tx, font=f, fill=(0, 0, 0))
                d.text((x, y), tx, font=f, fill=WHITE if light else INK); x += w + sp
    def captions(s, im, b, t, y=1040, light=False):
        pages, cur = [], []
        for w in s.words:
            cur.append(w)
            if len(cur) == 3 or w["w"][-1:] in ".,?!": pages.append(cur); cur = []
        if cur: pages.append(cur)
        pg = next((p for p in pages if p[0]["s"] - 0.05 <= t < p[-1]["e"] + 0.25), None)
        if not pg: return
        keys = {k.lower() for k in b.get("keywords", [])}
        s.keyline(im, y, [(w["w"] if w["s"] <= t + 0.01 else "", w["w"].lower().strip(",.?!") in keys) for w in pg if w["s"] <= t + 0.01], 64, light)

def grid_face(c, b, t):         # his full-face cut, white captions with the blue keyword box
    fr, m = c.spk.warp(c.spk.M(270)); c.spk.check(t, m); im = Image.fromarray((STUDIO * (1 - m) + fr * m).astype(np.uint8)); c.captions(im, b, t, 1330, True); return im
def grid_card(c, b, t):         # params: head [[text, key?], …] (2 lines max: line 1 small, line 2 big), image, crop, title, sub, select_word
    im = c.boxed(t); k = t - b["t0"]; d = ImageDraw.Draw(im); lines = b["head"]
    for j, ln in enumerate(lines): c.keyline(im, 190 + j * 80, [tuple(p) for p in ln], 56 if j == 0 and len(lines) > 1 else 70)
    y0 = 190 + len(lines) * 80 + 30; cw, ch = 920, 600; cd = Image.new("RGBA", (cw, ch), DARK + (255,)); dd = ImageDraw.Draw(cd)
    src = c.img(b["image"]); src = src.crop(tuple(b["crop"])) if b.get("crop") else src; z = 1 + 0.05 * ease(k / 1.5)
    hero = src.resize((int(cw * z), int(src.height * cw / src.width * z)), Image.LANCZOS); ox = (hero.width - cw) // 2; hero = hero.crop((ox, 0, ox + cw, min(hero.height, 460)))
    cd.paste(hero, (0, 0)); dd.text((30, 478), b["title"], font=FT(SB, 44), fill=WHITE); dd.text((30, 536), b.get("sub", ""), font=FT(PX, 26), fill=(160, 160, 165))
    on = t >= next((w["s"] for w in c.beat_words(b) if w["w"].lower().strip(",.?!") == b.get("select_word", "").lower()), b["t1"])
    put(im, cd, 80, y0, k + 0.3, 0.0); d = ImageDraw.Draw(im); box = (80, y0, 80 + cw, y0 + ch)
    if on: d.rectangle(box, outline=BLUE, width=4)
    handles(d, box, WHITE, BLUE if on else INK)
    c.captions(im, b, t, y0 + ch + 40); return im
def grid_tiles(c, b, t):        # params: head [[text, key?], …], tiles [[label, icon, on-word]] (4), pick (index of the selected tile)
    im = c.boxed(t); k = t - b["t0"]; c.keyline(im, 190, [tuple(p) for p in b["head"]], 70); d = ImageDraw.Draw(im)
    tw_, th = 440, 330; ws = c.beat_words(b)
    for i, (lab, ic, on_w) in enumerate(b["tiles"]):
        x, y = 90 + (i % 2) * (tw_ + 20), 300 + (i // 2) * (th + 20); a = ease((k - i * 0.08) / 0.15)
        if a <= 0: continue
        on = t >= next((w["s"] for w in ws if w["w"].lower().strip(",.?!") == on_w.lower()), 1e9)
        tl = Image.new("RGBA", (tw_, th), DARK + (255,)); td = ImageDraw.Draw(tl); ii = ICON(ic, 170); tl.paste(ii, ((tw_ - 170) // 2, 40), ii)
        td.rectangle([0, th - 76, tw_, th], fill=(16, 16, 18)); td.ellipse([24, th - 56, 60, th - 20], fill=BLUE if on else None, outline=BLUE if on else GREY, width=3)
        if on: td.line([(32, th - 38), (40, th - 30), (53, th - 46)], fill=WHITE, width=4)
        td.text((76, th - 60), lab, font=FT(SB, 36), fill=WHITE if on else (170, 170, 175)); put(im, tl, x, y, k - i * 0.08, 0.0)
        if i == b.get("pick", -1) and on: d = ImageDraw.Draw(im); d.rectangle([x - 4, y - 4, x + tw_ + 4, y + th + 4], outline=BLUE, width=4); handles(d, (x - 4, y - 4, x + tw_ + 4, y + th + 4), WHITE, BLUE)
    c.captions(im, b, t, 1040); return im

MOVES = {
 "grid_card":  {"fn": grid_card,  "use": "introducing a product, repo or screen: a dark card with a real capture, selection handles, a headline with the key word boxed blue"},
 "grid_tiles": {"fn": grid_tiles, "use": "options, features or sources (a list of 4): dark tiles tick on their words, the one he picks gets the blue selection frame"},
 "grid_face":  {"fn": grid_face,  "use": "an opinion, an emphasis or a turn; short beats between card sections"},
}
