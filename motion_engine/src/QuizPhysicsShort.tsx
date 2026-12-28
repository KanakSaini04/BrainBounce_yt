import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import quizData from './quizPhysicsData.json';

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
  angle: number;
  noteIdx: number;
  color: string;
  progress: number;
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

interface QuizRound {
  id: number;
  level: string;
  accent: string;
  levelColor: string;
  question: string;
  options: string[];
  correctIndex: number;
  explanation: string;
  startFrame: number;
  countdownFrames: number;
  revealFrames: number;
  ballColor: string;
  frames: BallFrame[];
  bounces: BounceEvent[];
  particles: Particle[];
}

const ROUNDS = quizData.rounds as QuizRound[];
const ARENA_R = quizData.arenaRadius;
const LABELS = ['A', 'B', 'C', 'D'];

// Real Quiz Blitz style — solid flat TV game-show colors, zero gradients, zero neon glows
const BG_BLUE = '#0057E7';
const DARK_BLUE = '#0038A8';
const SHADOW_BLUE = '#00267A';
const HEADER_RED = '#E60023';
const GOLD_YELLOW = '#FFE600';
const CORRECT_GREEN = '#00C853';

const LEVEL_COLORS: Record<number, {bg: string; text: string}> = {
  1: {bg: '#00C853', text: '#FFFFFF'}, // EASY
  2: {bg: '#FFE600', text: '#111111'}, // MEDIUM
  3: {bg: '#E60023', text: '#FFFFFF'}, // HARD
};

const OPTION_BADGE_COLORS = ['#E60023', '#0057E7', '#FF8C00', '#00A859'];
const BALL_COLORS = ['#FFE600', '#E60023', '#00C853', '#FF8C00', '#FFFFFF'];

function pickFlatColor(originalColor: string): string {
  let hash = 0;
  for (let i = 0; i < originalColor.length; i++) {
    hash = (hash * 31 + originalColor.charCodeAt(i)) >>> 0;
  }
  return BALL_COLORS[hash % BALL_COLORS.length];
}

export const QuizPhysicsShort: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const overallProgress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

  const activeRound =
    ROUNDS.find(
      (r) =>
        frame >= r.startFrame &&
        frame < r.startFrame + r.countdownFrames + r.revealFrames
    ) ?? null;

  const isIntro = frame < ROUNDS[0].startFrame;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: BG_BLUE,
        fontFamily: '"Arial Black", Arial, Helvetica, sans-serif',
        color: '#FFFFFF',
        overflow: 'hidden',
      }}
    >
      {/* Top solid progress bar */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 12,
          backgroundColor: SHADOW_BLUE,
          zIndex: 10,
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${overallProgress * 100}%`,
            backgroundColor: GOLD_YELLOW,
          }}
        />
      </div>

      {isIntro ? (
        <IntroView frame={frame} fps={fps} />
      ) : activeRound ? (
        <RoundView round={activeRound} frame={frame} fps={fps} />
      ) : null}
    </AbsoluteFill>
  );
};

const IntroView: React.FC<{frame: number; fps: number}> = ({frame, fps}) => {
  const titleScale = spring({
    frame,
    fps,
    config: {damping: 14, stiffness: 150},
  });
  const subOpacity = interpolate(frame, [10, 22], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const ringRot = frame * 2.8;
  const ballAngle = frame * 0.14;
  const bx = Math.cos(ballAngle) * 145;
  const by = Math.sin(ballAngle) * 145;

  return (
    <AbsoluteFill
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 0 140px 0',
      }}
    >
      {/* Quiz Blitz solid red header banner */}
      <div
        style={{
          width: '100%',
          backgroundColor: HEADER_RED,
          padding: '74px 40px 44px 40px',
          textAlign: 'center',
          borderBottom: `10px solid ${SHADOW_BLUE}`,
        }}
      >
        <div
          style={{
            fontSize: 66,
            fontWeight: 900,
            letterSpacing: 2,
            color: '#FFFFFF',
            transform: `scale(${titleScale})`,
            textShadow: '0 5px 0 #111111',
          }}
        >
          MATH <span style={{color: GOLD_YELLOW}}>BLITZ</span>
        </div>
      </div>

      {/* Big white hero card */}
      <div
        style={{
          width: '86%',
          backgroundColor: '#FFFFFF',
          borderRadius: 32,
          border: `6px solid #111111`,
          boxShadow: `0 12px 0 ${SHADOW_BLUE}`,
          padding: '54px 40px',
          textAlign: 'center',
          transform: `scale(${titleScale})`,
        }}
      >
        <div
          style={{
            fontSize: 108,
            fontWeight: 900,
            lineHeight: 1.04,
            color: '#111111',
          }}
        >
          90% FAIL
          <br />
          <span style={{color: HEADER_RED}}>#3</span>
        </div>
        <div
          style={{
            marginTop: 28,
            fontSize: 38,
            fontWeight: 900,
            color: BG_BLUE,
            opacity: subOpacity,
          }}
        >
          SOLVE BEFORE THE BALL ESCAPES!
        </div>
      </div>

      {/* Preview bouncing ball arena */}
      <div
        style={{
          position: 'relative',
          width: 460,
          height: 460,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <svg width={460} height={460} viewBox="-230 -230 460 460">
          <circle cx={0} cy={0} r={190} fill={DARK_BLUE} />
          <circle
            cx={0}
            cy={0}
            r={190}
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={14}
            strokeDasharray="235 115"
            strokeLinecap="round"
            transform={`rotate(${ringRot})`}
          />
          <circle
            cx={bx}
            cy={by}
            r={26}
            fill={GOLD_YELLOW}
            stroke="#111111"
            strokeWidth={5}
          />
        </svg>
      </div>
    </AbsoluteFill>
  );
};

