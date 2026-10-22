import React from "react";
import { AbsoluteFill, interpolate } from "remotion";
import { useClock } from "../ui";
import { C, M, PANEL, SAFE, T, audiowide, inter } from "./brand";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const p = (t: number, a: number, d: number, e: (x: number) => number) => interpolate(t, [a, a + d], [0, 1], { ...clamp, easing: e });

export type ListItem = { text: string; at: number };   // `at`: seconds from the graphic's start
export type GraphicProps = {
  x?: number;            // left edge of the zone (1080 px space)
  y?: number;            // top of the panel
  eyebrow?: string;
  teal?: "rule" | "eyebrow" | "marker";   // the ONE teal use
  head?: string[];       // display lines (Audiowide, uppercase)
  number?: string;       // big figure (Audiowide, one line)
  numberSize?: number;
  label?: string;        // under the number (Inter 500)
  body?: string;         // supporting line (Inter 500)
  list?: ListItem[];     // builds one item at a time
  panel?: boolean;       // brand-black rounded panel (bright-room default)
};

// One right-side graphic: stack = eyebrow / display / teal rule / supporting line (or list).
// Enters with a 24 px rise + fade (staggered 90 ms), the rule draws left→right, holds COMPLETELY
// still, exits with a plain fade. Lives in screen space (rendered as an overlay over the cut).
export const Graphic: React.FC<GraphicProps> = ({
  x = 1040, y = 120, eyebrow, teal = "rule", head = [], number, numberSize = T.number.size, label, body, list, panel = true,
}) => {
  const { t, s, total } = useClock();
  const out = 1 - p(t, total - M.exit, M.exit, M.easeOut);
  let k = 0;
  const el = (extra: React.CSSProperties = {}) => {
    const q = p(t, k++ * M.stagger, M.enter, M.easeIn);
    return { opacity: q, transform: `translateY(${(1 - q) * M.slide * s}px)`, ...extra };
  };
  const zoneW = 1920 - SAFE - x;                       // the panel never crosses the 96 px safe margin
  const items: React.ReactNode[] = [];
  if (eyebrow)
    items.push(<div key="eb" style={el({ fontFamily: inter, fontWeight: 600, fontSize: T.eyebrow.size * s, letterSpacing: T.eyebrow.track,
      textTransform: "uppercase", color: teal === "eyebrow" ? C.teal : C.muted, marginBottom: 22 * s })}>{eyebrow}</div>);
  for (const line of head)
    items.push(<div key={"h" + line} style={el({ fontFamily: audiowide, fontSize: T.headline.size * s, lineHeight: T.headline.lh,
      letterSpacing: T.headline.track, textTransform: "uppercase", color: C.white, whiteSpace: "nowrap" })}>{line}</div>);
  if (number)
    items.push(<div key="n" style={el({ fontFamily: audiowide, fontSize: numberSize * s, lineHeight: T.number.lh, color: C.white,
      whiteSpace: "nowrap" })}>{number}</div>);
  const ruleStart = k * M.stagger;
  if (teal === "rule") {
    const draw = p(t, ruleStart, M.rule, M.easeIn);
    items.push(<div key="r" style={{ marginTop: 26 * s, marginBottom: 6 * s, height: 6 * s, width: 150 * s }}>
      <div style={{ height: "100%", width: `${draw * 100}%`, background: C.teal, borderRadius: 3 * s }} /></div>);
    k++;
  }
  if (label)
    items.push(<div key="l" style={el({ marginTop: 18 * s, fontFamily: inter, fontWeight: 500, fontSize: T.body.size * s, lineHeight: T.body.lh, color: C.body, textWrap: "balance" } as React.CSSProperties)}>{label}</div>);
  if (body)
    items.push(<div key="b" style={el({ marginTop: 18 * s, fontFamily: inter, fontWeight: 500, fontSize: T.body.size * s, lineHeight: T.body.lh,
      color: C.body, maxWidth: (zoneW - 2 * PANEL.pad) * s, textWrap: "balance" } as React.CSSProperties)}>{body}</div>);
  if (list) {
    const active = list.reduce((a, it, i) => (t >= it.at ? i : a), -1);
    items.push(<div key="list" style={{ marginTop: 26 * s }}>{list.map((it, i) => {
      const q = p(t, it.at, M.enter, M.easeIn);
      const on = i === active;
      return <div key={i} style={{ display: "flex", alignItems: "center", gap: 20 * s, marginTop: i ? 18 * s : 0, opacity: q,
        transform: `translateY(${(1 - q) * M.slide * s}px)` }}>
        <div style={{ width: 14 * s, height: 14 * s, borderRadius: 7 * s, background: on && teal === "marker" ? C.teal : C.muted, flex: "none" }} />
        <div style={{ fontFamily: inter, fontWeight: 600, fontSize: 38 * s, lineHeight: 1.25, color: on ? C.white : C.body, whiteSpace: "nowrap" }}>{it.text}</div>
      </div>;
    })}</div>);
  }
  const pq = p(t, 0, M.enter, M.easeIn);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: x * s, top: y * s, maxWidth: zoneW * s, opacity: out }}>
        <div style={{ padding: `${PANEL.pad * s}px ${PANEL.pad * s}px ${(PANEL.pad - 6) * s}px`, borderRadius: PANEL.radius * s,
          background: panel ? `rgba(0,0,0,${PANEL.opacity * pq})` : "transparent" }}>{items}</div>
      </div>
    </AbsoluteFill>
  );
};
