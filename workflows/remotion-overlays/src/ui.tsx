// Shared pieces in the xtimates.com style: word reveal, block fade, panel, label, marker.
import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { bezier, easeIn, easeOut, progress } from "./anim";
import { colors, inter, motion, saira } from "./style";
import { loadFont as loadPlex } from "@remotion/google-fonts/IBMPlexMono";

export const plex = loadPlex("normal", { weights: ["500"], subsets: ["latin"] }).fontFamily;

export const useClock = () => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  return { t: frame / fps, s: width / 1920, total: durationInFrames / fps, width, height };
};

// Block fade: opacity + 12px rise (site FadeIn), and an optional plain exit fade.
export const fade = (t: number, at: number, s: number, exitAt?: number) => {
  const p = progress(t, at, motion.blockDur, easeOut);
  const x = exitAt === undefined ? 0 : progress(t, exitAt, motion.exitDur, easeIn);
  return { opacity: p * (1 - x), transform: `translateY(${(1 - p) * motion.blockRise * s}px)` };
};

// Headline word reveal (site RevealHeading): each word fades up 10px, 0.4s, 0.075s apart.
export const Words: React.FC<{ text: string; at: number; style?: React.CSSProperties; highlight?: string[] }> = ({
  text, at, style, highlight = [],
}) => {
  const { t, s } = useClock();
  const hl = new Set(highlight.map((w) => w.toLowerCase().replace(/[^a-z0-9']/g, "")));
  const words = text.split(" ");
  return (
    <span style={style}>
      {words.map((w, i) => {
        const p = progress(t, at + i * motion.wordStagger, motion.wordDur, bezier(motion.wordEase));
        const key = w.toLowerCase().replace(/[^a-z0-9']/g, "");
        return (
          <span key={i} style={{ display: "inline-block", opacity: p, transform: `translateY(${(1 - p) * motion.wordRise * s}px)`,
            color: hl.has(key) ? colors.highlight : undefined, marginRight: i < words.length - 1 ? "0.24em" : 0 }}>
            {w}
          </span>
        );
      })}
    </span>
  );
};

export const heading = (s: number, size = 64): React.CSSProperties => ({
  fontFamily: saira, fontWeight: 700, fontSize: size * s, lineHeight: 1.1, letterSpacing: "-0.01em", color: colors.foreground,
});
export const body = (s: number, size = 32): React.CSSProperties => ({
  fontFamily: inter, fontWeight: 500, fontSize: size * s, lineHeight: 1.35, color: colors.muted,
});
// label-caps: Inter semibold, uppercase, 0.06em tracking. Violet for eyebrows, muted otherwise.
export const label = (s: number, violet = false): React.CSSProperties => ({
  fontFamily: inter, fontWeight: 600, fontSize: 22 * s, letterSpacing: "0.06em", textTransform: "uppercase",
  color: violet ? colors.highlight : colors.muted,
});
export const panel = (s: number): React.CSSProperties => ({
  background: colors.background, borderRadius: 12 * s, padding: `${30 * s}px ${40 * s}px ${34 * s}px`,
});
// Small square marker (site TimelineSteps / checklist): grey, or violet when it matters.
export const Marker: React.FC<{ on: number; s: number }> = ({ on, s }) => (
  <span style={{ display: "inline-block", width: 14 * s, height: 14 * s, flexShrink: 0,
    background: on > 0.5 ? colors.highlight : "#6b6b72", transition: "none" }} />
);
