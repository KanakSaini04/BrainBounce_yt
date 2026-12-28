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

const FRAMES = physicsData.frames as BallFrame[];
const BOUNCES = physicsData.bounces as BounceEvent[];
const PARTICLES = physicsData.particles as Particle[];
const ARENA_R = physicsData.arenaRadius as number;
const ESCAPE_FRAME = physicsData.escapeFrame as number;
const HOOK_TOP = physicsData.hookTop as string;
const HOOK_SUB = physicsData.hookSub as string;

export const PhysicsOnlyShort: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const pIdx = Math.min(FRAMES.length - 1, frame);
  const curBall = FRAMES[pIdx];
  const isEscaped = frame >= ESCAPE_FRAME;

  const trailStart = Math.max(0, pIdx - 22);
  const trail = FRAMES.slice(trailStart, pIdx + 1);

  const pastBounces = BOUNCES.filter((b) => b.frame <= frame);
  const bounceCount = pastBounces.length;
  const lastBounce = pastBounces[pastBounces.length - 1];
  const sinceBounce = lastBounce ? frame - lastBounce.frame : 99;
  const ringFlash = sinceBounce < 6 ? 1 - sinceBounce / 6 : 0;

  const activeRipples = BOUNCES.filter(
    (b) => frame >= b.frame && frame - b.frame < 18
  );

  // Geometric bounce chords inside the circle (ViralBalls "Lines" + "Grow" feel!)
  const recentLines = pastBounces.slice(-26);

  const ringRotDeg = (frame * 1.15) % 360;
  const gapAngleDeg = isEscaped
    ? 85
    : frame > ESCAPE_FRAME - 45
    ? 22 + ((frame - (ESCAPE_FRAME - 45)) / 45) * 40
    : 18;
  const circumference = 2 * Math.PI * ARENA_R;
  const gapLen = (gapAngleDeg / 360) * circumference;
  const dashLen = circumference - gapLen;

  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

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

      {/* Minimal top hook (RoBounce style — crisp white text, zero clutter) */}
      <div
        style={{
          marginTop: 150,
          textAlign: 'center',
          padding: '0 54px',
        }}
      >
        <div
          style={{
            fontSize: 58,
            fontWeight: 900,
            lineHeight: 1.15,
            letterSpacing: -0.5,
            color: '#FFFFFF',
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
          {/* Geometric lines connecting recent wall bounces */}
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

          {/* Crisp flat white rotating ring (flashes solid ball color on impact) */}
          <circle
            cx={0}
            cy={0}
            r={ARENA_R}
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

          {/* Bounce shockwave rings */}
          {activeRipples.map((b, i) => {
            const age = (frame - b.frame) / 18;
            const r = 18 + age * 95;
            const op = (1 - age) * 0.75;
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

          {/* Escape particle explosion */}
          {isEscaped &&
            PARTICLES.map((p, idx) => {
              const dt = (frame - p.frame) / fps;
              if (dt < 0 || dt > 2.2) return null;
              const px = p.x + p.vx * dt;
              const py = p.y + p.vy * dt + 0.5 * 480 * dt * dt;
              const op = Math.max(0, 1 - dt / 1.8);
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

          {/* Motion trail */}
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
            BALL SIZE
          </div>
          <div style={{fontSize: 58, fontWeight: 900, color: '#FFE600'}}>
            {Math.round(curBall.r)}px
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
