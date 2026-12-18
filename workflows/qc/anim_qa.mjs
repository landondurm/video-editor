// anim_qa.mjs — animation + layout QA on a HyperFrames composition, BEFORE it renders (user, 2026-12-18: text out of its
// box, a cut-off "6", a number off-centre in its ring, rings showing before their card, "nothing moving" all reached review).
//
//   node workflows/qc/anim_qa.mjs <composition dir> [plan.json]     (exit 0 = clean, 1 = findings; JSON → <dir>/anim-qa.json)
//
// Loads <dir>/index.html in HyperFrames' own headless Chrome, seeks the paused GSAP timeline (window.__timelines.main) and
// measures the real DOM at each graphic beat of the plan (paid-social plan.json beats):
//   OVERFLOW   text wider/taller than its box, or a text box poking out of its card / tile / pill / stamp
//   CENTRE     a count's number not centred in its ring (> 12 px), or wider than the ring's inside
//   EARLY      a card / ring / tile / stamp / burst dot visible before its own moment (a fromTo that rendered early)
//   STILL      nothing in the beat's graphic changes between +1.5 s and +2.3 s after it starts (the "not moving" note)
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import os from "os";
const require = createRequire(path.join(os.homedir(), ".npm/_npx/0b1c23b0f89e12ff/node_modules/"));
const puppeteer = require("puppeteer-core");
const dir = path.resolve(process.argv[2]); const planPath = process.argv[3] || path.join(dir, "plan.json");
const plan = JSON.parse(fs.readFileSync(planPath, "utf8")); const beats = [...plan.beats].sort((a, b) => a.t0 - b.t0);
const chrome = fs.readdirSync(path.join(os.homedir(), ".cache/hyperframes/chrome/chrome-headless-shell")).map(v =>
  path.join(os.homedir(), ".cache/hyperframes/chrome/chrome-headless-shell", v, "chrome-headless-shell-mac-arm64/chrome-headless-shell")).find(fs.existsSync);
