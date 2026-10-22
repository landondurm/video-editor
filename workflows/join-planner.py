# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""
join-planner.py — turn approved picks into a prerender.py pieces file whose joins are tight
(measured air) and whose cut frames are on-lens (measured gaze), using L/J-cuts where the two
rules would otherwise fight.

  uv run workflows/join-planner.py projects/<job>/v2/picks.json [variant]
      → projects/<job>/v2/pieces.json  (variant "A", default)
      → projects/<job>/v2/pieces.<variant>.json  ("B": ~5 % punch at every join, alternating in/out;
         or any key under picks.json "variants", e.g. an alternative edit)
      → projects/<job>/v2/joins.json   per join: air, audio tail (L-cut > 0 / J-cut < 0), gaze at the
         cut frames, conflicts; plus mid-piece glances

picks.json: {"clip": "IMG_5641", "render": {...prerender render block...},
             "picks": [{"id", "from": <first word start (s)>, "to": <last word end (s)>, "text",
                        "beat_after": <air s, optional>, "in": / "out": <fixed audio edge, optional>}],
             "air": [0.15, 0.20], "air_max": 0.25, "variants": {...}}
"from"/"to" are WhisperX word times; they only locate the words. Every edge is MEASURED:

Audio (per join): the outgoing piece's audio ends δa after its last SOUND (the word plus any
trailing breath that runs on from it), the incoming one starts δb before its first sound (a breath
that leads into the word counts as sound, so breaths are never chopped). δa + δb = the join's air:
150–200 ms by default (never > 250), or the pick's "beat_after". δb is held to leave the 70 ms
crossfade inside silence when the previous sound in the source is close.

Picture (per join): the last picture frame of the outgoing piece and the first of the incoming
one must be on-lens (workflows/gaze.py), with the 6 frames before the out / after the in on-lens
too, and no off-lens frame shown in the silent stretch next to a cut. Picture and audio joins
may differ: with t = audio-out − picture-out, t > 0 is an L-cut (his last word runs on under the
next shot), t < 0 a J-cut. The planner takes the smallest |t| that satisfies the eyes; t also
shifts the incoming piece's picture in, so the incoming audio never starts until the tail is
done and the air is unchanged. Both picture edges stay on the frame grid (air is nudged within
its range to make that exact). When no t within ±0.8 s works, the join is a CONFLICT: reported,
with the best available option used.
"""
import json, os, subprocess, sys

import numpy as np

FPS = 30
HOP = 0.005
WIN_F = 6          # frames that must be on-lens next to a cut
SP = -45.0         # speech threshold, dBFS (his speech peaks −22…−30)


def envelope(src):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32); n = int(48000 * HOP)
    return 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)


class Audio:
    def __init__(self, src):
        self.e = envelope(src); self.room = float(np.percentile(self.e, 5))
        quiet = self.e[self.e < -50]                    # non-speech: noise floor incl. room clicks
        self.snd = max(self.room + 12, float(np.median(quiet)) + 8 if len(quiet) else self.room + 12)

    def i(self, t): return int(round(t / HOP))
    def t(self, i): return i * HOP

    def speech_on(self, w0):
        """The silence→speech edge nearest WhisperX's word start (its starts run ~50–100 ms late,
        and the window may also hold the tail of the previous word)."""
        a, b = self.i(w0 - 0.30), self.i(w0 + 0.10); seg = self.e[a - 1:b] > SP
        up = [a + i - 1 for i in range(1, len(seg)) if seg[i] and not seg[i - 1]]
        return self.t(min(up, key=lambda i: abs(self.t(i) - w0))) if up else w0

    def speech_off(self, w1):
        a, b = self.i(w1 - 0.10), self.i(w1 + 0.35); seg = self.e[a:b + 1] > SP
        dn = [a + i + 1 for i in range(len(seg) - 1) if seg[i] and not seg[i + 1]]
        return self.t(min(dn, key=lambda i: abs(self.t(i) - w1))) if dn else w1

    def sound_on(self, t_speech, limit=0.6):
        """Walk back from the speech onset while there's sound (breath) with gaps < 40 ms."""
        i = self.i(t_speech); lo = self.i(t_speech - limit); gap = 0
        while i > lo:
            if self.e[i - 1] > self.snd: gap = 0
            else:
                gap += 1
                if gap * HOP >= 0.04: return self.t(i - 1 + gap)
            i -= 1
        return self.t(i)

    def sound_off(self, t_speech, limit=0.6):
        i = self.i(t_speech); hi = self.i(t_speech + limit); gap = 0
        while i < hi:
            if self.e[i] > self.snd: gap = 0
            else:
                gap += 1
                if gap * HOP >= 0.04: return self.t(i - gap + 1)
            i += 1
        return self.t(i)

    def prev_sound_end(self, t, look=1.0):
        a = self.i(t - look); idx = np.where(self.e[a:self.i(t) - 1] > self.snd)[0]
        return self.t(a + idx[-1] + 1) if len(idx) else t - look

    def next_sound_start(self, t, look=1.0):
        a = self.i(t) + 1; idx = np.where(self.e[a:self.i(t + look)] > self.snd)[0]
        return self.t(a + idx[0]) if len(idx) else t + look


