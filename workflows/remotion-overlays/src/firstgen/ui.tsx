import React, { createContext, useContext } from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, M, SORA, loadSora } from "./brand";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// A Stack layer's own length (seconds); without it, the composition's length.
export const LayerDur = createContext<number | null>(null);
// A Stack layer can be cut in / out hard (no fade) so back-to-back shots read as one sequence.
export const LayerCut = createContext<{ noIn?: boolean; noOut?: boolean; slideIn?: boolean; slideOut?: boolean }>({});

// t in seconds, u = one design pixel (1 at 1920×1080 landscape / 1080×1920 portrait).
export const useClock = () => {
  loadSora();
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const u = Math.min(width, height) / 1080;
  const layer = useContext(LayerDur);
  return { t: frame / fps, fps, u, total: layer ?? durationInFrames / fps, width, height, portrait: height > width };
};

// Enter (fade + rise) at `at`, leave (plain fade) so it's gone by `total`.
export const useInOut = (at = 0, exit = true) => {
  const { t, u, total } = useClock();
  const cut = useContext(LayerCut);
  if (cut.slideIn || cut.slideOut) {                 // a quick slide up from below on entry / down on exit, fully opaque
    const si = cut.slideIn ? interpolate(t, [at, at + 0.22], [1, 0], { ...clamp, easing: M.ease }) : 0;
    const so = cut.slideOut ? interpolate(t, [total - 0.22, total], [0, 1], { ...clamp, easing: M.easeOut }) : 0;
    const fi = cut.slideIn || cut.noIn ? 1 : interpolate(t, [at, at + M.fade], [0, 1], { ...clamp, easing: M.ease });
    const fo = cut.slideOut || cut.noOut ? 1 : 1 - interpolate(t, [total - M.fade, total], [0, 1], { ...clamp, easing: M.easeOut });
    return { opacity: fi * fo, transform: `translateY(${(si + so) * 760 * u}px)` };
  }
  if (cut.noIn && cut.noOut) return { opacity: 1, transform: "none" };
  if (cut.noIn) exit = exit && true;
  const pin = cut.noIn ? 1 : interpolate(t, [at, at + M.fade], [0, 1], { ...clamp, easing: M.ease });
  const pout = exit && !cut.noOut ? interpolate(t, [total - M.fade, total], [0, 1], { ...clamp, easing: M.easeOut }) : 0;
  return { opacity: pin * (1 - pout), transform: `translateY(${(1 - pin) * M.rise * u}px)` };
};

export const text = (u: number, size: number, weight = 600, color: string = C.white): React.CSSProperties => ({
  fontFamily: SORA, fontWeight: weight, fontSize: size * u, lineHeight: 1.22, color, letterSpacing: "-0.01em",
});

export const eyebrow = (u: number, size = 22): React.CSSProperties => ({
  fontFamily: SORA, fontWeight: 600, fontSize: size * u, letterSpacing: "0.12em", textTransform: "uppercase", color: C.line,
});

// The house card: black 85 %, 10 px radius, 3 px purple rule down the left edge.
export const Card: React.FC<{ u: number; style?: React.CSSProperties; children: React.ReactNode; accent?: string }> = ({ u, style, children, accent = C.purple }) => (
  <div style={{ position: "relative", background: C.card, borderRadius: 10 * u, padding: `${28 * u}px ${40 * u}px ${30 * u}px ${44 * u}px`, ...style }}>
    <div style={{ position: "absolute", left: 0, top: 14 * u, bottom: 14 * u, width: 3 * u, background: accent }} />
    {children}
  </div>
);
