# Changelog — BrainBounce_yt

## 2026-12-31 — v1.2.0 (Fork-and-Run, Analytics Loop, Ring Race & Comment Bot)
- **Fork-and-Run Setup:** Added `config.json` (with gitignored `config.local.json` override), cross-platform `motion_engine/config_loader.py` (Chrome, Remotion, Node `PATH`, bold fonts), one-command `setup.py` (auto-downloads Kokoro-82M models), `Pillow>=10.0.0` in `requirements.txt`, and `secrets/README.md`. Removed dead legacy `1_Voice_Engine/voice_engine.py`.
- **YouTube Analytics API Loop (`motion_engine/analytics.py`):** Pulls 28-day per-video retention, watch time, views, likes, comments, shares, and subs gained (`yt-analytics.readonly`), classifies formats cleanly (`physics` checked before `who`), dampens low-view (`< 100`) retention skew, and feeds `schedule_7days.py --init` with weighted `4 / 3 / 2 / 1` format priority.
- **4-Ball Color Ring Race (`RingRaceShort`):** Added `motion_engine/src/RingRaceShort.tsx`, `ringRaceData.json`, and `motion_engine/generate_ring_race.py` (Blue, Yellow, Purple, Red racing through 5 spinning rings with live scoreboard, flat particles, and pentatonic chimes).
- **Automated Comment Handler (`motion_engine/handle_comments.py`):** Fetches recent comment threads, deduplicates via `secrets/replied_comments.json`, applies 5 keyword rules + optional local Ollama AI hook (`OLLAMA_URL`, `OLLAMA_MODEL`), supports `--dry-run`, `--mode {keywords,ai,hybrid}`, `--max-videos`, and `--max-replies` (`youtube.force-ssl` scope).
- **Uploader & Physics Tweaks:** Added `--no-thumbnail` flag to `upload_youtube.py` (saves API quota); upgraded `multiply` mode in `build_daily_batch.py` to spawn +1 ball on every bounce (cap `60`).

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
