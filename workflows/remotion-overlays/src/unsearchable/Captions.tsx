import React from "react";
import { AbsoluteFill } from "remotion";
import { useClock } from "../ui";
import { C, SAFE, T, inter } from "./brand";

export type CapPage = { s: number; e: number; words: { w: string }[] };

// Lower-left captions: one line, Inter 600 white, soft tight shadow (no glow, no teal, no word
// highlighting), baseline ≈ y 960, left at the 96 px margin, max width 860. Pages swap instantly.
export const Captions: React.FC<{ pages: CapPage[] }> = ({ pages }) => {
  const { t, s } = useClock();
  const page = pages.find((p) => t >= p.s && t < p.e);
  if (!page) return null;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: SAFE * s, top: (960 - T.caption.size) * s, maxWidth: 860 * s, whiteSpace: "nowrap",
        fontFamily: inter, fontWeight: 600, fontSize: T.caption.size * s, lineHeight: T.caption.lh, color: C.white,
        textShadow: `0 ${2 * s}px ${8 * s}px rgba(0,0,0,0.6)` }}>
        {page.words.map((w) => w.w).join(" ")}
      </div>
    </AbsoluteFill>
  );
};