def plan(picks_path, variant="A"):
    P = json.load(open(picks_path)); job = os.path.dirname(os.path.dirname(os.path.abspath(picks_path)))
    V = P.get("variants", {}).get(variant, {})
    picks = [dict(p) for p in P["picks"]]
    for pid, ch in V.get("picks", {}).items():
        next(p for p in picks if p["id"] == pid).update(ch)
    clip = P["clip"]; rb = P["render"]
    src = os.path.join(job, rb.get("source_dir", "raw"), clip + rb.get("source_ext", ".MP4"))
    A = Audio(src)
    G = json.load(open(os.path.join(job, "transcript", "gaze.json")))[clip]
    on = np.array([f["on_lens"] for f in G["frames"]]); score = [f["score"] for f in G["frames"]]
    for t in P.get("verified_on_lens", []):              # frames a human checked on the picture (logged in
        on[int(round(t * FPS))] = True                  # the job NOTES): overrides the conservative blink pad
    nfr = len(on)
    lo_air, hi_air = P.get("air", [0.15, 0.20]); air_max = P.get("air_max", 0.25)

    # measured sound edges per pick
    for p in picks:
        so = A.speech_on(p["from"]); sf = A.speech_off(p["to"])
        p["_on"] = A.sound_on(so); p["_off"] = A.sound_off(sf)
        if "splice_in" in p: p["_on"] = p["splice_in"]  # an edge inside connected speech (a splice)

    def ok(f0, f1):                                    # frames [f0, f1) all on-lens
        f0, f1 = max(0, f0), min(nfr, f1)
        return f1 > f0 and bool(on[f0:f1].all())

    joins = []; pieces = [{"id": p["id"], "clip": clip, "text": p["text"]} for p in picks]
    # first piece: picture + audio start together, ~0.12 s before the first sound, eyes on lens
    p0 = picks[0]; best = None
    for f in range(int(np.floor((p0["_on"] - 0.10) * FPS)), int(np.floor((p0["_on"] - 0.60) * FPS)) - 1, -1):
        if ok(f, max(f + WIN_F, int(np.ceil(p0["_on"] * FPS)))):
            best = f; break
    pieces[0]["in"] = (best if best is not None else int(np.floor((p0["_on"] - 0.12) * FPS))) / FPS
    if best is None:
        joins.append({"join": f"start → {p0['id']}", "conflict": "no on-lens first frame within 0.6 s before the first word"})
    for k in range(len(picks) - 1):
        a, b = picks[k], picks[k + 1]
        target = a.get("beat_after")
        rng = (target - 0.05, target + 0.05) if target else tuple(a.get("air_after", (lo_air, hi_air)))   # per-join override
        # δb: keep the incoming crossfade half (35 ms) clear of the previous source sound
        room_b = b["_on"] - A.prev_sound_end(b["_on"]) - 0.04
        room_a = A.next_sound_start(a["_off"]) - a["_off"] - 0.04
        db = 0.0 if "splice_in" in b else max(0.02, min(0.07, room_b))   # a splice starts exactly at its edge
        # air: the value in range, closest to the target centre, that puts both picture edges on the grid
        mid = target or (lo_air + hi_air) / 2
        base = a["_off"] - b["_on"]                     # a_out − b_in = base + air must be a whole number of frames
        cands = [n / FPS - base for n in range(int(np.floor((base + rng[0]) * FPS)) - 1, int(np.ceil((base + rng[1]) * FPS)) + 2)]
        cands = [x for x in cands if rng[0] - 1e-6 <= x <= rng[1] + 1e-6] or [min(max(mid, rng[0]), rng[1])]
        air = min(cands, key=lambda x: abs(x - mid))
        da = air - db
        if da > room_a:                                 # outgoing side has a sound close after: give air to δb
            da = max(0.02, room_a); db = air - da
        a_out = a["_off"] + da; b_in = b["_on"] - db
        d = round((a_out - b_in) * FPS)                 # picture: pA_out = B.in + d frames
        # search the picture cut: smallest |t|, t = a_out − pA_out
        best = None
        for step in range(0, int(0.8 * FPS) + 1):
            for s in ((0,) if step == 0 else (step, -step)):
                fa = int(round(a_out * FPS)) - s          # picture out frame (exclusive)
                fb = fa - d                               # picture in frame of b
                t = a_out - fa / FPS
                if fa / FPS < a["_on"] + 0.5 or fb / FPS > b["_off"] - 0.5:
                    continue
                need_a = ok(fa - WIN_F, fa) and (fa / FPS <= a["_off"] or ok(int(np.floor(a["_off"] * FPS)), fa))
                need_b = ok(fb, fb + WIN_F) and (fb / FPS >= b["_on"] or ok(fb, int(np.ceil(b["_on"] * FPS))))
                if need_a and need_b:
                    best = (fa, fb, t); break
            if best: break
        rec = {"join": f"{a['id']} → {b['id']}", "air_s": round(air, 3), "audio_out_src": round(a_out, 3), "audio_in_src": round(b_in, 3)}
        if best is None:
            # conflict: least-bad option = most on-lens frames across both windows, smallest |t|
            opts = []
            for s in range(-int(0.8 * FPS), int(0.8 * FPS) + 1):
                fa = int(round(a_out * FPS)) - s; fb = fa - d
                good = on[max(0, fa - WIN_F):fa].sum() + on[fb:fb + WIN_F].sum()
                opts.append((-good, abs(s), fa, fb))
            _, _, fa, fb = min(opts); best = (fa, fb, a_out - fa / FPS)
            rec["conflict"] = "no picture cut within ±0.8 s puts both cut frames on-lens at this air"
        fa, fb, t = best
        pieces[k]["out"] = fa / FPS; pieces[k + 1]["in"] = fb / FPS
        if abs(t) > 1e-6:
            pieces[k]["audio_tail"] = round(t, 4)
        rec.update({"picture_out_src": round(fa / FPS, 4), "picture_in_src": round(fb / FPS, 4),
                    "audio_tail_s": round(t, 3), "kind": "straight" if abs(t) < 1e-6 else ("L-cut" if t > 0 else "J-cut"),
                    "last_frame": {"t": round((fa - 1) / FPS, 3), "score": score[fa - 1], "on_lens": bool(on[fa - 1])},
                    "first_frame": {"t": round(fb / FPS, 3), "score": score[fb], "on_lens": bool(on[fb])}})
        joins.append(rec)
    # last piece: audio ~0.3 s after the last sound (into the end-card black); picture on the last
    # on-lens frame at or before that, the rest of the audio runs on under the black (L-cut)
    pl = picks[-1]; a_end = pl["_off"] + 0.30; fa_end = int(round(a_end * FPS)); best = None
    for f in range(fa_end, int(np.floor((pl["_off"] - 0.8) * FPS)), -1):
        if ok(f - WIN_F, f) and (f / FPS <= pl["_off"] or ok(int(np.floor(pl["_off"] * FPS)), f)):
            best = f; break
    fe = best if best is not None else fa_end
    pieces[-1]["out"] = fe / FPS
    if a_end - fe / FPS > 1e-6:
        pieces[-1]["audio_tail"] = round(a_end - fe / FPS, 4)
    if best is None:
        joins.append({"join": f"{pl['id']} → end", "conflict": "no on-lens last frame"})
    joins.append({"join": f"{pl['id']} → end", "picture_out_src": round(fe / FPS, 4), "audio_tail_s": round(a_end - fe / FPS, 3),
                  "last_frame": {"t": round((fe - 1) / FPS, 3), "score": score[fe - 1], "on_lens": bool(on[fe - 1])}})
    for p in pieces:
        p["in"] = round(p["in"], 4); p["out"] = round(p["out"], 4)
    # punch variant: ~5 % at every join, alternating in / out so punches never stack
    if V.get("punch_every_join"):
        amt = V["punch_every_join"]
        for k, p in enumerate(pieces[1:], 1):
            p["punch"] = amt if k % 2 else round(1 / (1 + amt) - 1, 4)
    # mid-piece glances (report only)
    glances = []
    for p in pieces:
        f0, f1 = int(round(p["in"] * FPS)), int(round(p["out"] * FPS)); run = 0
        for f in list(range(f0, f1)) + [None]:
            if f is not None and not on[f]:
                run += 1; continue
            if run >= 6:
                fr = range((f if f is not None else f1) - run, (f if f is not None else f1))
                blink = any(G["frames"][x]["blink"] for x in fr) and run <= 12   # a blink plus its padding
                glances.append({"piece": p["id"], "from_src": round(fr[0] / FPS, 3), "to_src": round((fr[-1] + 1) / FPS, 3),
                                "frames": run, "kind": "blink" if blink else "off-lens"})
            run = 0
    render = {**rb, **V.get("render", {})}
    out = {"render": render, "pieces": pieces}
    if variant != "A":
        out = {"variant": variant, **out}
    name = "pieces.json" if variant == "A" else f"pieces.{variant}.json"
    json.dump(out, open(os.path.join(job, "v2", name), "w"), indent=2)
    json.dump({"variant": variant, "joins": joins, "mid_piece_glances": glances}, open(os.path.join(job, "v2", f"joins{'' if variant == 'A' else '.' + variant}.json"), "w"), indent=2)
    # report
    tl = 0.0
    print(f"{os.path.basename(job)} {variant}")
    for k, p in enumerate(pieces):
        n = round((p["out"] - p["in"]) * FPS)
        print(f"  {p['id']}: {p['in']:7.3f} → {p['out']:7.3f}  ({n / FPS:5.2f} s){'  audio_tail %+.3f' % p['audio_tail'] if p.get('audio_tail') else ''}")
        tl += n / FPS
    for j in joins:
        c = f"  ⚠ CONFLICT: {j['conflict']}" if j.get("conflict") else ""
        if "air_s" in j:
            print(f"  join {j['join']}: air {j['air_s'] * 1000:.0f} ms, {j['kind']} {j['audio_tail_s'] * 1000:+.0f} ms, last frame score {j['last_frame']['score']}, first {j['first_frame']['score']}{c}")
        elif c:
            print(f"  {j['join']}:{c}")
    print(f"  runtime {tl:.2f} s; mid-piece glances: {sum(g['kind'] == 'off-lens' for g in glances)} off-lens, {sum(g['kind'] == 'blink' for g in glances)} blinks ≥ 6 frames")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    plan(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "A")
