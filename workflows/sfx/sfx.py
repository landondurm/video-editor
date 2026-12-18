# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile", "scipy", "pyloudnorm"]
# ///
"""sfx.py — the sound-effects step: real recorded SFX (Openverse → Real SFX) + code-generated SFX (earshot), frame-accurate.

  uv run workflows/sfx/sfx.py fetch [--per-role 8]          Openverse → assets/sfx/openverse/<role>/ (CC0 + Public Domain
                                                            only: these run as paid ads) + credits.json; reindex Real SFX
  uv run workflows/sfx/sfx.py short <clip folder>           one paid-social short: → outputs/<name>.sfx.mp4 (+ _sfx.wav)

What `short` does, touching nothing upstream (it reads what the paid-social build already wrote):
  cues     styles/paid-social/sfx.json: every pop / tick / swipe / whoosh / thud the build emitted, with its time + gain
  real     swipe, whoosh, thud → Real SFX (.claude/skills/real-sfx): from_cues.py swaps each cue for a REAL recording from
           the Openverse library (whooshes land on their measured peak, hits on their arrival), mix.py renders the track
  code     pop, tick → earshot (tools/earshot): the bank sound rendered as code, its measured peak placed on the cue's
           exact video frame (fps-snapped), level from the cue's gain
  mix      voice (the short's Auphonic voice, untouched) + both SFX tracks; ×4-oversampled limiter at −2 dBFS (the
           paid-social build's own), AAC 256k; picture = the build's silent render, stream-copied
Before/after: outputs/<name>.paid-social.mp4 (the build's synthesized SFX) vs outputs/<name>.sfx.mp4."""
import json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request
from fractions import Fraction

import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
LIB = os.path.join(REPO, "assets", "sfx", "openverse"); RSFX = os.path.join(REPO, ".claude", "skills", "real-sfx")
EARSHOT = os.path.join(REPO, "tools", "earshot", ".venv", "bin", "earshot"); SR = 48000
OK_LICENSES = {"cc0", "pdm"}                           # no attribution owed, commercial use and edits allowed (paid ads)
QUERIES = {"whoosh": ["whoosh", "swoosh", "swish", "swipe whoosh", "fast whoosh"],
           "hit": ["impact hit", "punch impact", "thud", "cinematic hit"]}
DUR_MS = {"whoosh": (150, 2500), "hit": (150, 2500)}
REAL = {"swipe", "whoosh", "thud"}                     # cue kinds → real recordings (Real SFX)
CODE = {"pop": "ui_pop/soft", "tick": "hover_tick/mid"}  # cue kinds → earshot bank sounds (code)

def run(cmd, **kw): return subprocess.run(cmd, check=True, **kw)

def fetch(per_role):
    os.makedirs(LIB, exist_ok=True); cp = os.path.join(LIB, "credits.json")
    credits = json.load(open(cp)) if os.path.exists(cp) else {}
    for role, qs in QUERIES.items():
        d = os.path.join(LIB, role); os.makedirs(d, exist_ok=True); got = len([f for f in os.listdir(d) if f.endswith(".mp3")])
        for q in qs:
            if got >= per_role: break
            url = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "page_size": 20})
            res = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "video-editor-sfx/1.0"}), timeout=30))["results"]
            for r in res:
                if got >= per_role: break
                lo, hi = DUR_MS[role]
                if r["license"] not in OK_LICENSES or not r.get("duration") or not lo <= r["duration"] <= hi or r["id"] in credits: continue
                name = re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")[:40]
                f = os.path.join(d, f"{role}-{name}-{r['id'][:8]}.{r.get('filetype') or 'mp3'}")
                try:
                    urllib.request.urlretrieve(r["url"], f)
                except Exception as e:
                    print(f"  ✗ {r['title']}: {e}"); continue
                credits[r["id"]] = {"file": os.path.relpath(f, REPO), "role": role, "title": r["title"], "creator": r.get("creator"),
                                    "license": r["license"], "license_version": r.get("license_version"), "license_url": r.get("license_url"),
                                    "source": r.get("source"), "landing": r.get("foreign_landing_url"), "url": r["url"], "query": q}
                got += 1; print(f"  + {role:6s} {r['license']:4s} {r['duration'] / 1000:4.1f}s  {r['title'][:50]}  ({r.get('creator')})")
        print(f"{role}: {got} sounds")
    json.dump(credits, open(cp, "w"), indent=1)
    run(["python3", os.path.join(RSFX, "scripts", "build_index.py")], cwd=RSFX)

def earshot_take(sound_id, cache):
    """render once per id; the take's measured peak time (s) from earshot's own JSON"""
    if sound_id not in cache:
        wav = os.path.join(cache["_dir"], sound_id.replace("/", "_") + ".wav")
        out = run([EARSHOT, "sfx", "render", sound_id, "-o", wav, "--json"], capture_output=True, text=True).stdout
        js = json.loads(out[out.index("{"):]); peak = None
        for k in ("peak_s", "peak", "apex_s", "t_peak"):
            if isinstance(js.get(k), (int, float)): peak = float(js[k]); break
        x, sr = sf.read(wav, dtype="float32", always_2d=True)
        if peak is None: peak = float(np.argmax(np.abs(x[:, 0])) / sr)
        cache[sound_id] = (x[:, 0], sr, peak)
    return cache[sound_id]

