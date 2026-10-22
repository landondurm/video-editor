import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { easeOut, progress } from "./anim";
import { colors } from "./style";
import { Marker, fade, heading, label, panel, plex, useClock } from "./ui";

// Top-left step tracker: the three steps come in together, then each lights up (violet marker,
// white title) as he reaches it; the others stay muted.
export const Steps: React.FC<{ eyebrow: string; steps: { title: string; at: number }[] }> = ({ eyebrow, steps }) => {
  const { t, s, total } = useClock();
  const active = steps.reduce((a, st, i) => (t >= st.at ? i : a), -1);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 96 * s, top: 96 * s, width: 520 * s, ...panel(s), ...fade(t, 0, s, total - 0.35) }}>
        <div style={label(s, true)}>{eyebrow}</div>
        <div style={{ marginTop: 22 * s, display: "flex", flexDirection: "column", gap: 16 * s }}>
          {steps.map((st, i) => {
            const on = progress(t, st.at, 0.3, easeOut) * (active === i ? 1 : 0);
            const g = Math.round(interpolate(on, [0, 1], [150, 255]));
            return (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 18 * s, ...fade(t, 0.15 + i * 0.075, s) }}>
                <Marker on={on} s={s} />
                <span style={{ fontFamily: plex, fontWeight: 500, fontSize: 28 * s, color: `rgb(${g},${g},${g})` }}>{`0${i + 1}`}</span>
                <span style={{ ...heading(s, 46), color: `rgb(${g},${g},${g})` }}>{st.title}</span>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
