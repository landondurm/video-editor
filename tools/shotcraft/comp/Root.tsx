import React from 'react';
import { Composition } from 'remotion';
import { FlyingWords916, FLYING_WORDS_916_DURATION } from './FlyingWords916';
import { BeatPump, beatPumpDefaults, type BeatPumpProps } from './BeatPump';

// Overlay comps take their size/fps/length from the props tools/overlay.py passes (the job's own base).
const fromProps = ({ props }: { props: BeatPumpProps }) => ({
  durationInFrames: Math.round(props.dur * props.fps), fps: props.fps, width: props.w, height: props.h,
});

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="FlyingWords916" component={FlyingWords916}
      durationInFrames={FLYING_WORDS_916_DURATION} fps={30} width={1080} height={1920} />
    <Composition id="BeatPump" component={BeatPump} defaultProps={beatPumpDefaults} calculateMetadata={fromProps}
      durationInFrames={150} fps={30} width={1080} height={1920} />
  </>
);
