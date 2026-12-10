"""build.py <job dir> <name> <video.mp4> <beats.json> — the storyboard for one deliverable, BEFORE export.
→ <job>/storyboard/<name>/index.html + frames/*.jpg (+ review.json once you save). Serve it with serve.py.
Every beat shows: two frames from the render, side by side (its first frame and its middle), the time range, what's said / the caption
phrases, the graphic on screen (+ its cue times), the sound + music cues. Per beat: Approve, or Flag with a note and
"one-time fix" vs "permanent rule". Permanent rules go to RULES.md (repo root) on save — read before every edit."""
import json, os, sys, subprocess, html
job, name, video, beats_f = sys.argv[1:5]
HOOK = json.load(open(sys.argv[sys.argv.index("--hook") + 1])) if "--hook" in sys.argv else None   # hook-pass flags (workflows/hook-pass)
B = json.load(open(beats_f)); out = os.path.join(job, "storyboard", name); fr = os.path.join(out, "frames"); os.makedirs(fr, exist_ok=True)
def still(t, f, w=360):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w}:-2", "-q:v", "3", f], check=True)
for b in B["beats"]:
    still((b["t0"] + b["t1"]) / 2, os.path.join(fr, f"{b['id']}-mid.jpg")); still(b["t0"] + 0.05, os.path.join(fr, f"{b['id']}-in.jpg"))
json.dump({**B, "video": os.path.abspath(video), "name": name, "job": os.path.basename(os.path.abspath(job))}, open(os.path.join(out, "beats.json"), "w"), indent=1)
E = lambda s: html.escape(str(s))
cards = []
hook_html = ""
if HOOK:
    fl = HOOK.get("flags", []); os_ = HOOK.get("on_screen", {})
    items = "".join(f'<li><b>{E(f["part"].capitalize())} missing.</b> Re-record: <q>{E(f.get("rerecord") or "—")}</q>' + (f'<br><span class=t>{E(f.get("why", ""))}</span>' if f.get("why") else "") + "</li>" for f in fl)
    chk = "".join(f"<li>{E(c)}</li>" for c in HOOK.get("checks", []))
    chk_html = f"<h2>Dropped — check these</h2><ul>{chk}</ul>" if chk else ""
    body_ = f"<ul>{items}</ul>" if fl else (f"<p>{E(HOOK['note'])}</p>" if HOOK.get("note") else "<p>Context → lean → snapback, all from the footage.</p>")
    hook_html = (f'<section class="hook {"bad" if fl else "ok"}"><h2>Hook</h2>' + body_
                 + (f'<p class=t>On screen from frame 1: “{E(os_.get("text", ""))}” · {E(os_.get("visual", ""))}</p>' if os_ else "") + chk_html + "</section>")
