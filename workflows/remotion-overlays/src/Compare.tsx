import React from "react";
import { AbsoluteFill } from "remotion";
import { easeIn, easeOut, progress } from "./anim";
import { colors } from "./style";
import { Marker, Words, body, fade, heading, label } from "./ui";
import { useClock } from "./ui";

type Row = { text: string; at: number };
type Col = { eyebrow: string; title: string; at: number; rows: Row[]; violet?: boolean };

// Full-frame "voice only" moment: the site's dark background covers the footage and two columns
// build as he says each part, then it fades back to him.
export const Compare: React.FC<{ left: Col; right: Col }> = ({ left, right }) => {
  const { t, s, total } = useClock();
  const bg = progress(t, 0, 0.4, easeOut) * (1 - progress(t, total - 0.4, 0.4, easeIn));
  const col = (c: Col) => (
    <div style={{ width: 700 * s, display: "flex", flexDirection: "column", gap: 20 * s }}>
      {c.eyebrow ? <div style={{ ...label(s, !!c.violet), ...fade(t, c.at, s) }}>{c.eyebrow}</div> : null}
      <div style={heading(s, 88)}><Words text={c.title} at={c.at + 0.05} highlight={c.violet ? [c.title.split(" ").pop() ?? ""] : []} /></div>
      <div style={{ display: "flex", flexDirection: "column", gap: 22 * s, marginTop: 18 * s }}>
        {c.rows.map((r, i) => (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 20 * s, ...fade(t, r.at, s) }}>
            <Marker on={c.violet ? 1 : 0} s={s} />
            <span style={{ ...body(s, 40), color: colors.foreground }}>{r.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
  return (
    <AbsoluteFill style={{ backgroundColor: colors.background, opacity: bg, alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", gap: 140 * s, marginBottom: 80 * s }}>
        {col(left)}
        <div style={{ width: 1, alignSelf: "stretch", background: "rgba(255,255,255,0.14)" }} />
        {col(right)}
      </div>
    </AbsoluteFill>
  );
};
