"""make_base.py — the clean clip the style demos are edited from: brent-cleaning-ads Ad C's first four lines (HC, C2, C3,
C4), same cut, locked template grade, head framing and Auphonic voice as the final, but no cards / captions / SFX.
→ base.mp4 (1080×1920) + words.json (word timings on this clip's timeline)."""
import sys, os, json, subprocess
V2 = "/Users/lanceengelman/Claude Code/content/video-editor/projects/brent-cleaning-ads/v2"; sys.argv = ["x"]; sys.path.insert(0, V2)
import build_ad as b
A = b.Ad("C"); keep = {"HC", "C2", "C3", "C4"}
A.TL = [x for x in A.TL if x[0] in keep]; acc = 0; tl = []
for pid, f0, f1, s in A.TL: tl.append((pid, f0, f1, acc)); acc += f1 - f0
A.TL = tl; A.F = acc; A.T = acc / b.fps
words = [w for w in A.words if w["pid"] in keep]
faces = A.faces(); zs, _ = A.zooms(faces)
here = os.path.dirname(os.path.abspath(__file__)); vid = os.path.join(here, "brent.mov"); wav = os.path.join(here, "voice.wav")
A.dir = here; A.render_brent(faces, zs, vid); A.audio([], wav)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                "-shortest", "-movflags", "+faststart", os.path.join(here, "base.mp4")], check=True)
os.remove(vid)
json.dump({"duration": A.T, "cuts": [round(s / b.fps, 3) for _, _, _, s in A.TL][1:], "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in words]}, open(os.path.join(here, "words.json"), "w"), indent=1)
print(f"base.mp4 {A.T:.2f}s, {len(words)} words, cuts at {[round(s / b.fps, 2) for _, _, _, s in A.TL][1:]}")
