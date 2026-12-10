# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "opencv-python-headless"]
# ///
"""analyze.py <references/<creator>/> — measure how a creator edits, from 3–5 of their videos (downloaded by fetch.sh from the
folder's links.txt). → <dir>/analysis/style.json + per-video stats + contact sheets + caption crops.
Measured (no guessing): cut rhythm (ffmpeg scene cuts → shot lengths, cuts/min), framing + zoom moves (YuNet face size per
sampled frame: punch-ins at cuts, push-ins inside shots, talking-head vs b-roll share), captions (Apple Vision OCR:
position band, text height, words per caption, casing, text/box colour), grade (L*, contrast, saturation, warmth),
transitions (hard cut vs dissolve at each cut), audio (loudness, a music bed under the pauses, sound-effect hits/min).
The brand sheet (fonts by eye from the caption crops, b-roll/graphics style, music choice) is written from these + the
contact sheets: presets/styles/<name>/STYLE.md. Never writes into presets/ itself."""
import json, os, re, subprocess, sys, glob, statistics as st
import numpy as np, cv2
D = os.path.abspath(sys.argv[1]); A = os.path.join(D, "analysis"); os.makedirs(A, exist_ok=True)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# downloads happen ONLY in fetch.sh (slow, one at a time, the user's login); analysis never touches the network
if "--consistency-only" in sys.argv:
    style = json.load(open(os.path.join(A, "style.json"))); per = style["videos"]
