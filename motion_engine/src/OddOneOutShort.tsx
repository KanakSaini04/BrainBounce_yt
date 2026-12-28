import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import oddData from './oddOneOutData.json';

interface OddRound {
  id: number;
  level: string;
  prompt: string;
  rows: number;
  cols: number;
  common: string;
  odd: string;
  oddIndex: number;
  startFrame: number;
  countdownFrames: number;
  revealFrames: number;
}

const ROUNDS = (oddData as {rounds: OddRound[]}).rounds;

const BG_BLUE = '#0057E7';
const SHADOW_BLUE = '#00267A';
const HEADER_RED = '#E60023';
const GOLD_YELLOW = '#FFE600';
const CORRECT_GREEN = '#00C853';

export const OddOneOutShort: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const round =
    ROUNDS.find(
      (r) =>
        frame >= r.startFrame &&
        frame < r.startFrame + r.countdownFrames + r.revealFrames
    ) ?? ROUNDS[ROUNDS.length - 1];

  if (!round) {
    return <AbsoluteFill style={{backgroundColor: BG_BLUE}} />;
  }

  const localFrame = Math.max(0, frame - round.startFrame);
  const isReveal = localFrame >= round.countdownFrames;
  const cdProgress = Math.min(1, localFrame / Math.max(1, round.countdownFrames));
  const secLeft = Math.max(
    0,
    Math.ceil((round.countdownFrames - localFrame) / fps)
  );
  const pop = spring({frame: localFrame, fps, config: {damping: 14, stiffness: 180}});

  const totalCells = round.rows * round.cols;
  const cellFontSize = round.cols >= 7 ? 56 : round.cols >= 6 ? 68 : 82;
  const cellHeight = round.rows >= 7 ? 104 : round.rows >= 6 ? 120 : 142;

  const badgeBg =
    round.level === 'EASY'
      ? CORRECT_GREEN
      : round.level === 'MEDIUM'
      ? GOLD_YELLOW
      : HEADER_RED;
  const badgeText = round.level === 'MEDIUM' ? '#111111' : '#FFFFFF';

  return (
    <AbsoluteFill
      style={{
        backgroundColor: BG_BLUE,
        fontFamily: '"Arial Black", Arial, Helvetica, sans-serif',
        color: '#FFFFFF',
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
          height: 14,
          backgroundColor: SHADOW_BLUE,
          zIndex: 10,
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${progress * 100}%`,
            backgroundColor: GOLD_YELLOW,
          }}
        />
      </div>

      {/* Flat red top header */}
      <div
        style={{
          backgroundColor: HEADER_RED,
          padding: '64px 40px 42px 40px',
          textAlign: 'center',
          borderBottom: `10px solid ${SHADOW_BLUE}`,
        }}
      >
        <div
          style={{
            display: 'inline-block',
            backgroundColor: badgeBg,
            color: badgeText,
            fontSize: 30,
            fontWeight: 900,
            padding: '10px 28px',
            borderRadius: 14,
            border: '5px solid #111111',
            marginBottom: 16,
          }}
        >
          LEVEL {round.id} · {round.level}
        </div>
        <div style={{fontSize: 56, fontWeight: 900, letterSpacing: -1}}>
          {round.prompt}
        </div>
      </div>

      {/* Main grid card */}
      <div
        style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '32px 44px',
        }}
      >
        <div
          style={{
            width: '100%',
            backgroundColor: '#FFFFFF',
            border: '8px solid #111111',
            borderRadius: 32,
            boxShadow: `0 16px 0 ${SHADOW_BLUE}`,
            padding: 28,
            transform: `scale(${0.92 + 0.08 * pop})`,
          }}
        >
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: `repeat(${round.cols}, 1fr)`,
              gap: 12,
            }}
          >
            {Array.from({length: totalCells}).map((_, idx) => {
              const isOdd = idx === round.oddIndex;
              const highlight = isReveal && isOdd;
              return (
                <div
                  key={idx}
                  style={{
                    height: cellHeight,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: cellFontSize,
                    fontWeight: 900,
                    color: highlight ? '#FFFFFF' : '#111111',
                    backgroundColor: highlight ? CORRECT_GREEN : '#F3F4F6',
                    borderRadius: 16,
                    border: highlight
                      ? '7px solid #111111'
                      : '3px solid #D1D5DB',
                    transform: highlight ? 'scale(1.08)' : 'scale(1)',
                  }}
                >
                  {isOdd ? round.odd : round.common}
                </div>
              );
            })}
          </div>
        </div>

        {/* Countdown bar / reveal footer */}
        <div style={{width: '100%', marginTop: 48, textAlign: 'center'}}>
          {!isReveal ? (
            <>
              <div
                style={{
                  fontSize: 64,
                  fontWeight: 900,
                  color: GOLD_YELLOW,
                  marginBottom: 18,
                }}
              >
                {secLeft}s
              </div>
              <div
                style={{
                  width: '100%',
                  height: 36,
                  backgroundColor: SHADOW_BLUE,
                  borderRadius: 18,
                  border: '6px solid #111111',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    height: '100%',
                    width: `${(1 - cdProgress) * 100}%`,
                    backgroundColor: GOLD_YELLOW,
                  }}
                />
              </div>
            </>
          ) : (
            <div
              style={{
                display: 'inline-block',
                backgroundColor: CORRECT_GREEN,
                color: '#FFFFFF',
                fontSize: 52,
                fontWeight: 900,
                padding: '20px 44px',
                borderRadius: 24,
                border: '7px solid #111111',
                boxShadow: `0 10px 0 ${SHADOW_BLUE}`,
              }}
            >
              FOUND: {round.odd} !
            </div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};
