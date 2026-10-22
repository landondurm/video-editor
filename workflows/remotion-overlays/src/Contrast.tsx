import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { easeOut, progress } from "./anim";
import { colors } from "./style";
import { Words, fade, heading, panel, useClock } from "./ui";

// "Not leads." → "Estimates.": the first line comes in, then dims to the site's faint grey as the
// second line comes in under it (the site uses faint/foreground contrast instead of strike-through).
export const Contrast: React.FC<{ before: string; after: string; switchAt: number }> = ({ before, after, switchAt }) => {
  const { t, s, total } = useClock();
  const dim = progress(t, switchAt, 0.3, easeOut);
  const c = interpolate(dim, [0, 1], [255, 160]);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 96 * s, bottom: 176 * s, ...panel(s), ...fade(t, 0, s, total - 0.35) }}>
        <div style={{ ...heading(s, 72), color: `rgb(${c},${c},${c})` }}><Words text={before} at={0.1} /></div>
        <div style={{ ...heading(s, 72), color: colors.foreground, marginTop: 4 * s }}><Words text={after} at={switchAt} /></div>
      </div>
    </AbsoluteFill>
  );
};
