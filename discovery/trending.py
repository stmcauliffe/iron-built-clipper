
import os
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API_KEY = os.environ["YOUTUBE_API_KEY"]

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"

SEARCH_TERMS = [
    "soccer highlights",
    "football stories",
    "viral sports moments",
    "motivational interviews",
]

def api_get(url, params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{url}?{query}",
        headers={"Accept": "application/json"}
    )
   
def api_get(url, params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}")

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print("YOUTUBE API ERROR:")
        print(details)
        raise


def discover():
    published_after = (
        datetime.now(timezone.utc) - timedelta(days=7)
    ).isoformat(timespec="seconds").replace("+00:00", "Z")

    found = {}

    for term in SEARCH_TERMS:
        results = api_get(SEARCH_URL, {
            "part": "snippet",
            "q": term,
            "type": "video",
            "order": "viewCount",
            "publishedAfter": published_after,
            "regionCode": "US",
            "maxResults": 25,
            "key": API_KEY
        })

        for item in results.get("items", []):
            video_id = item["id"]["videoId"]
            snippet = item["snippet"]

            found[video_id] = {
                "video_id": video_id,
                "title": snippet["title"],
                "channel": snippet["channelTitle"],
                "published": snippet["publishedAt"],
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "search_term": term
            }

    videos = list(found.values())
    enriched = []

    for start in range(0, len(videos), 50):
        batch = videos[start:start + 50]

        details = api_get(VIDEOS_URL, {
            "part": "statistics,contentDetails",
            "id": ",".join(v["video_id"] for v in batch),
            "key": API_KEY
        })

        detail_map = {
            item["id"]: item for item in details.get("items", [])
        }

        for video in batch:
            detail = detail_map.get(video["video_id"], {})
            stats = detail.get("statistics", {})

            video["views"] = int(stats.get("viewCount", 0))
            video["likes"] = int(stats.get("likeCount", 0))
            video["comments"] = int(stats.get("commentCount", 0))
            video["duration"] = detail.get(
                "contentDetails", {}
            ).get("duration", "")

            published = datetime.fromisoformat(
                video["published"].replace("Z", "+00:00")
            )
            age_hours = max(
                (datetime.now(timezone.utc) - published).total_seconds()
                / 3600, 1
            )

            video["views_per_hour"] = round(
                video["views"] / age_hours, 2
            )
            video["rights_status"] = "UNVERIFIED"
            enriched.append(video)

    enriched.sort(
        key=lambda v: v["views_per_hour"], reverse=True
    )

    os.makedirs("data", exist_ok=True)

    with open("data/trending.json", "w") as file:
        json.dump(enriched, file, indent=2)

    print(f"Discovered {len(enriched)} videos.")

    for video in enriched[:10]:
        print(
            video["views"], "views |",
            video["title"], "|",
            video["url"]
        )

if __name__ == "__main__":
    discover()
