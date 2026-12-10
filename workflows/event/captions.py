# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""
event/captions.py — burn-in captions for an EVENT-mode cut: every spoken bite, phrase by phrase.

  uv run workflows/event/captions.py projects/<job>
      reads  event/timeline.json (+ the bite word timings from the transcripts) and cut.json "captions_fix"
      writes event/captions/captions.mov (1920×1080 alpha, full timeline length, qtrle) + captions.json;
      build.py overlays it when cut.json graphics.captions = "event/captions/captions.mov".

Style (16:9 recap): Inter Bold 42 px, warm off-white (#F6F3EE, never pure white) on a soft near-black box
(rgba 12,12,14 @ 65 %), 10 px radius, bottom centre (box bottom y 1012). Phrase chunks ≤ 48 characters on one
line, split sentence → pause > 0.9 s → comma → before a connecting word, balanced, never across a sentence end; each chunk shows from just
before its first word to the next chunk (or 0.35 s after its last word). While a lower-left name label is up
(x 30–624, y 819–1016) the box moves right (centre x 1120, max 940 px) so it never covers the label or the
bottom-right watermark (x ≥ 1637).
cut.json "captions_fix": {"<bite id>": "<cleaned text, same word count>"} fixes ASR casing/punctuation/mishears
in the caption only (the transcript stays untouched).
"""
import json, os, re, subprocess, sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FONT = "hf-graphics/assets/fonts/Inter-Bold.otf"
SIZE, FG, BG = 42, (246, 243, 238, 255), (12, 12, 14, 166)
PADX, PADY, RAD, BOTTOM = 22, 12, 10, 1012
MAXC = 44
TJ = {"AM": "transcript/words.json", "BR": "broll-check/transcript/words.json", "TM": "testimonials/transcript/words.json"}


def words(job, bite, cache):
    root, clip = bite["src"].split("/", 1)
    f = TJ[root]
    if f not in cache:
        cache[f] = {os.path.splitext(c["clip"])[0]: c["words"] for c in json.load(open(os.path.join(job, f)))["clips"]}
    return [w for w in cache[f][os.path.splitext(clip)[0]]
            if w.get("start") is not None and bite["in"] - 0.02 <= w["start"] <= bite["out"] + 0.02]


BREAK_BEFORE = {"and", "but", "or", "so", "because", "that", "to", "from", "with", "of", "about", "where", "whose",
                "when", "if", "than", "for", "in", "who", "which", "even", "then"}


def _txt(c):
    return " ".join(x["t"] for x in c)


def _split(c):
    """phrase-aware split: a pause > 0.9 s, else the comma nearest the middle, else before a connecting word
    nearest the middle, else the middle; recurse until every piece fits one line (MAXC + 4 chars)."""
    if len(_txt(c)) <= MAXC + 4 or len(c) < 2:
        return [c]
    n = len(_txt(c))
    cands = []
    for k in range(1, len(c)):
        a, b = _txt(c[:k]), _txt(c[k:])
        if min(len(a), len(b)) < 8:
            continue
        bal = abs(len(a) - n / 2) / n
        if c[k]["s"] - c[k - 1]["e"] > 0.9:
            pri = 0
        elif c[k - 1]["t"][-1] in ",;:":
            pri = 1
        elif c[k]["t"].lower().strip(",.") in BREAK_BEFORE:
            pri = 2
        else:
            pri = 3
        cands.append((pri + 2.5 * bal, k))
    if not cands:
        return [c]
    k = min(cands)[1]
    return _split(c[:k]) + _split(c[k:])


def chunks(ws):
    sents, cur = [], []
    for w in ws:
        cur.append(w)
        if w["t"][-1] in ".?!" and not re.fullmatch(r"(?:[A-Za-z]\.){2,}", w["t"]):   # "U.S." is not a sentence end
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    out = []
    for s in sents:
        out += _split(s)
    return out


def lines(text, font, maxw):
    if font.getlength(text) <= maxw:
        return [text]
    ws = text.split(); best = None
    for k in range(1, len(ws)):
        a, b = " ".join(ws[:k]), " ".join(ws[k:])
        m = max(font.getlength(a), font.getlength(b))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


def draw(text, font, cx, maxw):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ls = lines(text, font, maxw - 2 * PADX)
    asc, desc = font.getmetrics(); lh = int((asc + desc) * 1.12)
    tw = max(font.getlength(l) for l in ls)
    bw, bh = tw + 2 * PADX, lh * len(ls) + 2 * PADY - (lh - asc - desc)
    x0, y0 = cx - bw / 2, BOTTOM - bh
    d.rounded_rectangle([x0, y0, x0 + bw, BOTTOM], RAD, fill=BG)
    for i, l in enumerate(ls):
        d.text((cx - font.getlength(l) / 2, y0 + PADY + i * lh), l, font=font, fill=FG)
    return img


def main():
    job = os.path.abspath(sys.argv[1])
    tl = json.load(open(os.path.join(job, "event", "timeline.json")))
    cut = json.load(open(os.path.join(job, "event", "cut.json")))
    fix = cut.get("captions_fix", {})
    fps = cut["fps"][0] / cut["fps"][1]
    font = ImageFont.truetype(os.path.join(job, FONT), SIZE)
    labels = [(l["start"], l["start"] + 3.5) for l in tl["labels"]]
    cache, caps = {}, []
    for b in tl["bites"]:
        ws = words(job, b, cache)
        toks = [w["w"] for w in ws]
        if b["id"] in fix:
            ft = fix[b["id"]].split()
            if len(ft) != len(toks):
                sys.exit(f"captions_fix {b['id']}: {len(ft)} words vs transcript {len(toks)}")
            toks = ft
        t0 = b["words_tl"][0] - b["in"]
        ws = [{"t": t, "s": w["start"] + t0, "e": w["end"] + t0} for t, w in zip(toks, ws)]
        if ws:
            ws[0]["t"] = ws[0]["t"][0].upper() + ws[0]["t"][1:]
        a_end = b["audio_tl"] + (b["out"] + b["apost"]) - (b["in"] - b["apre"])
        cs = chunks(ws)
        for i, c in enumerate(cs):
            s = c[0]["s"] - 0.08
            e = cs[i + 1][0]["s"] - 0.08 if i + 1 < len(cs) else min(c[-1]["e"] + 0.35, a_end + 0.1)
            e = max(e, s + 0.8)
            text = re.sub(r",$", "", " ".join(x["t"] for x in c))
            caps.append({"bite": b["id"], "start": round(s, 3), "end": round(e, 3), "text": text})
    for i in range(len(caps) - 1):                       # never overlap the next caption
        caps[i]["end"] = min(caps[i]["end"], caps[i + 1]["start"])
    d = os.path.join(job, "event", "captions"); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".png"):
            os.remove(os.path.join(d, f))
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(os.path.join(d, "blank.png"))
    total_f = tl["frames"]; lst, cur = [], 0
    for i, c in enumerate(caps):
        f0, f1 = max(int(round(c["start"] * fps)), cur), int(round(c["end"] * fps))
        if f1 <= f0:
            continue
        on_label = any(f0 / fps < le and f1 / fps > ls for ls, le in labels)
        c["shifted"] = on_label
        p = os.path.join(d, f"c{i:03d}.png")
        draw(c["text"], font, 1120 if on_label else 960, 940 if on_label else 1100).save(p)
        if f0 > cur:
            lst.append(("blank.png", f0 - cur))
        lst.append((os.path.basename(p), f1 - f0)); cur = f1
    if cur < total_f:
        lst.append(("blank.png", total_f - cur))
    with open(os.path.join(d, "list.txt"), "w") as fh:
        for f, n in lst:
            fh.write(f"file '{f}'\nduration {n / fps:.6f}\n")
        fh.write(f"file '{lst[-1][0]}'\n")
    out = os.path.join(d, "captions.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(d, "list.txt"),
                    "-vf", f"fps={cut['fps'][0]}/{cut['fps'][1]},format=argb", "-frames:v", str(total_f),
                    "-c:v", "qtrle", out], check=True)
    json.dump(caps, open(os.path.join(d, "captions.json"), "w"), indent=1)
    print(f"{len(caps)} captions → {out}")
    for c in caps:
        print(f"{c['start']:7.2f}–{c['end']:7.2f} {'→' if c.get('shifted') else ' '} {c['text']}")


if __name__ == "__main__":
    main()
