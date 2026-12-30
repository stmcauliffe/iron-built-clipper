"""Upload finished Iron Built videos to YouTube (free YouTube Data API).

Safe by default:
  * Does nothing unless the AUTO_PUBLISH repository variable is "true".
  * Does nothing unless the three OAuth secrets below are set.
  * Uploads as PRIVATE unless YOUTUBE_PRIVACY says otherwise, so you can
    review each video in YouTube Studio before making it public.
  * Only uploads videos that passed production/quality_check.py.

Environment variables:
  AUTO_PUBLISH            "true" to enable uploads.
  YOUTUBE_CLIENT_ID       OAuth client ID          (GitHub secret)
  YOUTUBE_CLIENT_SECRET   OAuth client secret      (GitHub secret)
  YOUTUBE_REFRESH_TOKEN   From publishing/get_youtube_token.py (GitHub secret)
  YOUTUBE_PRIVACY         private (default) | unlisted | public
  MAX_UPLOADS             Videos per run (default 1; uploads use a lot of quota)
"""

import json
import os
import sys
from pathlib import Path

SCRIPTS = Path("data/video_scripts.json")
REVIEW = Path("data/review_manifest.json")
PUBLISH_LOG = Path("data/publish_log.json")
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CATEGORY_PEOPLE_AND_BLOGS = "22"


def settings():
    return {
        "enabled": os.environ.get("AUTO_PUBLISH", "").strip().lower() == "true",
        "client_id": os.environ.get("YOUTUBE_CLIENT_ID", "").strip(),
        "client_secret": os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip(),
        "refresh_token": os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip(),
        "privacy": os.environ.get("YOUTUBE_PRIVACY", "private").strip().lower() or "private",
        "max_uploads": int(os.environ.get("MAX_UPLOADS", "1") or 1),
    }


def build_metadata(script, privacy):
    title = str(script.get("title", "Iron Built"))
    if len(title) > 95:
        title = title[:92].rstrip() + "..."
    if "#shorts" not in title.lower() and len(title) <= 90:
        title = f"{title} #shorts"

    description = script.get("description") or script.get("closing_call_to_action", "")
    return {
        "snippet": {
            "title": title,
            "description": description[:4900],
            "tags": script.get("tags", [])[:15],
            "categoryId": CATEGORY_PEOPLE_AND_BLOGS,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,  # narration is computer-generated
        },
    }


def select_videos(max_uploads):
    if not REVIEW.exists() or not SCRIPTS.exists():
        raise FileNotFoundError("Run production/quality_check.py first.")
    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))

    selected = []
    for item in review:
        if item.get("production_status") != "READY_FOR_REVIEW":
            continue
        video = Path(item.get("video_file", f"output/videos/iron_built_{item['script_number']}.mp4"))
        if video.exists():
            selected.append((item["script_number"], video, scripts[item["script_number"] - 1]))
        if len(selected) >= max_uploads:
            break
    return selected


def youtube_client(cfg):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    credentials = Credentials(
        token=None,
        refresh_token=cfg["refresh_token"],
        token_uri=TOKEN_URI,
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
        scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=credentials, cache_discovery=False)


def upload(youtube, video_path, metadata):
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=metadata, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def main():
    cfg = settings()

    if not cfg["enabled"]:
        print("Publishing is off (AUTO_PUBLISH is not 'true'). Videos are in the run's artifacts.")
        return
    missing = [k for k in ("client_id", "client_secret", "refresh_token") if not cfg[k]]
    if missing:
        print("Publishing skipped: missing secrets " + ", ".join(
            "YOUTUBE_" + m.upper() for m in missing) + ". See README > Publishing.")
        return
    if cfg["privacy"] not in {"private", "unlisted", "public"}:
        sys.exit("YOUTUBE_PRIVACY must be private, unlisted or public.")

    videos = select_videos(cfg["max_uploads"])
    if not videos:
        print("No videos passed quality checks; nothing to upload.")
        return

    youtube = youtube_client(cfg)
    log = []
    for number, path, script in videos:
        metadata = build_metadata(script, cfg["privacy"])
        try:
            video_id = upload(youtube, path, metadata)
        except Exception as error:  # report clearly, keep going
            print(f"Upload failed for video {number}: {error}")
            log.append({"script_number": number, "status": "FAILED", "error": str(error)})
            continue
        url = f"https://youtube.com/shorts/{video_id}"
        print(f"Uploaded video {number} as {cfg['privacy']}: {url}")
        log.append({"script_number": number, "status": "UPLOADED", "video_id": video_id,
                    "url": url, "privacy": cfg["privacy"], "title": metadata["snippet"]["title"]})

    PUBLISH_LOG.write_text(json.dumps(log, indent=2), encoding="utf-8")
    if log and all(item["status"] == "FAILED" for item in log):
        sys.exit("All uploads failed. Check the YouTube secrets (see README > Publishing).")


if __name__ == "__main__":
    main()
