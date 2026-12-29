
import json
import subprocess
import textwrap
import wave
from pathlib import Path

SCRIPTS = Path("data/video_scripts.json")
AUDIO_MANIFEST = Path("data/audio_manifest.json")
CAPTION_MANIFEST = Path("data/caption_manifest.json")
BRAND_FILE = Path("data/brand_config.json")
OUTPUT_DIR = Path("output/videos")
TEXT_DIR = Path("output/tmp_text")
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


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


def text_file(folder, name, text):
    """Write overlay text to a file so FFmpeg never has to escape it."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def drawtext(path, color, size, y, box=False, enable=None):
    parts = [
        f"drawtext=fontfile='{escape_filter_path(FONT)}'",
        f"textfile='{escape_filter_path(path)}'",
        f"fontcolor={color}",
        f"fontsize={size}",
        "x=(w-text_w)/2",
        f"y={y}",
    ]
    if box:
        parts.append("box=1:boxcolor=black@0.35:boxborderw=18")
    if enable:
        parts.append(f"enable='{enable}'")
    return ":".join(parts)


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
    secondary = brand["colors"].get("secondary", primary)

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
        output_file = OUTPUT_DIR / f"iron_built_{index}.mp4"
        subtitle_path = escape_filter_path(caption_file)
        text_dir = TEXT_DIR / str(index)

        filters = [
            drawtext(text_file(text_dir, "brand", brand.get("name", "IRON BUILT")),
                     accent, 64, "150"),
        ]

        # Title, wrapped so it never runs off the screen.
        title_lines = textwrap.wrap(title, width=26)[:4]
        for line_number, line in enumerate(title_lines):
            filters.append(drawtext(
                text_file(text_dir, f"title_{line_number}", line),
                primary, 56, str(270 + line_number * 78),
                box=True,
            ))

        # Scene overlays (from the script's scene_plan), evenly timed.
        scenes = script.get("scene_plan", [])
        if scenes:
            slot = duration / len(scenes)
            for number, scene in enumerate(scenes):
                overlay = str(scene.get("text_overlay", "")).strip()
                if not overlay:
                    continue
                for line_number, line in enumerate(textwrap.wrap(overlay, width=20)[:3]):
                    filters.append(drawtext(
                        text_file(text_dir, f"scene_{number}_{line_number}", line),
                        accent, 76, str(760 + line_number * 96),
                        enable=f"between(t,{number * slot:.2f},{(number + 1) * slot:.2f})",
                    ))

        tagline = brand.get("tagline", "")
        if tagline:
            filters.append(drawtext(
                text_file(text_dir, "tagline", tagline), secondary, 40, "h-180"
            ))

        filters.append(
            # libass measures these styles on a 384x288 canvas, scaled to the video.
            f"subtitles='{subtitle_path}':"
            f"force_style='FontName=DejaVu Sans,Bold=1,"
            f"FontSize=11,PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00000000,BorderStyle=1,"
            f"Outline=1.5,Shadow=1,Alignment=2,"
            f"MarginL=20,MarginR=20,MarginV=75'"
        )
        video_filter = ",".join(filters)

        command = [
            "ffmpeg",
            "-y",
            "-f", "lavfi",
            "-i", f"color=c={background}:s={width}x{height}:r={fps}:d={duration}",
            "-i", str(audio_file),
            "-vf", video_filter,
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