V = lambda f: f"frames/{f}?v={int(os.path.getmtime(os.path.join(fr, f)))}"   # cache-buster: a rebuilt still always reloads
for k, b in enumerate(B["beats"], 1):
    g = "".join(f"<li><b>{E(x['label'])}</b> <span class=t>{x['from']:.2f}–{x['to']:.2f}s</span>" + (f"<br><span class=t>cues: {E(', '.join(f'{c} {v:.2f}s' for c, v in x['cues'].items()))}</span>" if x["cues"] else "") + "</li>" for x in b["graphic"]) or "<li class=t>no graphic</li>"
    s = ", ".join(f"{x['kind']} {x['t']:.2f}s ({x['db']} dB)" for x in b["sound"]) or "none"
    cards.append(f'''<article class="beat" data-id="{E(b['id'])}">
  <div class="frames"><figure><img src="{E(V(b['id'] + '-in.jpg'))}" alt="First frame of beat {k}" loading="lazy"><figcaption>first frame</figcaption></figure><figure><img src="{E(V(b['id'] + '-mid.jpg'))}" alt="Middle frame of beat {k}" loading="lazy"><figcaption>middle</figcaption></figure></div>
  <div class="body">
    <header><span class="n">{k:02d}</span><h2>{E(b['id'])}</h2><span class="t">{b['t0']:.2f}–{b['t1']:.2f}s · {b['t1'] - b['t0']:.1f}s</span></header>
    {('<p class="hookflag">⚑ Hook: ' + E("; ".join(f["part"] + " missing — re-record: " + (f.get("rerecord") or "") for f in HOOK.get("flags", []))) + "</p>") if HOOK and k == 1 and HOOK.get("flags") else ""}
    {"".join(f'<p class="hookflag">⚑ {E(f)}</p>' for f in b.get("flags", []))}
    <p class="said">“{E(b['said'])}”</p>
    <dl><dt>Caption</dt><dd>{" <span class=sep>|</span> ".join(E(c) for c in b['caption']) or '—'}</dd>
        <dt>Graphic</dt><dd><ul>{g}</ul></dd>
        <dt>Sound</dt><dd>{E(s)}</dd><dt>Music</dt><dd>{E(b.get('music', '—'))}</dd></dl>
    <div class="decide">
      <label class="opt"><input type="radio" name="d-{E(b['id'])}" value="approve"> Approve</label>
      <label class="opt flag"><input type="radio" name="d-{E(b['id'])}" value="flag"> Flag</label>
    </div>
    <div class="note" hidden>
      <textarea placeholder="What should change in this beat?"></textarea>
      <div class="kind">This note is a
        <label><input type="radio" name="k-{E(b['id'])}" value="once" checked> one-time fix</label>
        <label><input type="radio" name="k-{E(b['id'])}" value="rule"> permanent rule</label></div>
    </div>
  </div>
</article>''')
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Storyboard · {E(name)}</title>
<style>
:root {{ --bg:#f4f3ef; --card:#fff; --ink:#1c1c1e; --mute:#6b6b70; --line:#e3e1db; --ok:#1a7f45; --flag:#b4232c; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#141416; --card:#1e1e21; --ink:#f1f1f2; --mute:#a2a2a8; --line:#323236; --ok:#3fbf75; --flag:#ff6b6b; color-scheme: dark; }} }}
* {{ box-sizing: border-box; }} body {{ margin:0; background:var(--bg); color:var(--ink); font: 15px/1.45 -apple-system, "Inter", system-ui, sans-serif; }}
.top {{ position: sticky; top: 0; z-index: 5; background: var(--bg); border-bottom: 1px solid var(--line); padding: 14px 20px; display:flex; gap:16px; align-items:center; flex-wrap: wrap; }}
.top h1 {{ font-size: 18px; margin: 0; }} .top .sum {{ color: var(--mute); font-variant-numeric: tabular-nums; }} .top .sp {{ flex:1; }}
button {{ font: inherit; font-weight: 600; border: 0; border-radius: 8px; padding: 9px 16px; background: var(--ink); color: var(--bg); cursor: pointer; }}
#status {{ color: var(--mute); }} main {{ max-width: 1100px; margin: 0 auto; padding: 20px; display: grid; gap: 16px; }}
.beat {{ display: grid; grid-template-columns: 380px 1fr; gap: 18px; background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px; }}
.beat.approve {{ border-color: var(--ok); box-shadow: inset 4px 0 0 var(--ok); }} .beat.flag {{ border-color: var(--flag); box-shadow: inset 4px 0 0 var(--flag); }}
.frames {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; align-content: start; }} .frames figure {{ margin: 0; }}
.frames img {{ width: 100%; max-width: 100%; border-radius: 8px; display:block; }}
.frames figcaption {{ color: var(--mute); font-size: 12px; margin-top: 4px; text-align: center; }}
header {{ display:flex; align-items: baseline; gap: 10px; }} header h2 {{ margin:0; font-size: 17px; }} .n {{ color: var(--mute); font-variant-numeric: tabular-nums; }}
.t {{ color: var(--mute); font-size: 13px; font-variant-numeric: tabular-nums; }} .said {{ font-size: 16px; margin: 6px 0 10px; }}
dl {{ display: grid; grid-template-columns: 70px 1fr; gap: 4px 12px; margin: 0 0 12px; }} dt {{ color: var(--mute); font-size: 12px; text-transform: uppercase; letter-spacing: .06em; padding-top: 2px; }}
dd {{ margin: 0; }} ul {{ margin: 0; padding-left: 16px; }} .sep {{ color: var(--mute); }}
.decide {{ display:flex; gap: 10px; }} .opt {{ border: 1px solid var(--line); border-radius: 8px; padding: 6px 12px; cursor: pointer; }}
.note textarea {{ width: 100%; min-height: 70px; margin-top: 10px; font: inherit; border: 1px solid var(--line); border-radius: 8px; padding: 8px; background: var(--bg); color: var(--ink); }}
.kind {{ margin-top: 6px; color: var(--mute); display:flex; gap: 14px; flex-wrap: wrap; }}
.hook {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 18px; }} .hook h2 {{ margin: 0 0 6px; font-size: 16px; }}
.hook.bad {{ border-color: var(--flag); box-shadow: inset 4px 0 0 var(--flag); }} .hook.ok {{ border-color: var(--ok); box-shadow: inset 4px 0 0 var(--ok); }}
.hook ul {{ margin: 0; }} .hookflag {{ color: var(--flag); font-weight: 600; margin: 6px 0 0; }}
@media (max-width: 640px) {{ .beat {{ grid-template-columns: 1fr; }} .frames {{ max-width: 100%; }} }}
</style></head><body>
<div class="top"><h1>Storyboard · {E(name)}</h1><span class="sum" id="sum"></span><span class="sp"></span><span id="status"></span><button id="save">Save review</button></div>
<main>{hook_html}{"".join(cards)}</main>
<script>
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
function state() {{ return $$(".beat").map(b => {{ const d = $("input[name^=d-]:checked", b), k = $("input[name^=k-]:checked", b);
  return {{ id: b.dataset.id, decision: d ? d.value : null, note: $("textarea", b).value.trim(), kind: k ? k.value : "once" }}; }}); }}
