# Changelog — BrainBounce_yt

## 2026-12-28 — v1.0.0 (Initial Production Launch)
- **Channel Created:** Launched `BrainBounce_yt` (`@BrainBounce_yt`) and renamed local folder + GitHub repo to `BrainBounce_yt`.
- **Standalone Formats Built:**
  - `QuizOnlyShort`: Flat solid Quiz Blitz blue (`#0057E7`), red header (`#E60023`), white cards with hard offset shadows, green reveal (`#00C853`). Zero gradients, zero neon glows.
  - `PhysicsOnlyShort`: Pure solid black (`#000000`) RoBounce/ViralBalls flat style with crisp white rotating ring, growing ball, geometric bounce chord lines, pentatonic marimba bounce chimes, escape explosion.
  - `QuizPhysicsShort`: Combined format pairing Quiz Blitz layout with bouncing-ball escape arena.
- **Offline Batch Engine:** Built `motion_engine/build_daily_batch.py` with non-repeating `used_log.json`, local Kokoro-82M FP16 voiceover, procedural SFX, explicit FFmpeg stream mapping (`-map 0:v:0 -map 1:a:0`), and `.txt` upload metadata.
- **YouTube Auto-Uploader:** Built `motion_engine/upload_youtube.py` using OAuth 2.0 + YouTube Data API v3 (`videos.insert`); verified first Private upload (`https://youtube.com/shorts/6ktXYiSaNOs`).
- **System Cleanup:** Removed legacy unused documentary/image/app folders (`2_Image_Engine`, `3_Video_Engine`, `app`, `warehouse`, `finaloutput`, `DemoVideo.tsx`, old launchers & old docs).
- **Security Hardening:** Added `secrets/`, `client_secret*.json`, and `token.json` to `.gitignore`; verified zero secrets tracked.
- **Full Documentation Suite:** Added `PRD.md`, `SRS.md`, `ARCHITECTURE.md`, `DESIGN_SYSTEM.md`, `OPERATIONS_RUNBOOK.md`, `CONTENT_PLAYBOOK.md`, `LICENSES.md`, `CHANGELOG.md`, and updated `README.md`, `package.json`, and `requirements.txt`.
