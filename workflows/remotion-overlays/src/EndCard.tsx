import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { bezier, easeOut, progress } from "./anim";
import { colors, motion, saira } from "./style";

export type EndCardProps = { line: string; logo?: string };

// Clean branded end card: the dark background fades in over the last frame of the footage,
// then the logo fades up and the line reveals word by word. No exit (the video ends on it).
export const EndCard: React.FC<EndCardProps> = ({ line, logo = "xtimates-logo-light.png" }) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const s = width / 1920;
  const t = frame / fps;
  const bg = progress(t, 0, motion.blockDur, easeOut);
  const logoIn = progress(t, 0.15, motion.blockDur, easeOut);
  const words = line.split(" ");
  const start = 0.35;
  return (
    <AbsoluteFill style={{ backgroundColor: colors.background, opacity: bg, alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 64 * s }}>
        <Img
          src={staticFile(logo)}
          style={{ width: 560 * s, opacity: logoIn, transform: `translateY(${(1 - logoIn) * motion.blockRise * s}px)` }}
        />
        <div
          style={{
            fontFamily: saira,
            fontWeight: 700,
            fontSize: 72 * s,
            lineHeight: 1.1,
            letterSpacing: "-0.01em",
            color: colors.foreground,
            textAlign: "center",
            maxWidth: 1500 * s,
          }}
        >
          {words.map((w, i) => {
            const p = progress(t, start + i * motion.wordStagger, motion.wordDur, bezier(motion.wordEase));
            return (
              <span
                key={i}
                style={{
                  display: "inline-block",
                  opacity: p,
                  transform: `translateY(${(1 - p) * motion.wordRise * s}px)`,
                  marginRight: i < words.length - 1 ? "0.24em" : 0,
                }}
              >
                {w}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
