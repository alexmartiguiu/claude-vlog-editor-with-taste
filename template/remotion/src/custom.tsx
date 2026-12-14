import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';

// Your own animated overlays. Add a component here and use it from edl.py:  CUSTOM('Arrow', at='over there', x=62, y=40)
const Arrow: React.FC<{x: number; y: number; color?: string}> = ({x, y, color = '#FFFFFF'}) => {
  // draws itself towards the point (x%, y%)
  const p = interpolate(useCurrentFrame(), [0, 12], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill>
      <svg viewBox="0 0 160 90" width="100%" height="100%" fill="none" stroke={color} strokeWidth={0.9} strokeLinecap="round" strokeLinejoin="round">
        <g transform={`translate(${x * 1.6} ${y * 0.9})`}>
          <path d="M 22 16 Q 20 1 2 0.4" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
          <path d="M 6.5 -3.4 L 1 0.4 L 6.2 4.6" opacity={p > 0.9 ? 1 : 0} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};

export const CUSTOM: Record<string, React.FC<any>> = {Arrow};
