# YouTube API Secrets (Gitignored)

Place your Google Cloud OAuth 2.0 Desktop credentials file here as:

```text
secrets/youtube_client_secret.json
```

How to get it:
1. Open Google Cloud Console and create a project.
2. Enable **YouTube Data API v3**.
3. Create **Credentials → OAuth client ID → Desktop app**.
4. Download the JSON file and save it as `secrets/youtube_client_secret.json`.
5. Run `check_channel.py` or `upload_youtube.py` once to authorize your channel — `secrets/token.json` will be saved automatically.

Never commit `youtube_client_secret.json` or `token.json` to Git.