else:
  vids = sorted(f for f in glob.glob(os.path.join(D, "*")) if f.lower().endswith((".mp4", ".mov", ".m4v", ".webm")))
  det = cv2.FaceDetectorYN.create(os.path.join(REPO, "assets/models/face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.7)
  def probe(f):
      j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,r_frame_rate,codec_type", "-of", "json", f], capture_output=True, text=True).stdout)
      v = next(s for s in j["streams"] if s["codec_type"] == "video"); n, d = map(int, v["r_frame_rate"].split("/"))
      return float(j["format"]["duration"]), v["width"], v["height"], n / d
  def cuts(f, thr=2.0):
      """Hard cuts: ffmpeg scdet scores per frame (this build prints only lavfi.scd.score, no cut time) → local peaks ≥ thr
      that stand ≥ 8× above their neighbourhood. Calibrated on brent-cleaning-ads Ad B (12 known cuts, a card over the lower
      half across every cut): cuts score 2.9–4.6 against a 0.04 median; recall 12/12, 0 false."""
      e = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-vf", "scdet=threshold=100,metadata=print", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
      t, sc, cur = [], [], None
      for ln in e.splitlines():
          m = re.search(r"pts_time:([\d.]+)", ln)
          if m: cur = float(m.group(1))
          m = re.search(r"lavfi\.scd\.score=([\d.]+)", ln)
          if m and cur is not None: t.append(cur); sc.append(float(m.group(1)))
      sc = np.array(sc); out = []
      for i in range(1, len(sc) - 1):
          nb = np.median(sc[max(0, i - 15):i + 16])
          if t[i] > 0.1 and sc[i] >= thr and sc[i] >= sc[i - 1] and sc[i] >= sc[i + 1] and sc[i] > 8 * max(nb, 0.05): out.append(round(t[i], 3))
      return out
  def frames(f, fps, w=360):
      p = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={fps},scale={w}:-2", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
      _, W, H, _ = probe(f); h = int(round(H * w / W / 2) * 2); n = len(p) // (w * h * 3)
      return np.frombuffer(p[: n * w * h * 3], np.uint8).reshape(n, h, w, 3)
  def ocr(f, fps, out):
      os.makedirs(out, exist_ok=True)
      subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"fps={fps},scale=720:-2", os.path.join(out, "f%05d.jpg")], check=True)
      r = subprocess.run(["swift", os.path.join(REPO, "workflows/screen-ocr.swift"), out], capture_output=True, text=True).stdout
      return [json.loads(l) for l in r.splitlines() if l.strip()]
  def audio(f):
      e = subprocess.run(["ffmpeg", "-nostats", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
      I = float((re.findall(r"I:\s+(-?[\d.]+) LUFS", e) or ["nan"])[-1])
      x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
      if not len(x): return {"lufs": I}
      hop = 320; k = len(x) // hop; env = 20 * np.log10(np.sqrt((x[: k * hop].reshape(k, hop) ** 2).mean(1)) + 1e-9)
      speech = np.percentile(env, 90); floor = np.percentile(env, 8)
      # spectral flux for hits (short broadband transients)
      S = np.abs(np.fft.rfft(x[: k * hop].reshape(k, hop) * np.hanning(hop), axis=1)); flux = np.maximum(0, np.diff(np.log1p(S), axis=0)).sum(1)
      thr = np.median(flux) + 6 * np.median(np.abs(flux - np.median(flux))); hits = int(((flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] >= flux[2:])).sum())
      return {"lufs": I, "speech_db": round(float(speech), 1), "floor_db": round(float(floor), 1), "gap_to_speech_db": round(float(speech - floor), 1),
              "music_bed_likely": bool(speech - floor < 30), "transient_hits_per_min": round(hits / (len(x) / 16000 / 60), 1)}
  per = []
  for f in vids:
      name = os.path.splitext(os.path.basename(f))[0]; dur, W, H, fps = probe(f); c = cuts(f); shots = np.diff([0] + c + [dur])
      F = frames(f, 4); faces = []; L = []
      for im in F:
          h, w = im.shape[:2]; det.setInputSize((w, h)); _, fc = det.detect(im)
          faces.append(float(max(fc, key=lambda r: r[2] * r[3])[3] / h) if fc is not None and len(fc) else 0.0)
          lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); L.append((lab[..., 0].mean() / 2.55, lab[..., 0].std() / 2.55, np.hypot(lab[..., 1] - 128, lab[..., 2] - 128).mean(), (lab[..., 2] - 128).mean()))
      fa = np.array(faces); t4 = np.arange(len(fa)) / 4
      jumps = []                                                      # punch-ins / outs: face size change across a cut
      for ct in c:
          a = fa[(t4 > ct - 0.6) & (t4 < ct - 0.05)]; b = fa[(t4 > ct + 0.05) & (t4 < ct + 0.6)]
          if len(a) and len(b) and a.mean() > 0.05 and b.mean() > 0.05: jumps.append(round(float(b.mean() / a.mean()), 2))
      pushes = []                                                     # gradual zooms inside shots
      for s0, s1 in zip([0] + c, c + [dur]):
          seg = fa[(t4 >= s0 + 0.1) & (t4 <= s1 - 0.1)]
          if len(seg) >= 6 and seg.min() > 0.05: pushes.append(round(float(np.polyfit(np.arange(len(seg)) / 4, seg, 1)[0] / seg.mean()), 3))
      trans = []                                                      # dissolve: the frame mid-way looks like neither side
      for ct in c:
          i = int(ct * 4)
          if 1 <= i < len(F) - 2:
              m = lambda p, q: float(np.abs(F[p].astype(np.int16) - F[q].astype(np.int16)).mean())
              trans.append("dissolve" if m(i, i - 1) < m(i - 1, i + 1) * 0.6 and m(i, i + 1) < m(i - 1, i + 1) * 0.6 else "cut")
      O = ocr(f, 2, os.path.join(A, name + "-ocr"))
      caps = []
      for k, fr in enumerate(O):
          for ln in fr["lines"]:
              x, y, w, h = ln["box"]
              if ln["conf"] >= 0.5 and len(ln["text"].strip()) >= 2: caps.append({"t": k / 2, "text": ln["text"], "y": y + h / 2, "h": h, "x": x + w / 2, "w": w})
      # the caption band: of all OCR'd text, captions are the lines that keep changing in one horizontal band (UI text in
      # graphics repeats or sits anywhere). Bucket by y (3 % of the frame); the band with the most distinct texts wins.
      if caps:
          band, hs = {}, {}
          for cp in caps: k_ = round(cp["y"] / 0.03); band.setdefault(k_, set()).add(cp["text"].lower()); hs.setdefault(k_, []).append(cp["h"])
          score = {k_: len(band[k_]) * float(np.median(hs[k_])) ** 1.5 for k_ in band}    # captions: many distinct lines AND big type
          b0 = max(score, key=score.get); h0 = float(np.median(hs[b0]))
          caps = [cp for cp in caps if abs(round(cp["y"] / 0.03) - b0) <= 1 and 0.6 * h0 <= cp["h"] <= 1.6 * h0]
      img = sorted(glob.glob(os.path.join(A, name + "-ocr", "*.jpg")))
      cols = []
      for cp in caps[:200]:                                            # text vs background colour inside the OCR box
          k = int(cp["t"] * 2)
          if k >= len(img): continue
          im = cv2.imread(img[k]); H2, W2 = im.shape[:2]; x0, x1 = int((cp["x"] - cp["w"] / 2) * W2), int((cp["x"] + cp["w"] / 2) * W2); y0, y1 = int((cp["y"] - cp["h"] / 2) * H2), int((cp["y"] + cp["h"] / 2) * H2)
          box = im[max(0, y0):y1, max(0, x0):x1].reshape(-1, 3)
          if len(box) < 20: continue
          lum = box.mean(1); hi, lo = box[lum >= np.percentile(lum, 85)].mean(0), box[lum <= np.percentile(lum, 15)].mean(0)
          bright_is_bg = (lum > lum.mean()).mean() > 0.5                 # the majority of a text box is its backing
          txt, bg = (lo, hi) if bright_is_bg else (hi, lo)
          cols.append((txt[::-1].round().tolist(), bg[::-1].round().tolist()))
      words = [len(cp["text"].split()) for cp in caps]
      au = audio(f); Ls = np.array(L)
      per.append({"video": os.path.basename(f), "duration_s": round(dur, 2), "size": [W, H], "fps": round(fps, 3),
          "cuts": len(c), "cuts_per_min": round(len(c) / dur * 60, 1), "shot_s": {"median": round(float(np.median(shots)), 2), "p25": round(float(np.percentile(shots, 25)), 2), "p75": round(float(np.percentile(shots, 75)), 2)},
          "face_on_screen_share": round(float((fa > 0.05).mean()), 2), "face_height_share": round(float(np.median(fa[fa > 0.05])) if (fa > 0.05).any() else 0, 2),
          "punch_ratio_at_cuts": jumps, "push_per_s_in_shots": pushes, "transitions": {t: trans.count(t) for t in set(trans)},
          "captions": {"lines_seen": len(caps), "y_center_median": round(float(np.median([cp["y"] for cp in caps])), 3) if caps else None,
                       "text_height_frac_median": round(float(np.median([cp["h"] for cp in caps])), 4) if caps else None, "words_per_line_median": float(np.median(words)) if words else None,
                       "uppercase_share": round(sum(cp["text"].isupper() for cp in caps) / len(caps), 2) if caps else None,
                       "text_rgb_median": np.median([c_[0] for c_ in cols], 0).round().tolist() if cols else None, "backing_rgb_median": np.median([c_[1] for c_ in cols], 0).round().tolist() if cols else None,
                       "examples": [cp["text"] for cp in caps[::max(1, len(caps) // 12)]][:12]},
          "grade": {"L": round(float(Ls[:, 0].mean()), 1), "contrast": round(float(Ls[:, 1].mean()), 1), "chroma": round(float(Ls[:, 2].mean()), 1), "warmth_b": round(float(Ls[:, 3].mean()), 1)},
          "audio": au})
      subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"fps={min(1.0, 24 / dur)},scale=240:-2,tile=6x4", "-frames:v", "1", os.path.join(A, name + "-sheet.jpg")])
      kd = os.path.join(A, name + "-shots"); os.makedirs(kd, exist_ok=True)       # one frame per shot (mid-shot), full width
      for k, (s0, s1) in enumerate(zip([0] + c, c + [dur])):
          subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(s0 + s1) / 2:.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", os.path.join(kd, f"{k:03d}_{s0:06.2f}.jpg")])
      print("✓", name, f"{per[-1]['cuts_per_min']} cuts/min, shot median {per[-1]['shot_s']['median']} s, captions y {per[-1]['captions']['y_center_median']}", flush=True)
  agg = lambda key: [p for p in per]
  style = {"videos": per, "summary": {
      "cuts_per_min_median": st.median(p["cuts_per_min"] for p in per), "shot_median_s": st.median(p["shot_s"]["median"] for p in per),
      "face_on_screen_share": st.median(p["face_on_screen_share"] for p in per), "face_height_share": st.median(p["face_height_share"] for p in per),
      "punch_ins_per_cut": round(sum(sum(1 for r in p["punch_ratio_at_cuts"] if r > 1.08 or r < 0.92) for p in per) / max(1, sum(len(p["punch_ratio_at_cuts"]) for p in per)), 2),
      "captions_y_center": st.median(p["captions"]["y_center_median"] for p in per if p["captions"]["y_center_median"] is not None) if any(p["captions"]["y_center_median"] for p in per) else None,
      "caption_words_per_line": st.median(p["captions"]["words_per_line_median"] for p in per if p["captions"]["words_per_line_median"]) if any(p["captions"]["words_per_line_median"] for p in per) else None,
      "lufs_median": st.median(p["audio"]["lufs"] for p in per), "music_bed_share": round(sum(p["audio"].get("music_bed_likely", False) for p in per) / len(per), 2)}}
def features(p):
    """Plain yes/no-style features per video — the 'every video vs once' split is computed from these."""
    c = p["captions"]; y = c["y_center_median"]; t = c["text_rgb_median"]; g = c["backing_rgb_median"]; F = {}
    F["captions on screen"] = c["lines_seen"] >= 10
    if F["captions on screen"]:
        F[f"captions in the {'top' if y < 0.4 else 'middle' if y < 0.62 else 'bottom'} third"] = True
        F[f"captions ~{int(round(c['words_per_line_median'] or 0))} word(s) per line"] = True
        F["captions in ALL CAPS" if (c["uppercase_share"] or 0) > 0.6 else "captions in sentence/mixed case"] = True
        if t: lum = sum(t) / 3; sat = max(t) - min(t)
        if t: F["caption text " + ("white" if lum > 200 and sat < 40 else "black/dark" if lum < 70 else "yellow" if t[0] > 180 and t[1] > 150 and t[2] < 110 else "coloured")] = True
        if g: F["caption on a solid box" if abs(sum(g) / 3 - sum(t) / 3) > 120 and (max(g) - min(g) < 40) else "caption without a box (stroke/shadow or over picture)"] = True
    F["talking head most of the time" if p["face_on_screen_share"] >= 0.6 else "b-roll / graphics most of the time"] = True
    if 0.15 < p["face_on_screen_share"] < 0.9: F["cuts away to b-roll/graphics"] = True
    F["punch-ins at cuts"] = sum(1 for r in p["punch_ratio_at_cuts"] if r > 1.08 or r < 0.92) >= 2
    F["slow push-ins inside shots"] = sum(1 for r in p["push_per_s_in_shots"] if abs(r) > 0.02) >= 2
    F[f"cut pace: {'fast (> 20/min)' if p['cuts_per_min'] > 20 else 'medium (8–20/min)' if p['cuts_per_min'] >= 8 else 'slow (< 8/min)'}"] = True
    F["dissolves/soft transitions"] = p["transitions"].get("dissolve", 0) >= 2
    F["music bed under the voice"] = p["audio"].get("music_bed_likely", False)
    # SFX density is NOT a feature: the transient counter can't tell SFX from speech consonants (Ad B: 82/min counted, 36 real)
    gr = p["grade"]; F["warm grade" if gr["warmth_b"] > 6 else "cool grade" if gr["warmth_b"] < -2 else "neutral grade"] = True
    F["bright, high-key look" if gr["L"] > 62 else "dark, low-key look" if gr["L"] < 38 else "mid-key look"] = True
    return {k: v for k, v in F.items() if v}
for p in per: p["features"] = sorted(features(p))
allf = sorted({f for p in per for f in p["features"]}); n = len(per)
style["consistency"] = {"videos": n, "every_video": [f for f in allf if sum(f in p["features"] for p in per) == n],
                        "most_videos": [f for f in allf if n > 2 and n - 1 >= sum(f in p["features"] for p in per) > n / 2],
                        "once": [f for f in allf if sum(f in p["features"] for p in per) == 1],
                        "counts": {f: sum(f in p["features"] for p in per) for f in allf}}
json.dump(style, open(os.path.join(A, "style.json"), "w"), indent=1)
print(json.dumps(style["consistency"], indent=1))
print(json.dumps(style["summary"], indent=1))
