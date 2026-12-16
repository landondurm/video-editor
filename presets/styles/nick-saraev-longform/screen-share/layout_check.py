# /// script
# dependencies = ["playwright"]
# ///
"""layout_check.py <hf-graphics dir> [ids…] — Lance's spacing rule (2026-12-16): graphics and highlight boxes never
overlap or touch. Loads every comp in headless Chrome, seeks it every 0.5 s, collects the visible graphic boxes of the
active scene (cards, list items, rings, chips, nodes, bubbles, tiles, messages, bars, big text, phones) and reports any
two that overlap or sit closer than GAP px. Nested boxes (one inside the other's subtree) are not compared.
Exit 1 when anything fails."""
import glob, json, os, sys, time
from playwright.sync_api import sync_playwright
GAP = 12
HF = os.path.abspath(sys.argv[1]); ids = sys.argv[2:]
comps = [os.path.join(HF, "compositions", f"{i}.html") for i in ids] or sorted(glob.glob(os.path.join(HF, "compositions", "*.html")))
SEL = ".it,.card2,.node,.chip,.ring,.bub,.tile,.msg,.barrow,.big,.phone,.ttl,.eq,.nt,.num,.rv,.arw,.lbl,.fig"
JS = """([sel, gap]) => {
  const vis = e => { let x = e; while (x && x !== document.body) { const cs = getComputedStyle(x);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false; x = x.parentElement; } return true; };
  const scene = [...document.querySelectorAll('.scene')].find(s => parseFloat(getComputedStyle(s).opacity) > 0.5);
  if (!scene) return [];
  const els = [...scene.querySelectorAll(sel)].filter(vis).map(e => ({e, r: e.getBoundingClientRect()}))
              .filter(o => o.r.width > 4 && o.r.height > 4);
  const out = [];
  for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
    const A = els[i], B = els[j];
    if (A.e.contains(B.e) || B.e.contains(A.e)) continue;
    const dx = Math.max(B.r.left - A.r.right, A.r.left - B.r.right), dy = Math.max(B.r.top - A.r.bottom, A.r.top - B.r.bottom);
    const g = Math.max(dx, dy);
    if (g < gap) out.push([A.e.id || A.e.className, B.e.id || B.e.className, Math.round(g)]);
  }
  return out; }"""
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless=True)
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    for c in comps:
        pg.goto("file://" + c); pg.wait_for_function("!!(window.__timelines && window.__timelines.main)", polling=100, timeout=60000)
        dur = pg.evaluate("window.__timelines.main.duration()"); seen = {}
        t = 0.25
        while t < dur:
            pg.evaluate(f"(()=>{{const T=window.__timelines.main;T.seek({t + 0.01});T.seek({t});}})()")
            for a_, b_, g in pg.evaluate(JS, [SEL, GAP]):
                k = (a_, b_); seen.setdefault(k, (t, g))
            t += 0.5
        name = os.path.basename(c)[:-5]
        if seen:
            bad += 1; print(f"✗ {name}: {len(seen)} pairs too close/overlapping")
            for (a_, b_), (t, g) in list(seen.items())[:8]: print(f"     t={t:.1f}s  {a_} ↔ {b_}  gap {g}px")
        else:
            print(f"✓ {name}")
    b.close()
sys.exit(1 if bad else 0)
