import React from "react";
import { AbsoluteFill } from "remotion";
import { colors, inter } from "./style";
import { useClock } from "./ui";

export type CapWord = { w: string; s: number; e: number };
export type CapPage = { s: number; e: number; words: CapWord[] };

// Bottom captions: one line at a time on a dark band; the word being spoken gets the violet
// highlighter (white text on #6F5AFE, 4.6:1). Pages swap instantly; nothing else moves.
export const Captions: React.FC<{ pages: CapPage[] }> = ({ pages }) => {
  const { t, s } = useClock();
  const page = pages.find((p) => t >= p.s && t < p.e);
  if (!page) return null;
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center" }}>
      <div style={{ marginBottom: 56 * s, background: "rgba(10,10,10,0.88)", borderRadius: 12 * s, padding: `${14 * s}px ${22 * s}px`,
        fontFamily: inter, fontWeight: 600, fontSize: 46 * s, lineHeight: 1.25, color: colors.foreground, whiteSpace: "nowrap" }}>
        {page.words.map((w, i) => {
          const next = page.words[i + 1];
          const on = t >= w.s && t < (next ? next.s : Math.max(w.e, page.e));
          return (
            <span key={i} style={{ padding: `${2 * s}px ${8 * s}px`, borderRadius: 8 * s, background: on ? "#6F5AFE" : "transparent" }}>
              {w.w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
