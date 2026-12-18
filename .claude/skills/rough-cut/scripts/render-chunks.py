#!/usr/bin/env python3
"""render-chunks.py <job_dir> — render a LONG cut's base video in chunks, then mux the final voice.

Why: splice.sh renders the whole EDL in one filtergraph. With 213 segments that either opens 213 4K decoders (killed)
or, with one input per clip and out-of-order segments, buffers decoded 4K frames until the machine swaps (stalled
1.5 h at 10.7 GB RSS). Here each chunk of ≤ CHUNK segments is one ffmpeg with per-segment seeking (the splice's
exact video path: -copyts, VideoToolbox decode repacked to the source pixel format, trim/setpts/concat, h264_videotoolbox
8M), the chunks are joined with the concat demuxer (stream copy, frame-exact), and the audio is the Auphonic-cleaned voice
that is already the cut's exact length. Verifies the frame count against the EDL.

Optional grade: LUT=<file.cube> applies a 3D LUT to every chunk, straight from the raw (10-bit decode → explicit Rec.709
limited→full RGB 16-bit → lut3d → back to Rec.709 limited, frames tagged bt709). Writes to its own chunk folder and
OUT (default outputs/<job>.graded.mp4); the ungraded base is never touched. VBITRATE overrides the 8M video bitrate.
VOICE overrides the audio (default v2/audio/<job>_auphonic-synced.wav). Re-runs resume: finished chunks carry a .ok marker.
Found on meta-ads-ai-customers-2027 (2026-12-12): 213 segments, 13:34, 48,794 frames = EDL; graded pass ~27 min."""
import json, os, subprocess, sys
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(_REPO, "workflows", "status")); import status, atexit   # the job dashboard
if len(sys.argv) > 1:
    status.begin(sys.argv[1], "render", "base-render", label="Base render in chunks")
    _ok = [False]; atexit.register(lambda: status.end(sys.argv[1], "base-render", ok=_ok[0], msg=None if _ok[0] else "stopped before the frame check passed"))
if subprocess.run(["python3", os.path.join(_REPO, "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")   # ≥ 30 GB before rendering
from fractions import Fraction
if len(sys.argv) < 2: sys.exit(__doc__)
J = os.path.abspath(sys.argv[1]); JOB = os.path.basename(J)
CHUNK, PAD = 16, 1.5
segs = json.load(open(os.path.join(J, "transcript", "cuts.json")))["segments"]
if any(s.get("vshift") for s in segs):                     # split edits (cut on action) only render through splice.sh
    sys.exit("✗ cuts.json has vshift split edits: render this job with splice.sh (render-chunks doesn't apply them)")
voice = os.environ.get("VOICE") or os.path.join(J, "v2", "audio", f"{JOB}_auphonic-synced.wav")
if not os.path.exists(voice): sys.exit(f"no voice track at {voice} (set VOICE=<wav the cut's exact length>)")
LUT = os.environ.get("LUT"); LUT = os.path.abspath(LUT) if LUT else None; VBR = os.environ.get("VBITRATE", "8M")
work = os.path.join(J, "cut", "base-chunks-graded" if LUT else "base-chunks"); os.makedirs(work, exist_ok=True)
GRADE = (f",scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=accurate_rnd+full_chroma_int,format=gbrp16le,"
         f"lut3d=file='{os.path.abspath(LUT)}':interp=trilinear,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd,"
         f"format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv") if LUT else ""
def probe(p, e):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={e}", "-of", "csv=p=0", p],
                          capture_output=True, text=True).stdout.splitlines()[0].split(",")[0].strip()
src = lambda c: os.path.join(J, "raw", c)
fps = Fraction(probe(src(segs[0]["clip"]), "r_frame_rate")); pix = probe(src(segs[0]["clip"]), "pix_fmt")
expect = sum(round((Fraction(s["end"]).limit_denominator(10**7) - Fraction(s["start"]).limit_denominator(10**7)) * fps) for s in segs)
parts = []
for c0 in range(0, len(segs), CHUNK):
    ch = segs[c0:c0 + CHUNK]; out = os.path.join(work, f"chunk{c0 // CHUNK:03d}.mp4"); parts.append(out)
    status.tick(J, "base-render", c0 // CHUNK, total=-(-len(segs) // CHUNK), note=f"chunk {c0 // CHUNK + 1}")
    if os.path.exists(out + ".ok"): continue
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-copyts"]; fc = []
    for i, s in enumerate(ch):
        s0 = max(0.0, s["start"] - PAD)
        cmd += ["-hwaccel", "videotoolbox", "-ss", f"{s0:.6f}", "-t", f"{s['end'] + PAD - s0:.6f}", "-i", src(s["clip"])]
        fc.append(f"[{i}:v]format={pix},trim={s['start']}:{s['end']},setpts=PTS-STARTPTS[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(ch))) + f"concat=n={len(ch)}:v=1:a=0{GRADE}[vc]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vc]", "-an", "-c:v", "h264_videotoolbox", "-b:v", VBR,
            "-video_track_timescale", "90000", out]
    r = subprocess.run(cmd)
    if r.returncode: sys.exit(f"chunk {c0 // CHUNK} failed ({r.returncode})")
    open(out + ".ok", "w").close(); print(f"chunk {c0 // CHUNK + 1}/{-(-len(segs) // CHUNK)} done", flush=True)
lst = os.path.join(work, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
vid = os.path.join(work, "video.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
out = os.environ.get("OUT") or os.path.join(J, "outputs", f"{JOB}.graded.mp4" if LUT else f"{JOB}.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", vid, "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out], check=True)
n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip())
print(f"→ {out}: {n} frames (EDL expects {expect}) {'✓' if n == expect else '✗ MISMATCH'}")
_ok[0] = n == expect
sys.exit(0 if n == expect else 1)
