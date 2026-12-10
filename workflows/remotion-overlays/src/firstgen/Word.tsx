import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { C, M, SORA } from "./brand";
import { useClock, useInOut } from "./ui";

// A plain graphic beat for a line the platform can't show (an analogy, a claim): big words on a dark card that fills
// the box. lines appear one by one at `at` (s, layer-relative); `dim` = indices drawn muted (things he dismisses).
export const Word: React.FC<{ box: { x: number; y: number; w: number; h: number }; eyebrow?: string; lines: string[]; at?: number[];
  dim?: number[]; size?: number; strike?: number[]; align?: "left" | "center" }> = ({ box, eyebrow, lines, at, dim = [], size = 84, strike = [], align = "left" }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const starts = at ?? lines.map((_, i) => 0.15 + i * 0.3);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: box.x * width, top: box.y * height, width: box.w * width, height: box.h * height, borderRadius: 22 * u,
        background: "#18181B", border: `${1 * u}px solid #27272A`, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: align === "center" ? "center" : "stretch", textAlign: align,
        padding: `0 ${64 * u}px`, boxSizing: "border-box", ...io }}>
        {eyebrow && <div style={{ fontFamily: SORA, fontWeight: 600, fontSize: 26 * u, letterSpacing: "0.12em", textTransform: "uppercase",
          color: C.muted, marginBottom: 26 * u }}>{eyebrow}</div>}
        {lines.map((l, i) => {
          const p = interpolate(t, [starts[i], starts[i] + 0.22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: M.ease });
          const k = strike.includes(i) ? interpolate(t, [starts[i] + 0.35, starts[i] + 0.7], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
          return <div key={i} style={{ position: "relative", alignSelf: align === "center" ? "center" : "flex-start", fontFamily: SORA, fontWeight: 600, fontSize: size * u, lineHeight: 1.12,
            letterSpacing: "-0.02em", color: dim.includes(i) ? "#71717A" : C.white, opacity: p, transform: `translateY(${(1 - p) * 14 * u}px)`,
            marginBottom: 14 * u }}>{l}
            {k > 0 && <div style={{ position: "absolute", left: 0, top: "55%", height: 6 * u, width: `${k * 100}%`, background: "#A1A1AA" }} />}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};
