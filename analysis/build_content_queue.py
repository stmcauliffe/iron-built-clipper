
import json
import os
from pathlib import Path

RANKED_FILE = Path("data/ranked_trends.json")
TRENDING_FILE = Path("data/trending.json")
OUTPUT_FILE = Path("data/content_queue.json")
MAX_VIDEOS = int(os.environ.get("MAX_VIDEOS", "5") or 5)

def load_videos():
    source = RANKED_FILE if RANKED_FILE.exists() else TRENDING_FILE

    if not source.exists():
        raise FileNotFoundError("No trending or ranked video data found.")

    with source.open("r", encoding="utf-8") as file:
        videos = json.load(file)

    print(f"Loaded {len(videos)} videos from {source}")
    return videos

def create_concept(video):
    title = str(video.get("title", "Inspirational story"))

    return {
        "concept": f"The story behind: {title}",
        "opening_hook": "What would you do if everything stood in your way?",
        "story_angle": "Focus on the challenge, the turning point, and the lesson.",
        "closing_message": "Your circumstances do not have to define your future."
    }

def build_queue(videos):
    queue = []

    videos = sorted(
        videos,
        key=lambda v: float(
            v.get("trend_score", v.get("views_per_hour", 0)) or 0
        ),
        reverse=True
    )

    seen = set()

    for video in videos:
        title = str(video.get("title", "")).strip()
        video_id = video.get("video_id", "")
        url = video.get("url", "")

        if not title or title.lower() in seen:
            continue

        seen.add(title.lower())

        item = {
            "source_title": title,
            "source_channel": video.get("channel", "Unknown"),
            "source_url": url,
            "trend_score": video.get("trend_score", 0),
            "views": video.get("views", 0),
            "views_per_hour": video.get("views_per_hour", 0),
            "content_concept": create_concept(video),
            "rights_status": "UNVERIFIED",
            "clip_eligible": False,
            "publishing_status": "NEEDS_PERMISSION"
        }

        queue.append(item)

        if len(queue) >= MAX_VIDEOS:
            break

    return queue

def main():
    videos = load_videos()
    queue = build_queue(videos)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(queue, file, indent=2, ensure_ascii=False)

    print(f"Created {len(queue)} content opportunities.")
    print(f"Saved queue to {OUTPUT_FILE}")

    for number, item in enumerate(queue, start=1):
        print(f"{number}. {item['source_title']}")

if __name__ == "__main__":
    main()
