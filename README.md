# Iron Built Clipper

Automated short-form video pipeline for the **Iron Built** channel
("Built Through Adversity"). Every day GitHub Actions:

1. **Discovers** trending YouTube videos in the niche (`discovery/trending.py`)
2. **Ranks** them by relevance and momentum (`analysis/rank_trends.py`)
3. **Builds a content queue** of the top ideas (`analysis/build_content_queue.py`)
4. **Writes original scripts** inspired by them (`production/generate_scripts.py`)
5. **Creates narration** with free text-to-speech (`production/generate_audio.py`)
6. **Creates captions** timed to the audio (`production/generate_captions.py`)
7. **Renders 1080x1920 vertical videos** with FFmpeg (`production/render_video.py`)
8. **Quality-checks** every video (`production/quality_check.py`)
9. **Optionally uploads** them to YouTube as *private* (`publishing/upload_youtube.py`)

Everything uses free tools: YouTube Data API (free quota), FFmpeg,
Piper / espeak-ng text-to-speech, and GitHub Actions minutes.

Source videos are used only as *inspiration*. No third-party footage or
audio is ever downloaded or reused; videos are original narration, text
and graphics.

## Workflows

| Workflow | When | What |
|---|---|---|
| Iron Built - Automated Production | Daily 11:30 UTC, or **Run workflow** | Full pipeline. Tick *sample mode* to test without the API. |
| Iron Built - Tests | Every pull request / push to main | Runs the whole pipeline on sample data (`pytest`). |
| Iron Built - Trend Discovery Only | Manual | Discovery + ranking only. |

Finished videos are attached to each run under **Artifacts** (kept 7 days).

## Setup

### 1. YouTube API key (discovery) — required
Already configured as the `YOUTUBE_API_KEY` repository secret. If discovery
fails, the log now says exactly why (invalid key, API not enabled, quota,
key restrictions). In Google Cloud Console the key should have
*Application restrictions: None* and *API restrictions: YouTube Data API v3*.

### 2. Publishing to YouTube — optional
Uploading needs OAuth (an API key cannot upload).

1. Google Cloud Console → *APIs & Services* → *OAuth consent screen*:
   User type **External**, add yourself as a test user, then click
   **Publish app** (status "In production"). Otherwise the refresh token
   expires after 7 days.
2. *Credentials* → *Create credentials* → *OAuth client ID* → **Desktop app**.
   Download the JSON file.
3. On your own computer:
   ```
   pip install google-auth-oauthlib
   python publishing/get_youtube_token.py client_secret.json
   ```
4. Add the three printed values as repository **secrets**
   (*Settings → Secrets and variables → Actions → Secrets*):
   `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`.
5. Add repository **variables** (same page, *Variables* tab):
   - `AUTO_PUBLISH` = `true`
   - `YOUTUBE_PRIVACY` = `private` (recommended), `unlisted` or `public`
   - `MAX_UPLOADS` = `1` (uploads use a lot of the daily API quota)

Note: Google keeps uploads from new, unaudited API projects **private**
regardless of settings. Review them in YouTube Studio and make them public
yourself, or apply for an API audit later.

## Running locally

```
sudo apt-get install ffmpeg espeak-ng fonts-dejavu-core
pip install -r requirements.txt -r requirements-dev.txt
pytest                         # full pipeline on sample data
IRON_BUILT_SAMPLE=1 python discovery/trending.py   # sample discovery
```

## Configuration

- Search terms: `SEARCH_TERMS` in `discovery/trending.py`
  (or a comma-separated `SEARCH_TERMS` environment variable).
- Ranking keywords: `KEYWORDS` in `analysis/rank_trends.py`.
- Videos per run: `MAX_VIDEOS` environment variable (default 5).
- Brand colors and text: `production/create_brand_assets.py`.
- Voice: Piper `en_US-ryan-medium` (set in the production workflow);
  falls back to espeak-ng automatically.
