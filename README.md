# BrainBounce_yt (`@BrainBounce_yt`)

![BrainBounce Banner](assets/brainbounce_banner.png)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-24+-339933.svg?logo=node.js&logoColor=white)](https://nodejs.org/)
[![Remotion](https://img.shields.io/badge/Remotion-v4-663399.svg?logo=react&logoColor=white)](https://www.remotion.dev/)
[![YouTube API v3](https://img.shields.io/badge/YouTube_API-v3-FF0000.svg?logo=youtube&logoColor=white)](https://developers.google.com/youtube/v3)

**100% Free · 100% Offline · 0 Paid APIs · Up to 6 YouTube Shorts/Day**

Automated local YouTube Shorts factory built with **Remotion**, **Kokoro-82M** offline US English voiceover, frame-synced procedural audio chimes, sub-stepped 2D physics simulations, a duplicate-blocking publish registry, and a **YouTube Data API v3** uploader.

---

## Brand & Visual Assets

All channel branding is generated locally as pure flat vector SVG and rasterized via headless Chrome—zero AI-generated images, zero gradients, and zero glow effects.

| Banner (`2560×1440`) | Logo (`800×800`) | Watermark (`150×150` RGBA) |
|:---:|:---:|:---:|
| ![BrainBounce Banner](assets/brainbounce_banner.png) | <img src="assets/brainbounce_logo.png" alt="BrainBounce Logo" width="140" /> | <img src="assets/brainbounce_watermark.png" alt="BrainBounce Watermark" width="90" /> |

Regenerate brand assets anytime:

```powershell
.\.venv\Scripts\python.exe motion_engine\assets_svg.py
```

---

## How to Create Shorts (5 Active Formats)

Every Short is rendered at **`1080×1920` (9:16), 30 fps, 30.0s** with a custom **thumbnail (`.png`)**, on-screen captions + **subtitle file (`.srt`)**, and SEO **`.txt`** metadata (title, description, tags under the 500-char API limit, `#Shorts`).

| Format | CLI Flag | Composition ID | Visual Style & Audio |
|---|---|---|---|
| **Quiz Short** | `--only quiz` | `QuizOnlyShort` | Flat Quiz Blitz style (`#0057E7` blue, `#E60023` header, white cards, instant green reveal). **54-question bank** (18 Easy, 18 Medium, 18 Hard), `0.5s` intro, Kokoro `am_michael` voiceover + UI SFX. |
| **Physics Short** | `--only physics` | `PhysicsOnlyShort` | Solid `#000000` black canvas, flat vector rings/balls, **7 physics modes**, **3 public-domain melodies** (`pentatonic`, `ode_to_joy`, `korobeiniki`), frame-synced chimes. |
| **Odd One Out** | `--only odd` | `OddOneOutShort` | Flat Quiz Blitz style 3-level grid eye test (`5×5 → 6×6 → 7×7`), frame-0 start, **12 symbol pairs**. |
| **Who Has More** | `--only who` | `WhoHasMoreShort` | Flat Quiz Blitz style 3-round A-vs-B trivia matchup, frame-0 start, **12 verified matchups**. |
| **Combined Dual** | `generate_quiz_physics.py` | `QuizPhysicsShort` | Split dual arena: Quiz card on top + bouncing ball physics below, synced to escape on answer reveal. |

---

## How to Use It

### 1. Render Single or Batch Shorts

```powershell
# Render all 4 daily formats at once:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only all

# Render both Quiz & Physics:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both

# Render one specific format:
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only quiz
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only physics
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only odd
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only who

# Render the combined dual-arena Short:
.\.venv\Scripts\python.exe motion_engine\generate_quiz_physics.py
```

### 2. Physics & Ring Modes (7 Modes)

Pass `--physics-mode` with `--only physics`:

```powershell
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only physics --physics-mode infinity_rings
```

| Mode | Mechanic |
|---|---|
| `random` | Picks a random mode (default) |
| `grow` | Ball grows larger on every bounce |
| `multiply` | Ball multiplies inside the ring |
| `rings` | Concentric rotating rings with gaps |
| `shatter` | Every bounce shatters wall segments |
| `infinity_rings` | Infinite nested ring escape loop |
| `shrink_ring` | Ring shrinks tighter with each bounce |
| `twin_rings` | Dual synchronized counter-rotating rings |

### 3. Schedule 7 Days (6 Shorts/Day = 42 Slots)

```powershell
# 1. Initialize the 42-slot schedule (JSON + Markdown record):
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --init

# 2. Render the next N Shorts in the queue:
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --render-next 6

# 3. Upload the next N rendered Shorts to YouTube (scheduled):
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --upload-next 6

# 4. Check queue status:
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --status
```

### 4. Upload & Uniqueness Gate

Every upload runs through `publish_registry.py` (`motion_engine/out/published_log.json`), blocking duplicates by **MP4 SHA-256 hash**, **normalized title**, and **subtitle/script fingerprint**.

```powershell
# Upload with default privacy (private):
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\physics_short.mp4

# Upload as public:
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\physics_short.mp4 `
  --privacy public

# Override the duplicate blocker (not recommended):
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video path\to\video.mp4 --allow-duplicate
```

### 5. Analytics & Automated Comments

```powershell
# Pull 28-day YouTube Analytics & rank formats (requires YouTube Analytics API enabled):
.\.venv\Scripts\python.exe motion_engine\analytics.py --days 28

# Rebuild 42-slot 7-day queue weighted by analytics rankings (4 / 3 / 2 / 1):
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --init

# Preview auto-replies to recent viewer comments without posting:
.\.venv\Scripts\python.exe motion_engine\handle_comments.py --dry-run

# Post replies (requests youtube.force-ssl once; tracks dedup in secrets/replied_comments.json):
.\.venv\Scripts\python.exe motion_engine\handle_comments.py --mode hybrid --max-videos 10 --max-replies 20
```

### 6. Extra Tools

```powershell
# Render a 4-Ball Color Ring Race Short (Blue, Yellow, Purple, Red):
.\.venv\Scripts\python.exe motion_engine\generate_ring_race.py --race-num 1 --out-stem ring_race_01

# Upload without a custom thumbnail (saves 50 API quota units/video):
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py --video path\to\video.mp4 --privacy public --no-thumbnail

# Inspect YouTube channel stats, views & recent upload statuses:
.\.venv\Scripts\python.exe motion_engine\check_channel.py --max 20

# View curated viral reference library (10 benchmarks & cues):
.\.venv\Scripts\python.exe motion_engine\reference.py --format all

# Open Remotion Studio to preview compositions visually:
cd motion_engine
npm run studio
```

---

## Requirements

| Component | Requirement | Notes |
|---|---|---|
| **OS** | Windows 11 / Linux / macOS | Commands above use Windows PowerShell |
| **Python** | `3.12+` | Virtual environment recommended (`.venv`) |
| **Node.js** | `v20+` (`v24+` tested) & `npm` | Required for Remotion v4 rendering |
| **FFmpeg** | Installed & on system `PATH` | Used for H.264 + AAC `48kHz` stereo muxing |
| **Browser** | Google Chrome | Headless rendering for Remotion & SVG assets |
| **TTS Models** | Kokoro-82M ONNX (`fp16` + voices bin) | Place in `1_Voice_Engine/models/` |
| **YouTube API** | *Optional* OAuth 2.0 Desktop JSON | Free quota: 10,000 units/day (~6 uploads/day) |

### One-Command Setup (Recommended)

Run the cross-platform setup script from the repo root. It creates `.venv`, installs Python + Remotion dependencies, auto-downloads the offline Kokoro-82M voice models, and prepares `secrets/`:

```powershell
python setup.py
```

Then:
1. Edit `config.json` with your own **channel name, handle, hashtag, and default tags**.
2. Drop your Google Cloud OAuth JSON at `secrets/youtube_client_secret.json` (see `secrets/README.md`).
3. Run `check_channel.py` or `upload_youtube.py` once to authorize your YouTube channel.

### Manual Setup Steps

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
├── 1_Voice_Engine/            # Kokoro-82M offline TTS models (gitignored)
├── assets/                    # Pure-SVG vector logo, banner & watermark PNGs
├── docs/                      # PRD, SRS, Architecture, Design System, Runbook, Playbook
├── library/                   # Local ambient audio beds and static assets
├── motion_engine/             # Remotion motion graphics & batch automation
│   ├── analytics.py           # YouTube Analytics API v2 puller & format scorer
│   ├── assets_gen.py          # Flat PNG thumbnail & SRT subtitle generator
│   ├── assets_svg.py          # Pure-SVG brand asset generator (logo/banner/watermark)
│   ├── build_daily_batch.py   # Batch generator (quiz, physics, odd, who, both, all)
│   ├── check_channel.py       # Read-only YouTube channel stats & upload inspector
│   ├── config_loader.py       # Cross-platform config, Chrome, Node & font loader
│   ├── generate_quiz_physics.py # Combined dual-arena Short generator
│   ├── generate_ring_race.py  # 4-Ball Color Ring Race Short generator
│   ├── handle_comments.py     # Automated comment handler (keywords + optional Ollama)
│   ├── publish_registry.py    # Permanent duplicate-blocking publish registry
│   ├── reference.py           # Curated viral reference library (10 benchmarks)
│   ├── schedule_7days.py      # Analytics-weighted 7-day 42-slot queue & scheduler
│   ├── upload_youtube.py      # Resumable YouTube Data API v3 uploader (--no-thumbnail)
│   ├── package.json           # Remotion v4 React dependencies
│   ├── src/                   # React compositions & starter JSON data
│   └── out/                   # Rendered MP4s, thumbnails, .srt, reports (gitignored)
├── secrets/                   # OAuth JSON, token & replied_comments (README tracked)
├── config.json                # Fork-ready channel branding, tags, voice & quota target
├── setup.py                   # One-command cross-platform setup + model downloader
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
