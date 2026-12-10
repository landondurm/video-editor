// FirstGen video brand (brand/firstgen/BRAND-VIDEO.md + brand.json): black / white, Sora, neutrals
// #F4F4F5 / #D9D9DE, purple #8913EB ONLY as a thin accent line (never a fill). Restrained, Vercel-style:
// things arrive (fade + small rise), hold still, leave. Matches projects/internal-system-walkthrough
// (black card 85 %, 10 px radius, 3 px purple rule on the left edge, 0.25 s fades).
//
// Sizes are authored for a 1920-wide landscape frame or a 1080-wide portrait frame; `unit()` scales
// them by the composition's short side, so 720p previews and 1440p masters match.
import { continueRender, delayRender, Easing, staticFile } from "remotion";

export const C = {
  black: "#000000", white: "#FFFFFF", light: "#F4F4F5", line: "#D9D9DE", purple: "#8913EB",
  card: "rgba(0,0,0,0.85)", muted: "#A1A1AA",
};

export const M = {
  fade: 0.25,                       // in / out, like the walkthrough cards
  rise: 12,                         // px rise on entrance
  ease: Easing.bezier(0.22, 1, 0.36, 1),
  easeOut: Easing.bezier(0.4, 0, 1, 1),
};

export const SORA = "SoraFG";
let loaded = false;
// Sora from the brand kit (copied into public/firstgen/ by overlays.json → public_assets).
export const loadSora = () => {
  if (loaded || typeof document === "undefined") return;
  loaded = true;
  const h = delayRender("Sora");
  const face = new FontFace(SORA, `url(${staticFile("firstgen/Sora.ttf")}) format("truetype")`, { weight: "100 800" });
  face.load().then((f) => { document.fonts.add(f); continueRender(h); }).catch(() => continueRender(h));
};
