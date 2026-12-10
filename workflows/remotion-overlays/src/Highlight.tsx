import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { bezier, easeIn, progress } from "./anim";

// Screen-recording annotation (screen-plus-cam jobs): a hand-drawn-style circle or rounded box
// around one UI element. Draws on (stroke reveal, `drawS`), holds still, fades out (`fadeS`).
// The box is in OUTPUT pixels at the hold, so the compositor never zooms while it is up.
export type HighlightProps = {
  box: [number, number, number, number]; // x, y, w, h (output px, at 1920 wide; scaled by width)
  shape?: "circle" | "box";
  color?: string; // Xtimates Signal Violet
  seed?: number; // varies the wobble so two circles never look stamped
  drawS?: number;
  fadeS?: number;
};

const rand = (seed: number) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};

// Ellipse drawn like a pen: starts a little past 12 o'clock, runs ~1.1 turns so the ends overlap,
// radius wobbles a few percent. Box: rounded rectangle, also overshooting its start corner.
const circlePath = (cx: number, cy: number, rx: number, ry: number, seed: number) => {
  const r = rand(seed + 7);
  const a0 = -Math.PI / 2 - 0.5 + r() * 0.3;
  const turns = 1.12;
  const w1 = 0.03 + r() * 0.03, w2 = r() * Math.PI * 2;
  const pts: string[] = [];
  const n = 90;
  for (let i = 0; i <= n; i++) {
    const u = i / n;
    const a = a0 + u * turns * Math.PI * 2;
    const k = 1 + w1 * Math.sin(a * 2 + w2) + 0.04 * u; // drifts outward so the overlap doesn't retrace
    pts.push(`${(cx + Math.cos(a) * rx * k).toFixed(1)},${(cy + Math.sin(a) * ry * k).toFixed(1)}`);
  }
  return "M" + pts.join(" L");
};

const boxPath = (x: number, y: number, w: number, h: number, rad: number, seed: number) => {
  const r = rand(seed + 3);
  const j = () => (r() - 0.5) * Math.min(w, h) * 0.04;
  const o = Math.min(w, h) * 0.08; // overshoot past the start
  return `M${x + rad + j()},${y + j()} L${x + w - rad},${y + j()} Q${x + w},${y} ${x + w + j()},${y + rad}` +
    ` L${x + w + j()},${y + h - rad} Q${x + w},${y + h} ${x + w - rad},${y + h + j()}` +
    ` L${x + rad},${y + h + j()} Q${x},${y + h} ${x + j()},${y + h - rad}` +
    ` L${x + j()},${y + rad} Q${x},${y} ${x + rad},${y + j()} L${x + rad + o},${y + j() - 2}`;
};

export const Highlight: React.FC<HighlightProps> = ({
  box, shape = "circle", color = "#6C5CE7", seed = 1, drawS = 0.4, fadeS = 0.3,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, durationInFrames } = useVideoConfig();
  const s = width / 1920;
  const t = frame / fps;
  const total = durationInFrames / fps;
  const [bx, by, bw, bh] = box.map((v) => v * s);
  const pad = 14 * s;
  const d = shape === "circle"
    ? circlePath(bx + bw / 2, by + bh / 2, bw / 2 * 1.18 + pad, bh / 2 * 1.3 + pad, seed)
    : boxPath(bx - pad, by - pad, bw + 2 * pad, bh + 2 * pad, 14 * s, seed);
  const draw = progress(t, 0, drawS, bezier([0.44, 0, 0.56, 1]));
  const fade = 1 - progress(t, total - fadeS, fadeS, easeIn);
  const stroke = 6 * s;
  return (
    <AbsoluteFill>
      <svg width={width} height={useVideoConfig().height} style={{ position: "absolute", inset: 0, opacity: fade }}>
        {/* soft dark under-stroke keeps the violet line readable on white UI and on dark UI */}
        <path d={d} fill="none" stroke="rgba(30,22,51,0.35)" strokeWidth={stroke + 5 * s} strokeLinecap="round"
          strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - draw} />
        <path d={d} fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round"
          pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - draw} />
      </svg>
    </AbsoluteFill>
  );
};
