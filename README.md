# BrainBounce_yt (`@BrainBounce_yt`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-24+-339933.svg?logo=node.js&logoColor=white)](https://nodejs.org/)
[![Remotion](https://img.shields.io/badge/Remotion-v4-663399.svg?logo=react&logoColor=white)](https://www.remotion.dev/)
[![YouTube API v3](https://img.shields.io/badge/YouTube_API-v3-FF0000.svg?logo=youtube&logoColor=white)](https://developers.google.com/youtube/v3)

**100% Free · 100% Offline · 0 Paid APIs · Up to 3 YouTube Shorts/Day**

Automated local YouTube Shorts factory built with **Remotion**, **Kokoro-82M** offline US English voiceover, frame-synced procedural audio chimes, sub-stepped 2D physics simulation, and a **YouTube Data API v3** uploader.

---

## Overview

**BrainBounce_yt** is a zero-cost, high-volume automated content engine designed to run locally on a standard PC or laptop. It generates high-retention, anti-"AI-slop" vertical Shorts (`1080×1920`, 30 fps, 30s) combining **fast-paced trivia quizzes** and **satisfying bouncing-ball physics simulations**, and publishes them straight to YouTube.

### Core Highlights

- **$0 Operating Cost:** Zero paid cloud APIs, stock media subscriptions, or text-to-speech credits.
- **100% Offline Generation:** Video rendering (Remotion + headless Chrome), voiceover synthesis (Kokoro ONNX), and audio composition (procedural synthesis) run completely offline.
- **High Retention Designs:** High-contrast visual layouts based on proven viral formats (*Quiz Blitz* and *RoBounce*).
- **Duplicate Prevention:** Tracks every used question UID and physics seed in `motion_engine/out/used_log.json`.
- **Automated Publishing:** Resumable YouTube Data API v3 uploader with automatic metadata formatting (`TITLE`, `DESCRIPTION`, tags, `#Shorts`, privacy status).

---

## Active Formats (`1080×1920`, 9:16, 30 fps, 30.0s)

| Format | Composition ID | Output File | Visual Style & Audio |
|---|---|---|---|
| **Quiz Short** | `QuizOnlyShort` | `quiz_short.mp4` | **Flat Quiz Blitz Style:** `#0057E7` background, `#E60023` header, white cards, yellow accents, instant green reveal. Kokoro `am_michael` TTS + card pops + countdown ticks + victory chord. |
| **Physics Short** | `PhysicsOnlyShort` | `physics_short.mp4` | **Satisfying Ball-in-Circle:** Pure black `#000000` canvas, rotating ring with gap, growing ball, geometric bounce chord lines, 44-particle escape burst. Frame-synced pentatonic marimba chimes. |
| **Combined Short** | `QuizPhysicsShort` | `quiz_physics_short.mp4` | **Dual Arena:** Quiz Blitz question cards on top + bouncing ball physics arena below, synced so the ball escapes right as the answer reveals. |

---

## Quick Start

### 1. Daily Batch Build
Generate daily Shorts (videos + `.txt` metadata files):

```powershell
# Build both Quiz & Physics Shorts:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both

# Or build only one format:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only quiz
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only physics

# Build combined Quiz + Physics Short:
.\.venv\Scripts\python.exe motion_engine\generate_quiz_physics.py
```

### 2. Upload to YouTube
Publish a rendered Short directly to YouTube (`@BrainBounce_yt`):

```powershell
# Upload with default privacy (private):
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\quiz_short.mp4

# Upload as public or scheduled:
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\physics_short.mp4 `
  --privacy public
```

### 3. Utility Tools

```powershell
# Inspect YouTube channel stats, views & recent upload statuses:
.\.venv\Scripts\python.exe motion_engine\check_channel.py --max 20

# View curated viral reference library (styles, benchmarks, cues):
.\.venv\Scripts\python.exe motion_engine\reference.py --format all
```

---

## Prerequisites & Installation

### System Requirements
- **OS:** Windows 11 / Linux / macOS
- **Python:** `3.12+`
- **Node.js:** `v20+` & `npm`
- **FFmpeg:** Installed and added to system `PATH`
- **Browser:** Google Chrome (for Remotion headless rendering)

### Setup Steps

1. **Clone the repository:**
   ```bash
   git clone https://github.com/KanakSaini04/BrainBounce_yt.git
   cd BrainBounce_yt
   ```

2. **Set up Python Virtual Environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Install Node.js Dependencies (Remotion):**
   ```powershell
   cd motion_engine
   npm install
   cd ..
   ```

4. **Configure YouTube OAuth Credentials:**
   - Create a Google Cloud project with the **YouTube Data API v3** enabled.
   - Download the OAuth 2.0 Desktop credentials JSON to `secrets/youtube_client_secret.json`.
   - On first upload or channel check, a browser tab will open to authorize access. `secrets/token.json` will be saved locally.

5. **Local Kokoro Voice Models:**
   - Ensure `1_Voice_Engine/models/kokoro-v1.0.fp16.onnx` and `voices-v1.0.bin` are placed in `1_Voice_Engine/models/`.

---

## Architecture & Technology Stack

```
                                  ┌──────────────────────────┐
                                  │  build_daily_batch.py    │
                                  └────────────┬─────────────┘
                                               │
                       ┌───────────────────────┴───────────────────────┐
                       ▼                                               ▼
          ┌─────────────────────────┐                     ┌─────────────────────────┐
          │  Physics Engine (2D)    │                     │   Question Selection    │
          │  8 substeps / frame     │                     │   Unused UID lookup     │
          └────────────┬────────────┘                     └────────────┬────────────┘
                       │                                               │
                       ▼                                               ▼
          ┌─────────────────────────┐                     ┌─────────────────────────┐
          │  Pentatonic Synth WAV   │                     │  Kokoro-82M TTS + SFX   │
          └────────────┬────────────┘                     └────────────┬────────────┘
                       │                                               │
                       └───────────────────────┬───────────────────────┘
                                               │
                                               ▼
                                  ┌──────────────────────────┐
                                  │   Remotion React Render  │
                                  │    (Headless Chrome)     │
                                  └────────────┬─────────────┘
                                               │
                                               ▼
                                  ┌──────────────────────────┐
                                  │   FFmpeg Audio Muxing    │
                                  │ (H.264 MP4 + AAC 192k)   │
                                  └────────────┬─────────────┘
                                               │
                                               ▼
                                  ┌──────────────────────────┐
                                  │    upload_youtube.py     │
                                  │ (Data API v3 Resumable)  │
                                  └──────────────────────────┘
```

- **Video Engine:** [Remotion v4](https://www.remotion.dev/) (React vertical canvas, composition bundle, frame-exact timing).
- **TTS Engine:** [Kokoro-82M ONNX](https://github.com/hexgrad/kokoro) (FP16 offline US male voiceover `am_michael`).
- **Audio Synthesis:** Python `numpy` + `soundfile` (harmonic sine bounce chimes, UI pops, countdown ticks).
- **Physics Engine:** Python 2D circle boundary simulation (sub-stepped integration, collision detection, particle velocity decay).
- **Uploader:** Python `google-api-python-client` (resumable YouTube video upload, metadata parsing, OAuth token refresh).

---

## Documentation Index

| Document | Description |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Vision, target audience, format definitions, KPIs, roadmap |
| [docs/SRS.md](docs/SRS.md) | Software Requirements Specification, functional/non-functional specs |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Comprehensive architecture diagrams, physics specs, audio math, Remotion contract |
| [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) | Strict color palettes, typography, safe zones, anti-AI-slop design rules |
| [docs/OPERATIONS_RUNBOOK.md](docs/OPERATIONS_RUNBOOK.md) | Daily operational runbook, build/upload workflow, security & OAuth gotchas |
| [docs/CONTENT_PLAYBOOK.md](docs/CONTENT_PLAYBOOK.md) | Hook rules, question bank schema, metadata specs, weekly rotation |
| [docs/LICENSES.md](docs/LICENSES.md) | License compliance checks for Remotion, Kokoro, FFmpeg, and audio beds |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Milestone release notes and version history |

---

## Repository Layout

```text
BrainBounce_yt/
├── 1_Voice_Engine/            # Kokoro-82M offline TTS synthesis engine & models
│   └── models/                # FP16 ONNX model & voices file (gitignored)
├── docs/                      # PRD, SRS, Architecture, Design System, Runbook, Playbook
├── library/                   # Local ambient audio beds and assets
├── motion_engine/             # Remotion motion graphics & batch automation
│   ├── build_daily_batch.py   # Daily batch generator for Quiz & Physics Shorts
│   ├── generate_quiz_physics.py # Generator for combined Quiz+Physics Shorts
│   ├── check_channel.py       # Read-only YouTube channel stats & video inspector
│   ├── reference.py           # Curated viral video style & benchmark library
│   ├── upload_youtube.py      # Resumable YouTube Data API v3 uploader
│   ├── package.json           # Remotion React dependencies
│   ├── src/                   # React Compositions & UI components
│   └── out/                   # Daily rendered MP4s, metadata .txt files, used_log.json
├── secrets/                   # OAuth 2.0 client secrets & tokens (gitignored)
├── LICENSE                    # MIT License
├── requirements.txt           # Python dependencies
└── README.md                  # System documentation
```

---

## Security & Privacy

> [!IMPORTANT]
> Never commit or share sensitive files such as `.env`, `secrets/youtube_client_secret.json`, or `secrets/token.json`. These are strictly gitignored to protect channel access.

---

## License

This project is licensed under the [MIT License](LICENSE).
