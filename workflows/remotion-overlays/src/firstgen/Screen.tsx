import React from "react";
import { AbsoluteFill, Img, interpolate, OffthreadVideo, staticFile } from "remotion";
import { C, M } from "./brand";
import { eyebrow, useClock, useInOut } from "./ui";

// A screen recording (or a still screenshot) of the FirstGen site / dashboard / a generated customer site.
//   box:   where the screen sits, as fractions of the frame {x, y, w, h} (the card keeps the media's aspect
//          inside it: `fit` cover|contain). Omit with full: true.
//   full:  fills the frame on the light neutral (a cutaway; the talking head is not under it).
//   chrome: "browser" (a thin top bar with three neutral dots) | "phone" (rounded device edge) | "none".
//   from:  seconds into the source video to start at; rate: playback rate.
//   scroll: for a tall still, [from, to] as fractions of the scrollable height, eased across the hold.
//   push:  slow zoom over the hold (1.00 → 1 + push), the only motion a still gets besides scroll.
//   label: a short screen name (1–4 words) under or over the screen, eyebrow style.
export type ScreenProps = {
  src: string; box?: { x: number; y: number; w: number; h: number }; full?: boolean;
  chrome?: "browser" | "phone" | "none"; fit?: "cover" | "contain"; from?: number; rate?: number;
  scroll?: [number, number]; push?: number; label?: string; labelPos?: "above" | "below";
  mediaAspect?: number; // w/h of the media, needed for scroll on stills
};

export const Screen: React.FC<ScreenProps> = ({
  src, box, full = false, chrome = "browser", fit = "cover", from = 0, rate = 1, scroll, push = 0.03, label, labelPos = "above",
}) => {
  const { t, fps, u, total, width, height } = useClock();
  const io = useInOut(0, true);
  const b = box ?? (full ? { x: 0.06, y: 0.08, w: 0.88, h: 0.84 } : { x: 0.1, y: 0.55, w: 0.8, h: 0.35 });
  const W = b.w * width, H = b.h * height, X = b.x * width, Y = b.y * height;
  const radius = chrome === "phone" ? 44 * u : 14 * u;
  const bar = chrome === "browser" ? 30 * u : 0;
  const k = interpolate(t, [0, total], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: M.ease });
  const zoom = 1 + push * k;
  const isVideo = /\.(mp4|mov|webm)$/i.test(src);
  const media: React.CSSProperties = { width: "100%", height: scroll ? "auto" : "100%", objectFit: fit, display: "block",
    transform: `scale(${zoom})`, transformOrigin: "50% 0%" };
  let mediaEl: React.ReactNode;
  if (isVideo) {
    mediaEl = <OffthreadVideo src={staticFile(src)} startFrom={Math.round(from * fps)} playbackRate={rate} muted style={media} />;
  } else if (scroll) {
    const y = interpolate(k, [0, 1], scroll);
    mediaEl = <Img src={staticFile(src)} style={{ ...media, transform: `translateY(${-y * 100}%) scale(${zoom})`, transformOrigin: "50% 0%" }} />;
  } else {
    mediaEl = <Img src={staticFile(src)} style={media} />;
  }
  const lab = label ? <div style={{ ...eyebrow(u, 22), color: full ? "#52525B" : C.white, textShadow: full ? "none" : "0 1px 8px rgba(0,0,0,0.6)",
    margin: labelPos === "above" ? `0 0 ${12 * u}px` : `${12 * u}px 0 0` }}>{label}</div> : null;
  return (
    <AbsoluteFill style={{ background: full ? C.light : "transparent", opacity: full ? 1 : io.opacity }}>
      <div style={{ position: "absolute", left: X, top: Y - (label && labelPos === "above" ? 40 * u : 0), width: W, ...(full ? {} : { transform: io.transform }),
        opacity: full ? io.opacity : 1 }}>
        {labelPos === "above" && lab}
        <div style={{ width: W, height: H, borderRadius: radius, overflow: "hidden", background: C.white,
          border: `${1 * u}px solid ${C.line}`, boxShadow: `0 ${18 * u}px ${48 * u}px rgba(0,0,0,0.28)` }}>
          {bar > 0 && (
            <div style={{ height: bar, background: C.light, borderBottom: `${1 * u}px solid ${C.line}`, display: "flex", alignItems: "center", gap: 7 * u, paddingLeft: 14 * u }}>
              {[0, 1, 2].map((i) => <div key={i} style={{ width: 10 * u, height: 10 * u, borderRadius: 99, background: C.line }} />)}
            </div>
          )}
          <div style={{ width: "100%", height: H - bar, overflow: "hidden" }}>{mediaEl}</div>
        </div>
        {labelPos === "below" && lab}
      </div>
    </AbsoluteFill>
  );
};
