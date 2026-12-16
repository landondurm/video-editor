"""pii_blur.py <job> [page.png …] — blur every phone number and email on the window pages (hf-graphics/assets/pages).
Lance's rule: blur customer names, emails and phone numbers. Each page is tiled (1600×1000) so Apple Vision reads it at
full size (workflows/screen-ocr.swift), any OCR line matching a phone/email pattern is Gaussian-blurred (padded), the
original kept in assets/pages/_orig/. Writes cut/pii-blur.json (page → boxes) for the NOTES."""
import glob, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageFilter
J = os.path.abspath(sys.argv[1]); REPO = os.path.dirname(os.path.dirname(J))
PG = os.path.join(J, "hf-graphics", "assets", "pages"); ORIG = os.path.join(PG, "_orig"); os.makedirs(ORIG, exist_ok=True)
pages = sys.argv[2:] or sorted(p for p in glob.glob(os.path.join(PG, "*.png")))
PHONE = re.compile(r"\(?\b\d{3}\)?[\s.\-–]?\d{3}[\s.\-–]\d{4}\b"); EMAIL = re.compile(r"\S+@\S+\.[a-z]{2,}", re.I)
report = json.load(open(os.path.join(J, "cut", "pii-blur.json"))) if os.path.exists(os.path.join(J, "cut", "pii-blur.json")) else {}
for p in pages:
    name = os.path.basename(p); src = os.path.join(ORIG, name)
    if not os.path.exists(src): shutil.copy(p, src)
    im = Image.open(src).convert("RGB"); W, H = im.size
    tmp = tempfile.mkdtemp(); tiles = []
    for k, y in enumerate(range(0, H, 900)):
        t = im.crop((0, y, W, min(H, y + 1000))); f = os.path.join(tmp, f"t{k:03d}.png"); t.save(f); tiles.append((f, y, t.size[1]))
    out = subprocess.run(["swift", os.path.join(REPO, "workflows", "screen-ocr.swift"), tmp], capture_output=True, text=True).stdout
    boxes = []
    for line in out.splitlines():
        d = json.loads(line); f, y0, th = next(t for t in tiles if os.path.basename(t[0]) == os.path.basename(d["file"]))
        for l in d["lines"]:
            if PHONE.search(l["text"]) or EMAIL.search(l["text"]):
                x, y, w, h = l["box"]; bx = (int(x * W) - 8, int(y0 + y * th) - 6, int((x + w) * W) + 8, int(y0 + (y + h) * th) + 6)
                boxes.append([*bx, l["text"]])
    out_im = im.copy()
    for x0, y0, x1, y1, _ in boxes:
        b = (max(0, x0), max(0, y0), min(W, x1), min(H, y1)); out_im.paste(out_im.crop(b).filter(ImageFilter.GaussianBlur(9)), b)
    out_im.save(p); report[name] = boxes; shutil.rmtree(tmp)
    print(f"{name}: {len(boxes)} blurred" + (" — " + "; ".join(b[4] for b in boxes[:6]) if boxes else ""), flush=True)
json.dump(report, open(os.path.join(J, "cut", "pii-blur.json"), "w"), indent=1)
