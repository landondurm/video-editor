#!/usr/bin/env node
// check.mjs <composition.html …> — a Three.js beat must render ONLY from HyperFrames time (workflows/three-beats/README.md).
// Fails on any real-clock / free-running driver, and on a missing piece of the timeline-sync pattern.
import fs from "node:fs";
const FORBID = [
  [/requestAnimationFrame\s*\(/, "requestAnimationFrame (free-running loop)"],
  [/setAnimationLoop\s*\(/, "renderer.setAnimationLoop (free-running loop)"],
  [/\bDate\.now\s*\(/, "Date.now (real clock)"],
  [/performance\.now\s*\(/, "performance.now (real clock)"],
  [/new\s+THREE\.Clock\b|\bnew\s+Clock\s*\(/, "THREE.Clock (real clock)"],
  [/\bsetInterval\s*\(/, "setInterval (real clock)"],
  [/\.getDelta\s*\(|\.getElapsedTime\s*\(/, "clock delta/elapsed time"],
  [/Math\.random\s*\(/, "Math.random (not deterministic: seed it from the index instead)"],
];
const REQUIRE = [
  [/gsap\.timeline\(\s*\{\s*paused:\s*true/, "a paused GSAP timeline"],
  [/window\.__timelines\[[^\]]+\]\s*=/, "registration in window.__timelines"],
  [/eventCallback\(\s*["']onUpdate["']/, "tl.eventCallback('onUpdate', …) that renders from tl.time()"],
  [/addEventListener\(\s*["']hf-seek["']/, "an hf-seek listener (Studio seeks with GSAP events suppressed)"],
  [/__hf\.buildReady/, "window.__hf.buildReady warm-up (shaders compiled before the first frame)"],
];
let bad = 0;
for (const f of process.argv.slice(2)) {
  const src = fs.readFileSync(f, "utf8"); const errs = [];
  for (const [re, why] of FORBID) if (re.test(src)) errs.push(`forbidden: ${why}`);
  for (const [re, why] of REQUIRE) if (!re.test(src)) errs.push(`missing: ${why}`);
  if (/from\s+["']three["']/.test(src) && !/"three":\s*"https:\/\/cdn\.jsdelivr\.net\/npm\/three@\d+\.\d+\.\d+/.test(src)) errs.push("missing: an importmap pinning three to an exact version");
  console.log(errs.length ? `✗ ${f}\n  ${errs.join("\n  ")}` : `✓ ${f}`); bad += errs.length ? 1 : 0;
}
process.exit(bad ? 1 : 0);
