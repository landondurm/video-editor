import React from "react";
import { Composition } from "remotion";
import { Card, type CardProps } from "./Card";
import { EndCard, type EndCardProps } from "./EndCard";
import { Contrast } from "./Contrast";
import { Compare } from "./Compare";
import { Checklist } from "./Checklist";
import { Lever } from "./Lever";
import { Steps } from "./Steps";
import { Captions } from "./Captions";
import { Highlight } from "./Highlight";

// Size, fps and length come from the render's input props, so one composition serves every
// overlay at any resolution: { width, height, fps, durationInFrames, ...component props }.
type Meta = { width: number; height: number; fps: number; durationInFrames: number };
const meta = ({ props }: { props: Record<string, unknown> }) => {
  const m = props as unknown as Meta;
  return { width: m.width, height: m.height, fps: m.fps, durationInFrames: m.durationInFrames };
};

export const Root: React.FC = () => (
  <>
    <Composition
      id="Card"
      component={Card as unknown as React.FC<Record<string, unknown>>}
      width={1920}
      height={1080}
      fps={60000 / 1001}
      durationInFrames={300}
      // Defaults carry no `sub`/`highlight`: input props are MERGED over these, so a default here
      // would leak onto every card that doesn't set its own.
      defaultProps={{ main: "Hit your number in 45 days, or every dollar you paid us back.",
        width: 1920, height: 1080, fps: 60000 / 1001, durationInFrames: 300 } as CardProps & Meta}
      calculateMetadata={meta}
    />
    <Composition
      id="EndCard"
      component={EndCard as unknown as React.FC<Record<string, unknown>>}
      width={1920}
      height={1080}
      fps={60000 / 1001}
      durationInFrames={300}
      defaultProps={{ line: "See if your area's open, or talk to our team.", width: 1920, height: 1080,
        fps: 60000 / 1001, durationInFrames: 300 } as EndCardProps & Meta}
      calculateMetadata={meta}
    />
    {(
      [
        ["Contrast", Contrast],
        ["Compare", Compare],
        ["Checklist", Checklist],
        ["Lever", Lever],
        ["Steps", Steps],
        ["Captions", Captions],
        ["Highlight", Highlight],
      ] as const
    ).map(([id, C]) => (
      <Composition key={id} id={id} component={C as unknown as React.FC<Record<string, unknown>>} width={1920} height={1080}
        fps={60000 / 1001} durationInFrames={300} defaultProps={{ width: 1920, height: 1080, fps: 60000 / 1001, durationInFrames: 300 }}
        calculateMetadata={meta} />
    ))}
  </>
);
