# Software Requirements Specification (SRS) — BrainBounce_yt

| Field | Value |
|---|---|
| **Document ID** | `BB-SRS-1.0` |
| **System** | `BrainBounce_yt` Local Shorts Pipeline |
| **Last Updated** | 2026-12-28 |

---

## 1. System Overview

A local Python + Node.js/Remotion + FFmpeg automation suite running on Windows 11 that:
1. Generates deterministic simulation data and question payloads.
2. Synthesizes offline voiceover and frame-synced procedural audio.
3. Renders `1080×1920` MP4 Shorts via Remotion and headless Chrome.
4. Muxes video + audio explicitly via FFmpeg.
5. Uploads Shorts to YouTube via OAuth 2.0 and YouTube Data API v3.

---

## 2. Operating Environment

| Component | Verified Requirement / Baseline |
|---|---|
| **OS** | Windows 11 (x64) |
| **GPU** | NVIDIA GeForce RTX 2050 (4 GB VRAM) — not required for CPU rendering/Kokoro |
| **Python** | `3.12.10` in `.venv\` |
| **Node.js / npm** | Node `v24.16.0`, npm `11.13.0` |
| **Browser** | Google Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`) |
| **FFmpeg / ffprobe** | FFmpeg `9.1-full_build` in `PATH` |
| **TTS Model** | `1_Voice_Engine\models\kokoro-v1.0.fp16.onnx` + `voices-v1.0.bin` |
| **Ambient Audio** | `library\music\01_dark_tech_ambient.wav` |

---

## 3. Functional Requirements

| ID | Requirement | Status |
|---|---|---|
| **FR-01** | Generate standalone `QuizOnlyShort` (`1080×1920`, 30 fps, 30.0s) with 3 escalating rounds (Easy, Medium, Hard). | Implemented |
| **FR-02** | Generate standalone `PhysicsOnlyShort` (`1080×1920`, 30 fps, 30.0s) with sub-stepped 2D ball-in-circle physics, grow-on-bounce, geometric chord lines, and escape burst. | Implemented |
| **FR-03** | Generate combined `QuizPhysicsShort` (`1080×1920`, 30 fps, 30.0s) pairing quiz cards with a synced bouncing-ball escape arena. | Implemented |
| **FR-04** | Synthesize offline US English voiceover using local Kokoro-82M FP16 ONNX (`am_michael`) with zero network calls. | Implemented |
| **FR-05** | Synthesize frame-synced procedural audio (pentatonic marimba chimes on bounce frame timestamps, card pop, countdown ticks, victory chord, escape chord). | Implemented |
| **FR-06** | Mux video and audio using explicit FFmpeg stream mapping (`-map 0:v:0 -map 1:a:0`) so Remotion's silent stereo AAC stream never overrides real audio. | Implemented |
| **FR-07** | Track used question IDs and physics seeds in `motion_engine\out\used_log.json` to prevent duplicate daily outputs. | Implemented |
| **FR-08** | Emit a companion `.txt` metadata file (`TITLE`, `DESCRIPTION`, tags, `PINNED COMMENT`) beside every rendered MP4 in `out\YYYY-MM-DD\`. | Implemented |
| **FR-09** | Upload MP4 + parsed metadata to YouTube via YouTube Data API v3 (`videos.insert`, resumable upload, `#Shorts`, `selfDeclaredMadeForKids=False`, configurable `--privacy` and `--publish-at`). | Implemented |
| **FR-10** | Support single-command selection (`--only quiz`, `--only physics`, `--only both`). | Implemented |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| **NFR-01** | **Cost** | \$0/month recurring cost; zero paid APIs required. |
| **NFR-02** | **Offline Capability** | Rendering, TTS, physics, and audio muxing must run with zero internet access. Network is used **only** for `upload_youtube.py`. |
| **NFR-03** | **Output Quality** | `1080×1920` H.264 (`yuvj420p` / `avc1`), 30 fps, exact `30.000s` duration, AAC mono `44100 Hz` audio (`~93–192 kbps`). |
| **NFR-04** | **Security** | OAuth credentials (`secrets/youtube_client_secret.json`), tokens (`secrets/token.json`), and `.env` must remain gitignored and never be logged or committed. |
| **NFR-05** | **License Safety** | All runtime libraries and models must allow commercial YouTube monetization (see `docs/LICENSES.md`). |
| **NFR-06** | **Quota Safety** | Stay within default YouTube Data API v3 free quota (10,000 units/day; ~1,600 units per `videos.insert` ≈ 6 uploads/day max; target 3/day). |

---

## 5. External Interfaces

### CLI — Batch Builder
```powershell
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only {quiz|physics|both}
```

### CLI — YouTube Uploader
```powershell
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video <path.mp4> `
  [--meta <path.txt>] `
  [--privacy {private|unlisted|public}] `
  [--publish-at <ISO-8601-UTC>]
```

---

## 6. Error Handling & Edge Cases

- **Missing JSON during Remotion bundling:** `build_daily_batch.py` creates minimal stub JSON files for both compositions before bundling `Root.tsx`.
- **Silent Remotion audio track:** FFmpeg explicitly maps `-map 0:v:0 -map 1:a:0`.
- **Exhausted question bank:** `pick_unused()` falls back to the full bank rather than crashing when all UIDs have been used.
- **Missing Kokoro model:** `synthesize_kokoro_lines()` logs a warning and returns silence instead of aborting.
- **Invalid/expired OAuth token:** `upload_youtube.py` refreshes automatically via `refresh_token`, or re-opens local browser flow if needed.
- **Windows backslash docstrings:** `upload_youtube.py` uses raw docstrings (`r"""`) to prevent Python `\U` unicode escape errors.
