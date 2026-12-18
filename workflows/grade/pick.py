# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""pick.py — the pass-1 grade picker: one grid, the user picks a letter, the job keeps that grade (user, 2026-12-18:
three grade rounds on Brent's shorts because the editor guessed; the user picks looks from a grid).

  uv run workflows/grade/pick.py grid <job> <video> [--times 3,12,25]   → projects/<job>/grade/grid.png (+ opens it)
  uv run workflows/grade/pick.py choose <job> <letter>                  → projects/<job>/grade.json {"grade_vf": …}

The grid: the same frames (default: 3 spread across the video) under every candidate in workflows/grade/candidates.json,
labelled A, B, C…, at full width per frame so skin and blacks can be judged (never thumbnails). Show it with the pass-1
assembly cut; the chosen letter goes to grade.json, which shorts.py and engine.py final apply in pass 2.
A rejected look never comes back unasked: drop or rename it in candidates.json."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = json.load(open(os.path.join(REPO, "workflows", "grade", "candidates.json")))["candidates"]
jd = lambda job: job if os.path.isdir(job) else os.path.join(REPO, "projects", job)

def chain(c):
    """the candidate as an ffmpeg -vf that takes and returns BT.709 limited-range video (RGB in between)"""
    inner = (f"lut3d=file='{os.path.join(REPO, c['lut'])}':interp=trilinear" if c.get("lut") else c["vf"])
    fmt = "format=gbrp16le" if c.get("lut") else "format=rgb24"
    return f"scale=in_color_matrix=bt709:in_range=tv:out_range=full,{fmt},{inner},scale=out_color_matrix=bt709:out_range=tv"

def grid(job, video, times):
    out = os.path.join(jd(job), "grade"); os.makedirs(out, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], capture_output=True, text=True).stdout)
    times = times or [round(dur * f, 2) for f in (0.2, 0.5, 0.8)]
    tiles = {}
    for c in C:
        for t in times:
            f = os.path.join(out, f"{c['key']}-{t}.png")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", chain(c), f], check=True)
            tiles[(c["key"], t)] = Image.open(f).convert("RGB")
    w0, h0 = tiles[(C[0]["key"], times[0])].size; s = 540 / max(w0, h0)       # 540 px on the long side: skin readable
    w, h = int(w0 * s), int(h0 * s); pad = 70
    G = Image.new("RGB", (w * len(times), (h + pad) * len(C)), (18, 18, 22)); d = ImageDraw.Draw(G)
    try: font = ImageFont.truetype(os.path.join(REPO, "brand", "firstgen", "fonts", "Sora.ttf"), 34)
    except Exception: font = ImageFont.load_default()
    for r, c in enumerate(C):
        d.text((16, r * (h + pad) + 16), f"{c['key']}  ·  {c['name']}", fill=(240, 240, 240), font=font)
        for k, t in enumerate(times): G.paste(tiles[(c["key"], t)].resize((w, h)), (k * w, r * (h + pad) + pad))
    for f in os.listdir(out):
        if f.endswith(".png") and f != "grid.png": os.remove(os.path.join(out, f))
    p = os.path.join(out, "grid.png"); G.save(p); print(f"→ {p}  ({len(C)} looks × {len(times)} frames at {', '.join(map(str, times))} s)")
    subprocess.run(["open", p])

def choose(job, key):
    c = next((x for x in C if x["key"].lower() == key.lower()), None)
    if not c: sys.exit(f"no candidate {key!r}: {', '.join(x['key'] for x in C)}")
    g = {"grade": c["name"], "key": c["key"], "grade_vf": (f"lut3d=file='{os.path.join(REPO, c['lut'])}':interp=trilinear" if c.get("lut") else c["vf"]),
         "rgb": "gbrp16le" if c.get("lut") else "rgb24"}
    json.dump(g, open(os.path.join(jd(job), "grade.json"), "w"), indent=1); print(f"✓ {job}: grade {c['key']} ({c['name']}) → grade.json")

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "grid": grid(a[1], a[2], [float(x) for x in a[a.index("--times") + 1].split(",")] if "--times" in a else None)
    elif len(a) == 3 and a[0] == "choose": choose(a[1], a[2])
    else: sys.exit(__doc__)
