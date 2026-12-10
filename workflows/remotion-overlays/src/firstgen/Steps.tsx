import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { C, M } from "./brand";
import { Card, eyebrow, text, useClock, useInOut } from "./ui";

// A process tracker: numbered steps, the active one bright with a purple rule, done ones white, later
// ones grey. `active` is a list of [seconds from start, step index] switches. Card or full-frame.
export type StepsProps = { title?: string; steps: { t: string; d?: string }[]; active: [number, number][];
  pos?: { x: number; y: number }; maxW?: number; full?: boolean; scale?: number; accent?: string };

export const Steps: React.FC<StepsProps> = ({ title, steps, active, pos = { x: 0.055, y: 0.12 }, maxW = 0.36, full = false, scale = 1, accent = C.purple }) => {
  const { t, u: u0, width, height } = useClock();
  const u = u0 * scale;               // scale: bigger type for a vertical panel
  const io = useInOut(0, true);
  let cur = -1;
  for (const [at, i] of active) if (t >= at) cur = i;
  const list = (
    <div>
      {title && <div style={{ ...eyebrow(u, full ? 26 : 22), marginBottom: 22 * u }}>{title}</div>}
      {steps.map((s, i) => {
        const p = interpolate(t, [0.1 + i * 0.09, 0.45 + i * 0.09], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: M.ease });
        const on = i === cur, done = i < cur;
        const col = on ? C.white : done ? "#D4D4D8" : "#71717A";
        return (
          <div key={i} style={{ display: "flex", gap: 20 * u, alignItems: "flex-start", marginBottom: 20 * u, opacity: p,
            transform: `translateY(${(1 - p) * 8 * u}px)` }}>
            <div style={{ width: 3 * u, alignSelf: "stretch", background: on ? accent : "transparent" }} />
            <div style={{ ...text(u, full ? 34 : 26, 600, col), width: 40 * u }}>{String(i + 1).padStart(2, "0")}</div>
            <div>
              <div style={{ ...text(u, full ? 44 : 34, 600, col) }}>{s.t}</div>
              {s.d && <div style={{ ...text(u, full ? 28 : 22, 400, on ? C.line : "#71717A"), marginTop: 4 * u }}>{s.d}</div>}
            </div>
          </div>
        );
      })}
    </div>
  );
  if (full) {
    return (
      <AbsoluteFill style={{ background: C.black, opacity: io.opacity, justifyContent: "center", paddingLeft: width * 0.12 }}>
        <div style={{ transform: io.transform }}>{list}</div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, width: maxW * width, ...io }}>
        <Card u={u} accent={accent}>{list}</Card>
      </div>
    </AbsoluteFill>
  );
};
