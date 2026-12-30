
import json
import re
import wave
from pathlib import Path

INPUT_FILE = Path("data/video_scripts.json")
AUDIO_MANIFEST = Path("data/audio_manifest.json")
OUTPUT_DIR = Path("output/captions")
MANIFEST_FILE = Path("data/caption_manifest.json")


def split_into_captions(text, max_words=6):
    """Split narration into short captions without crossing sentences."""
    captions = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = re.findall(r"\S+", sentence)
        if not words:
            continue
        chunks = max(1, -(-len(words) // max_words))  # ceiling division
        size = -(-len(words) // chunks)  # balance chunk lengths
        for i in range(0, len(words), size):
            captions.append(" ".join(words[i:i + size]))
    return captions


def get_audio_duration(audio_file):
    with wave.open(str(audio_file), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def timestamp(seconds):
    milliseconds = int(seconds * 1000)
    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds = (milliseconds % 60000) // 1000
    millis = milliseconds % 1000

    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def create_srt(script, index, duration):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    parts = list(script.get("narration", []))
    if script.get("closing_call_to_action"):
        parts.append(script["closing_call_to_action"])
    narration = " ".join(str(p).strip() for p in parts if str(p).strip())
    captions = split_into_captions(narration)

    if not captions:
        return None

    # Time each caption by its share of characters, which tracks speech
    # length far better than giving every caption the same duration.
    weights = [len(caption) + 4 for caption in captions]
    total = sum(weights)
    lines = []
    start = 0.0

    for number, (caption, weight) in enumerate(zip(captions, weights), start=1):
        end = min(start + duration * weight / total, duration)
        lines.extend([
            str(number),
            f"{timestamp(start)} --> {timestamp(end)}",
            caption,
            ""
        ])
        start = end

    output_file = OUTPUT_DIR / f"iron_built_{index}.srt"
    output_file.write_text("\n".join(lines), encoding="utf-8")

    return str(output_file)


def main():
    for path in [INPUT_FILE, AUDIO_MANIFEST]:
        if not path.exists():
            raise FileNotFoundError(f"Missing required file: {path}")

    scripts = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    audio_items = json.loads(AUDIO_MANIFEST.read_text(encoding="utf-8"))

    audio_map = {
        item["script_number"]: item
        for item in audio_items
    }

    manifest = []

    for index, script in enumerate(scripts, start=1):
        audio_item = audio_map.get(index)

        if not audio_item:
            print(f"Skipping captions {index}: audio manifest missing.")
            continue

        audio_file = Path(audio_item["audio_file"])

        if not audio_file.exists():
            print(f"Skipping captions {index}: audio file missing.")
            continue

        duration = get_audio_duration(audio_file)
        caption_file = create_srt(script, index, duration)

        if caption_file:
            manifest.append({
                "script_number": index,
                "caption_file": caption_file,
                "audio_duration_seconds": round(duration, 2)
            })

    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print(f"Generated captions for {len(manifest)} videos.")


if __name__ == "__main__":
    main()
