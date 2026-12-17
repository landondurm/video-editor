#!/usr/bin/env python3
"""song.py — a NAMED song from the music/ library, laid under a section and cut to its beat (librosa).

  python3 workflows/music/song.py find "Drake - Jimmy Cooks"
  python3 workflows/music/song.py place <job> <video.mp4> "Drake - Jimmy Cooks" --from 0 --to 8.5 --out <out.mp4>
          [--hit <video s>]        the video moment a downbeat must land on (default: --from)
          [--track-start <s>]      use this point in the song (e.g. the chorus) instead of its first strong downbeat
          [--bed -18]              music level under the voice (the background-music default: flat, no ducking)
          [--snap-cuts]            move picture cuts within ±3 frames of a beat onto it (split edit, audio untouched;
                                   writes "vshift" into transcript/cuts.json, then re-run splice.sh)
          [--no-music]             reels: don't mix it; write <out>.music-note.txt (song + where to start it in the app)

A comment like "Drake – Jimmy Cooks under the intro" → find it in music/ (filenames "Artist - Title.ext"; matching ignores
case, punctuation and "feat." parts). Not there → exit 2 and say exactly which track to add. Beats come from
tools/overlay.py beats (librosa), cached in music/.beats/. The song starts on a downbeat so its bar lines land on --hit;
the bed runs to --to, its fade-out starting on the last bar line. Video is stream-copied; only the audio is re-mixed."""
import argparse, json, os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.environ.get("MUSIC_DIR", os.path.join(REPO, "music")); EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".aiff")
norm = lambda s: [x for x in (re.sub(r"[^a-z0-9]", "", w) for w in
                  re.sub(r"\(.*?\)|\[.*?\]|\bfeat\.?.*|\bft\..*", " ", s.lower()).replace("&", " and ").split()) if x]

def find(q):
    want = set(norm(q)); best = None
    for f in sorted(os.listdir(LIB)) if os.path.isdir(LIB) else []:
        if not f.lower().endswith(EXT): continue
        have = set(norm(os.path.splitext(f)[0])); score = len(want & have) / max(1, len(want))
        if score >= 0.99 and (best is None or len(have) < best[1]): best = (f, len(have))
    return os.path.join(LIB, best[0]) if best else None

def missing(q):
    print(f"✗ \"{q}\" isn't in music/. Add the track there as  music/{q.replace('–', '-').strip()}.mp3  (or .wav/.m4a), "
             f"a file you're licensed to use, then ask again."); sys.exit(2)

def beats(track):
    cache = os.path.join(LIB, ".beats"); os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, os.path.splitext(os.path.basename(track))[0] + ".json")
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(track):
        subprocess.run([sys.executable, os.path.join(REPO, "tools", "overlay.py"), "beats", track, "--out", p, "--bpm-prior", "110"],
                       check=True, capture_output=True)
    return json.load(open(p))

def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
f_ = sp.add_parser("find"); f_.add_argument("query")
p_ = sp.add_parser("place"); p_.add_argument("job"); p_.add_argument("video"); p_.add_argument("query")
p_.add_argument("--from", dest="t0", type=float, required=True); p_.add_argument("--to", dest="t1", type=float)
p_.add_argument("--hit", type=float); p_.add_argument("--track-start", type=float); p_.add_argument("--bed", type=float, default=-18)
p_.add_argument("--snap-cuts", action="store_true"); p_.add_argument("--no-music", action="store_true"); p_.add_argument("--out", required=True)
a = ap.parse_args()

if a.cmd == "find":
    t = find(a.query)
    if not t: missing(a.query)
    B = beats(t); print(f"✓ {os.path.relpath(t, REPO)} · {B['tempo']} bpm · {len(B['beats'])} beats · {dur(t):.1f}s"); sys.exit(0)

track = find(a.query) or missing(a.query)
B = beats(track); vd = dur(a.video); t1 = min(a.t1 or vd, vd); hit = a.t0 if a.hit is None else a.hit; tdur = dur(track)
downs = B["downbeats"] or B["beats"]
if a.track_start is not None:                                    # the asked-for spot, snapped to its nearest downbeat
    anchor = min(downs, key=lambda d: abs(d - a.track_start))
