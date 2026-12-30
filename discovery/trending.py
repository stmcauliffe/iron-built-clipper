"""Discover trending YouTube videos for the Iron Built niche.

Uses the free YouTube Data API v3 (API key only, no OAuth needed).
Quota: each search term costs ~100 units; the free daily quota is 10,000.

Environment variables:
  YOUTUBE_API_KEY       Required for live discovery (GitHub secret).
  IRON_BUILT_SAMPLE=1   Use bundled sample data instead of the API
                        (used by tests and the pull-request CI check).
  SEARCH_TERMS          Optional comma-separated override of SEARCH_TERMS.
"""

import json
import os
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FILE = Path("data/trending.json")
SAMPLE_FILE = ROOT / "tests" / "sample_data" / "trending.json"

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"

SEARCH_TERMS = [
    "soccer highlights",
    "football stories",
    "viral sports moments",
    "motivational interviews",
    "comeback story",
]

# Plain-English explanations for the most common API failures.
ERROR_HELP = {
    "keyInvalid": "The YOUTUBE_API_KEY secret is not a valid key. Re-copy it from Google Cloud Console > APIs & Services > Credentials.",
    "API_KEY_INVALID": "The YOUTUBE_API_KEY secret is not a valid key. Re-copy it from Google Cloud Console > APIs & Services > Credentials.",
    "accessNotConfigured": "YouTube Data API v3 is not enabled for this Google Cloud project. Enable it under APIs & Services > Library.",
    "SERVICE_DISABLED": "YouTube Data API v3 is not enabled for this Google Cloud project. Enable it under APIs & Services > Library.",
    "quotaExceeded": "The free daily quota (10,000 units) is used up. It resets at midnight Pacific time.",
    "API_KEY_HTTP_REFERRER_BLOCKED": "The key is restricted to websites. Change the key's 'Application restrictions' to None (keep the API restriction to YouTube Data API v3).",
    "API_KEY_IP_ADDRESS_BLOCKED": "The key is restricted to IP addresses. GitHub runners use changing IPs; set 'Application restrictions' to None.",
    "API_KEY_SERVICE_BLOCKED": "The key's API restrictions do not include YouTube Data API v3. Add it under the key's 'API restrictions'.",
    "forbidden": "Google refused the request. Check the key restrictions and that the API is enabled.",
}


class YouTubeAPIError(RuntimeError):
    pass


def explain_error(body):
    try:
        error = json.loads(body).get("error", {})
    except (ValueError, AttributeError):
        return body[:500]

    reasons = [e.get("reason", "") for e in error.get("errors", [])]
    for detail in error.get("details", []):
        reasons.append(detail.get("reason", ""))

    for reason in reasons:
        if reason in ERROR_HELP:
            return f"{reason}: {ERROR_HELP[reason]}"

    return error.get("message", body[:500])


def api_get(url, params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{url}?{query}", headers={"Accept": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise YouTubeAPIError(
            f"YouTube API error (HTTP {error.code}) - {explain_error(body)}"
        ) from None


def age_in_hours(published):
    published_at = datetime.fromisoformat(published.replace("Z", "+00:00"))
    return max(
        (datetime.now(timezone.utc) - published_at).total_seconds() / 3600, 1
    )


def search_terms():
    override = os.environ.get("SEARCH_TERMS", "").strip()
    if override:
        return [t.strip() for t in override.split(",") if t.strip()]
    return SEARCH_TERMS


def discover_live(api_key):
    published_after = (
        datetime.now(timezone.utc) - timedelta(days=7)
    ).isoformat(timespec="seconds").replace("+00:00", "Z")

    found = {}

    for term in search_terms():
        results = api_get(SEARCH_URL, {
            "part": "snippet",
            "q": term,
            "type": "video",
            "order": "viewCount",
            "publishedAfter": published_after,
            "regionCode": "US",
            "relevanceLanguage": "en",
            "maxResults": 25,
            "key": api_key,
        })

        for item in results.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            if not video_id or video_id in found:
                continue
            snippet = item["snippet"]
            found[video_id] = {
                "video_id": video_id,
                "title": snippet["title"],
                "channel": snippet["channelTitle"],
                "published": snippet["publishedAt"],
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "search_term": term,
            }

    videos = list(found.values())
    enriched = []

    for start in range(0, len(videos), 50):
        batch = videos[start:start + 50]
        details = api_get(VIDEOS_URL, {
            "part": "statistics,contentDetails",
            "id": ",".join(v["video_id"] for v in batch),
            "key": api_key,
        })
        detail_map = {item["id"]: item for item in details.get("items", [])}

        for video in batch:
            detail = detail_map.get(video["video_id"], {})
            stats = detail.get("statistics", {})
            video["views"] = int(stats.get("viewCount", 0))
            video["likes"] = int(stats.get("likeCount", 0))
            video["comments"] = int(stats.get("commentCount", 0))
            video["duration"] = detail.get("contentDetails", {}).get("duration", "")
            video["views_per_hour"] = round(
                video["views"] / age_in_hours(video["published"]), 2
            )
            # Discovery only. Rights to the source video are never assumed.
            video["rights_status"] = "UNVERIFIED"
            enriched.append(video)

    return enriched


def main():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    if os.environ.get("IRON_BUILT_SAMPLE") == "1":
        shutil.copyfile(SAMPLE_FILE, OUTPUT_FILE)
        print(f"SAMPLE MODE: copied {SAMPLE_FILE.name} to {OUTPUT_FILE}")
        return

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        sys.exit(
            "YOUTUBE_API_KEY is not set. Add it in GitHub: Settings > "
            "Secrets and variables > Actions > New repository secret."
        )

    try:
        videos = discover_live(api_key)
    except YouTubeAPIError as error:
        sys.exit(str(error))

    videos.sort(key=lambda v: v["views_per_hour"], reverse=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(videos, file, indent=2, ensure_ascii=False)

    print(f"Discovered {len(videos)} videos.")
    for video in videos[:10]:
        print(video["views"], "views |", video["title"], "|", video["url"])


if __name__ == "__main__":
    main()
