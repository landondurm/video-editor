#!/usr/bin/env python3
"""render.py — render a job in a creator's DESIGN VOCABULARY (graphic-heavy, nick-cream) from a beat plan.

  uv run --with numpy --with opencv-python-headless --with pillow python presets/styles/moves/render.py \\
      <style> <plan.json> <out.mp4>          style = graphic-heavy | nick-cream | nick-grid

The preset is a vocabulary of MOVES (presets/styles/<name>/STYLE.md "Moves"), not a previous job's graphics. For every
new video the editor reads the transcript beat by beat, picks the move that fits each beat (a number, a process, a
comparison, a product screen, a list…), fills in that beat's own words/icons/real assets, and writes plan.json:

  {"base": "outputs/<job>.mp4",            the cut (any size; 4K keeps a tight punch-in sharp)
   "words": "outputs/<job>.transcript.json",
   "matte": "styles/matte.mkv",            workflows/cutout.py on a 1080×1920 copy of the cut
   "face": {"hair_top": 568, "face_x": 552, "face_h": 351, "face_cy": 795},   1080 coords, from workflows/face-frame.py
                                           (cx, h, cy); the hair top is re-measured from the matte
   "beats": [{"t0": 0.0, "t1": 1.1, "move": "row_giant", "why": "…", ...move params}, …]}

Rules enforced here: no move twice in a row; the head is never cropped on a cutout (frame-by-frame check printed at the
end, RULES.md); the speaker crop stays above the hands (hand line ≈ hair top + 1.85 × face height unless the plan sets
"hand_line"). Paths in plan.json are relative to the job folder (the plan's parent's parent, or "job" in the plan)."""
import importlib, json, os, subprocess, sys, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
STYLE, PLAN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
P = json.load(open(PLAN)); JOB = os.path.abspath(P.get("job") or os.path.dirname(os.path.dirname(os.path.abspath(PLAN))))
J = lambda p: p if os.path.isabs(p) else os.path.join(JOB, p)
W, H = 1080, 1920
lib = importlib.import_module({"graphic-heavy": "graphic_heavy", "nick-cream": "nick_cream", "nick-grid": "nick_grid"}[STYLE])

def probe(f):
    s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                   "-of", "json", f], capture_output=True, text=True).stdout)
    v = s["streams"][0]; n, d = map(int, v["r_frame_rate"].split("/")); return v["width"], v["height"], n / d, float(s["format"]["duration"])

BW, BH, FPS, DUR = probe(J(P["base"])); RATE = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                                                                "-of", "csv=p=0", J(P["base"])], capture_output=True, text=True).stdout.strip()
WORDS = [{"w": w.get("text", w.get("w", "")).strip(), "s": w["start"], "e": w["end"]} for w in json.load(open(J(P["words"])))["words"] if w.get("type", "word") == "word"]
FACE = {"hair_top": 568, "face_x": 552, "face_h": 351, **P.get("face", {})}

