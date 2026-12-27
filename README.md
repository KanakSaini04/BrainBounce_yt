# AiVideo Studio v1.0

Organization-grade automated YouTube production system for **Tech, AI, and Finance (US / UK audience)**.

## Folder Structure
```text
AiVideo/
├── 1_Voice_Engine/    # Edge-TTS (locked US Andrew) + Kokoro-82M FP16 offline + SRT captions
├── 2_Image_Engine/    # Dark-mode charts, stat cards, editorial slides + optional API/SD hooks
├── 3_Video_Engine/    # FFmpeg renderer (Ken Burns zoom, captions, auto ambient BGM mixing)
├── app/
│   ├── app.py         # 5-tab Windows desktop monitoring & production console
│   ├── core/          # config, logger, compliance, storage (FIFO), script_gen, packaging, pipeline
│   └── logs/          # Persistent run logs & runs.json ledger
├── finaloutput/       # Active videos (MAX 3, FIFO — oldest auto-moves to warehouse/<category>/)
├── warehouse/         # Archived videos by category (AI/, Tech/, Finance/, Uncategorized/)
├── library/           # Reusable assets (music/, fonts/, scripts/)
├── docs/              # Rules & compliance, licenses, architecture, operations guide, launch plan
└── config.json, LICENSE, README.md, requirements.txt, run_app.bat, setup.bat
```

## Quick Start
1. Double-click **`run_app.bat`** to open the desktop **Monitoring & Production Console**.
2. Check **Monitor** tab (FFmpeg, US Andrew voice, Kokoro offline, GPU, Music, FIFO all green).
3. Go to **Generate** → pick topic or load `library/scripts/video_01_script.txt` → click **Generate Video(s)**.
4. Review outputs inside **FinalOutput & Warehouse** tab (`final_video.mp4`, `metadata.txt`, `compliance_report.json`).

## Documentation
- [Rules & Compliance](docs/RULES_AND_COMPLIANCE.md)
- [Licenses & Attributions](docs/LICENSES_AND_ATTRIBUTIONS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Operations Guide](docs/OPERATIONS_GUIDE.md)
- [Jan 1 Launch Plan](docs/LAUNCH_JAN1.md)
- [LICENSE](LICENSE) (MIT)
