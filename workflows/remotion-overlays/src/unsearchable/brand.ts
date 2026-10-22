// Unsearchable video brand (brand/unsearchable/BRAND-VIDEO.md + brand.json). Pixel values are for a
// 1920×1080 canvas and scaled by the composition width, so 720p/1080p/1440p renders all match.
import { Easing } from "remotion";
import { loadFont as loadAudiowide } from "@remotion/google-fonts/Audiowide";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

export const audiowide = loadAudiowide("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily;
export const inter = loadInter("normal", { weights: ["500", "600"], subsets: ["latin"] }).fontFamily;

export const C = {
  black: "#000000", white: "#FFFFFF", teal: "#19A6A0", surface: "#141414",
  line: "#2A2A2A", muted: "#9A9A9A", body: "#D6D6D6",
};

export const T = {
  headline: { size: 76, lh: 1.06, track: "0.01em" },
  number: { size: 104, lh: 1.0 },          // brand.json graphic-number (one line; shrink per video to fit)
  eyebrow: { size: 30, track: "0.28em" },     // 22 → 30 (2026-10-22): legible on a phone (Skool is watched on phones)
  body: { size: 38, lh: 1.35 },            // 32 → 38, same reason
  caption: { size: 52, lh: 1.2 },
  tagline: { size: 40, lh: 1.5, track: "0.28em" },  // end card, two lines (2026-10-22): ~6 pt on a phone at 30 px was unreadable          // 44 → 52, same reason
};

export const M = {
  enter: 0.4,          // 350–450 ms
  exit: 0.26,          // 220–300 ms
  stagger: 0.09,
  slide: 24,
  rule: 0.4,
  easeIn: Easing.bezier(0.22, 1, 0.36, 1),   // entrance (eased out)
  easeOut: Easing.bezier(0.4, 0, 1, 1),      // exit
};

export const PANEL = { radius: 12, opacity: 0.85, pad: 40 };
export const SAFE = 96;
