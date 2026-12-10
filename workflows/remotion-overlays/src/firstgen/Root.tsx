import React from "react";
import { Composition } from "remotion";
import { Screen } from "./Screen";
import { Text, Disclaimer } from "./Text";
import { Steps } from "./Steps";
import { Captions } from "./Captions";
import { EndCard } from "./EndCard";
import { Stack } from "./Stack";

type Meta = { width: number; height: number; fps: number; durationInFrames: number };
const meta = ({ props }: { props: Record<string, unknown> }) => {
  const m = props as unknown as Meta;
  return { width: m.width, height: m.height, fps: m.fps, durationInFrames: m.durationInFrames };
};
const D = { width: 1920, height: 1080, fps: 60000 / 1001, durationInFrames: 240 };

// The FirstGen overlay set (its own entry point: src/firstgen/index.ts).
export const Root: React.FC = () => (
  <>
    {([["FgScreen", Screen], ["FgText", Text], ["FgDisclaimer", Disclaimer], ["FgSteps", Steps], ["FgCaptions", Captions],
       ["FgEndCard", EndCard], ["FgStack", Stack]] as const).map(([id, Comp]) => (
      <Composition key={id} id={id} component={Comp as unknown as React.FC<Record<string, unknown>>} width={1920} height={1080}
        fps={60000 / 1001} durationInFrames={240} defaultProps={D} calculateMetadata={meta} />
    ))}
  </>
);
