
import json
import subprocess
import wave
from pathlib import Path

SCRIPTS = Path("data/video_scripts.json")
AUDIO_MANIFEST = Path("data/audio_manifest.json")
CAPTION_MANIFEST = Path("data/caption_manifest.json")
BRAND_FILE = Path("data/brand_config.json")
OUTPUT_DIR = Path("output/videos")


def run(command):
    subprocess.run(command, check=True)


def audio_duration(audio_file):
    with wave.open(str(audio_file), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def escape_filter_path(path):
    return (
        str(path.resolve())
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


def main():
    for path in [SCRIPTS, AUDIO_MANIFEST, CAPTION_MANIFEST, BRAND_FILE]:
        if not path.exists():
            raise FileNotFoundError(f"Missing required file: {path}")

    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))
    audio_items = json.loads(AUDIO_MANIFEST.read_text(encoding="utf-8"))
    caption_items = json.loads(CAPTION_MANIFEST.read_text(encoding="utf-8"))
    brand = json.loads(BRAND_FILE.read_text(encoding="utf-8"))

    audio_map = {item["script_number"]: item for item in audio_items}
    caption_map = {item["script_number"]: item for item in caption_items}

    width = brand["video"]["width"]
    height = brand["video"]["height"]
    fps = brand["video"]["frames_per_second"]

    background = brand["colors"]["background"]
    primary = brand["colors"]["primary"]
    accent = brand["colors"]["accent"]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for index, script in enumerate(scripts, start=1):
        audio_item = audio_map.get(index)
        caption_item = caption_map.get(index)

        if not audio_item or not caption_item:
            print(f"Skipping video {index}: missing audio or captions.")
            continue

        audio_file = Path(audio_item["audio_file"])
        caption_file = Path(caption_item["caption_file"])

        if not audio_file.exists() or not caption_file.exists():
            print(f"Skipping video {index}: media file missing.")
            continue

        duration = audio_duration(audio_file)
        if duration <= 0:
            print(f"Skipping video {index}: invalid audio duration.")
            continue

        title = str(script.get("title", f"IRON BUILT {index}"))
        safe_title = (
            title.replace("\\", " ")
            .replace(":", " ")
            .replace("'", " ")
            .replace("%", " ")
            .replace(",", " ")
            .replace("[", " ")
            .replace("]", " ")
            .replace(";", " ")
        )

        output_file = OUTPUT_DIR / f"iron_built_{index}.mp4"
        subtitle_path = escape_filter_path(caption_file)

        drawtext = (
            f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/"
            f"DejaVuSans-Bold.ttf:"
            f"text='IRON BUILT':"
            f"fontcolor={accent}:fontsize=54:"
            f"x=(w-text_w)/2:y=150,"
            f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/"
            f"DejaVuSans-Bold.ttf:"
            f"text='{safe_title}':"
            f"fontcolor={primary}:fontsize=48:"
            f"x=(w-text_w)/2:y=280:"
            f"box=1:boxcolor=black@0.35:boxborderw=24,"
            f"subtitles='{subtitle_path}':"
            f"force_style='FontName=DejaVu Sans,"
            f"FontSize=18,PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00101820,BorderStyle=1,"
            f"Outline=3,Shadow=1,Alignment=5,"
            f"MarginV=260'"
        )

        command = [
            "ffmpeg",
            "-y",
            "-f", "lavfi",
            "-i", f"color=c={background}:s={width}x{height}:r={fps}:d={duration}",
            "-i", str(audio_file),
            "-vf", drawtext,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            str(output_file)
        ]

        print(f"Rendering Iron Built video {index}...")
        run(command)
        print(f"Created: {output_file}")

    print("Iron Built video rendering complete.")


if __name__ == "__main__":
    main()
