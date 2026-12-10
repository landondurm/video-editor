import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { C, M } from "./brand";
import { Card, eyebrow, useClock, useInOut } from "./ui";

// A code / file listing in the house card (structured data, a sitemap): monospace lines that type in one by one.
//   lines: the text, one per entry (leading spaces kept). at: start time of each line (s, layer-relative; default
//   0.25 s apart). hi: substrings drawn in the brand purple (keys worth pointing at). title: eyebrow over the card.
export type CodeProps = { title?: string; lines: string[]; at?: number[]; hi?: string[]; pos?: { x: number; y: number }; maxW?: number; size?: number };

const paint = (line: string, hi: string[], u: number) => {
  if (!hi.length) return line;
  const re = new RegExp(`(${hi.map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "g");
  return line.split(re).map((p, i) => (hi.includes(p) ? <span key={i} style={{ color: C.purple, fontWeight: 600 }}>{p}</span> : <span key={i}>{p}</span>));
};

export const Code: React.FC<CodeProps> = ({ title, lines, at, hi = [], pos = { x: 0.555, y: 0.14 }, maxW = 0.39, size = 24 }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const starts = at ?? lines.map((_, i) => 0.3 + i * 0.25);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, width: maxW * width, ...io }}>
        <Card u={u}>
          {title && <div style={{ ...eyebrow(u, 22), marginBottom: 18 * u }}>{title}</div>}
          <div style={{ fontFamily: "'Geist Mono', ui-monospace, Menlo, monospace", fontSize: size * u, lineHeight: 1.55, color: C.white, whiteSpace: "pre" }}>
            {lines.map((l, i) => {
              const p = interpolate(t, [starts[i], starts[i] + 0.22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: M.ease });
              const n = Math.round(l.length * interpolate(t, [starts[i], starts[i] + 0.35], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
              return <div key={i} style={{ opacity: p, minHeight: size * u * 1.55 }}>{paint(l.slice(0, n), hi, u)}</div>;
            })}
          </div>
        </Card>
      </div>
    </AbsoluteFill>
  );
};
