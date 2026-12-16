#!/usr/bin/env python3
"""prep_pages.py <src.png> [name] [max_height]   (env HF=<job>/hf-graphics, default ./hf-graphics) — scale a capture to the window's 1600 px content width → assets/pages/<name>.png.
Full-page 2× captures are split-safe (PIL decodes them fine); output stays PNG so blur boxes keep their edges."""
import os, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(os.path.basename(src))[0]
maxh = int(sys.argv[3]) if len(sys.argv) > 3 else None
im = Image.open(src).convert("RGB"); k = 1600 / im.width
im = im.resize((1600, round(im.height * k)), Image.LANCZOS)
if maxh and im.height > maxh: im = im.crop((0, 0, 1600, maxh))
d = os.path.join(os.environ.get("HF", "hf-graphics"), "assets", "pages"); os.makedirs(d, exist_ok=True)
out = os.path.join(d, name + ".png"); im.save(out, optimize=True)
print(f"{out} 1600×{im.height} (×{k:.4f})")
