#!/usr/bin/env node
// Bundle src/scene.jsx with esbuild, open it in headless Chrome (puppeteer-core + the installed Google
// Chrome, nothing downloaded), step physics + render one frame at a time, pipe PNGs into ffmpeg.
//
//   node render.mjs                       -> tests/r3f-rapier-test.mp4 (1080x1920, 30 fps, 10 s)
//   node render.mjs --out path.mp4 --seconds 10
//   CHROME=/path/to/chrome node render.mjs
import { build } from "esbuild";
import puppeteer from "puppeteer-core";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { copyFileSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const OUT = resolve(arg("--out", join(HERE, "tests", "r3f-rapier-test.mp4")));
const SECONDS = +arg("--seconds", 10), FPS = 30, W = 1080, H = 1920;
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const DIST = join(HERE, "dist");

rmSync(DIST, { recursive: true, force: true });
mkdirSync(DIST, { recursive: true });
await build({ entryPoints: [join(HERE, "src/scene.jsx")], bundle: true, format: "esm", minify: true,
  outfile: join(DIST, "bundle.js"), jsx: "automatic", define: { "process.env.NODE_ENV": '"production"' }, logLevel: "warning" });
copyFileSync(join(HERE, "../../brand/firstgen/fonts/Sora.ttf"), join(DIST, "Sora.ttf"));
writeFileSync(join(DIST, "index.html"), `<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;background:#0B0912;overflow:hidden}</style></head>
<body><div id="root"></div><script type="module" src="./bundle.js"></script></body></html>`);

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  args: ["--allow-file-access-from-files", "--disable-background-networking", "--no-first-run",
    "--disable-component-update", "--disable-sync", "--metrics-recording-only", "--use-angle=metal",
    "--enable-unsafe-swiftshader", "--hide-scrollbars"],
  userDataDir: join(DIST, "chrome-profile"),
});
try {
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.error("page error:", e.message));
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.goto(pathToFileURL(join(DIST, "index.html")).href);
  await page.waitForFunction("window.__ready === true", { timeout: 60000 });
  mkdirSync(dirname(OUT), { recursive: true });
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "png", "-framerate", String(FPS), "-i", "-",
    "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p",
    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-movflags", "+faststart", OUT], { stdio: ["pipe", "inherit", "inherit"] });
  const n = SECONDS * FPS;
  for (let i = 0; i < n; i++) {
    await page.evaluate((k) => window.__frame(k), i);
    const png = await page.screenshot({ type: "png", clip: { x: 0, y: 0, width: W, height: H } });
    if (!ff.stdin.write(png)) await once(ff.stdin, "drain");
    if (i % 60 === 0) process.stdout.write(`frame ${i}/${n}\n`);
  }
  ff.stdin.end();
  const [code] = await once(ff, "close");
  if (code !== 0) throw new Error("ffmpeg failed");
  console.log(OUT);
} finally {
  await browser.close();
  rmSync(join(DIST, "chrome-profile"), { recursive: true, force: true });
}
