import React from "react";
import { AbsoluteFill } from "remotion";
import { colors } from "./style";
import { Marker, body, fade, label, panel, plex, useClock } from "./ui";

type Row = { title: string; value?: string; at: number; on?: boolean; faint?: boolean };

// Right-side panel (clear of a centred face): a label, then rows that tick in as he says them,
// joined by a thin line like the site's TimelineSteps. Values in Plex Mono (numbers only) or faint.
export const Checklist: React.FC<{ eyebrow: string; rows: Row[] }> = ({ eyebrow, rows }) => {
  const { t, s, total } = useClock();
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", right: 96 * s, top: 150 * s, width: 660 * s, ...panel(s), ...fade(t, 0, s, total - 0.35) }}>
        <div style={label(s, true)}>{eyebrow}</div>
        <div style={{ position: "relative", marginTop: 26 * s, display: "flex", flexDirection: "column", gap: 26 * s }}>
          <div style={{ position: "absolute", left: 6.5 * s, top: 14 * s, bottom: 14 * s, width: 1, background: "rgba(255,255,255,0.14)" }} />
          {rows.map((r, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 22 * s, ...fade(t, r.at, s) }}>
              <Marker on={r.on === false ? 0 : 1} s={s} />
              <span style={{ ...body(s, 34), color: colors.foreground, flex: 1 }}>{r.title}</span>
              {r.value ? (
                <span style={r.faint ? { ...body(s, 30), color: "#A0A0A0" } : { fontFamily: plex, fontWeight: 500, fontSize: 30 * s, color: colors.foreground }}>
                  {r.value}
                </span>
              ) : null}
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