const browser = await puppeteer.launch({ executablePath: chrome, args: ["--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage(); await page.setViewport({ width: 1080, height: 1920 });
await page.goto("file://" + path.join(dir, "index.html"), { waitUntil: "load" });
for (let k = 0; k < 300; k++) {                 // the composition's paused timeline (a plain poll: waitForFunction stalled here)
  if (await page.evaluate(() => !!(window.__timelines && window.__timelines.main))) break;
  if (k === 299) { console.error("anim-qa: the composition never exposed window.__timelines.main"); process.exit(3); }
  await new Promise(r => setTimeout(r, 100));
}
await page.evaluate(() => document.fonts.ready);
const seek = t => page.evaluate(t => { window.__timelines.main.time(t, false); }, t);
const findings = [];
const add = (kind, t, beat, msg) => findings.push({ kind, t: +t.toFixed(2), beat, msg });
for (let i = 0; i < beats.length; i++) {
  const b = beats[i]; if (b.move === "punch") continue;
  const sel = `#b${i}`; const tShow = Math.min(b.t1 - 0.05, Math.max(b.t0 + 0.1, ...[...(b.cards || []), ...(b.steps || [])].map(x => x.at + 0.6), b.at ? b.at + (b.dur || 0.9) + 0.3 : 0));
  // OVERFLOW + CENTRE once everything in the beat is on screen
  await seek(tShow);
  const lay = await page.evaluate(sel => {
    const out = []; const root = document.querySelector(sel); if (!root) return out;
    const vis = e => { const s = getComputedStyle(e); return s.visibility !== "hidden" && +s.opacity > 0.05 && e.offsetParent !== null; };
    for (const box of root.querySelectorAll(".card3d,.step,.tile,.pill,.stamp,.cl")) {
      if (!vis(box)) continue; const r = box.getBoundingClientRect();
      if (!box.querySelector(".sheen") && (box.scrollWidth > box.clientWidth + 2 || box.scrollHeight > box.clientHeight + 2))   // the sheen overhangs on purpose
        out.push(["OVERFLOW", `${box.className.split(" ")[0]} "${box.innerText.trim().slice(0, 40)}" overflows its box`]);
      for (const t of box.querySelectorAll("b,span,.w,.t,.n")) {
        if (!vis(t)) continue; const q = t.getBoundingClientRect();
        if (q.left < r.left - 2 || q.right > r.right + 2 || q.top < r.top - 2 || q.bottom > r.bottom + 2)
          { out.push(["OVERFLOW", `"${t.innerText.trim().slice(0, 30)}" pokes out of its ${box.className.split(" ")[0]}`]); break; }
      }
    }
    const big = root.querySelector(".big"), ring = root.querySelector(".cring");
    if (big && ring && vis(big)) {
      const a = big.getBoundingClientRect(), c = ring.getBoundingClientRect();
      const dx = (a.left + a.width / 2) - (c.left + c.width / 2), stat = big.closest(".stat").getBoundingClientRect();
      const dy = (stat.top + stat.height / 2) - (c.top + c.height / 2);
      if (Math.hypot(dx, dy) > 12) out.push(["CENTRE", `count off-centre in its ring by ${Math.round(Math.hypot(dx, dy))} px`]);
      if (a.width > c.width * 0.9) out.push(["CENTRE", `count "${big.innerText}" (${Math.round(a.width)} px) wider than its ring's inside (${Math.round(c.width * 0.9)} px)`]);
    }
    return out;
  }, sel);
  lay.forEach(([k, m]) => add(k, tShow, i, m));
  // EARLY: each timed item just before its own moment
  const items = [];
  (b.cards || []).forEach((c, k) => items.push([`${sel}-k${k}`, c.at], [`${sel}-r${k}`, c.at + 0.2]));
  (b.steps || []).forEach((s, k) => items.push([`${sel}-s${k}`, s.at]));
  if (b.stamp) items.push([`${sel}-st`, b.stamp.at]);
  if (b.move === "count") for (let q = 0; q < 10; q++) items.push([`${sel}-d${q}`, (b.at || 0) + (b.dur || 0.9)]);
  for (const [id, at] of items) {
    const t = Math.max(b.t0 + 0.02, at - 0.06); if (t >= at) continue; await seek(t);
    const o = await page.evaluate(id => { const e = document.querySelector(id); if (!e) return 0; const s = getComputedStyle(e); return s.visibility === "hidden" ? 0 : +s.opacity; }, id);
    if (o > 0.05) add("EARLY", t, i, `${id} visible (opacity ${o.toFixed(2)}) before its moment at ${at.toFixed(2)} s`);
  }
  // STILL: anything in the beat's graphic still changing 1.5–2.3 s in (transforms / opacity of every element)
  if (b.t1 - b.t0 > 2.6) {
    const snap = () => page.evaluate(sel => [...document.querySelectorAll(`${sel} *`)].filter(e => !e.classList.contains("pz"))
      .map(e => { const s = getComputedStyle(e); return s.transform + "|" + s.opacity + "|" + e.textContent.length; }).join(";"), sel);
    await seek(b.t0 + 1.5); const s1 = await snap(); await seek(b.t0 + 2.3); const s2 = await snap();
    if (s1 === s2) add("STILL", b.t0 + 1.5, i, `${b.move} beat: nothing in the graphic moves between +1.5 s and +2.3 s`);
  }
}
await browser.close();
fs.writeFileSync(path.join(dir, "anim-qa.json"), JSON.stringify(findings, null, 1));
const fmt = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, "0")}`;
console.log(`anim-qa · ${path.basename(path.dirname(path.dirname(dir)))}: ${beats.length} beats, ${findings.length} findings`);
for (const f of findings) console.log(`  ${f.kind.padEnd(8)} ${fmt(f.t)}  beat ${f.beat}: ${f.msg}`);
process.exit(findings.length ? 1 : 0);
