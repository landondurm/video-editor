"""beats_from_plan.py <plan.json> <out beats.json> [--pieces pieces.json] — one storyboard beat per spoken line (piece)
from an ad-engine plan (projects/<job>/v2/out/<ad>/plan.json: timeline, layers, cues). Each beat = its time range on the
final timeline, the caption phrases inside it, the graphic(s) on screen, and the sound cues (SFX / music) that fire in it.
Other engines just need to write the same beats.json shape:
  {"video": "...", "fps": ..., "beats": [{"id", "t0", "t1", "said", "caption": [..], "graphic": [..], "sound": [..]}]}"""
import json, sys, os
plan = json.load(open(sys.argv[1])); out = sys.argv[2]
pieces = {}
if "--pieces" in sys.argv:
    pieces = {p["id"]: p for p in json.load(open(sys.argv[sys.argv.index("--pieces") + 1]))["pieces"]}
FPS = 60000 / 1001
# one beat per piece: merge the timeline segments of a piece (a piece can be split by pause trims)
span = {}
for pid, f0, f1, s in plan["timeline"]:
    a, b = s / FPS, (s + f1 - f0) / FPS
    span[pid] = (min(span.get(pid, (a, b))[0], a), max(span.get(pid, (a, b))[1], b))
order = sorted(span, key=lambda k: span[k][0])
NAMES = {"CxFix": "FIX: funnel → the form loses its address field", "CxPrice": "PRICE: the /start price box", "CxWatch": "WATCH: dashboard panels",
         "CxBetter": "BETTER: Day 1 → Day 30 on the real site", "CxEdit": "EDIT: the site editor", "CxStart": "START: /start signup",
         "CxFlip": "FLIP: three boxes flip", "CxPages": "PAGES: 31 pages, services, towns", "CxReviews": "REVIEWS: Google → the site",
         "CxLead": "LEAD: form → Leads → text", "CxSteps": "STEPS: /start steps", "CxTrial": "TRIAL: 30 days free", "CxWait": "WAIT: 6-week calendar",
         "CxBuild": "BUILD: build steps → site → dashboard", "CxReady": "READY: your site is ready", "CxApprove": "APPROVE: look it over",
         "CxFind": "FIND: find your business", "CxDomain": "DOMAIN: connect with one click", "CxChat": "CHAT: changes by message"}
cards = [l for l in plan["layers"] if l["comp"].startswith("Cx")]
caps = next((l["props"]["pages"] for l in plan["layers"] if l["comp"] == "FgCaptions"), [])
beats = []
for pid in order:
    t0, t1 = span[pid]
    on = [l for l in cards if min(t1, l["from"] + l["dur"]) - max(t0, l["from"]) > 0.3]   # skip the 0.2 s hand-off overlaps
    g = []
    for l in on:
        cue = {k: round(v + l["from"], 2) for k, v in l["props"].items() if k.endswith("At") and isinstance(v, (int, float)) and t0 - 0.2 <= v + l["from"] <= t1 + 0.2}
        g.append({"comp": l["comp"], "label": NAMES.get(l["comp"], l["comp"]), "from": round(l["from"], 2), "to": round(l["from"] + l["dur"], 2), "cues": cue})
    c = [" ".join(w["w"] for w in p["words"]) for p in caps if t0 - 0.05 <= p["s"] < t1 - 0.05]
    snd = [{"t": round(c_[0], 2), "kind": c_[1], "db": c_[2]} for c_ in plan.get("cues", []) if t0 <= c_[0] < t1]
    beats.append({"id": pid, "t0": round(t0, 3), "t1": round(t1, 3), "said": " ".join(c), "caption": c, "graphic": g, "sound": snd,
                  "music": "none (r8 template: no music bed)"})
json.dump({"plan": os.path.abspath(sys.argv[1]), "fps": FPS, "duration": plan.get("T"), "beats": beats}, open(out, "w"), indent=1)
print(f"{len(beats)} beats → {out}")