def matte_hair_top():                                                           # the matte is ground truth for a cutout: face-frame's
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", J(P["matte"]), "-vf", "select=not(mod(n\\,10))", "-vsync", "0",   # hair estimate
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout       # can sit ~50 px low
    if len(raw) < W * H: return None
    m = np.frombuffer(raw[:len(raw) // (W * H) * W * H], np.uint8).reshape(-1, H, W)
    return float(np.median([np.argmax((f > 128).sum(1) > 20) for f in m]))
_ht = None if "hair_top" in P.get("face_override", {}) else matte_hair_top()
if _ht: print(f"hair top from the matte: y{_ht:.0f} (face-frame said y{FACE['hair_top']:.0f})"); FACE["hair_top"] = _ht
FACE.setdefault("face_cy", FACE["hair_top"] + 0.75 * FACE["face_h"])                # face box centre: pass face-frame.json "cy" as face_cy
HAND = P.get("hand_line", FACE["hair_top"] + 1.85 * FACE["face_h"])           # 1080 coords: nothing below this line is shown
BEATS = sorted(P["beats"], key=lambda b: b["t0"])
for a, b in zip(BEATS, BEATS[1:]):
    if a["move"] == b["move"]: sys.exit(f"✗ plan uses {a['move']} twice in a row ({a['t0']} / {b['t0']}): vary the layout")
for b in BEATS:
    if b["move"] not in lib.MOVES: sys.exit(f"✗ unknown move {b['move']} for {STYLE}; moves: {', '.join(lib.MOVES)}")

class Speaker:
    """the cut-out speaker for this frame; framing from the clip's own face measurement"""
    def __init__(s): s.head_x = float(FACE["face_x"]); s.f = None; s.m = None; s.clip = []
    def frame(s, fbytes, mbytes):
        s.f = np.frombuffer(fbytes, np.uint8).reshape(BH, BW, 3)
        s.m = np.frombuffer(mbytes, np.uint8).reshape(H, W) if len(mbytes) == W * H else np.zeros((H, W), np.uint8)
        band = s.m[int(FACE["hair_top"]):int(FACE["hair_top"] + 0.7 * FACE["face_h"])].astype(np.float32); cols = band.sum(0)
        if cols.sum() > 1000: s.head_x = 0.85 * s.head_x + 0.15 * float((cols * np.arange(W)).sum() / cols.sum())
    def M(s, hair_y, bottom=H, cx=W / 2):
        """scale so the hair sits at hair_y and the hand line lands at `bottom` (never shows hands)"""
        sc = (bottom - hair_y) / (HAND - FACE["hair_top"]); return np.array([[sc, 0, cx - s.head_x * sc], [0, sc, hair_y - FACE["hair_top"] * sc]], np.float32)
    def chin(s, Mx):                                                                # where the chin lands in the frame (chest text goes below)
        return float(Mx[1, 1] * (FACE["face_cy"] + FACE["face_h"] / 2) + Mx[1, 2])
    def warp(s, Mx, bw=False):
        Mf = Mx.copy(); Mf[:, :2] *= W / BW                                         # the base may be 4K: same mapping in its pixels
        fr = cv2.warpAffine(s.f, Mf, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        if bw: fr = np.repeat(fr.mean(2, keepdims=True), 3, 2) * 1.04
        m = cv2.warpAffine(s.m, Mx, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255.0
        return fr, m
    def check(s, t, m, reach=None):                                                 # RULES.md: never crop the head on a cutout
        top = float(m[:3].sum()); cut = float((m * (1 - reach))[:H // 2].sum()) if reach is not None else 0.0
        s.clip.append((t, top + cut)); return m

def main():
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", J(P["base"]), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    mat = subprocess.Popen(["ffmpeg", "-v", "error", "-i", J(P["matte"]), "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", RATE, "-i", "-", "-i", J(P["base"]),
                            "-map", "0:v", "-map", "1:a", "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-c:v", "libx264",
                            "-crf", "16", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac",
                            "-b:a", "256k", "-t", f"{DUR}", OUT], stdin=subprocess.PIPE)
    spk = Speaker(); ctx = lib.Ctx(WORDS, JOB, spk, W, H); ctx.fps = RATE; n = 0; fsz = BW * BH * 3
    while True:
        b = dec.stdout.read(fsz); mb = mat.stdout.read(W * H)
        if len(b) < fsz: break
        t = n / FPS; n += 1; spk.frame(b, mb)
        beat = next((x for x in BEATS if x["t0"] <= t < x["t1"]), BEATS[-1])
        im = lib.MOVES[beat["move"]]["fn"](ctx, beat, t)
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); enc.wait(); dec.wait(); mat.stdout.close(); mat.wait()
    bad = [round(t, 2) for t, v in spk.clip if v > 50]
    print(f"{STYLE}: {n} frames → {OUT}\n  cut-out frames checked: {len(spk.clip)}, head clipped: {len(bad)} {bad[:8]}")
    if bad: sys.exit("✗ a head was cropped on a cutout (RULES.md): fix the plan's framing before review")

if __name__ == "__main__":
    main()
