import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import physicsData from './physicsOnlyData.json';

interface BallFrame {
  x: number;
  y: number;
  r: number;
  color: string;
  escaped: boolean;
}

interface BounceEvent {
  timeS: number;
  frame: number;
  x: number;
  y: number;
  color: string;
}

interface Particle {
  frame: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  color: string;
  size: number;
}

interface RingBreak {
  radius: number;
  breakFrame: number;
  speedDeg: number;
  color: string;
}

interface WallSegment {
  id: number;
  startDeg: number;
  endDeg: number;
  breakFrame: number;
  color: string;
}

const DATA = physicsData as {
  mode?:
    | 'grow'
    | 'multiply'
    | 'rings'
    | 'shatter'
    | 'infinity_rings'
    | 'shrink_ring'
    | 'twin_rings';
  arenaRadius: number;
  arenaRadii?: number[];
  escapeFrame: number;
  hookTop: string;
  hookSub: string;
  frames: BallFrame[];
  extraBalls?: BallFrame[][];
  rings?: RingBreak[];
  walls?: WallSegment[];
  bounces: BounceEvent[];
  particles: Particle[];
};

const MODE = DATA.mode ?? 'grow';
const FRAMES = DATA.frames;
const EXTRA_BALLS = DATA.extraBalls ?? [];
const RINGS = DATA.rings ?? [];
const WALLS = DATA.walls ?? [];
const BOUNCES = DATA.bounces;
const PARTICLES = DATA.particles;
const ARENA_R = DATA.arenaRadius;
const ARENA_RADII = DATA.arenaRadii ?? [];
const ESCAPE_FRAME = DATA.escapeFrame;
const HOOK_TOP = DATA.hookTop;
const HOOK_SUB = DATA.hookSub;

