import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { useClock } from "../ui";
import { C, M, T, inter } from "./brand";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Footage fades to brand-black over 500 ms, the white lockup (≈34 % of frame width) fades in,
// the tagline (eyebrow style, muted) follows 300 ms later; hold, then the video ends. No CTA, no URL.
export const EndCard: React.FC<{ logo: string; tagline: string | string[]; fadeS?: number }> = ({ logo, tagline, fadeS = 0.5 }) => {
  const { t, s } = useClock();
  const bg = interpolate(t, [0, fadeS], [0, 1], clamp);
  const lock = interpolate(t, [fadeS, fadeS + M.enter], [0, 1], { ...clamp, easing: M.easeIn });
  const tag = interpolate(t, [fadeS + 0.3, fadeS + 0.3 + M.enter], [0, 1], { ...clamp, easing: M.easeIn });
  return (
    <AbsoluteFill style={{ backgroundColor: `rgba(0,0,0,${bg})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 44 * s }}>
        <Img src={staticFile(logo)} style={{ width: 0.34 * 1920 * s, opacity: lock }} />
        <div style={{ opacity: tag, fontFamily: inter, fontWeight: 600, fontSize: T.tagline.size * s, lineHeight: T.tagline.lh,
          letterSpacing: T.tagline.track, textTransform: "uppercase", color: C.muted, textAlign: "center" }}>
          {(Array.isArray(tagline) ? tagline : [tagline]).map((l) => <div key={l} style={{ paddingLeft: T.tagline.size * 0.28 * s }}>{l}</div>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};
