# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow", "opencv-python-headless"]
# ///
"""apply.py <style name> <clip.mp4> <words.json> <out.mp4> — edit a clip in a named reference style
(presets/styles/<name>/params.json, built ONLY from what repeats in every reference video — see STYLE.md).
words.json: {"duration", "cuts": [s, …], "words": [{"w", "s", "e"}]} on the clip's own timeline (e.g. a canonical transcript).
Applies: captions (font, size, case, words per caption, position, fill / active-word colour, stroke / box / shadow, pop-in),
zoom pattern (punch-ins alternating at cuts and/or slow push-ins, ± on a timer for long shots), a light grade nudge, and SFX
on caption changes or cuts (SFX from projects/brent-hook-test-ads/audio/r4/sfx). Never touches the locked presets."""
import json, os, sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
name, clip, wj, out = sys.argv[1:5]
TITLE = sys.argv[sys.argv.index("--title") + 1] if "--title" in sys.argv else None      # the hook's context, as a topic label
arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
PANELS = [os.path.abspath(x) for x in arg("--panels").split(",")] if arg("--panels") else []   # real assets for split-layout panels
CARDS = [(os.path.abspath(a), float(b), float(c)) for a, b, c in (x.rsplit(":", 2) for x in arg("--cards").split(";"))] if arg("--cards") else []   # real screenshot cards
TAKE = [(float(a), float(b), w) for a, b, w in (x.split(":", 2) for x in arg("--takeover").split(";"))] if arg("--takeover") else []
CUT = arg("--cutout")                                                  # optional matte from workflows/cutout.py (white = person)
PANEL_VID = arg("--panel-video")                                       # split layout: an animated panel (panel_box size) instead of stills
INSERTS = [(os.path.abspath(a), float(b), float(c)) for a, b, c in (x.rsplit(":", 2) for x in arg("--inserts").split(";"))] if arg("--inserts") else []
PUNCH_AT = [float(x) for x in arg("--punch-at").split(",")] if arg("--punch-at") else []   # extra punch-in points (zoom only)
SPK_CROP = [int(v) for v in arg("--speaker-crop").split(",")] if arg("--speaker-crop") else None   # split: speaker source window x0,y0,w
P = json.load(open(os.path.join(HERE, name, "params.json"))); W = json.load(open(wj))
C, Z, G, X = P["captions"], P.get("zoom", {}), P.get("grade", {}), P.get("sfx", {})
def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate", "-select_streams", "v", "-of", "json", f], capture_output=True, text=True).stdout)["streams"][0]
    n, d = map(int, j["r_frame_rate"].split("/")); return j["width"], j["height"], n / d
Wd, Ht, fps = probe(clip)
def mkfont(wght=None):
    f = ImageFont.truetype(os.path.join(REPO, C["font"]) if not C["font"].startswith("/") else C["font"], int(C["size"]), index=C.get("font_index", 0))
    if isinstance(wght, list): f.set_variation_by_axes(wght)            # multi-axis variable fonts: all axis values in order
    elif wght: f.set_variation_by_axes([wght])                          # single-axis variable fonts (e.g. Montserrat[wght])
    return f
font = mkfont(C.get("wght")); E = C.get("emph") or {}; efont = mkfont(E.get("wght", C.get("wght"))) if E else font
STOP = set("a an the and or but if to of in on at for with is it it's that this you your i we our they them he she be are was were do does did so as by from not no just than then there here what which who how".split())
def keyword(words):                                                      # the emphasised word of a phrase: longest non-stopword
    c = [i for i, w in enumerate(words) if w.lower().strip(",.?!'\"") not in STOP] or list(range(len(words)))
    return max(c, key=lambda i: len(words[i]))
# caption pages: N words per page (never across a cut), sentence breaks end a page
pages, cur = [], []
cuts = W.get("cuts", [])
for w in W["words"]:
    if cur and (len(cur) >= C["words_per_caption"] or any(cur[-1]["e"] <= c <= w["s"] + 0.02 for c in cuts) or cur[-1]["w"][-1:] in ".?!"): pages.append(cur); cur = []
    cur.append(w)