else:                                                            # the first downbeat after any silent/pickup intro
    anchor = next((d for d in downs if d >= 0.25), downs[0])
s_in = anchor - (hit - a.t0)                                     # song time at the section start
if s_in < 0: anchor = next(d for d in downs if d - (hit - a.t0) >= 0); s_in = anchor - (hit - a.t0)
bar = 4 * 60 / max(B["tempo"], 1)
length = t1 - a.t0
bars = [d - s_in for d in downs if 0 < d - s_in < length]       # bar lines inside the section (section time)
length = min(length, tdur - s_in)
grid = [round(a.t0 + b - s_in, 3) for b in B["beats"] if s_in <= b < s_in + length]
note = {"song": os.path.splitext(os.path.basename(track))[0], "file": os.path.relpath(track, REPO), "tempo": B["tempo"],
        "track_start_s": round(s_in, 3), "track_start_tc": f"{int(s_in // 60)}:{s_in % 60:06.3f}",
        "video_from_s": a.t0, "video_to_s": round(a.t0 + length, 3), "downbeat_on_video_s": hit, "bed_db": a.bed,
        "beats_in_video_time": grid}

if a.snap_cuts:
    J = os.path.join(REPO, "projects", a.job) if not os.path.isdir(a.job) else a.job; cp = os.path.join(J, "transcript", "cuts.json")
    if not os.path.exists(cp): sys.exit("✗ --snap-cuts needs transcript/cuts.json (the splice EDL)")
    E = json.load(open(cp)); S = E["segments"]; fps = 30.0; moved = []
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip()
    if "/" in r: n_, d_ = r.split(",")[0].split("/"); fps = int(n_) / int(d_)
    t = 0.0
    for i in range(1, len(S)):
        t += S[i - 1]["end"] - S[i - 1]["start"]
        if not (a.t0 < t < a.t0 + length): continue
        b = min(grid, key=lambda g: abs(g - t)) if grid else None
        if b is not None and 0 < abs(b - t) <= 3 / fps:
            S[i]["vshift"] = round(float(S[i].get("vshift", 0)) + (b - t), 4); moved.append((round(t, 3), round(b - t, 3)))
    if moved:
        shutil.copy(cp, cp.replace(".json", ".pre-beat.json")); json.dump(E, open(cp, "w"), indent=1)
    note["snapped_cuts"] = moved
    print(f"✓ {len(moved)} picture cuts snapped onto the beat (split edits, audio untouched); re-run splice.sh to render them")

if a.no_music:                                                  # reels: the song goes on in the app (its own licence)
    shutil.copy(a.video, a.out) if os.path.abspath(a.video) != os.path.abspath(a.out) else None
    txt = (f"Song: {note['song']}\nStart the song at {note['track_start_tc']} (a downbeat), under {a.t0:.2f}s → {note['video_to_s']:.2f}s of the video.\n"
           f"Its downbeat lands on {hit:.2f}s. Tempo {B['tempo']} bpm. Exported without music so you can add it in-app.\n")
    open(os.path.splitext(a.out)[0] + ".music-note.txt", "w").write(txt)
    json.dump(note, open(os.path.splitext(a.out)[0] + ".music-note.json", "w"), indent=1)
    print(txt.strip()); sys.exit(0)

fs = max([b for b in bars if length - b <= 2.5 and length - b >= 0.4] or [length - min(1.2, length / 4)])   # fade starts on a bar line
fo = length - fs
flt = (f"[1:a]atrim={s_in:.4f}:{s_in + length:.4f},asetpts=PTS-STARTPTS,aresample=48000,volume={a.bed}dB,"
       f"afade=t=out:st={fs:.3f}:d={fo:.3f},adelay={int(a.t0 * 1000)}:all=1,apad[m];"
       "[0:a]aresample=48000[v];[v][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.891:latency=1[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", track, "-filter_complex", flt, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", a.out], check=True)
json.dump(note, open(os.path.splitext(a.out)[0] + ".music.json", "w"), indent=1)
print(f"✓ {note['song']} under {a.t0:.2f}–{note['video_to_s']:.2f}s from {note['track_start_tc']} in the song ({B['tempo']} bpm, "
      f"downbeat on {hit:.2f}s, {len(grid)} beats in the window) → {a.out}")
