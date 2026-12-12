#!/usr/bin/env python3
"""compare.py <reference.mp4> <candidate.mp4> — does the candidate LOOK the same as the reference?

Checks stream shape (codec, size, fps, frame count, duration, audio layout) exactly, then per-frame
picture similarity (SSIM + PSNR, worst frame and mean) and the decoded audio (sample-exact md5, else
the largest sample difference). The Apple hardware encoder is not deterministic, so two runs of the
SAME pipeline differ slightly: the noise floor is measured as baseline vs baseline2, and a candidate
passes when it sits inside that floor."""
import json, re, subprocess, sys

def probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,nb_frames,sample_rate,channels:format=duration",
        "-of", "json", p], capture_output=True, text=True).stdout)
    s = {x["codec_type"]: {k: v for k, v in x.items() if k != "codec_type"} for x in j["streams"]}
    return s, round(float(j["format"]["duration"]), 2)

def pic(ref, cand):
    out = subprocess.run(["ffmpeg", "-v", "info", "-i", cand, "-i", ref, "-lavfi",
        "[0:v][1:v]ssim=stats_file=-;[0:v][1:v]psnr=stats_file=/dev/null", "-f", "null", "-"],
        capture_output=True, text=True)
    ss = [float(m) for m in re.findall(r"All:([0-9.]+)", out.stdout)]
    psnr = re.search(r"PSNR .* average:([0-9.inf]+) min:([0-9.inf]+)", out.stderr)
    return {"ssim_mean": round(sum(ss) / len(ss), 5), "ssim_min": round(min(ss), 5), "frames": len(ss),
            "psnr_avg": psnr.group(1), "psnr_min": psnr.group(2)}

def audio(p):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a", "-f", "s16le", "-"], capture_output=True).stdout

def main(ref, cand):
    (sr, dr), (sc, dc) = probe(ref), probe(cand)
    shape_ok = sr == sc and abs(dr - dc) < 0.02
    p = pic(ref, cand); ar, ac = audio(ref), audio(cand)
    if ar == ac: a = {"audio": "identical"}
    else:
        import array
        x, y = array.array("h", ar), array.array("h", ac)
        a = {"audio": "differs", "len": (len(x), len(y)), "max_abs_diff": max(abs(i - j) for i, j in zip(x, y)) if len(x) == len(y) else None}
    r = {"shape_identical": shape_ok, **p, **a}
    if not shape_ok: r["shape"] = {"ref": [sr, dr], "cand": [sc, dc]}
    print(json.dumps(r, indent=1)); return r

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
