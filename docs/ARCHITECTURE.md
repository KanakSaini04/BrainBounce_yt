# System Architecture — AiVideo Studio v1.0

## Layout
```text
AiVideo/
├── 1_Voice_Engine/
│   ├── voice_engine.py     # Edge-TTS (locked en-US-AndrewNeural) + Kokoro-82M FP16 offline fallback
│   ├── timing_engine.py    # Synced SRT caption builder
│   └── models/             # kokoro-v1.0.fp16.onnx + voices-v1.0.bin
├── 2_Image_Engine/
│   └── image_engine.py     # Dark-mode stat cards, matplotlib charts, editorial slides, API/SD hooks
├── 3_Video_Engine/
│   └── video_engine.py     # FFmpeg 9.1 assembler (Ken Burns zoom, captions, looped BGM mixing)
├── app/
│   ├── app.py              # 5-tab CustomTkinter desktop dashboard
│   ├── core/
│   │   ├── config.py       # Paths, config, health checks, engine sys.path registration
│   │   ├── logger.py       # Persistent logs + runs.json ledger
│   │   ├── compliance.py   # Pre-flight YouTube/finance check
│   │   ├── storage.py      # 3-video FIFO finaloutput -> warehouse/<category>/
│   │   ├── script_gen.py   # Custom script / Gemini API / Ollama / built-in fallback
│   │   ├── packaging.py    # metadata.txt + thumbnail_prompt.txt
│   │   └── pipeline.py     # 7-step orchestrator
│   └── logs/               # Runtime logs + runs.json
├── finaloutput/            # Active videos (max 3, FIFO)
├── warehouse/              # Archived by category: AI/, Tech/, Finance/, Uncategorized/
├── library/
│   ├── music/              # 2 original ambient loops + user tracks
│   ├── fonts/
│   └── scripts/            # Ready scripts (video_01_script.txt)
└── docs/
```

## 7-Step Pipeline Flow
1. **Script (`app/core/script_gen.py`)** → `script.json` + auto category (`AI` / `Tech` / `Finance`).
2. **Compliance (`app/core/compliance.py`)** → `compliance_report.json` (word count, disclaimer, risky phrases, duplicate slug).
3. **Voice (`1_Voice_Engine/voice_engine.py`)** → per-scene narration + `narration.wav` (Edge-TTS `en-US-AndrewNeural` or Kokoro-82M offline).
4. **Captions (`1_Voice_Engine/timing_engine.py`)** → synced `captions.srt`.
5. **Visuals (`2_Image_Engine/image_engine.py`)** → `visuals/*.png` (stat cards, charts, editorial slides, optional API/SD).
6. **Render (`3_Video_Engine/video_engine.py`)** → `final_video.mp4` (H.264, AAC 192k, zoom, captions, BGM).
7. **Packaging & FIFO (`app/core/packaging.py` + `app/core/storage.py`)** → `metadata.txt`, `thumbnail_prompt.txt`, then FIFO moves oldest video over limit (`3`) to `warehouse/<category>/`.
