import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { bezier, easeIn, easeOut, progress } from "./anim";
import { colors, inter, motion, saira } from "./style";

export type CardProps = {
  main: string;
  sub?: string;
  highlight?: string[]; // words of `main` (case-insensitive, punctuation ignored) drawn in violet
};

const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9']/g, "");

// Lower-third text panel: enters (panel fade-up, then a word reveal, then the small line),
// holds perfectly still, exits with a fade. Sits bottom-left, clear of a centred face.
export const Card: React.FC<CardProps> = ({ main, sub, highlight = [] }) => {
  const frame = useCurrentFrame();
  const { fps, width, durationInFrames } = useVideoConfig();
  const s = width / 1920;
  const t = frame / fps;
  const total = durationInFrames / fps;
  const words = main.split(" ");
  const hl = new Set(highlight.map(norm));

  const panel = progress(t, 0, motion.blockDur, easeOut);
  const wordsStart = 0.1;
  const wordsEnd = wordsStart + (words.length - 1) * motion.wordStagger + motion.wordDur;
  const subIn = progress(t, wordsEnd - 0.1, motion.blockDur, easeOut);
  const exit = progress(t, total - motion.exitDur, motion.exitDur, easeIn);

  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: 96 * s,
          bottom: 176 * s, // above the caption band
          maxWidth: 980 * s,
          padding: `${30 * s}px ${40 * s}px ${34 * s}px`,
          background: colors.background,
          borderRadius: 12 * s, // the site's one radius, scaled from 8px on a 1280px-wide page
          opacity: panel * (1 - exit),
          transform: `translateY(${(1 - panel) * motion.blockRise * s + exit * 6 * s}px)`,
        }}
      >
        <div
          style={{
            fontFamily: saira,
            fontWeight: 700,
            fontSize: 64 * s,
            lineHeight: 1.1,
            letterSpacing: "-0.01em",
            color: colors.foreground,
          }}
        >
          {words.map((w, i) => {
            const p = progress(t, wordsStart + i * motion.wordStagger, motion.wordDur, bezier(motion.wordEase));
            return (
              <span
                key={i}
                style={{
                  display: "inline-block",
                  opacity: p,
                  transform: `translateY(${(1 - p) * motion.wordRise * s}px)`,
                  color: hl.has(norm(w)) ? colors.highlight : undefined,
                  marginRight: i < words.length - 1 ? "0.24em" : 0,
                }}
              >
                {w}
              </span>
            );
          })}
        </div>
        {sub ? (
          <div
            style={{
              marginTop: 16 * s,
              fontFamily: inter,
              fontWeight: 500,
              fontSize: 32 * s,
              lineHeight: 1.35,
              color: colors.muted,
              opacity: subIn,
              transform: `translateY(${(1 - subIn) * motion.blockRise * s}px)`,
            }}
          >
            {sub}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
