import { Easing, interpolate } from "remotion";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Progress 0→1 of an animation that starts at `start` seconds and lasts `dur` seconds.
export const progress = (t: number, start: number, dur: number, ease: (x: number) => number) =>
  interpolate(t, [start, start + dur], [0, 1], { ...clamp, easing: ease });

export const easeOut = Easing.bezier(0, 0, 0.58, 1);
export const easeIn = Easing.bezier(0.42, 0, 1, 1);
export const bezier = (b: readonly [number, number, number, number]) => Easing.bezier(b[0], b[1], b[2], b[3]);