if cur: pages.append(cur)
txt = lambda s: s.upper() if C.get("case") == "upper" else s
strip = lambda s: s.rstrip(",.") if C.get("strip_punct", True) else s
def draw_page(pg, active):
    im = Image.new("RGBA", (Wd, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    words = [txt(strip(w["w"])) for w in pg]; sp = font.getlength(" "); kw = keyword(words) if E else -1
    fnt = [efont if i == kw else font for i in range(len(words))]
    widths = [fnt[i].getlength(w) for i, w in enumerate(words)]; maxw = Wd * C.get("max_width", 0.84)
    bpad = E.get("box_pad", 10) if E.get("box") else 0
    adv = [w_ + (2 * bpad if i == kw else 0) for i, w_ in enumerate(widths)]   # a boxed keyword takes its padding as space
    lines, line, lw = [], [], 0                                           # wrap
    for i, w in enumerate(words):
        if line and lw + sp + adv[i] > maxw: lines.append(line); line, lw = [], 0
        lw += (sp if line else 0) + adv[i]; line.append(i)
    lines.append(line)
    asc, desc = font.getmetrics(); lh = (asc + desc) * C.get("line_height", 1.05); total = lh * len(lines)
    y0 = Ht * C["y"] - total / 2
    for li, ln in enumerate(lines):
        lwid = sum(adv[i] for i in ln) + sp * (len(ln) - 1); x = (Wd - lwid) / 2; y = y0 + li * lh
        if C.get("box"):
            pad = C.get("box_pad", 18); d.rounded_rectangle([x - pad, y - pad * 0.6, x + lwid + pad, y + lh + pad * 0.2], radius=C.get("box_radius", 12), fill=tuple(C["box"]) + (int(255 * C.get("box_alpha", 1)),))
        for i in ln:
            if i == kw and E.get("box"):
                x += bpad; d.rounded_rectangle([x - bpad, y + 2, x + widths[i] + bpad, y + lh * 0.98], radius=E.get("box_radius", 8), fill=tuple(E["box"]) + (255,))
            fill = tuple(C["active_fill"]) if (C.get("active_fill") and i == active) else tuple(E["fill"]) if (i == kw and E.get("fill")) else tuple(C["fill"])
            if C.get("shadow"):
                sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((x + C.get("shadow_dx", 0), y + C.get("shadow_dy", 5)), words[i], font=fnt[i], fill=(0, 0, 0, int(255 * C.get("shadow_alpha", 0.6))))
                im.alpha_composite(Image.fromarray(cv2.GaussianBlur(np.array(sh), (0, 0), C.get("shadow_blur", 6)))); d = ImageDraw.Draw(im)
            d.text((x, y), words[i], font=fnt[i], fill=fill + (255,), stroke_width=int(C.get("stroke", 0)), stroke_fill=tuple(C.get("stroke_color", [0, 0, 0])) + (255,))
            x += widths[i] + sp + (bpad if i == kw else 0)
    return np.array(im)
def draw_title():
    T = P.get("title");
    if not (T and TITLE): return None
    f = ImageFont.truetype(os.path.join(REPO, T["font"]), int(T["size"]))
    if T.get("wght"): f.set_variation_by_axes(T["wght"] if isinstance(T["wght"], list) else [T["wght"]])
    lines = [TITLE.upper() if T.get("case") == "upper" else TITLE] if "/" not in TITLE else [x.strip().upper() if T.get("case") == "upper" else x.strip() for x in TITLE.split("/")]
    if len(lines) == 1 and f.getlength(lines[0]) > Wd * 0.86:           # too wide for one line → two balanced lines
        ws = lines[0].split(); k = min(range(1, len(ws)), key=lambda k: abs(f.getlength(" ".join(ws[:k])) - f.getlength(" ".join(ws[k:]))), default=1)
        lines = [" ".join(ws[:k]), " ".join(ws[k:])]
    im = Image.new("RGBA", (Wd, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im); asc, desc = f.getmetrics(); lh = asc + desc
    w = max(f.getlength(l) for l in lines); pad = 26; bw, bh = w + 2 * pad, lh * len(lines) + pad
    x0, y0 = (Wd - bw) / 2, Ht * T["y"] - bh / 2
    if Ht > Wd: y0 = max(y0, Ht * 200 / 1920 + bh * 0.06 + 2)          # short-form: never into the top 200 px band (incl. the 1.12× pop)
    global TITLE_CY; TITLE_CY = y0 + bh / 2                             # the pop-in scales around the box's real centre
    if T.get("plate"): d.rounded_rectangle([x0 + 8, y0 + 10, x0 + bw + 8, y0 + bh + 10], radius=14, fill=tuple(T["plate"]) + (255,))
    if T.get("box"): d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=14, fill=tuple(T["box"]) + (255,))
    if T.get("shadow"):
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        k = float(arg("--title-shadow") or 1)                         # strength: 1 = the style's own; >1 = denser, wider
        for i, l in enumerate(lines): sd.text(((Wd - f.getlength(l)) / 2, y0 + pad / 2 + i * lh + 3), l, font=f, fill=(0, 0, 0, min(255, int(160 * k))),
                                             stroke_width=int(3 * (k - 1)), stroke_fill=(0, 0, 0, min(255, int(160 * k))))
        g = cv2.GaussianBlur(np.array(sh), (0, 0), 4 + 2 * (k - 1))
        for _ in range(max(1, round(k))): im.alpha_composite(Image.fromarray(g))   # stacked → a dark halo behind the type
        d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text(((Wd - f.getlength(l)) / 2, y0 + pad / 2 + i * lh), l, font=f, fill=tuple(T["fill"]) + (255,),
                                         stroke_width=int(T.get("stroke", 0)), stroke_fill=(0, 0, 0, 255))
    return np.array(im)
TITLE_IM = draw_title()
if P.get("title") and P["title"].get("until_frac"):                    # hold scales with the clip: a share of its length,
    P["title"]["until"] = min(W["duration"], P["title"].get("until_max", 1e9),           # never over the cap,
                              max(P["title"].get("until_min", 2.0), P["title"]["until_frac"] * W["duration"]))   # never under the minimum
CP = P.get("cards", {}); CARD_IMS = []
for pth, c0, c1 in CARDS:
    ci = cv2.cvtColor(cv2.imread(pth), cv2.COLOR_BGR2RGB); cw = int(Wd * CP.get("w", 0.62)); ci = cv2.resize(ci, (cw, int(ci.shape[0] * cw / ci.shape[1])), interpolation=cv2.INTER_AREA)
    CARD_IMS.append((ci[: int(Ht * CP.get("max_h", 0.3))], c0, c1))
L = P.get("layout", {}); TK = P.get("takeover", {})
def rr_mask(w, h, r):
    m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for cx_, cy_ in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)): cv2.circle(m, (cx_, cy_), r, 255, -1)
    return m[..., None] / 255.0
