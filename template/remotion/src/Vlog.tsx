import React from 'react';
import {Video as StudioVideo} from '@remotion/media';
import {AbsoluteFill, Audio, getRemotionEnvironment, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {CUSTOM} from './custom';
import timeline from './timeline.json';

// Everything on screen comes from timeline.json (written by build.py). How it LOOKS comes from style.json.
type Keys = [number, number][];
type Timed = {from: number; dur: number};
type ClipT = Timed & {src: string; trim: number; speed: number; portrait: boolean; fill: 'crop' | 'blur' | 'fit'; focus: [number, number]; zoom: [number, number]; rotate: number; fadeIn: number; fadeOut: number};
type SoundT = Timed & {src: string; trim: number; speed?: number; vol: Keys};
type Tile = {src: string; trim: number; portrait: boolean; focus?: [number, number]};
type OverlayT = Timed & Partial<Tile> & {kind: string; pos: string | [number, number]; enter: 'cut' | 'fade' | 'pop' | 'slide'; width?: number; title?: string; body?: string; text?: string; size?: number; tiles?: Tile[]; component?: string; props?: object};
type SubT = {from: number; to: number; text: string; second?: string | null};
const T = timeline as unknown as {style: any; clips: ClipT[]; voices: SoundT[]; overlays: OverlayT[]; subs: SubT[]; music: SoundT[]; sfx: (Timed & {src: string; vol: number})[]};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const at = (k: Keys, f: number) => interpolate(f, k.map((x) => x[0]), k.map((x) => x[1]), clamp);

// Frame-exact in the final render, smooth in Studio. Always silent: clip sound is a separate layer, so it can start earlier or end later than the picture.
const Footage: React.FC<{src: string; trim: number; speed?: number; style?: React.CSSProperties; fit?: 'cover' | 'contain'}> = ({src, trim, speed = 1, style, fit = 'cover'}) => {
  const props = {src: staticFile(src), trimBefore: trim, playbackRate: speed, muted: true, style: {width: '100%', height: '100%', ...style}};
  return getRemotionEnvironment().isRendering ? <OffthreadVideo {...props} style={{...props.style, objectFit: fit}} /> : <StudioVideo {...props} objectFit={fit} />;
};

const Clip: React.FC<{c: ClipT}> = ({c}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const opacity = Math.min(c.fadeIn ? interpolate(f, [0, c.fadeIn], [0, 1], clamp) : 1, c.fadeOut ? interpolate(f, [c.dur - c.fadeOut, c.dur - 1], [1, 0], clamp) : 1);
  const mismatch = c.portrait !== height > width;
  const fit = mismatch && c.fill !== 'crop' ? 'contain' : 'cover';
  return (
    <AbsoluteFill style={{opacity, overflow: 'hidden'}}>
      {mismatch && c.fill === 'blur' ? <AbsoluteFill style={{filter: 'blur(40px) brightness(0.6)', transform: 'scale(1.2)'}}><Footage src={c.src} trim={c.trim} speed={c.speed} /></AbsoluteFill> : null}
      <AbsoluteFill style={{transform: `scale(${interpolate(f, [0, c.dur], c.zoom, clamp)}) rotate(${c.rotate}deg)`, transformOrigin: `${c.focus[0]}% ${c.focus[1]}%`}}>
        <Footage src={c.src} trim={c.trim} speed={c.speed} fit={fit} style={{objectPosition: fit === 'cover' ? `${c.focus[0]}% ${c.focus[1]}%` : undefined}} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const place = (pos: OverlayT['pos'], margin: number): {css: React.CSSProperties; shift: string; from: [number, number]} => {
  if (Array.isArray(pos)) return {css: {left: `${pos[0]}%`, top: `${pos[1]}%`}, shift: '', from: [0, 40]};
  const css: React.CSSProperties = {};
  if (pos.includes('left')) css.left = margin; else if (pos.includes('right')) css.right = margin; else css.left = '50%';
  if (pos.includes('top')) css.top = margin; else if (pos.includes('bottom')) css.bottom = margin; else css.top = '50%';
  return {css, shift: `translate(${css.left === '50%' ? '-50%' : '0'}, ${css.top === '50%' ? '-50%' : '0'})`, from: pos.includes('left') ? [-80, 0] : pos.includes('right') ? [80, 0] : [0, pos.includes('top') ? -80 : 80]};
};

const Overlay: React.FC<{o: OverlayT}> = ({o}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const S = T.style.overlays;
  const n = Math.max(1, Math.round(S.enter_seconds * fps));
  const cut = o.enter === 'cut';
  const inn = cut ? 1 : interpolate(f, [0, n], [0, 1], clamp);
  const opacity = cut ? 1 : Math.min(inn, interpolate(f, [o.dur - n, o.dur], [1, 0], clamp));
  if (o.kind === 'custom') {
    const C = CUSTOM[o.component!];
    if (!C) throw new Error(`src/custom.tsx has no component called ${o.component}`);
    return <AbsoluteFill style={{opacity}}><C {...o.props} /></AbsoluteFill>;
  }
  if (o.kind === 'grid') {
    const cols = Math.ceil(Math.sqrt(o.tiles!.length)), rows = Math.ceil(o.tiles!.length / cols);
    return <AbsoluteFill style={{opacity, backgroundColor: 'black'}}>{o.tiles!.map((t, i) => (
      <div key={i} style={{position: 'absolute', overflow: 'hidden', width: `${100 / cols}%`, height: `${100 / rows}%`, left: `${(i % cols) * 100 / cols}%`, top: `${Math.floor(i / cols) * 100 / rows}%`}}><Footage src={t.src} trim={t.trim} /></div>
    ))}</AbsoluteFill>;
  }
  if (o.pos === 'full') return <AbsoluteFill style={{opacity, backgroundColor: 'black'}}>{o.kind === 'video' ? <Footage src={o.src!} trim={o.trim!} /> : <Img src={staticFile(o.src!)} style={{width: '100%', height: '100%', objectFit: 'contain'}} />}</AbsoluteFill>;
  const {css, shift, from} = place(o.pos, S.margin);
  const move = o.enter === 'slide' ? ` translate(${from[0] * (1 - inn)}px, ${from[1] * (1 - inn)}px)` : o.enter === 'pop' ? ` scale(${0.85 + 0.15 * spring({frame: f, fps, config: {damping: 14, stiffness: 180}})})` : '';
  const box: React.CSSProperties = {position: 'absolute', ...css, transform: shift + move, opacity, fontFamily: S.font, width: o.kind === 'text' && !o.width ? 'max-content' : `${o.width ?? 30}%`, maxWidth: '90%'};
  const frame: React.CSSProperties = {borderRadius: S.radius, overflow: 'hidden', boxShadow: S.shadow ? '0 12px 36px rgba(0,0,0,0.35)' : undefined};
  if (o.kind === 'text') return <div style={{...box, ...(S.text_box ? {background: S.text_box, borderRadius: S.radius, padding: '0.35em 0.7em'} : {textShadow: '0 2px 10px rgba(0,0,0,0.8)'}), color: S.text_color, fontSize: o.size ?? S.text_size, fontWeight: 600, lineHeight: 1.25, whiteSpace: 'pre-line'}}>{o.text}</div>;
  if (o.kind === 'card') return (
    <div style={{...box, ...frame, background: S.card_color, color: S.card_text}}>
      {o.src ? <Img src={staticFile(o.src)} style={{width: '100%', display: 'block', maxHeight: 360, objectFit: 'cover'}} /> : null}
      <div style={{padding: '24px 30px 28px'}}><div style={{fontSize: 38, fontWeight: 700}}>{o.title}</div><div style={{fontSize: 28, lineHeight: 1.35, marginTop: 8, whiteSpace: 'pre-line'}}>{o.body}</div></div>
    </div>
  );
  return <div style={{...box, ...frame, ...(o.kind === 'video' ? {aspectRatio: o.portrait ? '9 / 16' : '16 / 9'} : {})}}>{o.kind === 'video' ? <Footage src={o.src!} trim={o.trim!} /> : <Img src={staticFile(o.src!)} style={{width: '100%', display: 'block'}} />}</div>;
};

const Subtitle: React.FC<{s: SubT}> = ({s}) => {
  const S = T.style.subtitles;
  const line = (size: number, color: string): React.CSSProperties => ({fontFamily: S.font, fontSize: size, fontWeight: S.weight, color, lineHeight: 1.25, textAlign: 'center', maxWidth: '86%', whiteSpace: 'pre-line',
    ...(S.box ? {background: S.box, padding: '0.15em 0.5em', borderRadius: 6} : {WebkitTextStroke: `${S.outline_width}px ${S.outline}`, paintOrder: 'stroke fill', strokeLinejoin: 'round'})});
  return <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: S.bottom}}><div style={line(S.size, S.color)}>{s.text}</div>{s.second ? <div style={line(S.second_size, S.second_color)}>{s.second}</div> : null}</AbsoluteFill>;
};

const Sound: React.FC<{s: SoundT}> = ({s}) => <Audio src={staticFile(s.src)} trimBefore={s.trim} playbackRate={s.speed ?? 1} volume={(f) => at(s.vol, f)} />;

export const Vlog: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: 'black'}}>
    {T.clips.map((c, i) => <Sequence key={`c${i}`} name={c.src} from={c.from} durationInFrames={c.dur} premountFor={30}><Clip c={c} /></Sequence>)}
    {T.overlays.map((o, i) => <Sequence key={`o${i}`} name={`${o.kind} ${o.title ?? o.text ?? o.src ?? ''}`} from={o.from} durationInFrames={o.dur} premountFor={30}><Overlay o={o} /></Sequence>)}
    {T.subs.map((s, i) => <Sequence key={`s${i}`} name="subtitle" from={s.from} durationInFrames={s.to - s.from}><Subtitle s={s} /></Sequence>)}
    {[...T.voices, ...T.music].map((s, i) => <Sequence key={`a${i}`} name={`sound ${s.src}`} from={s.from} durationInFrames={s.dur}><Sound s={s} /></Sequence>)}
    {T.sfx.map((s, i) => <Sequence key={`f${i}`} name={s.src} from={s.from} durationInFrames={s.dur}><Audio src={staticFile(s.src)} volume={s.vol} /></Sequence>)}
  </AbsoluteFill>
);