def short(folder):
    folder = os.path.abspath(folder); name = os.path.basename(folder)
    ps = os.path.join(folder, "styles", "paid-social"); work = os.path.join(folder, "work-sfx"); os.makedirs(work, exist_ok=True)
    events = json.load(open(os.path.join(ps, "sfx.json")))["events"]
    silent = os.path.join(ps, "renders", "silent.mp4"); base = os.path.join(folder, "outputs", f"{name}.mov")
    plan = json.load(open(os.path.join(ps, "plan.json"))); fps = float(Fraction(plan.get("fps", "30000/1001")))
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent], capture_output=True, text=True).stdout)
    n = int(round(dur * SR))
    voice = os.path.join(work, "voice.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-map", "0:a", "-ac", "2", "-ar", str(SR), "-t", f"{dur:.4f}", "-c:a", "pcm_s24le", voice])
    # ---- real recordings: Real SFX from_cues (its own aliases: swipe → whoosh, thud → hit) + mix.py, SFX track only
    real_ev = [e for e in events if e["sfx"] in REAL]
    json.dump({"events": [{"t": e["t"], "kind": e["sfx"]} for e in real_ev]}, open(os.path.join(work, "real-cues.in.json"), "w"))
    cues = os.path.join(work, "real-cues.json")
    run(["python3", os.path.join(RSFX, "scripts", "from_cues.py"), os.path.join(work, "real-cues.in.json"), "--video", silent, "--out", cues], cwd=RSFX)
    c = json.load(open(cues)); c["video"] = silent; c["keep_audio"] = "no"; c.pop("base_audio", None); json.dump(c, open(cues, "w"), indent=1)
    run(["python3", os.path.join(RSFX, "scripts", "mix.py"), cues, "--out", os.path.join(work, "real.mp4")], cwd=RSFX)
    rt = os.path.join(work, "real_sfx_track.wav")
    if not os.path.exists(rt): rt = next(os.path.join(work, f) for f in os.listdir(work) if f.endswith("_sfx_track.wav"))
    real, rsr = sf.read(rt, dtype="float32", always_2d=True); assert rsr == SR, rsr
    real = np.pad(real[:n], ((0, max(0, n - len(real))), (0, 0)))
    if real.shape[1] == 1: real = np.repeat(real, 2, 1)
    # ---- code sounds: earshot, the take's peak on the cue's frame
    cache = {"_dir": work}; code = np.zeros((n, 2), np.float32); placed = []
    for e in events:
        if e["sfx"] not in CODE: continue
        x, sr, pk = earshot_take(CODE[e["sfx"]], cache); assert sr == SR
        t = round(e["t"] * fps) / fps                                     # the exact video frame
        s0 = int(round((t - pk) * SR)); g = 10 ** ((e["gain"] + 6) / 20)  # bank takes render at −1 dBFS peak; cue gain as in the build
        a, b = max(0, s0), min(n, s0 + len(x))
        if b > a: code[a:b] += (x[a - s0:b - s0] * g)[:, None]
        placed.append((e["sfx"], round(t, 3)))
    sf.write(os.path.join(work, "code_sfx_track.wav"), code, SR, subtype="PCM_24")
    sfx = real + code
    # level: the new SFX layer sits where the build's own synthesized layer sat under the voice (same integrated
    # loudness), so before/after compares sounds, not volume; one gain for the whole layer keeps real vs code balance
    import pyloudnorm as pyln, scipy.signal as ss
    old = np.zeros(n)
    for e in events:
        x, sr = sf.read(os.path.join(REPO, "presets", "styles", "paid-social", "sfx", e["sfx"] + ".wav"), dtype="float32", always_2d=True)
        x = x[:, 0] if sr == SR else ss.resample_poly(x[:, 0], SR, sr)
        s0 = int(e["t"] * SR); b_ = min(n, s0 + len(x))
        if b_ > s0: old[s0:b_] += x[:b_ - s0] * 10 ** (e["gain"] / 20)
    m = pyln.Meter(SR); lo, ln_ = m.integrated_loudness(np.c_[old, old]), m.integrated_loudness(sfx)
    sfx *= 10 ** ((lo - ln_) / 20); print(f"  SFX layer level-matched to the build's: {ln_:.1f} → {lo:.1f} LUFS")
    sf.write(os.path.join(folder, "outputs", f"{name}_sfx.wav"), sfx, SR, subtype="PCM_24")
    # ---- final mix: voice + SFX, the build's limiter, onto the silent picture
    out = os.path.join(folder, "outputs", f"{name}.sfx.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", voice, "-i", os.path.join(folder, "outputs", f"{name}_sfx.wav"), "-filter_complex",
         "[1:a][2:a]amix=inputs=2:normalize=0:duration=first,aresample=192000,"
         "alimiter=limit=0.7943:level=disabled:attack=5:release=50:asc=1:latency=1,aresample=48000[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}", out])
    kinds = {}
    for e in events: kinds[e["sfx"]] = kinds.get(e["sfx"], 0) + 1
    print(f"✓ {out}\n  cues {kinds} · real (Openverse via Real SFX): {len(real_ev)} · code (earshot): {len(placed)}")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "fetch": fetch(int(sys.argv[sys.argv.index("--per-role") + 1]) if "--per-role" in sys.argv else 8)
    elif sys.argv[1] == "short" and len(sys.argv) > 2:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "status")); import status   # dashboard
        with status.step(os.path.abspath(sys.argv[2]), "pass2", "sfx", label="Sound effects"): short(sys.argv[2])
    else: sys.exit(__doc__)
