import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { C, M } from "./brand";
import { Card, eyebrow, text, useClock, useInOut } from "./ui";

// On-screen text in the house card. pos: {x, y} fractions (top-left of the card), maxW fraction.
//   eyebrow (optional, tracked caps), lines (headline, one per entry), sub (smaller, muted).
//   full: the card's words on a black frame instead (a full-screen text beat; no talking head under it).
export type TextProps = { eyebrow?: string; lines: string[]; sub?: string; pos?: { x: number; y: number }; maxW?: number;
  size?: number; full?: boolean; align?: "left" | "center"; scale?: number; accent?: string };

export const Text: React.FC<TextProps> = ({ eyebrow: eb, lines, sub, pos = { x: 0.055, y: 0.1 }, maxW = 0.42, size, full = false, align = "left", scale = 1, accent = C.purple }) => {
  const { t, u: u0, width, height, portrait } = useClock();
  const u = u0 * scale;
  const io = useInOut(0, true);
  const hs = size ?? (full ? 76 : portrait ? 56 : 52);
  const inner = (
    <>
      {eb && <div style={{ ...eyebrow(u, full ? 26 : 22), marginBottom: 14 * u }}>{eb}</div>}
      {lines.map((l, i) => {
        const p = interpolate(t, [0.08 * i, 0.08 * i + 0.35], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: M.ease });
        return <div key={i} style={{ ...text(u, hs, 600), opacity: p, transform: `translateY(${(1 - p) * 8 * u}px)` }}>{l}</div>;
      })}
      {sub && <div style={{ ...text(u, hs * 0.5, 400, C.line), marginTop: 16 * u, lineHeight: 1.4 }}>{sub}</div>}
    </>
  );
  if (full) {
    return (
      <AbsoluteFill style={{ background: C.black, opacity: io.opacity, justifyContent: "center", alignItems: align === "center" ? "center" : "flex-start",
        padding: `0 ${width * 0.09}px`, textAlign: align }}>
        <div style={{ maxWidth: width * 0.82, transform: io.transform }}>
          <div style={{ width: 64 * u, height: 3 * u, background: C.purple, marginBottom: 28 * u, ...(align === "center" ? { marginLeft: "auto", marginRight: "auto" } : {}) }} />
          {inner}
        </div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, maxWidth: maxW * width, ...io }}>
        <Card u={u} accent={accent}>{inner}</Card>
      </div>
    </AbsoluteFill>
  );
};

// One small legal line (the ads' only text): white on a black 85 % strip, bottom of the safe zone.
export const Disclaimer: React.FC<{ line: string; y?: number }> = ({ line, y = 0.80 }) => {
  const { u, height } = useClock();
  const io = useInOut(0, true);
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ position: "absolute", top: y * height, opacity: io.opacity, background: C.card, borderRadius: 8 * u,
        padding: `${10 * u}px ${18 * u}px`, ...text(u, 30, 500, C.white), whiteSpace: "nowrap" }}>{line}</div>
    </AbsoluteFill>
  );
};
