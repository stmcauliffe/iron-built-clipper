
import json
import re
from pathlib import Path

INPUT_FILE = Path("data/video_scripts.json")
OUTPUT_DIR = Path("output/captions")
MANIFEST_FILE = Path("data/caption_manifest.json")

def split_into_captions(text, max_words=7):
    words = re.findall(r"\S+", text)
    return [
        " ".join(words[i:i + max_words])
        for i in range(0, len(words), max_words)
    ]

def create_srt(script, index):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    narration = " ".join(script.get("narration", []))
    captions = split_into_captions(narration)

    duration = max(1, int(script.get("target_length_seconds", 45)))
    interval = duration / max(len(captions), 1)

    def timestamp(seconds):
        milliseconds = int(seconds * 1000)
        hours = milliseconds // 3600000
        minutes = (milliseconds % 3600000) // 60000
        seconds = (milliseconds % 60000) // 1000
        millis = milliseconds % 1000

        return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"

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
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        scripts = json.load(file)

    manifest = []

    for index, script in enumerate(scripts, start=1):
        caption_file = create_srt(script, index)
        manifest.append({
            "script_number": index,
            "caption_file": caption_file
        })

    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print(f"Generated captions for {len(manifest)} videos.")

if __name__ == "__main__":
    main()
