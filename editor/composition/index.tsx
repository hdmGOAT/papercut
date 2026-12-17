import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { AnimShotView, Card, type Size } from './Main.tsx';

const size = { width: 1920, height: 1080, fps: 30, frames: 1 };
const fit = ({ props }: { props: Size }) => ({ width: props.width, height: props.height, fps: props.fps, durationInFrames: props.frames });

const Root: React.FC = () => (
  <>
    <Composition id="Card" component={Card} defaultProps={size} calculateMetadata={fit} />
    <Composition id="Anim" component={AnimShotView as React.FC<any>} defaultProps={size} calculateMetadata={fit} />
  </>
);

registerRoot(Root);
