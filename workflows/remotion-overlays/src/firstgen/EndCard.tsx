import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C } from "./brand";
import { text, useClock, useInOut } from "./ui";

// FirstGen lockup (white) on black, an optional line under it, thin purple rule between.
export const EndCard: React.FC<{ line?: string }> = ({ line }) => {
  const { u } = useClock();
  const io = useInOut(0, false);
  return (
    <AbsoluteFill style={{ background: C.black, justifyContent: "center", alignItems: "center" }}>
      <div style={{ ...io, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <Img src={staticFile("firstgen/lockup-white.svg")} style={{ height: 84 * u }} />
        {line && <>
          <div style={{ width: 64 * u, height: 3 * u, background: C.purple, margin: `${34 * u}px 0 ${26 * u}px` }} />
          <div style={{ ...text(u, 36, 500, C.light) }}>{line}</div>
        </>}
      </div>
    </AbsoluteFill>
  );
};
