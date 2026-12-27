# Daily Operations Guide

## One-Time Setup
1. Verify `config.json` has your locked voice (`en-US-AndrewNeural`).
2. Drop 1–2 royalty-free `.mp3` or `.wav` tracks into `assets/music/`.
3. Optional: Start **Ollama** and pull a model (`ollama pull llama3.2`) for unlimited offline auto-scripts, or add a Gemini API key in **Settings**.
4. Create and phone-verify your YouTube channel (unlocks custom thumbnails and videos over 15 minutes).

## Daily 2-Video Workflow
1. Double-click `run_app.bat` to launch **AiVideo Studio**.
2. Check the **Monitor** tab — confirm FFmpeg, Edge-TTS, and GPU show **OK**.
3. Open the **Generate** tab:
   - Enter 1–2 topics (1 per line) or paste a full custom script.
   - Confirm voice (`US — Andrew`), resolution (`1920x1080` for upload, `1280x720` for fast test), and length (`10` min).
   - Click **Generate Video(s)**.
4. Watch live step progress (`Script → Compliance → Voice → Captions → Visuals → Render → Packaging`).
5. Open the **Projects** tab to play `final_video.mp4` and review `metadata.txt`.
6. Create/attach thumbnail, review compliance checklist, and upload to YouTube Studio.

## Troubleshooting
- **Edge-TTS error:** Check internet connection (Edge-TTS requires online access).
- **FFmpeg not found:** Install via `winget install Gyan.FFmpeg` and restart the app.
- **Ollama shows OFFLINE:** Optional. Either run `ollama serve` or paste your script / use a Gemini API key.
- **Slow 1080p renders:** Switch resolution to `1280x720` in the Generate tab for quick drafts, then `1920x1080` for final upload.
