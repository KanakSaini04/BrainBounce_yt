# Operations Runbook — BrainBounce_yt

## 1. Daily 3-Shorts Build Routine

From `C:\Users\kanak\Music\BrainBounce_yt`:

```powershell
# Generate BOTH separate Shorts (Quiz + Physics) + .txt metadata
.\.venv\Scripts\python.exe motion_engine\build_daily_batch.py --only both
```

Output lands in `motion_engine\out\YYYY-MM-DD\`:
- `quiz_short.mp4` + `quiz_short.txt`
- `physics_short.mp4` + `physics_short.txt`

To render the combined format as Short #3:
```powershell
.\.venv\Scripts\python.exe motion_engine\generate_quiz_physics.py
```

---

## 2. Publishing to YouTube (`upload_youtube.py`)

### Upload as Private (safe test)
```powershell
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\quiz_short.mp4 `
  --privacy private
```

### Upload as Public
```powershell
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\physics_short.mp4 `
  --privacy public
```

### Schedule Upload (UTC ISO-8601)
```powershell
.\.venv\Scripts\python.exe motion_engine\upload_youtube.py `
  --video motion_engine\out\2026-12-28\quiz_short.mp4 `
  --publish-at 2026-12-29T14:00:00Z
```

> **Note:** New Shorts appear under the **Shorts** tab in YouTube Studio (not the **Videos** tab).

---

## 3. OAuth & Secret Safety

- Credentials live in `secrets\youtube_client_secret.json` (gitignored).
- Saved session token lives in `secrets\token.json` (gitignored).
- If you accidentally authorized the wrong Google channel:
  1. Delete `secrets\token.json`.
  2. Re-run `upload_youtube.py`.
  3. Pick **BrainBounce_yt** (`@BrainBounce_yt`) in the browser picker.
- Never paste or commit `.env`, `youtube_client_secret.json`, or `token.json`.

---

## 4. Pushing Changes to GitHub

```powershell
cd C:\Users\kanak\Music\BrainBounce_yt
git status --short
git check-ignore -v .env secrets\youtube_client_secret.json secrets\token.json
git push origin main
```

---

## 5. Automated Analytics & Optimization Loop (`analytics.py`)

Pulls per-video performance via **YouTube Analytics API v2** (`yt-analytics.readonly` scope) and scores each format (`odd`, `physics`, `who`, `quiz`) with low-view confidence dampening (`< 100` views):

```powershell
# 1. Enable "YouTube Analytics API" once in Google Cloud Console (same project as OAuth JSON).
# 2. Pull 28-day analytics (writes motion_engine/out/analytics_report.json + .md):
.\.venv\Scripts\python.exe motion_engine\analytics.py --days 28

# 3. Rebuild the 42-slot 7-day queue weighted by top-performing formats (4 / 3 / 2 / 1):
.\.venv\Scripts\python.exe motion_engine\schedule_7days.py --init
```

- **Key metrics pulled:** `views`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `likes`, `comments`, `shares`, `subscribersGained`.
- **Quota tip:** Pass `--no-thumbnail` to `upload_youtube.py` to save `50` API units per Short (`6` uploads fit cleanly in one `10,000`-unit window, resetting daily at midnight PST / `1:30 PM IST`).

---

## 6. Known Gotchas & Fixes

| Issue | Cause | Fix |
|---|---|---|
| Uploaded MP4 has no sound | Remotion embeds silent AAC on track `0:1` | Always mux with `-map 0:v:0 -map 1:a:0` |
| Remotion fails to bundle on fresh run | `Root.tsx` imports missing `*Data.json` | `build_daily_batch.py` auto-creates stub JSONs first |
| `interpolate` error | Decreasing `inputRange` (e.g. `[0.2, 0]`) | Always keep `inputRange` strictly ascending (`[0, 0.2]`) |
| `SyntaxError: unicodeescape` | Windows path inside normal docstring | Use raw docstring `r"""..."""` |
| Video not visible in Studio | Looking at **Videos** tab | Check the **Shorts** tab |
| Sandbox `git push` fails (`0xC0000022`) | Sandboxed `sh.exe` blocks Credential Manager | Run `git push origin main` in your normal PowerShell |

---

## 7. Automated Comment Handling (`handle_comments.py`)

Fetches recent top-level comment threads, skips self-comments and already-replied threads (tracked in gitignored `secrets/replied_comments.json`), and replies via fixed keyword rules and/or an optional local Ollama AI hook (`OLLAMA_URL`, `OLLAMA_MODEL`).

- **Scope:** Posting replies requires `https://www.googleapis.com/auth/youtube.force-ssl` (automatically requested when running without `--dry-run`). `--dry-run` works with read-only access.
- **Safety cap:** `--max-replies` defaults to `20` per run to protect daily YouTube API quota.

```powershell
# Preview proposed replies without posting:
.\.venv\Scripts\python.exe motion_engine\handle_comments.py --dry-run

# Post replies using fixed keyword rules only:
.\.venv\Scripts\python.exe motion_engine\handle_comments.py --mode keywords

# Hybrid mode (keywords first, optional local Ollama fallback):
.\.venv\Scripts\python.exe motion_engine\handle_comments.py --mode hybrid --max-videos 10 --max-replies 20
```
