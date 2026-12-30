
import json
import re
from pathlib import Path

INPUT_FILE = Path("data/content_queue.json")
OUTPUT_FILE = Path("data/video_scripts.json")

def clean_title(title):
    """Make a source title safe and readable for narration and on-screen text.

    Removes #hashtags, @handles, emojis/symbols and separator clutter that
    trending titles are full of (and that the video font cannot draw).
    """
    title = str(title)
    title = re.sub(r"[#@]\S+", " ", title)            # hashtags and handles
    title = re.sub(r"[^\w\s'.,!?&:-]", " ", title)     # emojis, symbols, slashes
    title = re.sub(r"[_]+", " ", title)
    title = re.sub(r"\s*([!?.,])\1+", r"\1", title)    # "!!!" -> "!"
    title = re.sub(r"\s+", " ", title).strip(" -|:,.")
    if len(title) > 70:
        title = title[:70].rsplit(" ", 1)[0].rstrip(" -|:,.")
    return title or "An inspirational story"


def generate_script(item):
    title = clean_title(item.get("source_title", "An inspirational story"))

    return {
        "title": f"The Power of Never Giving Up: {title}",
        "format": "Short-form motivational video",
        "target_length_seconds": 45,
        "narration": [
            "There are moments when giving up feels easier than carrying on.",
            f"Consider this story: {title}.",
            "Every setback can become a lesson. Every difficult chapter can help shape what comes next.",
            "Progress does not always happen overnight. Sometimes it starts with one more attempt, one more step, and one more decision to keep going.",
            "Your past does not have to determine your future. Keep moving forward."
        ],
        "scene_plan": [
            {
                "scene": 1,
                "visual": "Original cinematic footage of a person facing a difficult challenge.",
                "text_overlay": "WHEN GIVING UP FEELS EASIER"
            },
            {
                "scene": 2,
                "visual": "Original footage showing a difficult journey or obstacle.",
                "text_overlay": "EVERY STORY HAS A TURNING POINT"
            },
            {
                "scene": 3,
                "visual": "Original footage of someone working toward a goal.",
                "text_overlay": "KEEP SHOWING UP"
            },
            {
                "scene": 4,
                "visual": "Original footage showing achievement and renewed confidence.",
                "text_overlay": "YOUR FUTURE IS STILL BEING WRITTEN"
            }
        ],
        "closing_call_to_action": "Follow Iron Built for more stories that inspire you to keep going.",
        "source_reference": item.get("source_url", ""),
        "rights_status": "UNVERIFIED",
        "uses_original_narration": True,
        "uses_third_party_footage": False,
        "description": (
            "A short story about persistence and pushing through adversity. "
            "Follow Iron Built for more. #motivation #mindset #shorts"
        ),
        "tags": ["motivation", "never give up", "mindset", "iron built", "shorts"],
        "ready_for_production": False
    }

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing input file: {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        queue = json.load(file)

    scripts = [generate_script(item) for item in queue]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(scripts, file, indent=2, ensure_ascii=False)

    print(f"Generated {len(scripts)} original video scripts.")
    print(f"Saved scripts to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
