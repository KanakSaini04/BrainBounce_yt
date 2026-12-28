import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import quizData from './quizOnlyData.json';

interface QuizRound {
  id: number;
  level: string;
  question: string;
  options: string[];
  correctIndex: number;
  explanation: string;
  startFrame: number;
  countdownFrames: number;
  revealFrames: number;
}

const ROUNDS = quizData.rounds as QuizRound[];
const LABELS = ['A', 'B', 'C', 'D'];

// Real Quiz Blitz flat solid TV game-show palette — zero gradients, zero neon glow
const BG_BLUE = '#0057E7';
const DARK_BLUE = '#0038A8';
const SHADOW_BLUE = '#00267A';
const HEADER_RED = '#E60023';
const GOLD_YELLOW = '#FFE600';
const CORRECT_GREEN = '#00C853';

const LEVEL_STYLE: Record<number, {bg: string; text: string}> = {
  1: {bg: '#00C853', text: '#FFFFFF'},
  2: {bg: '#FFE600', text: '#111111'},
  3: {bg: '#E60023', text: '#FFFFFF'},
};

const OPTION_BADGE_COLORS = ['#E60023', '#0057E7', '#FF8C00', '#00A859'];

export const QuizOnlyShort: React.FC = () => {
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
          height: 14,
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
  const scale = spring({
    frame,
    fps,
    config: {damping: 12, stiffness: 150},
  });
  const subOpacity = interpolate(frame, [10, 22], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 0 180px 0',
      }}
    >
      <div
        style={{
          width: '100%',
          backgroundColor: HEADER_RED,
          padding: '84px 40px 54px 40px',
          textAlign: 'center',
          borderBottom: `12px solid ${SHADOW_BLUE}`,
        }}
      >
        <div
          style={{
            fontSize: 78,
            fontWeight: 900,
            letterSpacing: 2,
            color: '#FFFFFF',
            textShadow: '0 6px 0 #111111',
            transform: `scale(${scale})`,
          }}
        >
          QUICK <span style={{color: GOLD_YELLOW}}>QUIZ</span>
        </div>
      </div>

      <div
        style={{
          width: '86%',
          backgroundColor: '#FFFFFF',
          borderRadius: 36,
          border: '8px solid #111111',
          boxShadow: `0 16px 0 ${SHADOW_BLUE}`,
          padding: '74px 44px',
          textAlign: 'center',
          transform: `scale(${scale})`,
        }}
      >
        <div
          style={{
            fontSize: 128,
            fontWeight: 900,
            lineHeight: 1.04,
            color: '#111111',
          }}
        >
          3 LEVELS
          <br />
          <span style={{color: HEADER_RED}}>100% BRAIN</span>
        </div>
        <div
          style={{
            marginTop: 40,
            fontSize: 44,
            fontWeight: 900,
            color: BG_BLUE,
            opacity: subOpacity,
          }}
        >
          ONLY 1 IN 10 GETS #3 RIGHT!
        </div>
      </div>

      <div
        style={{
          display: 'flex',
          gap: 24,
          opacity: subOpacity,
        }}
      >
        {['EASY', 'MEDIUM', 'HARD'].map((label, idx) => {
          const st = LEVEL_STYLE[idx + 1];
          return (
            <div
              key={label}
              style={{
                padding: '18px 34px',
                borderRadius: 18,
                backgroundColor: st.bg,
                color: st.text,
                fontSize: 34,
                fontWeight: 900,
                border: '5px solid #111111',
                boxShadow: `0 8px 0 ${SHADOW_BLUE}`,
              }}
            >
              {label}
            </div>
          );
        })}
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

  const lvl = LEVEL_STYLE[round.id] ?? {bg: GOLD_YELLOW, text: '#111111'};

  const cardSpring = spring({
    frame: localFrame,
    fps,
    config: {damping: 14, stiffness: 140},
  });
  const cardScale = interpolate(cardSpring, [0, 1], [0.92, 1]);

  const barColor = isReveal
    ? CORRECT_GREEN
    : timeLeftFrac > 0.5
    ? GOLD_YELLOW
    : timeLeftFrac > 0.25
    ? '#FF8C00'
    : HEADER_RED;

  const urgencyPulse =
    !isReveal && secsLeft <= 2 ? 1 + 0.04 * Math.sin(localFrame * 0.9) : 1;

  const isMultiLine = round.question.includes('\n');

  return (
    <AbsoluteFill
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        padding: '0 0 120px 0',
        justifyContent: 'space-between',
      }}
    >
      {/* Solid red game-show header */}
      <div
        style={{
          width: '100%',
          backgroundColor: HEADER_RED,
          padding: '54px 52px 34px 52px',
          borderBottom: `10px solid ${SHADOW_BLUE}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div
          style={{
            padding: '12px 30px',
            borderRadius: 14,
            backgroundColor: lvl.bg,
            color: lvl.text,
            fontSize: 36,
            fontWeight: 900,
            letterSpacing: 2,
            border: '5px solid #111111',
          }}
        >
          {round.level}
        </div>

        <div
          style={{
            fontSize: 46,
            fontWeight: 900,
            color: '#FFFFFF',
            textShadow: '0 5px 0 #111111',
          }}
        >
          QUESTION <span style={{color: GOLD_YELLOW}}>{round.id}/{ROUNDS.length}</span>
        </div>
      </div>

      {/* Center quiz body — big and spacious with no physics clutter */}
      <div
        style={{
          width: '100%',
          padding: '0 54px',
          display: 'flex',
          flexDirection: 'column',
          gap: 36,
          transform: `scale(${cardScale})`,
        }}
      >
        {/* Question Card */}
        <div
          style={{
            width: '100%',
            padding: isMultiLine ? '64px 44px' : '90px 44px',
            borderRadius: 34,
            backgroundColor: '#FFFFFF',
            border: `8px solid ${isReveal ? CORRECT_GREEN : '#111111'}`,
            boxShadow: `0 14px 0 ${SHADOW_BLUE}`,
            textAlign: 'center',
            minHeight: 330,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              fontSize: isMultiLine ? 66 : 104,
              fontWeight: 900,
              lineHeight: 1.2,
              letterSpacing: -1,
              whiteSpace: 'pre-line',
              color: '#111111',
            }}
          >
            {round.question}
          </div>
        </div>

        {/* Stacked vertical A/B/C/D options (super easy to read on phones!) */}
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 24,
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
                    config: {damping: 11, stiffness: 180},
                  })
                : 0;
            const scale = isReveal
              ? isCorrect
                ? 1 + 0.05 * revealPop
                : 0.96
              : interpolate(optSpring, [0, 1], [0.92, 1]);

            const bg = isReveal && isCorrect ? CORRECT_GREEN : '#FFFFFF';
            const textColor = isReveal && isCorrect ? '#FFFFFF' : '#111111';
            const badgeBg =
              isReveal && isCorrect ? '#FFFFFF' : OPTION_BADGE_COLORS[idx];
            const badgeColor =
              isReveal && isCorrect ? CORRECT_GREEN : '#FFFFFF';
            const opacity = isReveal && !isCorrect ? 0.42 : 1;

            return (
              <div
                key={idx}
                style={{
                  padding: '28px 34px',
                  borderRadius: 26,
                  backgroundColor: bg,
                  border: '6px solid #111111',
                  boxShadow: `0 10px 0 ${SHADOW_BLUE}`,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 28,
                  transform: `scale(${scale})`,
                  opacity,
                }}
              >
                <div
                  style={{
                    width: 78,
                    height: 78,
                    borderRadius: 18,
                    backgroundColor: badgeBg,
                    color: badgeColor,
                    border: '4px solid #111111',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 42,
                    fontWeight: 900,
                    flexShrink: 0,
                  }}
                >
                  {isReveal && isCorrect ? '✓' : LABELS[idx]}
                </div>
                <div
                  style={{
                    fontSize: 60,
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

        {/* Countdown Bar OR Explanation Card */}
        <div
          style={{
            height: 100,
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
                gap: 24,
                transform: `scale(${urgencyPulse})`,
              }}
            >
              <div
                style={{
                  flex: 1,
                  height: 36,
                  borderRadius: 999,
                  backgroundColor: DARK_BLUE,
                  border: '5px solid #111111',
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
                  width: 102,
                  textAlign: 'center',
                  fontSize: 48,
                  fontWeight: 900,
                  color: '#111111',
                  backgroundColor: GOLD_YELLOW,
                  border: '5px solid #111111',
                  borderRadius: 18,
                  padding: '8px 0',
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {secsLeft}s
              </div>
            </div>
          ) : (
            <div
              style={{
                padding: '20px 40px',
                borderRadius: 22,
                backgroundColor: CORRECT_GREEN,
                border: '6px solid #111111',
                boxShadow: `0 8px 0 ${SHADOW_BLUE}`,
                color: '#FFFFFF',
                fontSize: 38,
                fontWeight: 900,
                textAlign: 'center',
              }}
            >
              {round.explanation}
            </div>
          )}
        </div>
      </div>

      {/* Bottom CTA */}
      <div
        style={{
          padding: '14px 36px',
          borderRadius: 999,
          backgroundColor: DARK_BLUE,
          border: '4px solid #FFFFFF',
          fontSize: 32,
          fontWeight: 900,
          color: '#FFFFFF',
          letterSpacing: 1,
        }}
      >
        {round.id === 3 && isReveal
          ? 'COMMENT YOUR SCORE: 0/3 → 3/3'
          : 'COMMENT YOUR ANSWER BELOW!'}
      </div>
    </AbsoluteFill>
  );
};
