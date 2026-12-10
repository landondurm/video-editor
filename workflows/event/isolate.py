# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["demucs", "numpy", "soundfile", "torchaudio<2.9", "torch<2.9"]
# ///
"""
event/isolate.py — find venue/DJ music under each bite and isolate the voice where it's there (Demucs).

  uv run workflows/event/isolate.py projects/<job> [--write]

For every bite in event/cut.json: extract the bite's audio window (+0.3 s each side), separate it with Demucs
htdemucs into vocals / drums / bass / other, and measure each stem during the SPEECH span:
  music present  ⇔  bass within 30 dB of the vocals, or drums within 15 dB of the vocals
                    (calibrated on this shoot, v7: room tone, crowd murmur, claps and mic handling land in "other"/"drums"
                    at 17–26 dB under the voice with NO bass (−47…−64 dB under); the DJ bed under Darla's intro shows up
                    as bass 9–16 dB under the voice. Bass is the tell.)
  isolation risk ⇔  the vocals stem loses > 3 dB vs the original in speech-dominant frames (the voice itself
                    is being eaten → thin/watery), or music is within 10 dB of the voice (more to remove → more
                    artefacts). Risky bites are flagged for the user to audition; this file can't listen.
--write: isolated vocals (48 kHz) → event/iso/<bite>.wav and cut.json bite["iso"] = {"path", "t0"} for every
bite with music present; build.py then uses the isolated voice for that bite.
Event mode only.
"""
import json, os, subprocess, sys

import numpy as np, soundfile as sf, torch
from demucs.apply import apply_model
from demucs.pretrained import get_model

SR = 44100


def load(path, ss, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(ss, 0):.4f}", "-t", f"{dur:.4f}", "-i", path, "-map", "0:a:0",
                          "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-9))


def main():
    job = os.path.abspath(sys.argv[1])
    cp = os.path.join(job, "event", "cut.json"); cut = json.load(open(cp))
    roots = {k: (v if os.path.isabs(v) else os.path.join(job, v)) for k, v in cut["roots"].items()}
    model = get_model("htdemucs"); model.eval()
    names = model.sources                                    # drums, bass, other, vocals
    od = os.path.join(job, "event", "iso"); os.makedirs(od, exist_ok=True)
    report = []
    for it in cut["items"]:
        if "bite" not in it:
            continue
        root, clip = it["src"].split("/", 1)
        d = roots[root]
        path = next(os.path.join(d, f) for f in os.listdir(d) if os.path.splitext(f)[0] == os.path.splitext(clip)[0])
        t0 = max(it["in"] - it.get("apre", 0.1) - 0.3, 0.0)
        t1 = it["out"] + it.get("apost", 0.15) + 0.3
        x = load(path, t0, t1 - t0)
        with torch.no_grad():
            st = apply_model(model, torch.from_numpy(x.T.copy())[None], device="cpu", split=True, overlap=0.25)[0].numpy()
        stems = {n: st[i].T for i, n in enumerate(names)}
        a, b = int((it["in"] - t0) * SR), int((it["out"] - t0) * SR)
        lv = {n: rms_db(stems[n][a:b]) for n in names}
        orig = rms_db(x[a:b])
        music = (lv["bass"] > lv["vocals"] - 30) or (lv["drums"] > lv["vocals"] - 15)
        # voice loss in speech-dominant 50 ms frames
        w = SR // 20; vs, os_ = stems["vocals"][a:b].mean(1), x[a:b].mean(1)
        n = len(vs) // w
        ev = 20 * np.log10(np.sqrt((vs[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
        eo = 20 * np.log10(np.sqrt((os_[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
        top = ev > np.percentile(ev, 60)
        loss = float(np.median(eo[top] - ev[top])) if top.any() else 0.0
        accomp = max(lv["drums"], lv["bass"], lv["other"])
        risk = loss > 3.0 or (music and accomp > lv["vocals"] - 10)
        row = {"id": it["bite"], "src": it["src"], "music": bool(music), "risk": bool(risk), "voice_loss_db": round(loss, 1),
               **{f"{k}_db": round(v, 1) for k, v in lv.items()}, "orig_db": round(orig, 1)}
        report.append(row)
        print(f"{it['bite']:4s} {it['src']:16s} vocals {lv['vocals']:6.1f}  drums {lv['drums']:6.1f}  bass {lv['bass']:6.1f}  "
              f"other {lv['other']:6.1f}  → music {'YES' if music else 'no '}  voice loss {loss:4.1f} dB"
              f"{'  ⚠ AUDITION' if risk else ''}", flush=True)
        if music and "--write" in sys.argv:
            out = os.path.join(od, f"{it['bite']}.wav")
            v48 = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-ar", "48000",
                                  "-f", "f32le", "-"], input=stems["vocals"].astype(np.float32).tobytes(), capture_output=True).stdout
            sf.write(out, np.frombuffer(v48, np.float32).reshape(-1, 2), 48000, subtype="FLOAT")
            it["iso"] = {"path": os.path.relpath(out, job), "t0": round(t0, 4)}
        elif "--write" in sys.argv:
            it.pop("iso", None)
    if "--write" in sys.argv:
        json.dump(cut, open(cp, "w"), indent=1)
        json.dump(report, open(os.path.join(od, "report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