function paint() {{ let a = 0, f = 0; $$(".beat").forEach(b => {{ const d = $("input[name^=d-]:checked", b); b.classList.toggle("approve", d && d.value === "approve");
  b.classList.toggle("flag", d && d.value === "flag"); $(".note", b).hidden = !(d && d.value === "flag"); if (d) d.value === "approve" ? a++ : f++; }});
  $("#sum").textContent = `${{a}} approved · ${{f}} flagged · ${{$$(".beat").length - a - f}} to review`; }}
document.addEventListener("change", paint);
fetch("review.json").then(r => r.ok ? r.json() : null).then(rv => {{ if (!rv) return paint(); for (const x of rv.beats || []) {{ const b = $(`.beat[data-id="${{CSS.escape(x.id)}}"]`); if (!b) continue;
  if (x.decision) {{ const i = $(`input[name^=d-][value=${{x.decision}}]`, b); if (i) i.checked = true; }} $("textarea", b).value = x.note || "";
  const k = $(`input[name^=k-][value=${{x.kind || "once"}}]`, b); if (k) k.checked = true; }} paint(); }}).catch(paint);
$("#save").onclick = async () => {{ const s = state(); const bad = s.filter(x => x.decision === "flag" && !x.note);
  if (bad.length) {{ $("#status").textContent = `Add a note to flagged beat ${{bad[0].id}}`; return; }}
  $("#status").textContent = "Saving…"; try {{ const r = await fetch("api/review", {{ method: "POST", headers: {{ "content-type": "application/json" }}, body: JSON.stringify({{ beats: s }}) }});
  const j = await r.json(); $("#status").textContent = r.ok ? `Saved ${{new Date(j.saved).toLocaleTimeString()}}${{j.rules_added ? ` · ${{j.rules_added}} rule(s) added to RULES.md` : ""}}` : "Save failed: " + j.error; }}
  catch (e) {{ $("#status").textContent = "Save failed — is serve.py running?"; }} }};
</script></body></html>'''
open(os.path.join(out, "index.html"), "w").write(page)
print(f"{len(B['beats'])} beats → {out}/index.html")
