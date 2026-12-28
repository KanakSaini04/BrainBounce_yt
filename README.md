# BrainBounce_yt — Offline YouTube Shorts Pipeline

**100% free · 100% offline · 0 APIs · Unlimited local renders**

Builds vertical `1080×1920` (9:16, 30 fps, 30s) YouTube Shorts with local **Remotion** rendering, **Kokoro-82M** offline US voiceover, procedural marimba/pop/tick/ding audio, and ready-to-upload `.txt` metadata (title, description, tags, pinned comment).

## Active Formats

1. **`QuizOnlyShort`** (`quiz_short.mp4`) — Quiz Blitz style flat solid blue/red/white/yellow 3-round quiz (Easy → Medium → Hard) with offline voiceover.
2. **`PhysicsOnlyShort`** (`physics_short.mp4`) — Pure black RoBounce/ViralBalls style growing bouncing ball with geometric bounce lines, ascending pentatonic marimba notes, and escape burst.
3. **`QuizPhysicsShort`** (`combined_short` / `out\quiz_physics_short.mp4`) — Both combined in one Short (Quiz Blitz cards on top, bouncing ball arena below).

## Quick Run

From `C:\Users\kanak\Music\BrainBounce_yt`:

```powershell
# Build BOTH separate Shorts (saves to motion_engine\out\YYYY-MM-DD\)
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both

# Build only Quiz Short
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only quiz

# Build only Physics Short
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only physics
```

Each output folder contains:
- `quiz_short.mp4` + `quiz_short.txt`
- `physics_short.mp4` + `physics_short.txt`

Used questions and physics seeds are logged in `motion_engine\out\used_log.json` so daily videos do not repeat.

## Folder Map

```text
BrainBounce_yt/
├── 1_Voice_Engine/models/      # Local Kokoro-82M FP16 ONNX model + voices
├── library/music/              # Local ambient background pad (.wav)
├── motion_engine/
│   ├── build_daily_batch.py    # Daily offline builder (Quiz + Physics + metadata)
│   ├── generate_quiz_physics.py# Combined Quiz + Physics generator
│   ├── src/
│   │   ├── Root.tsx            # Registers the 3 active compositions
│   │   ├── QuizOnlyShort.tsx   # Flat Quiz Blitz Short
│   │   ├── PhysicsOnlyShort.tsx# Pure black bouncing ball Short
│   │   ├── QuizPhysicsShort.tsx# Combined Quiz + Physics Short
│   │   └── *Data.json          # Precomputed frames, bounces, questions
│   └── out/
│       ├── YYYY-MM-DD/         # Daily rendered MP4s + upload metadata (.txt)
│       ├── quiz_physics_short.mp4
│       └── used_log.json       # Tracks used questions & physics seeds
├── docs/
│   └── SYSTEM_DOC.md           # Full architecture, rules & daily workflow
├── .venv/                      # Python 3.12 environment
└── README.md
```

## Full Documentation

See [`docs/SYSTEM_DOC.md`](docs/SYSTEM_DOC.md) for licenses, daily 3-video upload workflow, adding new questions, and troubleshooting.
