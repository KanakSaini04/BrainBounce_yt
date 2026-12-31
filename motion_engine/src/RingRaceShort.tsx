import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import raceData from './ringRaceData.json';

interface RaceBallMeta {
  id: string;
  name: string;
  color: string;
  winFrame: number;
}

interface BallFrame {
  x: number;
  y: number;
  score: number;
}

interface RingMeta {
  radius: number;
  speedDeg: number;
  gapDeg: number;
  offsetDeg: number;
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

const DATA = raceData as {
  hookTop: string;
  hookSub: string;
  winnerName: string;
  winnerColor: string;
  winnerFrame: number;
  ballRadius: number;
  rings: RingMeta[];
  balls: RaceBallMeta[];
  tracks: BallFrame[][];
  particles: Particle[];
};

const RINGS = DATA.rings;
const BALLS = DATA.balls;
const TRACKS = DATA.tracks;
const PARTICLES = DATA.particles;
const BALL_R = DATA.ballRadius;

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

export const RingRaceShort: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const fIdx = Math.max(0, Math.min((TRACKS[0]?.length ?? 1) - 1, frame));
  const hasWinner = DATA.winnerFrame >= 0 && frame >= DATA.winnerFrame;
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
        padding: '0 0 110px 0',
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
            backgroundColor: hasWinner ? DATA.winnerColor : '#FFFFFF',
          }}
        />
      </div>

      {/* Hook Header */}
      <div style={{marginTop: 120, textAlign: 'center', padding: '0 44px'}}>
        <div
          style={{
            fontSize: 54,
            fontWeight: 900,
            lineHeight: 1.12,
            color: hasWinner ? DATA.winnerColor : '#FFFFFF',
            whiteSpace: 'pre-line',
          }}
        >
          {hasWinner ? `${DATA.winnerName.toUpperCase()} WINS!` : DATA.hookTop}
        </div>
        <div
          style={{
            marginTop: 14,
            fontSize: 30,
            fontWeight: 700,
            color: hasWinner ? '#FFFFFF' : '#AAAAAA',
          }}
        >
          {hasWinner ? 'Did you pick the right color? Comment!' : DATA.hookSub}
        </div>
      </div>

      {/* Live 4-color scoreboard */}
      <div
        style={{
          display: 'flex',
          gap: 18,
          justifyContent: 'center',
          alignItems: 'center',
          marginTop: 10,
          padding: '0 36px',
        }}
      >
        {BALLS.map((ball, i) => {
          const cur = TRACKS[i]?.[fIdx] ?? {x: 0, y: 0, score: 0};
          const isWin = hasWinner && ball.name === DATA.winnerName;
          return (
            <div
              key={ball.id}
              style={{
                width: 222,
                padding: '14px 10px',
                borderRadius: 18,
                backgroundColor: isWin ? ball.color : '#111111',
                border: `4px solid ${ball.color}`,
                textAlign: 'center',
              }}
            >
              <div
                style={{
                  fontSize: 22,
                  fontWeight: 800,
                  color: isWin ? '#000000' : ball.color,
                  letterSpacing: 1,
                }}
              >
                {ball.name.toUpperCase()}
              </div>
              <div
                style={{
                  fontSize: 44,
                  fontWeight: 900,
                  color: isWin ? '#000000' : '#FFFFFF',
                  lineHeight: 1.05,
                  marginTop: 4,
                }}
              >
                {cur.score}
              </div>
            </div>
          );
        })}
      </div>

      {/* Concentric Ring Race Arena */}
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
          {/* 5 rotating concentric rings with gaps */}
          {RINGS.map((rg, idx) => {
            const rot = (rg.offsetDeg + frame * rg.speedDeg) % 360;
            const start = rg.gapDeg / 2;
            const end = 360 - rg.gapDeg / 2;
            return (
              <g key={`ring-${idx}`} transform={`rotate(${rot.toFixed(2)})`}>
                <path
                  d={polarToArc(rg.radius, start, end)}
                  fill="none"
                  stroke={rg.color}
                  strokeWidth={14}
                  strokeLinecap="round"
                />
              </g>
            );
          })}

          {/* Crisp flat particle bursts on ring escape */}
          {PARTICLES.map((p, i) => {
            const age = frame - p.frame;
            if (age < 0 || age > 22) return null;
            const t = age / 30;
            const px = p.x + p.vx * t;
            const py = p.y + p.vy * t;
            const op = Math.max(0, 1 - age / 22);
            return (
              <circle
                key={`pt-${i}`}
                cx={px}
                cy={py}
                r={p.size * op}
                fill={p.color}
                opacity={op}
              />
            );
          })}

          {/* Short trails */}
          {BALLS.map((ball, bi) => {
            const track = TRACKS[bi] ?? [];
            const start = Math.max(0, fIdx - 8);
            const pts = track.slice(start, fIdx);
            return pts.map((pt, ti) => {
              const frac = (ti + 1) / (pts.length + 1);
              return (
                <circle
                  key={`tr-${bi}-${ti}`}
                  cx={pt.x}
                  cy={pt.y}
                  r={BALL_R * 0.45 * frac}
                  fill={ball.color}
                  opacity={frac * 0.35}
                />
              );
            });
          })}

          {/* 4 Colored Racing Balls */}
          {BALLS.map((ball, bi) => {
            const cur = TRACKS[bi]?.[fIdx] ?? {x: 0, y: 0, score: 0};
            return (
              <g key={`ball-${ball.id}`}>
                <circle cx={cur.x} cy={cur.y} r={BALL_R} fill={ball.color} />
                <circle
                  cx={cur.x - BALL_R * 0.28}
                  cy={cur.y - BALL_R * 0.28}
                  r={BALL_R * 0.26}
                  fill="#FFFFFF"
                  opacity={0.55}
                />
              </g>
            );
          })}
        </svg>
      </div>

      {/* Bottom caption cue */}
      <div
        style={{
          fontSize: 28,
          fontWeight: 800,
          color: '#FFFFFF',
          letterSpacing: 1,
          textAlign: 'center',
        }}
      >
        {hasWinner
          ? 'FOLLOW FOR RACE #2 TOMORROW!'
          : 'EACH RING ESCAPED = +1 POINT'}
      </div>
    </AbsoluteFill>
  );
};
