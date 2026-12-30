
import json
import subprocess
from pathlib import Path

SCRIPTS = Path("data/video_scripts.json")
AUDIO = Path("data/audio_manifest.json")
CAPTIONS = Path("data/caption_manifest.json")
BRAND = Path("data/brand_config.json")
OUTPUT = Path("output/videos")
REPORT = Path("data/review_manifest.json")
MAX_SHORTS_SECONDS = 180  # YouTube Shorts limit


def main():
    required = [SCRIPTS, AUDIO, CAPTIONS, BRAND]

    missing = [str(path) for path in required if not path.exists()]

    if missing:
        raise FileNotFoundError(
            "Missing required files: " + ", ".join(missing)
        )

    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))
    audio = json.loads(AUDIO.read_text(encoding="utf-8"))
    captions = json.loads(CAPTIONS.read_text(encoding="utf-8"))

    audio_by_number = {
        item["script_number"]: item for item in audio
    }
    captions_by_number = {
        item["script_number"]: item for item in captions
    }

    results = []

    for index, script in enumerate(scripts, start=1):
        video = OUTPUT / f"iron_built_{index}.mp4"
        audio_item = audio_by_number.get(index, {})
        caption_item = captions_by_number.get(index, {})

        audio_file = Path(audio_item.get("audio_file", ""))
        caption_file = Path(caption_item.get("caption_file", ""))

        checks = {
            "video_exists": video.exists() and video.stat().st_size > 0,
            "audio_exists": audio_file.exists(),
            "captions_exist": caption_file.exists(),
            "original_narration": script.get(
                "uses_original_narration", False
            ),
            # Videos are built only from original narration, text and
            # graphics. If third-party footage is ever added, its rights
            # must be VERIFIED before the video can pass.
            "rights_cleared": (
                not script.get("uses_third_party_footage", False)
                or script.get("rights_status") == "VERIFIED"
            ),
            "shorts_length_ok": 0 < float(
                audio_item.get("duration_seconds", 0) or 0
            ) <= MAX_SHORTS_SECONDS,
        }

        results.append({
            "script_number": index,
            "title": script.get("title", f"Iron Built Video {index}"),
            "video_file": str(video),
            "checks": checks,
            "production_status": (
                "READY_FOR_REVIEW"
                if all(checks.values())
                else "NEEDS_ATTENTION"
            ),
            "publishing_status": "AWAITING_HUMAN_APPROVAL"
        })

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )

    ready = sum(
        item["production_status"] == "READY_FOR_REVIEW"
        for item in results
    )

    print(f"Videos ready for review: {ready}/{len(results)}")
    print(f"Review report saved to: {REPORT}")


if __name__ == "__main__":
    main()
