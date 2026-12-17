// The parts of a video that need a browser: captions and slates (one image each) and
// animated shots. ffmpeg does everything else, see engine.ts.
import React, { useCallback } from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { PLAIN_THEME, type Anim, type Shot, type TextItem, type Theme } from '../shared/model.ts';
import { AnimFrame } from './Anim.tsx';

export type Size = { width: number; height: number; fps: number; frames: number };
export type CardProps = Size & { text?: Pick<TextItem, 'text' | 'style'>; slate?: string; theme?: Theme };
export type AnimProps = Size & { anim: Anim; shot: Pick<Shot, 'in' | 'speed' | 'fadeIn' | 'fadeOut'>; grainStart: number; mediaBase: string };

const Slate: React.FC<{ label: string; th: Theme }> = ({ label, th }) => (
  <AbsoluteFill style={{ background: th.slateColor, justifyContent: 'center', alignItems: 'center' }}>
    <div style={{ color: '#888', fontFamily: th.font, fontSize: 64, textTransform: 'uppercase', letterSpacing: 4 }}>{label || 'Slate'}</div>
    <div style={{ color: '#555', fontFamily: th.font, fontSize: 28, marginTop: 12 }}>no clip yet</div>
  </AbsoluteFill>
);

const SHADOW = (unit: number, th: Theme) => !th.shadow ? 'none' : `0 0 ${8 * unit}px rgba(0,0,0,.9), 0 ${3 * unit}px ${4 * unit}px rgba(0,0,0,.9)`;

// A name tag: lower left, the first line bold, the rest smaller underneath.
const NameTag: React.FC<{ text: string; unit: number; th: Theme }> = ({ text, unit, th }) => {
  const [name, ...rest] = text.split('\n');
  return (
    <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'flex-start', padding: `0 0 ${110 * unit}px ${96 * unit}px` }}>
      <div style={{ fontFamily: th.font, color: th.color, textShadow: SHADOW(unit, th), borderLeft: `${6 * unit}px solid ${th.color}`, paddingLeft: 22 * unit }}>
        <div style={{ fontWeight: th.titleWeight, fontSize: 64 * unit, lineHeight: 1.1 }}>{name}</div>
        {rest.length > 0 && <div style={{ fontWeight: th.weight, fontSize: 38 * unit, lineHeight: 1.25, marginTop: 6 * unit, letterSpacing: 2 * unit }}>{rest.join('\n')}</div>}
      </div>
    </AbsoluteFill>
  );
};

const Text: React.FC<{ item: Pick<TextItem, 'text' | 'style'>; th: Theme }> = ({ item, th }) => {
  const { width, height } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  if (item.style === 'name') return <NameTag text={item.text} unit={unit} th={th} />;
  const title = item.style === 'title';
  return (
    <AbsoluteFill style={{ justifyContent: title ? 'center' : 'flex-end', alignItems: 'center', padding: `0 ${80 * unit}px ${title ? 0 : 90 * unit}px` }}>
      <div
        style={{
          fontFamily: th.font,
          fontWeight: title ? th.titleWeight : th.weight,
          fontSize: (title ? 110 : 56) * unit,
          lineHeight: 1.15,
          color: th.color,
          textAlign: 'center',
          textTransform: title && th.titleCase === 'upper' ? 'uppercase' : 'none',
          letterSpacing: title ? 3 * unit : 0,
          textShadow: SHADOW(unit, th),
          whiteSpace: 'pre-wrap',
        }}
      >
        {item.text}
      </div>
    </AbsoluteFill>
  );
};

export const Card: React.FC<CardProps> = ({ text, slate, theme = PLAIN_THEME }) => (text ? <Text item={text} th={theme} /> : <Slate label={slate ?? ''} th={theme} />);

// One shot from anim.json (the only one in `anim`). Its fades go in before the dither.
export const AnimShotView: React.FC<AnimProps> = ({ anim, shot, frames, grainStart, mediaBase }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const urlFor = useCallback((src: string) => `${mediaBase}/${src.split('/').map(encodeURIComponent).join('/')}`, [mediaBase]);
  const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;
  const fadeIn = shot.fadeIn ? interpolate(frame, [0, shot.fadeIn * fps], [0, 1], clamp) : 1;
  const fadeOut = shot.fadeOut ? interpolate(frame, [frames - shot.fadeOut * fps, frames], [1, 0], clamp) : 1;
  const time = shot.in + (frame / fps) * (shot.speed || 1);
  return <AnimFrame anim={anim} shot={anim.shots[0]} time={time} globalFrame={grainStart + frame} fps={fps} fade={Math.min(fadeIn, fadeOut)} urlFor={urlFor} />;
};
