# Automated YouTube Video System — Plan (Locked v1)

## Goal
Build a local, **unlimited, free-first** system on your Windows 11 laptop that produces **2 × 10-minute English YouTube videos per day** targeting **US / UK viewers** (highest ad RPM).

## Locked Niche & Audience
- **Niches:** Tech, AI, and Finance (explainers, news breakdowns, case studies, comparisons).
- **Audience:** US / UK (English narration, USD/GBP context, high-value original analysis).
- **Monetization fit:** Original scripts + mixed visuals (AI art, charts, B-roll/cards) + clear narration so every video passes YouTube's reused/inauthentic content rules.
- **Reference example:** `Example/alexandria_example.mp4`.

## Hardware Target
- Windows 11 laptop — 16 GB RAM, 512 GB SSD, RTX 2050 (4 GB VRAM).
- Output: **16:9, 1080p (or 720p fast mode), 30 fps, H.264 + AAC**.

## Locked Stack (Free & Unlimited)
1. **Voice (`02_voice`) — Unlimited ~20 min/day:**
   - **Primary:** **Kokoro-82M** (100% local, offline, free, unlimited, very natural English US/UK voices).
   - **Fast option:** **Edge-TTS** (`edge-tts` — free US/UK neural voices like `en-US-AndrewNeural`, `en-GB-RyanNeural`, zero GPU load, very fast).
2. **Visuals (`04_visuals`) — Hybrid Unlimited (Both):**
   - **Fast / Online:** Free API / generator endpoint + optional free stock B-roll (Pexels API key, free tier) for tech/finance footage.
   - **Offline / Unlimited Fallback:** Local image generation on RTX 2050 4 GB VRAM (SD 1.5 / fast quantized model) so you never hit rate limits.
   - **Data Visuals (Bonus for Finance/Tech):** Auto-generated clean dark-mode charts/slides (Python `matplotlib` / HTML cards) so videos look original and pro.
3. **Timing & Captions (`03_timing`):**
   - `faster-whisper` (local, free) or exact sentence timing from TTS → synced `captions.srt`.
4. **Render (`05_render`):**
   - `ffmpeg` — slow zoom/pan (Ken Burns), crossfades, burned-in captions, audio normalization, optional low-volume background music.
5. **Packaging (`06_packaging`):**
   - Auto-generates `metadata.txt` (3 title ideas, description, chapters, tags, thumbnail prompt).

## 6-Step Pipeline Flow
```text
Topic / News -> 01_script (script.json)
             -> 02_voice (narration.wav)
             -> 03_timing (captions.srt + scene cut times)
             -> 04_visuals (hybrid: charts + API/stock + local SD fallback)
             -> 05_render (ffmpeg -> final_video.mp4)
             -> 06_packaging (metadata.txt + thumbnail prompt)
```

## Folder Layout
```text
New folder/
├── plan.md
├── Example/
│   └── alexandria_example.mp4
├── assets/
│   ├── fonts/
│   └── music/
├── src/
│   ├── script_gen.py
│   ├── voice_gen.py      # Kokoro + Edge-TTS switch
│   ├── timing_gen.py     # faster-whisper -> captions.srt
│   ├── image_gen.py      # API/stock + local SD fallback + chart cards
│   ├── render.py         # ffmpeg assembler
│   └── run_pipeline.py   # single-command runner
├── projects/
│   └── <video_slug>/
│       ├── script.json
│       ├── narration.wav
│       ├── captions.srt
│       ├── visuals/
│       ├── final_video.mp4
│       └── metadata.txt
└── config.json
```

## Build Phases
- **Phase 1 (Core MVP):** CLI pipeline (`run_pipeline.py`) that produces a clean 1–2 min Tech/AI/Finance video end-to-end (voice + hybrid visuals + captions + MP4).
- **Phase 2 (10-Min Scale + Charts):** Batch scene generation, dark-mode stat/chart cards, background music mixing, and faster-whisper exact sync.
- **Phase 3 (Daily 2-Video Automation):** Queue file (`topics.txt`) to run 2 videos back-to-back overnight + `metadata.txt` + thumbnail prompt.
- **Phase 4 (Optional UI & Upload):** Minimal local web dashboard + optional YouTube API draft upload (always review before publishing).

## Still to Confirm
- **Control:** Start with **CLI** first (fastest to build), or add a **local web dashboard** after Phase 1?
- **Ready to start Phase 1?**
