import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import whoData from './whoHasMoreData.json';

interface WhoRound {
  id: number;
  category: string;
  question: string;
  leftName: string;
  leftValue: string;
  rightName: string;
  rightValue: string;
  winner: 'left' | 'right';
  startFrame: number;
  countdownFrames: number;
  revealFrames: number;
}

const ROUNDS = (whoData as {rounds: WhoRound[]}).rounds;

const BG_BLUE = '#0057E7';
const SHADOW_BLUE = '#00267A';
const HEADER_RED = '#E60023';
const GOLD_YELLOW = '#FFE600';
const CORRECT_GREEN = '#00C853';

export const WhoHasMoreShort: React.FC = () => {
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

  const leftWin = isReveal && round.winner === 'left';
  const rightWin = isReveal && round.winner === 'right';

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
          padding: '68px 40px 46px 40px',
          textAlign: 'center',
          borderBottom: `10px solid ${SHADOW_BLUE}`,
        }}
      >
        <div
          style={{
            display: 'inline-block',
            backgroundColor: GOLD_YELLOW,
            color: '#111111',
            fontSize: 30,
            fontWeight: 900,
            padding: '10px 28px',
            borderRadius: 14,
            border: '5px solid #111111',
            marginBottom: 18,
          }}
        >
          ROUND {round.id} · {round.category}
        </div>
        <div style={{fontSize: 54, fontWeight: 900, lineHeight: 1.15}}>
          {round.question}
        </div>
      </div>

      {/* A vs B Cards */}
      <div
        style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '32px 54px',
          gap: 36,
          transform: `scale(${0.92 + 0.08 * pop})`,
        }}
      >
        {/* Left Option */}
        <div
          style={{
            width: '100%',
            backgroundColor: leftWin ? CORRECT_GREEN : '#FFFFFF',
            color: leftWin ? '#FFFFFF' : '#111111',
            border: '9px solid #111111',
            borderRadius: 34,
            boxShadow: `0 16px 0 ${SHADOW_BLUE}`,
            padding: '54px 40px',
            textAlign: 'center',
          }}
        >
          <div style={{fontSize: 64, fontWeight: 900}}>{round.leftName}</div>
          {isReveal && (
            <div
              style={{
                marginTop: 18,
                fontSize: 52,
                fontWeight: 900,
                color: leftWin ? GOLD_YELLOW : '#6B7280',
              }}
            >
              {round.leftValue}
            </div>
          )}
        </div>

        {/* VS Badge */}
        <div
          style={{
            backgroundColor: GOLD_YELLOW,
            color: '#111111',
            fontSize: 44,
            fontWeight: 900,
            padding: '14px 36px',
            borderRadius: 999,
            border: '7px solid #111111',
          }}
        >
          VS
        </div>

        {/* Right Option */}
        <div
          style={{
            width: '100%',
            backgroundColor: rightWin ? CORRECT_GREEN : '#FFFFFF',
            color: rightWin ? '#FFFFFF' : '#111111',
            border: '9px solid #111111',
            borderRadius: 34,
            boxShadow: `0 16px 0 ${SHADOW_BLUE}`,
            padding: '54px 40px',
            textAlign: 'center',
          }}
        >
          <div style={{fontSize: 64, fontWeight: 900}}>{round.rightName}</div>
          {isReveal && (
            <div
              style={{
                marginTop: 18,
                fontSize: 52,
                fontWeight: 900,
                color: rightWin ? GOLD_YELLOW : '#6B7280',
              }}
            >
              {round.rightValue}
            </div>
          )}
        </div>

        {/* Countdown bar */}
        <div style={{width: '100%', marginTop: 22, textAlign: 'center'}}>
          {!isReveal ? (
            <>
              <div
                style={{
                  fontSize: 62,
                  fontWeight: 900,
                  color: GOLD_YELLOW,
                  marginBottom: 14,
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
            <div style={{fontSize: 48, fontWeight: 900, color: GOLD_YELLOW}}>
              {round.winner === 'left' ? round.leftName : round.rightName} WINS!
            </div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};
