import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
  Sequence,
} from 'remotion';

const BG = '#070B14';
const PANEL = 'rgba(15, 23, 42, 0.88)';
const BORDER = 'rgba(56, 189, 248, 0.25)';
const CYAN = '#38BDF8';
const BLUE = '#0284C7';
const AMBER = '#F59E0B';
const EMERALD = '#10B981';
const TEXT = '#F8FAFC';
const MUTED = '#94A3B8';

const AnimatedGridBg: React.FC<{progress: number}> = ({progress}) => {
  const frame = useCurrentFrame();
  const shiftX = (frame * 0.45) % 64;
  const shiftY = (frame * 0.3) % 64;
  const glowScale = 1 + Math.sin(frame * 0.04) * 0.08;

  return (
    <AbsoluteFill style={{backgroundColor: BG, overflow: 'hidden'}}>
      {/* Subtle moving dot/grid field */}
      <div
        style={{
          position: 'absolute',
          inset: -64,
          backgroundImage:
            'linear-gradient(rgba(56,189,248,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(56,189,248,0.06) 1px, transparent 1px)',
          backgroundSize: '64px 64px',
          transform: `translate(${shiftX}px, ${shiftY}px)`,
        }}
      />
      {/* Breathing ambient cyan glow */}
      <div
        style={{
          position: 'absolute',
          width: 700,
          height: 700,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(56,189,248,0.16) 0%, rgba(7,11,20,0) 70%)',
          top: -220,
          right: -140,
          transform: `scale(${glowScale})`,
        }}
      />
      {/* Breathing ambient amber glow */}
      <div
        style={{
          position: 'absolute',
          width: 560,
          height: 560,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(245,158,11,0.10) 0%, rgba(7,11,20,0) 70%)',
          bottom: -240,
          left: -120,
          transform: `scale(${2 - glowScale})`,
        }}
      />
      {/* Top live progress bar */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 5,
          backgroundColor: 'rgba(30,41,59,0.8)',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${Math.min(100, Math.max(0, progress * 100))}%`,
            background: `linear-gradient(90deg, ${CYAN}, ${AMBER})`,
            boxShadow: `0 0 14px ${CYAN}`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

/* ---------- SCENE 1: 0s - 5s (Hook + Live $1.8T Counter) ---------- */
const SceneHookCounter: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const tagEnter = spring({frame, fps, config: {damping: 14, stiffness: 120}});
  const titleEnter = spring({frame: frame - 8, fps, config: {damping: 15, stiffness: 110}});
  const numEnter = spring({frame: frame - 18, fps, config: {damping: 16, stiffness: 80}});
  const subEnter = spring({frame: frame - 36, fps, config: {damping: 14, stiffness: 100}});

  const counterVal = interpolate(frame, [20, 95], [0, 1.8], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const fadeOut = interpolate(frame, [132, 149], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: 'Segoe UI, Inter, Arial, sans-serif',
        opacity: fadeOut,
        padding: 72,
      }}
    >
      {/* Badge */}
      <div
        style={{
          transform: `translateY(${(1 - tagEnter) * -20}px)`,
          opacity: tagEnter,
          backgroundColor: 'rgba(245,158,11,0.14)',
          border: `1px solid ${AMBER}`,
          color: AMBER,
          padding: '8px 20px',
          borderRadius: 999,
          fontSize: 18,
          fontWeight: 700,
          letterSpacing: 2.2,
          marginBottom: 24,
        }}
      >
        US / UK AI & MARKETS
      </div>

      {/* Headline */}
      <div
        style={{
          transform: `translateY(${(1 - titleEnter) * 28}px)`,
          opacity: titleEnter,
          color: TEXT,
          fontSize: 54,
          fontWeight: 800,
          textAlign: 'center',
          letterSpacing: -1,
          marginBottom: 18,
        }}
      >
        The 2027 AI Investment Surge
      </div>

      {/* Big live ticking counter */}
      <div
        style={{
          transform: `scale(${0.86 + numEnter * 0.14})`,
          opacity: numEnter,
          fontSize: 162,
          fontWeight: 900,
          letterSpacing: -4,
          background: `linear-gradient(135deg, ${CYAN} 0%, #E0F2FE 55%, ${AMBER} 100%)`,
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          lineHeight: 1.05,
        }}
      >
        ${counterVal.toFixed(1)}T
      </div>

      {/* Subline */}
      <div
        style={{
          transform: `translateY(${(1 - subEnter) * 20}px)`,
          opacity: subEnter,
          color: MUTED,
          fontSize: 28,
          fontWeight: 500,
          marginTop: 18,
        }}
      >
        Projected global AI capital spending in 2027
      </div>
    </AbsoluteFill>
  );
};

