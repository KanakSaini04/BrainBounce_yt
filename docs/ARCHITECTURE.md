# System Architecture — BrainBounce_yt

## 1. End-to-End Pipeline

```mermaid
flowchart TD
  A["build_daily_batch.py"] --> B["Load out/used_log.json"]
  B --> C["PhysicsOnlyShort Generator"]
  B --> D["QuizOnlyShort Generator"]

  C --> C1["2D Sub-stepped Physics (8 substeps/frame)"]
  C1 --> C2["src/physicsOnlyData.json"]
  C1 --> C3["Pentatonic Marimba + Escape Chord WAV"]

  D --> D1["Select Unused Easy/Med/Hard Questions"]
  D1 --> D2["src/quizOnlyData.json"]
  D1 --> D3["Kokoro-82M Offline TTS + SFX + BGM WAV"]

  C2 --> R["Remotion + Local Chrome (--concurrency=8)"]
  D2 --> R
  R --> T["Temp Silent H.264 MP4"]

  T --> M["FFmpeg Mux (-map 0:v:0 -map 1:a:0, AAC 192k)"]
  C3 --> M
  D3 --> M

  M --> O["out/YYYY-MM-DD/*.mp4 + *.txt"]
  O --> U["upload_youtube.py (OAuth 2.0 + Data API v3)"]
  U --> Y["YouTube Shorts (@BrainBounce_yt)"]
```

---

## 2. Module Responsibilities

| File | Role |
|---|---|
| `motion_engine/build_daily_batch.py` | Orchestrates physics sim, question selection, Kokoro TTS, procedural SFX, Remotion render, FFmpeg muxing, `.txt` metadata, and `used_log.json` updates. |
| `motion_engine/generate_quiz_physics.py` | Standalone generator for the combined `QuizPhysicsShort` composition. |
| `motion_engine/upload_youtube.py` | Parses `.txt` metadata, handles OAuth 2.0 token lifecycle, and performs resumable uploads to YouTube Data API v3. |
| `motion_engine/src/Root.tsx` | Registers the 3 active compositions (`QuizOnlyShort`, `PhysicsOnlyShort`, `QuizPhysicsShort`). |
| `motion_engine/src/QuizOnlyShort.tsx` | React/Remotion UI for flat Quiz Blitz–style 3-round quiz. |
| `motion_engine/src/PhysicsOnlyShort.tsx` | React/Remotion SVG renderer for pure black bouncing ball simulation with geometric bounce lines and escape burst. |
| `motion_engine/src/QuizPhysicsShort.tsx` | Combined Quiz Blitz card layout + bouncing ball escape arena. |

---

## 3. Physics Engine (`PhysicsOnlyShort`)

- **Arena:** Circular boundary, radius `400 px` (viewBox `-480 -480 960 960`).
- **Integration:** Fixed 30 fps frame output with `8` physics sub-steps per frame (`dt = 1 / 240 s`) to prevent tunneling at high speed.
- **Mechanics:**
  - Constant downward gravity (`760 px/s²`).
  - Reflection on boundary normal with speed boost (`×1.022`, capped at `1150 px/s`).
  - Bounce debounce (`≥ 4 frames`) prevents double-triggering notes.
  - Ball grows `+2.4 px` per bounce (capped at `135 px`).
  - Color cycles through flat primary palette on every collision.
  - Geometric lines connect the last `26` bounce points to the live ball.
  - At `escapeFrame` (`26.5s`, frame `795`), the ball bursts outward with `44` gravity-affected particles.

---

## 4. Audio Engine

- **Sample rate:** `44100 Hz`, 16-bit PCM mono WAV (encoded to AAC `192 kbps` in MP4).
- **Voiceover (`QuizOnlyShort` / `QuizPhysicsShort`):** Local `kokoro-v1.0.fp16.onnx` + `voices-v1.0.bin`, voice `am_michael`, speed `1.08`, resampled from native rate to `44100 Hz`.
- **Bounce chimes:** Harmonic sine synthesis (`f` + `0.28 × 2f`) with exponential decay and `3 ms` fade-in (click-free), cycling across C-major/A-minor pentatonic frequencies (`261.63 Hz` → `1174.66 Hz`).
- **UI SFX:** Card pop (`520 Hz`), final 3-second countdown ticks (`880 Hz`), victory chord (`C5-E5-G5`), escape chord (`C5-E5-G5-C6`).
- **BGM bed:** Looped `library/music/01_dark_tech_ambient.wav` mixed at `0.06` gain under quiz audio.
- **Normalization:** Peak-normalized to `0.82–0.85` to prevent clipping.

---

## 5. Remotion + FFmpeg Muxing Contract

Remotion embeds a silent stereo AAC track on stream `#0:1`. All renders MUST pass through:

```powershell
ffmpeg -y -i <temp_video.mp4> -i <audio.wav> `
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest <output.mp4>
```

---

## 6. Security Boundary

- `secrets/youtube_client_secret.json` — OAuth client credentials (user-managed, gitignored).
- `secrets/token.json` — Refresh/access token created after first browser login (gitignored).
- `.env` — Local private overrides (gitignored).
- No secret file is read into LLM prompts or committed to Git.
