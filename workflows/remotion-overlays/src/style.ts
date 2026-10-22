// The xtimates.com look, from ~/xtimates/packages/ui (DESIGN.md + src/styles/globals.css + src/fonts.ts).
// Sizes are authored for 1920×1080 and scaled by the composition width, so 1080p and 1440p match.
import { loadFont as loadSaira } from "@remotion/google-fonts/SairaCondensed";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

export const saira = loadSaira("normal", { weights: ["700"], subsets: ["latin"] }).fontFamily;
export const inter = loadInter("normal", { weights: ["500", "600"], subsets: ["latin"] }).fontFamily;

// Dark-section tokens (.tone-dark in globals.css).
export const colors = {
  background: "#0A0A0A",
  foreground: "#FFFFFF",
  muted: "#CBCBCB",
  highlight: "#9D8FFF", // violet as a highlighter only
};

// DESIGN.md → Motion.
export const motion = {
  wordRise: 10, // headline words fade up from 10px
  wordDur: 0.4, // 0.4s each
  wordStagger: 0.075, // 0.075s apart
  wordEase: [0.44, 0, 0.56, 1] as const,
  blockRise: 12, // FadeIn: opacity + 12px rise
  blockDur: 0.4, // 0.4s, easeOut
  exitDur: 0.35, // no exit on the site (it never leaves the page); a plain fade
};
