import React from "react";
import { Composition } from "remotion";
import { Graphic } from "./Graphic";
import { Captions } from "./Captions";
import { EndCard } from "./EndCard";

type Meta = { width: number; height: number; fps: number; durationInFrames: number };
const meta = ({ props }: { props: Record<string, unknown> }) => {
  const m = props as unknown as Meta;
  return { width: m.width, height: m.height, fps: m.fps, durationInFrames: m.durationInFrames };
};
const D = { width: 1920, height: 1080, fps: 30, durationInFrames: 150 };

// The Unsearchable overlay set (its own entry point: src/unsearchable/index.ts).
export const Root: React.FC = () => (
  <>
    {([["UnsGraphic", Graphic], ["UnsCaptions", Captions], ["UnsEndCard", EndCard]] as const).map(([id, Comp]) => (
      <Composition key={id} id={id} component={Comp as unknown as React.FC<Record<string, unknown>>} width={1920} height={1080}
        fps={30} durationInFrames={150} defaultProps={D} calculateMetadata={meta} />
    ))}
  </>
);
