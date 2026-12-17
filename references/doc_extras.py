# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mlx-whisper", "numpy", "demucs", "soundfile", "torch<2.9", "torchaudio<2.9", "opencv-python-headless", "pillow"]
# ///
"""doc_extras.py <references/<name>/> <video> <step> — the documentary-specific measurements analyze.py doesn't make.
Everything lands in <dir>/analysis/ (gitignored: references stay private).

  transcribe   MLX Whisper large-v3, word timestamps → transcript.json (segments + words) + transcript.txt
  music        Demucs htdemucs splits vocals from the rest → music_map.json: per 0.5 s the music level, its
               brightness (share of energy above 2 kHz) and the voice level; events: music IN (rises out of silence),
               DROP (falls to silence/near-silence inside the film), MUFFLED (low-passed: brightness collapses while
               the level holds), SWELL (jumps up with no voice) + a plot (music_map.png)
  cuts         every cut: hard cuts (scdet peaks, analyze.py's calibrated rule) + fades through black (blackdetect) +
               dissolves (a ramp of small scene scores with no peak) → <video>-cuts.json (cuts, shot lengths, kinds)
  keyframes    one frame per shot (middle) from analysis/<video>-cuts.json → frames/shot-NNNN.jpg + sheets of 48
               (frames/sheet-NN.jpg, timestamps burned on) for reading titles, framing and b-roll by eye"""
import json, os, subprocess, sys
import numpy as np

D, V, STEP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
A = os.path.join(D, "analysis"); os.makedirs(A, exist_ok=True); NAME = os.path.splitext(os.path.basename(V))[0]

def pcm(sr, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", V, "-map", "0:a:0", "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32); return x.reshape(-1, ch) if ch > 1 else x

if STEP == "transcribe":
    import mlx_whisper
    r = mlx_whisper.transcribe(pcm(16000), path_or_hf_repo="mlx-community/whisper-large-v3-mlx", word_timestamps=True,
                               condition_on_previous_text=False, temperature=0, language="en")
    segs = [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip(),
             "words": [{"w": w["word"].strip(), "start": round(w["start"], 2), "end": round(w["end"], 2)} for w in s.get("words", [])]}
            for s in r["segments"]]
    json.dump({"video": os.path.basename(V), "segments": segs}, open(os.path.join(A, "transcript.json"), "w"), indent=1)
    with open(os.path.join(A, "transcript.txt"), "w") as f:
        for s in segs: f.write(f"[{int(s['start'] // 60)}:{s['start'] % 60:05.2f}] {s['text']}\n")
    print(f"✓ transcript: {len(segs)} segments, {sum(len(s['words']) for s in segs)} words")