/* ---------- SCENE 2: 5s - 10s (Animated Bar Comparison) ---------- */
const SceneBarChart: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const headerEnter = spring({frame, fps, config: {damping: 14, stiffness: 120}});
  const bar1Prog = spring({frame: frame - 16, fps, config: {damping: 16, stiffness: 65}});
  const bar2Prog = spring({frame: frame - 32, fps, config: {damping: 16, stiffness: 65}});
  const badgeEnter = spring({frame: frame - 68, fps, config: {damping: 11, stiffness: 150}});

  const fadeOut = interpolate(frame, [132, 149], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const bar1Height = bar1Prog * 210; // $1.1T
  const bar2Height = bar2Prog * 340; // $1.8T
  const val1 = (bar1Prog * 1.1).toFixed(1);
  const val2 = (bar2Prog * 1.8).toFixed(1);

  return (
    <AbsoluteFill
      style={{
        fontFamily: 'Segoe UI, Inter, Arial, sans-serif',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '60px 90px',
        opacity: fadeOut,
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: 1060,
          backgroundColor: PANEL,
          border: `1px solid ${BORDER}`,
          borderRadius: 24,
          padding: '40px 56px 46px',
          boxShadow: '0 24px 70px rgba(0,0,0,0.48)',
          position: 'relative',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            transform: `translateY(${(1 - headerEnter) * -18}px)`,
            opacity: headerEnter,
            marginBottom: 24,
          }}
        >
          <div>
            <div style={{color: CYAN, fontSize: 16, fontWeight: 700, letterSpacing: 2}}>
              GLOBAL AI SPENDING
            </div>
            <div style={{color: TEXT, fontSize: 38, fontWeight: 800, marginTop: 4}}>
              2026 vs 2027 Jump
            </div>
          </div>

          <div
            style={{
              transform: `scale(${badgeEnter})`,
              opacity: badgeEnter,
              backgroundColor: 'rgba(16,185,129,0.16)',
              border: `1px solid ${EMERALD}`,
              color: EMERALD,
              padding: '10px 22px',
              borderRadius: 14,
              fontSize: 28,
              fontWeight: 800,
            }}
          >
            +63.6% YoY
          </div>
        </div>

        {/* Bars container */}
        <div
          style={{
            height: 390,
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'space-around',
            borderBottom: '2px solid rgba(148,163,184,0.3)',
            paddingBottom: 18,
            paddingTop: 40,
          }}
        >
          {/* Bar 1 */}
          <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', width: 240}}>
            <div style={{color: TEXT, fontSize: 38, fontWeight: 800, marginBottom: 12}}>
              ${val1}T
            </div>
            <div
              style={{
                width: 160,
                height: Math.max(4, bar1Height),
                borderRadius: '14px 14px 4px 4px',
                background: `linear-gradient(180deg, ${BLUE}, #0369A1)`,
                boxShadow: '0 0 24px rgba(2,132,199,0.35)',
              }}
            />
            <div style={{color: MUTED, fontSize: 24, fontWeight: 700, marginTop: 14}}>2026</div>
          </div>

          {/* Bar 2 */}
          <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', width: 240}}>
            <div style={{color: CYAN, fontSize: 44, fontWeight: 900, marginBottom: 12}}>
              ${val2}T
            </div>
            <div
              style={{
                width: 160,
                height: Math.max(4, bar2Height),
                borderRadius: '14px 14px 4px 4px',
                background: `linear-gradient(180deg, ${CYAN}, ${BLUE})`,
                boxShadow: '0 0 36px rgba(56,189,248,0.45)',
              }}
            />
            <div style={{color: TEXT, fontSize: 24, fontWeight: 800, marginTop: 14}}>2027</div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- SCENE 3: 10s - 15s (Dual Split Animated Cards) ---------- */
const SceneDualSplit: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const headerEnter = spring({frame, fps, config: {damping: 14, stiffness: 120}});
  const leftEnter = spring({frame: frame - 10, fps, config: {damping: 14, stiffness: 100}});
  const rightEnter = spring({frame: frame - 22, fps, config: {damping: 14, stiffness: 100}});
  const barUs = spring({frame: frame - 32, fps, config: {damping: 15, stiffness: 70}});
  const barUk = spring({frame: frame - 42, fps, config: {damping: 15, stiffness: 70}});

  const usVal = Math.round(barUs * 14);
  const ukVal = Math.round(barUk * 20);

  return (
    <AbsoluteFill
      style={{
        fontFamily: 'Segoe UI, Inter, Arial, sans-serif',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '60px 80px',
      }}
    >
      <div
        style={{
          color: TEXT,
          fontSize: 44,
          fontWeight: 800,
          marginBottom: 40,
          opacity: headerEnter,
          transform: `translateY(${(1 - headerEnter) * -18}px)`,
        }}
      >
        Real Economy Impact Since 2022
      </div>

      <div style={{display: 'flex', gap: 36, width: '100%', maxWidth: 1060}}>
        {/* US Card */}
        <div
          style={{
            flex: 1,
            backgroundColor: PANEL,
            border: `1px solid ${BORDER}`,
            borderRadius: 24,
            padding: '42px 38px',
            opacity: leftEnter,
            transform: `translateX(${(1 - leftEnter) * -60}px)`,
            boxShadow: '0 22px 60px rgba(0,0,0,0.45)',
          }}
        >
          <div style={{color: CYAN, fontSize: 18, fontWeight: 700, letterSpacing: 2}}>
            UNITED STATES
          </div>
          <div style={{color: TEXT, fontSize: 28, fontWeight: 700, marginTop: 10}}>
            AI-Adopting Productivity
          </div>
          <div style={{color: CYAN, fontSize: 96, fontWeight: 900, margin: '18px 0 22px'}}>
            +{usVal}%
          </div>
          <div
            style={{
              height: 16,
              borderRadius: 999,
              backgroundColor: 'rgba(148,163,184,0.18)',
              overflow: 'hidden',
            }}
          >
            <div
              style={{
                width: `${barUs * 68}%`,
                height: '100%',
                borderRadius: 999,
                background: `linear-gradient(90deg, ${BLUE}, ${CYAN})`,
              }}
            />
          </div>
        </div>

        {/* UK Card */}
        <div
          style={{
            flex: 1,
            backgroundColor: PANEL,
            border: '1px solid rgba(245,158,11,0.35)',
            borderRadius: 24,
            padding: '42px 38px',
            opacity: rightEnter,
            transform: `translateX(${(1 - rightEnter) * 60}px)`,
            boxShadow: '0 22px 60px rgba(0,0,0,0.45)',
          }}
        >
          <div style={{color: AMBER, fontSize: 18, fontWeight: 700, letterSpacing: 2}}>
            UNITED KINGDOM
          </div>
          <div style={{color: TEXT, fontSize: 28, fontWeight: 700, marginTop: 10}}>
            Digital & AI Sector Output
          </div>
          <div style={{color: AMBER, fontSize: 96, fontWeight: 900, margin: '18px 0 22px'}}>
            +{ukVal}%
          </div>
          <div
            style={{
              height: 16,
              borderRadius: 999,
              backgroundColor: 'rgba(148,163,184,0.18)',
              overflow: 'hidden',
            }}
          >
            <div
              style={{
                width: `${barUk * 92}%`,
                height: '100%',
                borderRadius: 999,
                background: `linear-gradient(90deg, #D97706, ${AMBER})`,
              }}
            />
          </div>
        </div>
      </div>

      {/* Subtle footer pill */}
      <div
        style={{
          marginTop: 40,
          color: MUTED,
          fontSize: 20,
          fontWeight: 500,
          opacity: interpolate(frame, [45, 70], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          }),
        }}
      >
        Rendered locally at 30fps with Remotion • Zero GPU VRAM required
      </div>
    </AbsoluteFill>
  );
};

export const DemoVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();

  return (
    <AbsoluteFill>
      <AnimatedGridBg progress={frame / durationInFrames} />
      <Sequence from={0} durationInFrames={150}>
        <SceneHookCounter />
      </Sequence>
      <Sequence from={150} durationInFrames={150}>
        <SceneBarChart />
      </Sequence>
      <Sequence from={300} durationInFrames={150}>
        <SceneDualSplit />
      </Sequence>
    </AbsoluteFill>
  );
};
