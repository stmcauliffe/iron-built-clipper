
import json
import re
from pathlib import Path

INPUT_FILE = Path("data/trending.json")
OUTPUT_FILE = Path("data/ranked_trends.json")

KEYWORDS = [
    "motivation", "inspirational", "inspiration", "overcoming",
    "comeback", "never give up", "discipline", "success",
    "mindset", "resilience", "life story", "personal growth",
    "interview", "struggle", "perseverance", "determination",
    "motivational speech", "inspiring story", "adversity",
    "mental toughness", "believe in yourself"
]

def score_video(video):
    title = str(video.get("title", "")).lower()
    channel = str(video.get("channel", "")).lower()
    text = f"{title} {channel}"

    matches = [word for word in KEYWORDS if word in text]
    relevance = min(len(matches) * 12, 60)

    views_per_hour = float(video.get("views_per_hour", 0) or 0)
    views = int(video.get("views", 0) or 0)
    likes = int(video.get("likes", 0) or 0)
    comments = int(video.get("comments", 0) or 0)

    engagement = (likes + comments) / max(views, 1)
    engagement_score = min(engagement * 1000, 20)
    velocity_score = min(views_per_hour / 1000, 20)

    total = relevance + engagement_score + velocity_score

    return {
        **video,
        "trend_score": round(total, 2),
        "matched_keywords": matches,
        "rights_status": "UNVERIFIED",
        "clip_eligible": False
    }

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing input file: {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        videos = json.load(file)

    ranked = [score_video(video) for video in videos]

    ranked.sort(key=lambda video: video["trend_score"], reverse=True)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(ranked, file, indent=2, ensure_ascii=False)

    print(f"Ranked {len(ranked)} videos.")
    print(f"Saved results to {OUTPUT_FILE}")

    for video in ranked[:10]:
        print(f'{video["trend_score"]} | {video.get("title", "Untitled")}')

if __name__ == "__main__":
    main()