const RoundView: React.FC<{round: QuizRound; frame: number; fps: number}> = ({
  round,
  frame,
  fps,
}) => {
  const localFrame = Math.max(0, frame - round.startFrame);
  const isReveal = localFrame >= round.countdownFrames;
  const revealLocal = Math.max(0, localFrame - round.countdownFrames);

  const timeLeftFrac = Math.max(
    0,
    1 - localFrame / Math.max(1, round.countdownFrames)
  );
  const secsLeft = Math.max(
    0,
    Math.ceil((round.countdownFrames - localFrame) / fps)
  );

  const lvl = LEVEL_COLORS[round.id] ?? {bg: GOLD_YELLOW, text: '#111111'};

  const cardSpring = spring({
    frame: localFrame,
    fps,
    config: {damping: 14, stiffness: 140},
  });
  const cardScale = interpolate(cardSpring, [0, 1], [0.94, 1]);

  const barColor = isReveal
    ? CORRECT_GREEN
    : timeLeftFrac > 0.5
    ? GOLD_YELLOW
    : timeLeftFrac > 0.25
    ? '#FF8C00'
    : HEADER_RED;

  const urgencyPulse =
    !isReveal && secsLeft <= 2 ? 1 + 0.035 * Math.sin(localFrame * 0.9) : 1;

  const pIdx = Math.min(round.frames.length - 1, localFrame);
  const curBall = round.frames[pIdx];
  const curBallColor = pickFlatColor(curBall.color);
  const trailStart = Math.max(0, pIdx - 10);
  const trail = round.frames.slice(trailStart, pIdx + 1);

  const activeRipples = round.bounces.filter(
    (b) => localFrame >= b.frame && localFrame - b.frame < 16
  );

  const lastBounce = round.bounces
    .filter((b) => b.frame <= localFrame)
    .slice(-1)[0];
  const sinceBounce = lastBounce ? localFrame - lastBounce.frame : 99;
  const ringFlash = sinceBounce < 6 ? 1 - sinceBounce / 6 : 0;

  const gapAngleDeg = isReveal
    ? 95
    : timeLeftFrac < 0.2
    ? interpolate(timeLeftFrac, [0, 0.2], [48, 18], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 18;
  const ringRotDeg = (localFrame * 1.45) % 360;
  const circumference = 2 * Math.PI * ARENA_R;
  const gapLen = (gapAngleDeg / 360) * circumference;
  const dashLen = circumference - gapLen;

  const isMultiLine = round.question.includes('\n');

  return (
    <AbsoluteFill
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        padding: '0 0 96px 0',
        justifyContent: 'space-between',
      }}
    >
      {/* Quiz Blitz solid red top banner */}
      <div
        style={{
          width: '100%',
          backgroundColor: HEADER_RED,
          padding: '44px 52px 26px 52px',
          borderBottom: `8px solid ${SHADOW_BLUE}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div
          style={{
            padding: '10px 26px',
            borderRadius: 12,
            backgroundColor: lvl.bg,
            color: lvl.text,
            fontSize: 32,
            fontWeight: 900,
            letterSpacing: 2,
            border: '4px solid #111111',
          }}
        >
          {round.level}
        </div>

        <div
          style={{
            fontSize: 42,
            fontWeight: 900,
            color: '#FFFFFF',
            textShadow: '0 4px 0 #111111',
            letterSpacing: 1,
          }}
        >
          ROUND <span style={{color: GOLD_YELLOW}}>{round.id}/{ROUNDS.length}</span>
        </div>
      </div>

      {/* Main Content Container */}
      <div
        style={{
          width: '100%',
          padding: '0 52px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          flex: 1,
          justifyContent: 'space-between',
          marginTop: 28,
        }}
      >
        {/* Question Card + 2x2 Options */}
        <div
          style={{
            width: '100%',
            transform: `scale(${cardScale})`,
          }}
        >
          <div
            style={{
              width: '100%',
              padding: isMultiLine ? '36px 40px' : '54px 40px',
              borderRadius: 28,
              backgroundColor: '#FFFFFF',
              border: `6px solid ${isReveal ? CORRECT_GREEN : '#111111'}`,
              boxShadow: `0 10px 0 ${SHADOW_BLUE}`,
              textAlign: 'center',
              minHeight: 220,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <div
              style={{
                fontSize: isMultiLine ? 54 : 84,
                fontWeight: 900,
                lineHeight: 1.18,
                letterSpacing: -1,
                whiteSpace: 'pre-line',
                color: '#111111',
              }}
            >
              {round.question}
            </div>
          </div>

          {/* 2x2 Solid White Option Buttons */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: 22,
              marginTop: 26,
            }}
          >
            {round.options.map((opt, idx) => {
              const isCorrect = idx === round.correctIndex;
              const optSpring = spring({
                frame: Math.max(0, localFrame - idx * 3),
                fps,
                config: {damping: 14, stiffness: 160},
              });
              const revealPop =
                isReveal && isCorrect
                  ? spring({
                      frame: revealLocal,
                      fps,
                      config: {damping: 12, stiffness: 180},
                    })
                  : 0;
              const scale = isReveal
                ? isCorrect
                  ? 1 + 0.06 * revealPop
                  : 0.96
                : interpolate(optSpring, [0, 1], [0.9, 1]);

              const bg = isReveal && isCorrect ? CORRECT_GREEN : '#FFFFFF';
              const textColor = isReveal && isCorrect ? '#FFFFFF' : '#111111';
              const badgeBg =
                isReveal && isCorrect ? '#FFFFFF' : OPTION_BADGE_COLORS[idx];
              const badgeColor =
                isReveal && isCorrect ? CORRECT_GREEN : '#FFFFFF';
              const opacity = isReveal && !isCorrect ? 0.45 : 1;

              return (
                <div
                  key={idx}
                  style={{
                    padding: '24px 22px',
                    borderRadius: 22,
                    backgroundColor: bg,
                    border: '5px solid #111111',
                    boxShadow: `0 8px 0 ${SHADOW_BLUE}`,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 18,
                    transform: `scale(${scale})`,
                    opacity,
                  }}
                >
                  <div
                    style={{
                      width: 60,
                      height: 60,
                      borderRadius: 14,
                      backgroundColor: badgeBg,
                      color: badgeColor,
                      border: '3px solid #111111',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: 34,
                      fontWeight: 900,
                      flexShrink: 0,
                    }}
                  >
                    {isReveal && isCorrect ? '✓' : LABELS[idx]}
                  </div>
                  <div
                    style={{
                      fontSize: 48,
                      fontWeight: 900,
                      color: textColor,
                    }}
                  >
                    {opt}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Countdown Bar OR Explanation Strip */}
          <div
            style={{
              marginTop: 28,
              height: 74,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {!isReveal ? (
              <div
                style={{
                  width: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 20,
                  transform: `scale(${urgencyPulse})`,
                }}
              >
                <div
                  style={{
                    flex: 1,
                    height: 28,
                    borderRadius: 999,
                    backgroundColor: DARK_BLUE,
                    border: '4px solid #111111',
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      height: '100%',
                      width: `${timeLeftFrac * 100}%`,
                      backgroundColor: barColor,
                    }}
                  />
                </div>
                <div
                  style={{
                    width: 82,
                    textAlign: 'center',
                    fontSize: 40,
                    fontWeight: 900,
                    color: '#111111',
                    backgroundColor: GOLD_YELLOW,
                    border: '4px solid #111111',
                    borderRadius: 14,
                    padding: '4px 0',
                    fontVariantNumeric: 'tabular-nums',
                  }}
                >
                  {secsLeft}s
                </div>
              </div>
            ) : (
              <div
                style={{
                  padding: '14px 34px',
                  borderRadius: 18,
                  backgroundColor: CORRECT_GREEN,
                  border: '5px solid #111111',
                  boxShadow: `0 6px 0 ${SHADOW_BLUE}`,
                  color: '#FFFFFF',
                  fontSize: 32,
                  fontWeight: 900,
                }}
              >
                {round.explanation}
              </div>
            )}
          </div>
        </div>

        {/* Lower Section: Bouncing Ball Arena on crisp dark-blue disc */}
        <div
          style={{
            position: 'relative',
            width: 580,
            height: 580,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <svg width={580} height={580} viewBox="-290 -290 580 580">
            {/* Solid dark blue arena floor */}
            <circle cx={0} cy={0} r={ARENA_R} fill={DARK_BLUE} />

            {/* Crisp solid white rotating ring (flashes yellow/green on bounce/escape) */}
            <circle
              cx={0}
              cy={0}
              r={ARENA_R}
              fill="none"
              stroke={
                isReveal
                  ? CORRECT_GREEN
                  : ringFlash > 0.15
                  ? GOLD_YELLOW
                  : '#FFFFFF'
              }
              strokeWidth={14 + ringFlash * 4}
              strokeDasharray={`${dashLen} ${gapLen}`}
              strokeLinecap="round"
              transform={`rotate(${ringRotDeg})`}
            />

            {/* Crisp flat bounce ripples */}
            {activeRipples.map((b, i) => {
              const age = (localFrame - b.frame) / 16;
              const r = 16 + age * 64;
              const op = (1 - age) * 0.75;
              return (
                <circle
                  key={`${b.frame}-${i}`}
                  cx={b.x}
                  cy={b.y}
                  r={r}
                  fill="none"
                  stroke="#FFFFFF"
                  strokeWidth={4}
                  opacity={op}
                />
              );
            })}

            {/* Escape particle burst */}
            {isReveal &&
              round.particles.map((p, idx) => {
                const dt = (localFrame - p.frame) / fps;
                if (dt < 0 || dt > 1.8) return null;
                const px = p.x + p.vx * dt;
                const py = p.y + p.vy * dt + 0.5 * 420 * dt * dt;
                const op = Math.max(0, 1 - dt / 1.5);
                return (
                  <circle
                    key={idx}
                    cx={px}
                    cy={py}
                    r={p.size * (0.4 + 0.6 * op)}
                    fill={pickFlatColor(p.color)}
                    opacity={op}
                  />
                );
              })}

            {/* Clean flat trail */}
            {trail.map((tf, i) => {
              const frac = (i + 1) / trail.length;
              return (
                <circle
                  key={i}
                  cx={tf.x}
                  cy={tf.y}
                  r={tf.r * (0.3 + 0.7 * frac)}
                  fill={pickFlatColor(tf.color)}
                  opacity={frac * 0.35}
                />
              );
            })}

            {/* Solid primary ball with crisp dark outline */}
            <circle
              cx={curBall.x}
              cy={curBall.y}
              r={curBall.r}
              fill={curBallColor}
              stroke="#111111"
              strokeWidth={4}
            />
          </svg>

          {/* Center label inside arena */}
          <div
            style={{
              position: 'absolute',
              fontSize: isReveal ? 48 : 30,
              fontWeight: 900,
              letterSpacing: 2,
              color: isReveal ? GOLD_YELLOW : 'rgba(255,255,255,0.45)',
              textShadow: isReveal ? '0 4px 0 #111111' : 'none',
              pointerEvents: 'none',
            }}
          >
            {isReveal
              ? 'ESCAPED!'
              : `BOUNCES ${round.bounces.filter((b) => b.frame <= localFrame).length}`}
          </div>
        </div>

        {/* Bottom CTA pill */}
        <div
          style={{
            padding: '10px 30px',
            borderRadius: 999,
            backgroundColor: DARK_BLUE,
            border: '3px solid #FFFFFF',
            fontSize: 28,
            fontWeight: 900,
            color: '#FFFFFF',
            letterSpacing: 1,
          }}
        >
          {round.id === 3 && isReveal
            ? 'COMMENT YOUR SCORE: 0/3 → 3/3'
            : 'COMMENT YOUR ANSWER BEFORE 0s!'}
        </div>
      </div>
    </AbsoluteFill>
  );
};
