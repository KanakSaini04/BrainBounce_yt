# System Documentation — BrainBounce_yt Shorts Engine

## 1. Purpose & Hard Rules

- **Goal:** Unlimited, **$0**, **100% offline** YouTube Shorts engine targeting high-retention US/global audiences at up to **3 Shorts/day**.
- **Design rule:** Flat, bold, high-contrast human-looking visuals — **no gradients, no neon glows, no glassmorphic dark-blue AI slop**.
  - **Quiz format:** Solid Quiz Blitz blue (`#0057E7`), red header banner (`#E60023`), white cards with black text and hard offset shadows, yellow accents (`#FFE600`), green reveal (`#00C853`).
  - **Physics format:** Pure solid black (`#000000`), crisp white rotating ring, flat primary ball colors, geometric bounce lines, live bounce & ball-size counters.
- **No paid APIs:** Zero Gemini, Pexels, Pixabay, ElevenLabs, or cloud rendering needed.

---

## 2. Verified Licenses

| Component | License | Commercial YouTube Use | Cost |
|---|---|---|---|
| **Remotion** | Remotion Free License (individuals & teams ≤ 3) | Allowed | $0 |
| **Kokoro-82M** (local ONNX FP16) | Apache 2.0 | Allowed | $0 |
| **FFmpeg** | Local binary | Allowed | $0 |
| **Procedural Audio** (numpy sine/chime synthesis) | Self-generated | Allowed | $0 |

---

## 3. Daily Pipeline Flow

```text
build_daily_batch.py
  ├── 1. Loads out/used_log.json (avoids repeating questions/seeds)
  ├── 2. PhysicsOnlyShort:
  │      ├── Sub-stepped 2D physics (8 substeps/frame, grow + speed-up + escape)
  │      ├── Writes src/physicsOnlyData.json
  │      ├── Generates tuned pentatonic marimba bounce SFX + escape chord
  │      ├── Renders via Remotion + local Chrome (--concurrency=8)
  │      └── Muxes with FFmpeg (-map 0:v:0 -map 1:a:0, AAC 192 kbps)
  ├── 3. QuizOnlyShort:
  │      ├── Picks unused Easy / Medium / Hard questions
  │      ├── Writes src/quizOnlyData.json
  │      ├── Generates offline Kokoro-82M voiceover (am_michael) + SFX + BGM pad
  │      ├── Renders via Remotion + local Chrome (--concurrency=8)
  │      └── Muxes with FFmpeg (-map 0:v:0 -map 1:a:0, AAC 192 kbps)
  └── 4. Saves MP4 + human-ready upload .txt metadata to out/YYYY-MM-DD/
```

---

## 4. Output Specs

- **Resolution:** `1080×1920` (9:16 vertical)
- **Frame rate:** `30 fps`
- **Duration:** `30.0s` (`900 frames`)
- **Video codec:** H.264 (`avc1`)
- **Audio codec:** AAC, `44100 Hz`, mono, ~`188 kbps` (Quiz) / `93–192 kbps` (Physics)

---

## 5. How to Add More Questions

Open `motion_engine\build_daily_batch.py` and append entries to:
- `EASY_BANK` (`uid`: `"e5"`, `"e6"`, ...)
- `MEDIUM_BANK` (`uid`: `"m5"`, `"m6"`, ...)
- `HARD_BANK` (`uid`: `"h5"`, `"h6"`, ...)

Each item uses:
```python
{
    "uid": "e5",
    "question": "4 + 4 × 2 = ?",
    "options": ["16", "12", "8", "10"],
    "correctIndex": 1,  # 0-based (A=0, B=1, C=2, D=3)
    "explanation": "Multiply first: 4 + 8 = 12",
    "voiceQ": "Easy one. Four plus four times two.",
    "voiceA": "Twelve! Multiply first.",
}
```
Keep `voiceQ` under ~4 seconds and `voiceA` under ~2.8 seconds so voiceover never overlaps the next card or reveal.

---

## 6. Daily 3-Video Upload Routine (Human Channel Style)

1. Run `.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both`
2. Upload each MP4 from `motion_engine\out\YYYY-MM-DD\` to YouTube Studio (takes ~30s each).
3. Copy the **Title**, **Description**, and **Pinned Comment** from the matching `.txt` file.
4. Track views and retention after 48 hours:
   - Double down on the winning format (Quiz vs. Physics vs. Combined).
   - Keep hooks short (first 1.5 seconds decide swipe vs. watch).

---

## 7. Known Gotchas (Already Fixed)

- **Silent MP4 after muxing:** Remotion creates a silent stereo AAC stream on track `0:1`. Always keep explicit `-map 0:v:0 -map 1:a:0` in FFmpeg so the real audio track is used.
- **Missing JSON during bundling:** Remotion bundles every composition in `Root.tsx` together. `build_daily_batch.py` auto-creates minimal stub JSONs if `quizOnlyData.json` or `physicsOnlyData.json` is missing.
- **Remotion `interpolate` range order:** `inputRange` must always be strictly increasing (e.g. `[0, 0.2]`, never `[0.2, 0]`).