def backdrop():
    bg = np.full((Ht, Wd, 3), L.get("bg_rgb", [238, 238, 236]), np.uint8)
    if L.get("bg") in ("grid", "blueprint"):
        col = tuple(L.get("grid_rgb", [222, 222, 220])); step = L.get("grid_step", 54)
        for x_ in range(0, Wd, step): cv2.line(bg, (x_, 0), (x_, Ht), col, 1)
        for y_ in range(0, Ht, step): cv2.line(bg, (0, y_), (Wd, y_), col, 1)
    return bg
BG = backdrop() if L.get("type") == "split" else None
PANEL_IMS = []
for pth in PANELS:
    im_ = cv2.cvtColor(cv2.imread(pth), cv2.COLOR_BGR2RGB); px, py, pw, ph = [int(v * (Wd if i % 2 == 0 else Ht)) for i, v in enumerate(L.get("panel_box", [0.06, 0.05, 0.88, 0.42]))]
    sc_ = pw / im_.shape[1]; im_ = cv2.resize(im_, (pw, int(im_.shape[0] * sc_)), interpolation=cv2.INTER_AREA)[:ph]
    if im_.shape[0] < ph: im_ = np.vstack([im_, np.full((ph - im_.shape[0], pw, 3), 255, np.uint8)])
    PANEL_IMS.append(im_)
