"""Generate narration audio (WAV) for each video script.

Free, offline text-to-speech only:
  1. Piper (natural-sounding neural voice) when the piper-tts package and a
     voice model are available. Set PIPER_MODEL to the .onnx voice file path.
  2. espeak-ng (robotic but always available) as an automatic fallback.

Outputs:
  output/audio/iron_built_<n>.wav
  data/audio_manifest.json
"""

import json
import os
import shutil
import subprocess
import wave
from pathlib import Path

INPUT_FILE = Path("data/video_scripts.json")
OUTPUT_DIR = Path("output/audio")
MANIFEST_FILE = Path("data/audio_manifest.json")
DEFAULT_PIPER_MODEL = Path("models/piper/en_US-ryan-medium.onnx")


def load_piper_voice():
    model = Path(os.environ.get("PIPER_MODEL", DEFAULT_PIPER_MODEL))
    if not model.exists():
        print(f"Piper voice not found at {model}; using espeak-ng.")
        return None
    try:
        try:
            from piper_tts import PiperVoice  # newer package name
        except ImportError:
            from piper import PiperVoice
        voice = PiperVoice.load(str(model))
        print(f"Using Piper voice: {model.name}")
        return voice
    except Exception as error:  # package missing or incompatible model
        print(f"Piper unavailable ({error}); using espeak-ng.")
        return None


def synthesize_piper(voice, text, output_file):
    with wave.open(str(output_file), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)


def synthesize_espeak(text, output_file):
    if not shutil.which("espeak-ng"):
        raise RuntimeError(
            "espeak-ng is not installed. In GitHub Actions it is installed "
            "by the 'Install production tools' step."
        )
    subprocess.run(
        ["espeak-ng", "-v", "en-us", "-s", "145", "-a", "170",
         "-w", str(output_file), text],
        check=True,
    )


def wav_duration(path):
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def narration_text(script):
    parts = list(script.get("narration", []))
    cta = script.get("closing_call_to_action")
    if cta:
        parts.append(cta)
    return " ".join(p.strip() for p in parts if str(p).strip())


def generate_audio(script, index, voice):
    text = narration_text(script)
    if not text:
        print(f"Skipping script {index}: no narration.")
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / f"iron_built_{index}.wav"

    engine = "espeak-ng"
    if voice is not None:
        try:
            synthesize_piper(voice, text, output_file)
            engine = "piper"
        except Exception as error:
            print(f"Piper failed for script {index} ({error}); using espeak-ng.")
            synthesize_espeak(text, output_file)
    else:
        synthesize_espeak(text, output_file)

    duration = wav_duration(output_file)
    print(f"Generated narration {output_file} ({duration:.1f}s, {engine})")

    return {
        "script_number": index,
        "audio_file": str(output_file),
        "duration_seconds": round(duration, 2),
        "tts_engine": engine,
        "status": "GENERATED",
    }


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing {INPUT_FILE}")

    scripts = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    voice = load_piper_voice()

    manifest = []
    for index, script in enumerate(scripts, start=1):
        result = generate_audio(script, index, voice)
        if result:
            manifest.append(result)

    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(manifest)} narration files.")


if __name__ == "__main__":
    main()