function polarToArc(r: number, startDeg: number, endDeg: number): string {
  const s = (startDeg * Math.PI) / 180;
  const e = (endDeg * Math.PI) / 180;
  const x1 = r * Math.cos(s);
  const y1 = r * Math.sin(s);
  const x2 = r * Math.cos(e);
  const y2 = r * Math.sin(e);
  const large = endDeg - startDeg > 180 ? 1 : 0;
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${r} ${r} 0 ${large} 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

export const PhysicsOnlyShort: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const pIdx = Math.min(FRAMES.length - 1, frame);
  const curBall = FRAMES[pIdx];
  const curArenaR = ARENA_RADII[pIdx] ?? ARENA_R;
  const isEscaped = frame >= ESCAPE_FRAME;

  const trailStart = Math.max(0, pIdx - 20);
  const trail = FRAMES.slice(trailStart, pIdx + 1);

  const pastBounces = BOUNCES.filter((b) => b.frame <= frame);
  const bounceCount = pastBounces.length;
  const lastBounce = pastBounces[pastBounces.length - 1];
  const sinceBounce = lastBounce ? frame - lastBounce.frame : 99;
  const ringFlash = sinceBounce < 6 ? 1 - sinceBounce / 6 : 0;

  const activeRipples = BOUNCES.filter(
    (b) => frame >= b.frame && frame - b.frame < 16
  );

  // Geometric bounce chords inside the circle
  const recentLines = MODE === 'grow' ? pastBounces.slice(-24) : [];

  const ringRotDeg = (frame * 1.15) % 360;
  const gapAngleDeg = isEscaped
    ? 85
    : frame > ESCAPE_FRAME - 45
    ? 22 + ((frame - (ESCAPE_FRAME - 45)) / 45) * 40
    : 18;
  const circumference = 2 * Math.PI * curArenaR;
  const gapLen = (gapAngleDeg / 360) * circumference;
  const dashLen = circumference - gapLen;

  // Live active balls count for multiply / twin_rings mode
  const activeExtra = EXTRA_BALLS.map((arr) =>
    arr[Math.min(arr.length - 1, frame)]
  ).filter((b) => b && b.r > 0);
  const activeBallCount = 1 + activeExtra.length;

  const ringsLeft = RINGS.filter((rg) => frame < rg.breakFrame).length;
  const ringsBroken = RINGS.filter((rg) => frame >= rg.breakFrame).length;
  const wallsLeft = WALLS.filter((w) => frame < w.breakFrame).length;

  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

  const rightLabel =
    MODE === 'multiply' || MODE === 'twin_rings'
      ? 'BALLS'
      : MODE === 'rings'
      ? 'RINGS LEFT'
      : MODE === 'infinity_rings'
      ? 'BROKEN'
      : MODE === 'shrink_ring'
      ? 'RING SIZE'
      : MODE === 'shatter'
      ? 'WALLS LEFT'
      : 'BALL SIZE';
  const rightValue =
    MODE === 'multiply' || MODE === 'twin_rings'
      ? `${activeBallCount}`
      : MODE === 'rings'
      ? `${ringsLeft}`
      : MODE === 'infinity_rings'
      ? `${ringsBroken}`
      : MODE === 'shrink_ring'
      ? `${Math.round(curArenaR)}px`
      : MODE === 'shatter'
      ? `${wallsLeft}`
      : `${Math.round(curBall.r)}px`;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#000000',
        fontFamily: '"Arial Black", Arial, Helvetica, sans-serif',
        color: '#FFFFFF',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 0 130px 0',
        overflow: 'hidden',
      }}
    >
      {/* Top progress bar */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 10,
          backgroundColor: '#222222',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${progress * 100}%`,
            backgroundColor: isEscaped ? '#22C55E' : '#FFFFFF',
          }}
        />
      </div>

      {/* Minimal top hook */}
      <div
        style={{
          marginTop: 150,
          textAlign: 'center',
          padding: '0 54px',
        }}
      >
        <div
          style={{
            fontSize: 56,
            fontWeight: 900,
            lineHeight: 1.15,
            letterSpacing: -0.5,
            color: '#FFFFFF',
            whiteSpace: 'pre-line',
          }}
        >
          {HOOK_TOP}
        </div>
        <div
          style={{
            marginTop: 18,
            fontSize: 34,
            fontWeight: 700,
            color: isEscaped ? '#22C55E' : '#AAAAAA',
          }}
        >
          {isEscaped ? 'IT ESCAPED!' : HOOK_SUB}
        </div>
      </div>

      {/* Full-width physics ring arena */}
      <div
        style={{
          position: 'relative',
          width: 960,
          height: 960,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <svg width={960} height={960} viewBox="-480 -480 960 960">
          {/* Geometric lines connecting recent wall bounces (grow mode) */}
          {recentLines.map((b, i) => (
            <line
              key={`l-${b.frame}-${i}`}
              x1={b.x}
              y1={b.y}
              x2={curBall.x}
              y2={curBall.y}
              stroke={b.color}
              strokeWidth={3}
              opacity={((i + 1) / recentLines.length) * 0.45}
            />
          ))}

          {/* Mode: Concentric / Infinity / Twin Rings */}
          {(MODE === 'rings' ||
            MODE === 'infinity_rings' ||
            MODE === 'twin_rings') &&
            RINGS.map((rg, idx) => {
              if (frame >= rg.breakFrame) return null;
              const drawR =
                MODE === 'infinity_rings'
                  ? Math.max(95, rg.radius - frame * 0.14)
                  : rg.radius;
              if (drawR > 435) return null;
              const c = 2 * Math.PI * drawR;
              const gLen = (30 / 360) * c;
              const dLen = c - gLen;
              const rot = (frame * rg.speedDeg + idx * 45) % 360;
              return (
                <circle
                  key={`rg-${idx}`}
                  cx={0}
                  cy={0}
                  r={drawR}
                  fill="none"
                  stroke={rg.color}
                  strokeWidth={11}
                  strokeDasharray={`${dLen} ${gLen}`}
                  strokeLinecap="round"
                  transform={`rotate(${rot})`}
                />
              );
            })}

          {/* Mode: Shatter Walls */}
          {MODE === 'shatter' &&
            WALLS.map((w) => {
              if (frame >= w.breakFrame) return null;
              return (
                <path
                  key={`w-${w.id}`}
                  d={polarToArc(ARENA_R, w.startDeg + 1.5, w.endDeg - 1.5)}
                  fill="none"
                  stroke={w.color}
                  strokeWidth={18}
                  strokeLinecap="round"
                />
              );
            })}

          {/* Default / Grow / Multiply / Shrink Ring outer ring */}
          {(MODE === 'grow' ||
            MODE === 'multiply' ||
            MODE === 'shrink_ring') && (
            <circle
              cx={0}
              cy={0}
              r={curArenaR}
              fill="none"
              stroke={
                isEscaped
                  ? '#22C55E'
                  : ringFlash > 0.15
                  ? curBall.color
                  : '#FFFFFF'
              }
              strokeWidth={14 + ringFlash * 6}
              strokeDasharray={`${dashLen} ${gapLen}`}
              strokeLinecap="round"
              transform={`rotate(${ringRotDeg})`}
            />
          )}

          {/* Bounce shockwave rings */}
          {activeRipples.slice(-6).map((b, i) => {
            const age = (frame - b.frame) / 16;
            const r = 18 + age * 85;
            const op = (1 - age) * 0.7;
            return (
              <circle
                key={`r-${b.frame}-${i}`}
                cx={b.x}
                cy={b.y}
                r={r}
                fill="none"
                stroke={b.color}
                strokeWidth={4}
                opacity={op}
              />
            );
          })}

          {/* Particle bursts (ring/wall shatter + escape explosion) */}
          {PARTICLES.map((p, idx) => {
            const dt = (frame - p.frame) / fps;
            if (dt < 0 || dt > 1.8) return null;
            const px = p.x + p.vx * dt;
            const py = p.y + p.vy * dt + 0.5 * 460 * dt * dt;
            const op = Math.max(0, 1 - dt / 1.5);
            return (
              <circle
                key={`p-${idx}`}
                cx={px}
                cy={py}
                r={p.size * (0.4 + 0.6 * op)}
                fill={p.color}
                opacity={op}
              />
            );
          })}

          {/* Extra balls (multiply / twin_rings modes) */}
          {activeExtra.map((eb, idx) => (
            <circle key={`eb-${idx}`} cx={eb.x} cy={eb.y} r={eb.r} fill={eb.color} />
          ))}

          {/* Motion trail for main ball */}
          {trail.map((tf, i) => {
            const frac = (i + 1) / trail.length;
            return (
              <circle
                key={`t-${i}`}
                cx={tf.x}
                cy={tf.y}
                r={tf.r * (0.28 + 0.72 * frac)}
                fill={tf.color}
                opacity={frac * 0.34}
              />
            );
          })}

          {/* Main solid bouncing ball */}
          <circle cx={curBall.x} cy={curBall.y} r={curBall.r} fill={curBall.color} />
        </svg>
      </div>

      {/* Clean live stats footer */}
      <div
        style={{
          display: 'flex',
          gap: 64,
          alignItems: 'center',
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        <div style={{textAlign: 'center'}}>
          <div style={{fontSize: 26, fontWeight: 700, color: '#888888'}}>
            BOUNCES
          </div>
          <div style={{fontSize: 58, fontWeight: 900, color: '#FFFFFF'}}>
            {bounceCount}
          </div>
        </div>
        <div style={{textAlign: 'center'}}>
          <div style={{fontSize: 26, fontWeight: 700, color: '#888888'}}>
            {rightLabel}
          </div>
          <div style={{fontSize: 58, fontWeight: 900, color: '#FFE600'}}>
            {rightValue}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
