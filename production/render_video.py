
import json
import subprocess
from pathlib import Path

INPUT_FILE = Path("data/video_scripts.json")
OUTPUT_DIR = Path("output/videos")

WIDTH = 1080
HEIGHT = 1920
FPS = 30

def make_video(script, index):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    title = script.get("title", "Iron Built")
    narration = " ".join(script.get("narration", []))

    # Create a simple original text-based video.
    safe_title = title.replace(":", " ").replace("'", "")

    output_file = OUTPUT_DIR / f"iron_built_{index}.mp4"

    command = [
        "ffmpeg",
        "-y",
        "-f", "lavfi",
        "-i", "color=c=black:s=1080x1920:d=15:r=30",
        "-vf",
        (
            "drawtext=text='IRON BUILT':"
            "fontcolor=white:fontsize=58:"
            "x=(w-text_w)/2:y=220,"
            f"drawtext=text='{safe_title[:55]}':"
            "fontcolor=white:fontsize=48:"
            "x=(w-text_w)/2:y=(h-text_h)/2"
        ),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-an",
        str(output_file)
    ]

    subprocess.run(command, check=True)

    print(f"Created video: {output_file}")
    print(f"Script narration prepared: {narration[:100]}")

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        scripts = json.load(file)

    for index, script in enumerate(scripts, start=1):
        make_video(script, index)

    print(f"Finished rendering {len(scripts)} videos.")

if __name__ == "__main__":
    main()
