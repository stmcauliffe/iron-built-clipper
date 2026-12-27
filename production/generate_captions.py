
import json
import re
import wave
from pathlib import Path

INPUT_FILE = Path("data/video_scripts.json")
AUDIO_MANIFEST = Path("data/audio_manifest.json")
OUTPUT_DIR = Path("output/captions")
MANIFEST_FILE = Path("data/caption_manifest.json")


def split_into_captions(text, max_words=7):
    words = re.findall(r"\S+", text)
    return [
        " ".join(words[i:i + max_words])
        for i in range(0, len(words), max_words)
    ]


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

    narration = " ".join(script.get("narration", []))
    captions = split_into_captions(narration)

    if not captions:
        return None

    interval = duration / len(captions)
    lines = []

    for number, caption in enumerate(captions, start=1):
        start = (number - 1) * interval
        end = min(number * interval, duration)

        lines.extend([
            str(number),
            f"{timestamp(start)} --> {timestamp(end)}",
            caption,
            ""
        ])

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