def split_frame(fr, t, zm=None):
    out = BG.copy()
    if PANEL_VID:                                                      # animated panel, frame-locked to the clip
        px, py, pw, ph = [int(v * (Wd if i % 2 == 0 else Ht)) for i, v in enumerate(L["panel_box"])]
        pf = PANEL_R.get(int(round(t * fps)))
        if pf is not None:
            cv2.rectangle(out, (px + 6, py + 10), (px + pw + 6, py + ph + 10), (200, 200, 198), -1)
            m = rr_mask(pw, ph, L.get("radius", 18)); out[py:py + ph, px:px + pw] = (out[py:py + ph, px:px + pw] * (1 - m) + pf * m).astype(np.uint8)
    elif PANEL_IMS:
        px, py, pw, ph = [int(v * (Wd if i % 2 == 0 else Ht)) for i, v in enumerate(L["panel_box"])]
        k_ = (sum(1 for c in cuts if c <= t) + int(t // L.get("panel_every_s", 99))) % len(PANEL_IMS)
        cv2.rectangle(out, (px + 6, py + 10), (px + pw + 6, py + ph + 10), (200, 200, 198), -1)          # soft shadow
        m = rr_mask(pw, ph, L.get("radius", 18)); out[py:py + ph, px:px + pw] = (out[py:py + ph, px:px + pw] * (1 - m) + PANEL_IMS[k_] * m).astype(np.uint8)
    sx, sy, sw, sh = [int(v * (Wd if i % 2 == 0 else Ht)) for i, v in enumerate(L["speaker_box"])]
    if SPK_CROP:                                                       # frame the speaker like the references (head near the top)
        x0_, y0_, w_ = SPK_CROP; h_ = int(w_ * sh / sw); src = fr[y0_:y0_ + h_, x0_:x0_ + w_]
    else: src = fr[int(Ht * L.get("speaker_src_y", 0.08)):, :]
    sc2 = sw / src.shape[1]; sp_ = cv2.resize(src, (sw, int(src.shape[0] * sc2)))[:sh]
    if sp_.shape[0] < sh: sp_ = np.vstack([sp_, np.repeat(sp_[-1:], sh - sp_.shape[0], 0)])
    mt = matte_at(t, zm)
    if mt is not None:                                                 # CUT-OUT: the speaker on the page's grid, no room behind
        msrc = mt[y0_:y0_ + h_, x0_:x0_ + w_, 0] if SPK_CROP else mt[int(Ht * L.get("speaker_src_y", 0.08)):, :, 0]
        ms = cv2.resize(msrc, (sw, int(msrc.shape[0] * sc2)))[:sh]
        if ms.shape[0] < sh: ms = np.vstack([ms, np.repeat(ms[-1:], sh - ms.shape[0], 0)])
        m = (rr_mask(sw, sh, L.get("radius", 18))[..., 0] * ms)[..., None]
    else: m = rr_mask(sw, sh, L.get("radius", 18))
    out[sy:sy + sh, sx:sx + sw] = (out[sy:sy + sh, sx:sx + sw] * (1 - m) + sp_ * m).astype(np.uint8)
    if L.get("handles"):                                                       # design-tool selection frame round the speaker
        hc = tuple(L.get("handle_rgb", [40, 120, 255])); cv2.rectangle(out, (sx, sy), (sx + sw, sy + sh), hc, 2)
        for hx, hy in ((sx, sy), (sx + sw, sy), (sx, sy + sh), (sx + sw, sy + sh), (sx + sw // 2, sy), (sx + sw // 2, sy + sh)):
            cv2.rectangle(out, (hx - 7, hy - 7), (hx + 7, hy + 7), (255, 255, 255), -1); cv2.rectangle(out, (hx - 7, hy - 7), (hx + 7, hy + 7), hc, 2)
    return out
TK_FONT = None
class Seq:
    """Frames of a video read forward on demand (frames are asked for in time order), so a long matte or panel video
    never sits in memory. get(i) → frame i, or None past the end."""
    def __init__(s, path, w, h, fmt, ch):
        s.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", fmt, "-s", f"{w}x{h}", "-"], stdout=subprocess.PIPE)
        s.sz, s.shape, s.i, s.f = w * h * ch, (h, w, ch) if ch > 1 else (h, w), -1, None
    def get(s, i):
        while s.i < i:
            b = s.p.stdout.read(s.sz)
            if len(b) < s.sz: return s.f if s.f is not None and i - s.i < 3 else None
            s.f = np.frombuffer(b, np.uint8).reshape(s.shape); s.i += 1
        return s.f
MATTE = None
if CUT:                                                                # the cut-out matte, frame by frame
    MJ = json.load(open(os.path.splitext(CUT)[0] + ".json")); MATTE = Seq(CUT, Wd, Ht, "gray", 1)
if PANEL_VID:
    _pb = [int(v * (Wd if i % 2 == 0 else Ht)) for i, v in enumerate(L["panel_box"])]; PANEL_R = Seq(PANEL_VID, _pb[2], _pb[3], "rgb24", 3)
INS_R = {pth: Seq(pth, Wd, Ht, "rgb24", 3) for pth, _, _ in INSERTS}
def matte_at(t, zm):
    if MATTE is None or not (MJ["from"] - 0.5 / fps <= t < MJ["to"]): return None
    m = MATTE.get(max(0, int(round((t - MJ["from"]) * fps))))
    if m is None: return None
    if zm is not None: m = cv2.warpAffine(m, zm, (Wd, Ht), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)   # same punch-in as the frame
    return m.astype(np.float32)[..., None] / 255.0
HEAD = {}
def takeover_frame(fr, t, tk, zm=None):
    global TK_FONT
    a0, a1, word = tk; out = np.full((Ht, Wd, 3), TK.get("bg_rgb", [246, 246, 244]), np.uint8)
    m = matte_at(t, zm)
    if m is not None:                                                  # CUT-OUT: the word goes BEHIND the speaker
        if TK_FONT is None:
            sz = int(TK.get("size", 230))
            while True:
                TK_FONT = ImageFont.truetype(os.path.join(REPO, TK.get("font", C["font"])), sz)
                if TK_FONT.getlength(word.upper()) <= Wd * 0.94 or sz < 60: break
                sz -= 6
        if tk not in HEAD:                                             # head top, measured once per takeover (stable word)
            rows = np.where((m[..., 0][:, int(Wd * 0.2):int(Wd * 0.8)] > 0.5).sum(1) > Wd * 0.03)[0]
            HEAD[tk] = int(rows[0]) if len(rows) else int(Ht * 0.3)
        im = Image.fromarray(out); d = ImageDraw.Draw(im); bb = d.textbbox((0, 0), word.upper(), font=TK_FONT)
        wh = bb[3] - bb[1]; y = HEAD[tk] + TK.get("word_overlap", 0.45) * wh - bb[3]   # the head covers the word's lower part
        d.text(((Wd - (bb[2] - bb[0])) / 2 - bb[0], y), word.upper(), font=TK_FONT, fill=tuple(TK.get("word_rgb", [255, 90, 31])))
        g = cv2.cvtColor(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB) if TK.get("speaker_bw", True) else fr
        return (np.array(im) * (1 - m) + g * m).astype(np.uint8)
    if TK_FONT is None:
        TK_FONT = ImageFont.truetype(os.path.join(REPO, TK.get("font", C["font"])), int(TK.get("size", 230)))
        if TK.get("wght"): TK_FONT.set_variation_by_axes([TK["wght"]])
    im = Image.fromarray(out); d = ImageDraw.Draw(im); w_ = TK_FONT.getlength(word.upper()); size_ok = TK_FONT
    d.text(((Wd - w_) / 2, Ht * TK.get("word_y", 0.18)), word.upper(), font=TK_FONT, fill=tuple(TK.get("word_rgb", [255, 90, 31])))
    out = np.array(im)
    g = cv2.cvtColor(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB) if TK.get("speaker_bw", True) else fr     # the speaker, B&W, in front
    y0 = int(Ht * TK.get("speaker_y", 0.3)); out[y0:] = g[int(Ht * 0.12):int(Ht * 0.12) + Ht - y0]
    return out
def zoom_at(t):
    shots = [0.0] + sorted(cuts + PUNCH_AT) + [W["duration"]]; k = max(i for i in range(len(shots) - 1) if shots[i] <= t) if t >= 0 else 0
    s0, s1 = shots[k], shots[min(k + 1, len(shots) - 1)]
    z = 1.0
    if Z.get("punch"): z = Z["punch"][k % len(Z["punch"])]
    if Z.get("timer_s"):                                                  # long shots: re-punch on a timer
        z = Z["punch"][(k + int((t - s0) // Z["timer_s"])) % len(Z["punch"])] if Z.get("punch") else z
    if Z.get("push_per_s"): z *= 1 + Z["push_per_s"] * (t - s0)
    return z
grade = []
if G.get("sat") or G.get("contrast") or G.get("brightness"): grade.append(f"eq=saturation={G.get('sat', 1)}:contrast={G.get('contrast', 1)}:brightness={G.get('brightness', 0)}")
if G.get("filters"): grade.append(G["filters"])                       # a style's own look (e.g. a teal/orange split)
if G.get("warmth"): w_ = G["warmth"]; grade.append(f"colorbalance=rm={w_:.3f}:bm={-w_:.3f}:rh={w_ / 2:.3f}:bh={-w_ / 2:.3f}")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", clip, "-vf", ",".join(grade + ["format=rgb24"]) if grade else "format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
tmpv = out + ".v.mov"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{Wd}x{Ht}", "-r", f"{fps}", "-i", "-", "-c:v", "prores_ks", "-profile:v", "2", tmpv], stdin=subprocess.PIPE)
cache = {}; n = 0; fsz = Wd * Ht * 3
while True:
    b = dec.stdout.read(fsz)
    if len(b) < fsz: break
    t = n / fps; fr = np.frombuffer(b, np.uint8).reshape(Ht, Wd, 3); z = zoom_at(t); M = None
    if abs(z - 1) > 1e-4:
        cx, cy = Wd / 2, Ht * Z.get("anchor_y", 0.36)
        M = np.array([[z, 0, cx - z * cx], [0, z, cy - z * cy]], np.float32); fr = cv2.warpAffine(fr, M, (Wd, Ht), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if L.get("type") == "split": fr = split_frame(fr, t, M)
    cd_ = next((x for x in CARD_IMS if x[1] <= t < x[2]), None)
    if cd_ is not None:
        ci, c0, c1 = cd_[0], cd_[1], cd_[2]; cx0, cy0 = int(Wd * CP.get("x", 0.06)), int(Ht * CP.get("y", 0.05))
        sl = min(1, (t - c0) / 0.12, (c1 - t) / 0.12); ch, cw = ci.shape[:2]; m = rr_mask(cw, ch, CP.get("radius", 22)) * sl
        fr = fr.copy(); fr[cy0:cy0 + ch, cx0:cx0 + cw] = (fr[cy0:cy0 + ch, cx0:cx0 + cw] * (1 - m) + ci * m).astype(np.uint8)
    tk = next((x for x in TAKE if x[0] <= t < x[1]), None)
    if tk: fr = takeover_frame(fr, t, tk, M)
    ins = next((x for x in INSERTS if x[1] <= t < x[2]), None)          # a full-frame graphic clip, under the captions
    if ins:
        f_ = INS_R[ins[0]].get(int(round((t - ins[1]) * fps)))
        if f_ is not None: fr = f_.copy(); tk = tk or ins
    pg = next((p for p in pages if p[0]["s"] - 0.02 <= t < (pages[pages.index(p) + 1][0]["s"] if pages.index(p) + 1 < len(pages) else p[-1]["e"] + 0.4)), None)
    if pg is not None:
        act = max([i for i, w in enumerate(pg) if w["s"] <= t + 0.01] or [0])
        key = (id(pg), act if C.get("active_fill") else -1)
        if key not in cache: cache[key] = draw_page(pg, act)
        ov = cache[key]; sc = 1.0
        if C.get("pop"): sc = 1 + C["pop"] * max(0, 1 - (t - pg[0]["s"]) / 0.12)
        a = ov[..., 3:4] / 255.0
        if sc > 1.001:
            M = np.array([[sc, 0, Wd / 2 * (1 - sc)], [0, sc, Ht * C["y"] * (1 - sc)]], np.float32)
            ovs = cv2.warpAffine(ov, M, (Wd, Ht)); a = ovs[..., 3:4] / 255.0; fr = (fr * (1 - a) + ovs[..., :3] * a).astype(np.uint8)
        else: fr = (fr * (1 - a) + ov[..., :3] * a).astype(np.uint8)
    if TITLE_IM is not None and t < P["title"]["until"] and not tk:          # a takeover is its own page: no label on it
        sc = 1 + 0.12 * max(0, 1 - t / 0.15); a_ = TITLE_IM
        if sc > 1.001: a_ = cv2.warpAffine(TITLE_IM, np.array([[sc, 0, Wd / 2 * (1 - sc)], [0, sc, TITLE_CY * (1 - sc)]], np.float32), (Wd, Ht))
        al = a_[..., 3:4] / 255.0 * min(1, (P["title"]["until"] - t) / 0.12); fr = (fr * (1 - al) + a_[..., :3] * al).astype(np.uint8)
    enc.stdin.write(fr.tobytes()); n += 1
dec.wait(); enc.stdin.close(); enc.wait()
for r_ in [MATTE, globals().get("PANEL_R")] + list(INS_R.values()):  # readers stopped early: close them quietly
    if r_ is not None: r_.p.stdout.close(); r_.p.kill(); r_.p.wait()
# audio: the clip's voice + SFX on the style's trigger (+ optional music bed if params name a track)
SFXD = os.path.join(REPO, "projects/brent-hook-test-ads/audio/r4/sfx"); hits = []
if X.get("on") == "caption": hits = [p[0]["s"] for p in pages]
elif X.get("on") == "cut": hits = cuts
inputs, flt = ["-i", tmpv, "-i", clip], []
if hits and X.get("kind"):
    sf = os.path.join(SFXD, X["kind"] + ".wav")
    for k, h in enumerate(hits): inputs += ["-i", sf]; flt.append(f"[{k + 2}:a]adelay={int(h * 1000)}|{int(h * 1000)},volume={X.get('db', -20)}dB[s{k}]")
    mix = "".join(f"[s{k}]" for k in range(len(hits)))
    flt.append(f"[1:a]{mix}amix=inputs={len(hits) + 1}:normalize=0:duration=first,alimiter=limit=0.89[a]"); amap = "[a]"
else: amap = "1:a"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, *(["-filter_complex", ";".join(flt)] if flt else []), "-map", "0:v", "-map", amap,
                "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
os.remove(tmpv); print(f"{name}: {n} frames → {out}")