elif STEP == "music":
    import torch, soundfile as sf
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    SR = 44100; x = pcm(SR, 2).T.copy(); m = get_model("htdemucs"); m.eval()
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    with torch.no_grad():
        out = apply_model(m, torch.from_numpy(x)[None], device=dev, split=True, overlap=0.1, progress=True)[0].cpu().numpy()
    names = m.sources                                            # drums, bass, other, vocals
    voc = out[names.index("vocals")].mean(0); mus = sum(out[i] for i, n in enumerate(names) if n != "vocals").mean(0)
    sf.write(os.path.join(A, "music-stem.wav"), mus, SR, subtype="PCM_16")    # private, for listening checks
    hop = SR // 2; k = len(mus) // hop
    def lev(s): return 20 * np.log10(np.sqrt((s[:k * hop].reshape(k, hop) ** 2).mean(1)) + 1e-9)
    ml, vl = lev(mus), lev(voc)
    S = np.abs(np.fft.rfft(mus[:k * hop].reshape(k, hop) * np.hanning(hop), axis=1)) ** 2
    f = np.fft.rfftfreq(hop, 1 / SR); bright = S[:, f > 2000].sum(1) / (S[:, f > 60].sum(1) + 1e-12)
    sm = lambda a, n=3: np.convolve(a, np.ones(n) / n, "same")
    mls, brs = sm(ml), sm(bright, 5)
    on = mls > -45                                               # music audible at all (stem level, dBFS)
    ref_b = np.median(brs[on]) if on.any() else 0
    ev = []
    for i in range(2, k - 2):
        t = i * 0.5
        if on[i] and not on[i - 1] and on[i:i + 4].all(): ev.append({"t": t, "event": "in", "level_db": round(float(mls[i + 2]), 1)})
        if on[i - 1] and not on[i] and (~on[i:i + 4]).all(): ev.append({"t": t, "event": "drop", "from_db": round(float(mls[i - 2]), 1)})
        if on[i] and mls[i] - mls[i - 2] > 8 and vl[i] < -40: ev.append({"t": t, "event": "swell", "rise_db": round(float(mls[i] - mls[i - 2]), 1)})
    muff, start = [], None                                       # muffled: brightness < 35 % of the film's typical, level held
    for i in range(k):
        m_ = on[i] and brs[i] < 0.35 * ref_b
        if m_ and start is None: start = i
        if (not m_ or i == k - 1) and start is not None:
            if i - start >= 4: muff.append({"t": start * 0.5, "end": i * 0.5, "event": "muffled", "brightness": round(float(brs[start:i].mean() / ref_b), 2)})
            start = None
    ev = sorted(ev + muff, key=lambda e: e["t"])
    json.dump({"hop_s": 0.5, "music_db": [round(float(v), 1) for v in ml], "voice_db": [round(float(v), 1) for v in vl],
               "brightness": [round(float(v), 3) for v in bright], "music_on_share": round(float(on.mean()), 3),
               "events": ev}, open(os.path.join(A, "music_map.json"), "w"))
    from PIL import Image, ImageDraw
    W, H = 2400, 420; im = Image.new("RGB", (W, H), (16, 16, 20)); d = ImageDraw.Draw(im)
    X = lambda i: int(i / k * W); Y = lambda db: int(np.interp(db, [-70, -5], [H - 30, 20]))
    for i in range(1, k):
        d.line([(X(i - 1), Y(vl[i - 1])), (X(i), Y(vl[i]))], fill=(90, 150, 255))
        d.line([(X(i - 1), Y(mls[i - 1])), (X(i), Y(mls[i]))], fill=(255, 170, 60), width=2)
    for e in ev:
        c = {"in": (80, 220, 120), "drop": (240, 70, 70), "muffled": (180, 120, 255), "swell": (255, 230, 80)}[e["event"]]
        if e["event"] == "muffled": d.rectangle([X(e["t"] / 0.5), H - 20, X(e["end"] / 0.5), H - 8], fill=c)
        else: d.line([(X(e["t"] / 0.5), 10), (X(e["t"] / 0.5), H - 30)], fill=c)
    for mnt in range(0, int(k * 0.5 / 60) + 1, 2): d.text((X(mnt * 120), H - 16), f"{mnt}m", fill=(200, 200, 200))
    im.save(os.path.join(A, "music_map.png"))
    print(f"✓ music map: music audible {on.mean():.0%} of the film · {sum(e['event']=='in' for e in ev)} ins · "
          f"{sum(e['event']=='drop' for e in ev)} drops · {len(muff)} muffled spans · {sum(e['event']=='swell' for e in ev)} swells")

