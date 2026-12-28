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

## 5. Weekly Analytics Review Loop

Once a week, check **YouTube Studio → Analytics → Content → Shorts** for each format:
- **Viewed vs. Swiped Away** (target ≥ 65–75%): if low, tighten the first `0.5–1.5s` hook.
- **Average Percentage Viewed** (target ≥ 75–90%): if dropping mid-video, shorten countdowns or raise bounce speed.
- **Comments per 100 views**: test more controversial/tricky `#3` questions to spark debates.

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
