# AiVideo Studio

Automated local YouTube video builder for **Tech, AI, and Finance (US / UK audience)**.

## Quick Start
1. Double-click **`run_app.bat`** to open the desktop app.
2. Enter 1 or more topics (1 per line for daily batch runs).
3. Pick your **US / UK voice**, **resolution** (`720p` or `1080p`), and **length** (`1–12 min`).
4. Click **Generate Video(s)**.
5. Output saves inside `projects/<date_topic>/`:
   - `final_video.mp4` (ready to upload)
   - `metadata.txt` (3 titles, SEO description, chapters, tags)
   - `thumbnail_prompt.txt`
   - `captions.srt` & `narration.wav`

## Optional Upgrades (in Settings tab)
- **Background music:** Drop any royalty-free `.mp3` / `.wav` into `assets/music/`.
- **AI script writer:** Paste a free Gemini API key or run local Ollama.
- **Extra visuals:** Add a custom `image_api_url` or `local_sd_command` (runs alongside built-in dark-mode charts, stat cards, and editorial slides).
