import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { bezier, progress } from "./anim";
import { colors } from "./style";
import { body, fade, label, panel, useClock } from "./ui";

// The calculator look from the site: a slider that moves (ad spend up), then a violet bar that
// fills (estimates up), then the "based on your data" note. No numbers: nothing to invent.
export const Lever: React.FC<{ eyebrow: string; slider: string; bar: string; note: string; moveAt: number; fillAt: number; noteAt: number }> = ({
  eyebrow, slider, bar, note, moveAt, fillAt, noteAt,
}) => {
  const { t, s, total } = useClock();
  const ease = bezier([0.44, 0, 0.56, 1]);
  const knob = interpolate(progress(t, moveAt, 0.9, ease), [0, 1], [0.32, 0.78]);
  const fill = interpolate(progress(t, fillAt, 0.8, ease), [0, 1], [0.3, 0.84]); // FillBar: 0.8s
  const track = { height: 6 * s, background: "#2a2a2d", borderRadius: 3 * s, position: "relative" as const };
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", right: 96 * s, top: 150 * s, width: 600 * s, ...panel(s), ...fade(t, 0, s, total - 0.35) }}>
        <div style={label(s, true)}>{eyebrow}</div>
        <div style={{ ...body(s, 32), color: colors.foreground, marginTop: 26 * s }}>{slider}</div>
        <div style={{ ...track, marginTop: 26 * s }}>
          <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${knob * 100}%`, background: colors.foreground, borderRadius: 3 * s }} />
          <div style={{ position: "absolute", left: `${knob * 100}%`, top: "50%", width: 26 * s, height: 26 * s, marginLeft: -13 * s, marginTop: -13 * s,
            background: colors.foreground, borderRadius: 6 * s }} />
        </div>
        <div style={{ ...body(s, 32), color: colors.foreground, marginTop: 44 * s }}>{bar}</div>
        <div style={{ ...track, height: 22 * s, marginTop: 18 * s, borderRadius: 6 * s }}>
          <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${fill * 100}%`, background: colors.highlight, borderRadius: 6 * s }} />
        </div>
        <div style={{ ...body(s, 26), marginTop: 22 * s, ...fade(t, noteAt, s) }}>{note}</div>
      </div>
    </AbsoluteFill>
  );
};
