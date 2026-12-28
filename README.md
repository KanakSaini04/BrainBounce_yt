# BrainBounce_yt (`@BrainBounce_yt`)

**100% free · 100% offline · 0 paid APIs · Up to 3 YouTube Shorts/day**

Automated local YouTube Shorts factory built with **Remotion**, **Kokoro-82M** offline US voiceover, procedural marimba/SFX audio, and a **YouTube Data API v3** uploader.

---

## Active Formats (`1080×1920`, 9:16, 30 fps, 30s)

| Format | Composition ID | Output | Visual Style |
|---|---|---|---|
| **Quiz Short** | `QuizOnlyShort` | `quiz_short.mp4` | Flat Quiz Blitz blue (`#0057E7`), red header (`#E60023`), white cards, yellow accents, green reveal |
| **Physics Short** | `PhysicsOnlyShort` | `physics_short.mp4` | Pure solid black (`#000000`), crisp white rotating ring, growing ball, bounce lines, marimba chimes |
| **Combined Short** | `QuizPhysicsShort` | `quiz_physics_short.mp4` | Quiz Blitz cards on top + bouncing ball physics arena below |

---

## Quick Start

From `C:\Users\kanak\Music\BrainBounce_yt`:

```powershell
# 1. Build both separate Shorts + upload metadata (.txt)
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both

# Build only one format:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only quiz
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only physics

# 2. Upload a Short to BrainBounce_yt (default: private)
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\quiz_short.mp4 `
  --privacy private
```

---

## Documentation Index

| Document | Contents |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Vision, target audience, formats, success metrics, non-goals, roadmap |
| [docs/SRS.md](docs/SRS.md) | Functional & non-functional requirements, I/O specs, error handling |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline diagram, module responsibilities, audio & physics engine design |
| [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) | Locked colors, typography, layout safe zones, anti-AI-slop rules |
| [docs/OPERATIONS_RUNBOOK.md](docs/OPERATIONS_RUNBOOK.md) | Daily 3-Shorts build/upload routine, OAuth security, known gotchas |
| [docs/CONTENT_PLAYBOOK.md](docs/CONTENT_PLAYBOOK.md) | Hook rules, question-bank schema, metadata format, weekly rotation |
| [docs/LICENSES.md](docs/LICENSES.md) | Verified licenses for Remotion, Kokoro-82M, FFmpeg, procedural audio |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Milestone and release history |

---

## Repository Layout

```text
BrainBounce_yt/
├── 1_Voice_Engine/models/       # Local Kokoro-82M FP16 ONNX + voices (gitignored)
├── library/music/               # Local ambient bed (.wav)
├── motion_engine/
│   ├── build_daily_batch.py     # Offline generator for QuizOnlyShort & PhysicsOnlyShort
│   ├── generate_quiz_physics.py # Offline generator for combined QuizPhysicsShort
│   ├── upload_youtube.py        # YouTube Data API v3 uploader
│   ├── package.json             # Remotion scripts & deps
│   ├── src/
│   │   ├── Root.tsx             # Registers active compositions
│   │   ├── QuizOnlyShort.tsx
│   │   ├── PhysicsOnlyShort.tsx
│   │   ├── QuizPhysicsShort.tsx
│   │   └── *Data.json           # Precomputed simulation & quiz data
│   └── out/                     # Daily rendered MP4s, .txt metadata, used_log.json (gitignored)
├── secrets/                     # youtube_client_secret.json & token.json (gitignored)
├── docs/                        # PRD, SRS, Architecture, Design System, Runbook, Playbook
├── requirements.txt
└── README.md
```

> **Security:** Never commit or share `.env`, `secrets/youtube_client_secret.json`, or `secrets/token.json`.