elif STEP == "cuts":
    import re
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", V, "-map", "0:v:0", "-vf", "scdet=threshold=100,metadata=print,blackdetect=d=0.08:pix_th=0.08",
                        "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    t, sc, cur, blacks = [], [], None, []
    for ln in e.splitlines():
        m = re.search(r"pts_time:([\d.]+)", ln)
        if m: cur = float(m.group(1))
        m = re.search(r"lavfi\.scd\.score=([\d.]+)", ln)
        if m and cur is not None: t.append(cur); sc.append(float(m.group(1)))
        m = re.search(r"black_start:([\d.]+) black_end:([\d.]+)", ln)
        if m: blacks.append((float(m.group(1)), float(m.group(2))))
    sc = np.array(sc); t = np.array(t); hard = []
    for i in range(1, len(sc) - 1):                                 # analyze.py's rule: local peak ≥ 2.0, ≥ 8× its neighbourhood
        nb = np.median(sc[max(0, i - 15):i + 16])
        if t[i] > 0.1 and sc[i] >= 2.0 and sc[i] >= sc[i - 1] and sc[i] >= sc[i + 1] and sc[i] > 8 * max(nb, 0.05): hard.append(round(float(t[i]), 3))
    # dissolves: ≥ 8 consecutive frames of elevated score (0.4–2), no hard cut inside, centre = the cut point
    diss, i = [], 0
    while i < len(sc):
        if 0.4 <= sc[i] < 2.0:
            j = i
            while j + 1 < len(sc) and 0.4 <= sc[j + 1] < 2.5: j += 1
            if j - i >= 7 and not any(t[i] <= h <= t[j] for h in hard): diss.append((round(float(t[i]), 3), round(float(t[j]), 3)))
            i = j + 1
        else: i += 1
    fades = [(round(a, 3), round(b, 3)) for a, b in blacks if a > 0.2]
    # a motion run is a WHIP transition when the scene before and after differs (HSV histogram), else camera movement
    import cv2
    def grab(tt):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, tt):.3f}", "-i", V, "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=160:-2",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        return np.frombuffer(r, np.uint8).reshape(-1, 160, 3) if r else None
    def hist(im):
        h = cv2.calcHist([cv2.cvtColor(im, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 16], [0, 180, 0, 256]); return cv2.normalize(h, h).flatten()
    whips, moves = [], []
    for a_, b_ in diss:
        x, y = grab(a_ - 0.15), grab(b_ + 0.15)
        same = x is not None and y is not None and cv2.compareHist(hist(x), hist(y), cv2.HISTCMP_CORREL) > 0.6
        (moves if same else whips).append((a_, b_))
    diss = whips
    allc = sorted([(h, "cut") for h in hard] + [((a + b) / 2, "whip") for a, b in diss] + [((a + b) / 2, "fade-black") for a, b in fades
                  if not any(a - 0.3 <= h <= b + 0.3 for h in hard)])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", V], capture_output=True, text=True).stdout)
    cuts = [round(c, 3) for c, _ in allc]; shots = np.diff([0] + cuts + [dur])
    json.dump({"duration": dur, "cuts": cuts, "kinds": [k for _, k in allc], "shot_s": [round(float(x), 3) for x in shots],
               "blacks": fades, "whips": diss, "camera_moves": moves}, open(os.path.join(A, f"{NAME}-cuts.json"), "w"))
    print(f"✓ {len(cuts)} cuts ({len(hard)} hard, {len(diss)} whip transitions ({len(moves)} in-shot camera moves not counted), {sum(k == 'fade-black' for _, k in allc)} fades through black) · "
          f"median shot {np.median(shots):.2f}s · p25 {np.percentile(shots, 25):.2f} · p75 {np.percentile(shots, 75):.2f} · {len(cuts) / dur * 60:.1f} cuts/min")

elif STEP == "keyframes":
    from PIL import Image, ImageDraw
    cuts = json.load(open(os.path.join(A, f"{NAME}-cuts.json")))["cuts"]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", V], capture_output=True, text=True).stdout)
    bounds = [0.0] + cuts + [dur]; FD = os.path.join(D, "frames"); os.makedirs(FD, exist_ok=True)
    mids = [((a + b) / 2, a, b) for a, b in zip(bounds, bounds[1:])]
    tiles = []
    for n, (t, a, b) in enumerate(mids):
        p = os.path.join(FD, f"shot-{n:04d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", V, "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=320:-2", p])
        if os.path.exists(p): tiles.append((p, a, b - a, n))
    for s in range(0, len(tiles), 48):
        chunk = tiles[s:s + 48]; w, h = Image.open(chunk[0][0]).size; S = Image.new("RGB", (w * 8, (h + 18) * 6), (10, 10, 12)); d = ImageDraw.Draw(S)
        for i, (p, a, L, n) in enumerate(chunk):
            x, y = (i % 8) * w, (i // 8) * (h + 18); S.paste(Image.open(p), (x, y + 18))
            d.text((x + 3, y + 2), f"#{n} {int(a // 60)}:{a % 60:04.1f} · {L:.1f}s", fill=(255, 220, 90))
        S.save(os.path.join(FD, f"sheet-{s // 48:02d}.jpg"), quality=85)
    print(f"✓ {len(tiles)} shot keyframes, {(len(tiles) + 47) // 48} sheets → {FD}")
