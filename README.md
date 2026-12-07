# mallu-story-reels

Fully automated **Malayalam story-series reels**: one thriller/mystery story told as ~10 daily episodes (45–60 s each,
cliffhanger every day), then the next story. Free to run.

1. **Claude (scheduled task, daily)** writes the next episode `reels/<date>-<series>-epNN/reel.json` from the story plan in
   `series/<slug>/series.json` (cast, locations, episode outlines, secret solution). See `CLAUDE.md`.
2. **GitHub Actions** (`.github/workflows/build-reels.yml`) runs on that push:
   - backgrounds: each story location is painted once by **Cloudflare Workers AI** (FLUX.2 klein, free daily quota) → `series/<slug>/bg/`, committed back and reused;
   - **Gemini TTS** Malayalam narration;
   - HTML render with Chrome + ffmpeg: code-drawn, shaded cartoon characters (same look every episode), film-style shots
     (wide/medium/close-up with depth of field), cuts and flashes, light shafts, rain/fog/lightning, glowing lanterns/torches, no subtitles,
     "ഭാഗം N" badge, suspense sound bed, "തുടരും…" end card → 1080×1920 MP4 + cover.
3. **studio.youknowwhy.co** schedules it via `POST /api/v1/posts` (same as the Arabic/Romanian pages; `ref` = episode folder, so no double posts).

## Setup
Repo → Settings → Secrets and variables → Actions:

| Name | Type | Value |
| --- | --- | --- |
| `CF_ACCOUNT_ID` | secret | Cloudflare account ID |
| `CF_API_TOKEN` | secret | Cloudflare API token with **Workers AI** permission |
| `GEMINI_API_KEY` | secret | Google AI Studio API key (same as the Arabic repo) |
| `YKW_API_TOKEN` | secret | Token from studio.youknowwhy.co (same as the Arabic repo) |

Then put the page in `config.json`: `brand.handle` (e.g. `@yourpage`), `brand.name`, and `accounts` (e.g. `["instagram:@yourpage"]`).
Until `accounts` is set, episodes are rendered only: download them from the workflow run's **Artifacts**.

## Local test
```
pip install -r requirements.txt && python -m playwright install chromium
python scripts/process_reels.py --dry reels/<dir>   # placeholder backgrounds, silent audio, no API calls
```
Re-run an episode: delete its `status.json` and push, or run the workflow manually.
