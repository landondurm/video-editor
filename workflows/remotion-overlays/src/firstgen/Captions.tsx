import React from "react";
import { AbsoluteFill } from "remotion";
import { C, SORA } from "./brand";
import { useClock } from "./ui";

export type CapWord = { w: string; s: number; e: number };
export type CapPage = { s: number; e: number; words: CapWord[] };

// One line at a time, Sora 600 white on a black 85 % box; pages swap instantly. The spoken word is full
// white, the rest of the line #D9D9DE. `y` = top of the line as a fraction of the frame height; `hide` =
// [start, end] seconds where a cutaway / full-screen graphic owns the frame (captions step aside).
export const Captions: React.FC<{ pages: CapPage[]; y?: number; size?: number; hide?: [number, number][] }> = ({ pages, y = 0.86, size, hide = [] }) => {
  const { t, u, height, portrait } = useClock();
  if (hide.some(([a, b]) => t >= a && t < b)) return null;
  const page = pages.find((p) => t >= p.s && t < p.e);
  if (!page) return null;
  const fs = (size ?? (portrait ? 50 : 42)) * u;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ position: "absolute", top: y * height, background: C.card, borderRadius: 10 * u, padding: `${10 * u}px ${20 * u}px`,
        fontFamily: SORA, fontWeight: 600, fontSize: fs, lineHeight: 1.25, whiteSpace: "nowrap", letterSpacing: "-0.01em" }}>
        {page.words.map((w, i) => {
          const next = page.words[i + 1];
          const on = t >= w.s && t < (next ? next.s : Math.max(w.e, page.e));
          return <span key={i} style={{ color: on ? C.white : C.line, marginRight: i < page.words.length - 1 ? "0.26em" : 0 }}>{w.w}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};
