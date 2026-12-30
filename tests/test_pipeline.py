"""End-to-end test: run every pipeline step on sample data (no API calls)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    "discovery/trending.py",
    "analysis/rank_trends.py",
    "analysis/build_content_queue.py",
    "production/generate_scripts.py",
    "production/create_brand_assets.py",
    "production/generate_audio.py",
    "production/generate_captions.py",
    "production/render_video.py",
    "production/quality_check.py",
    "publishing/upload_youtube.py",
    "production/summary.py",
]


@pytest.fixture(scope="module")
def workdir(tmp_path_factory):
    work = tmp_path_factory.mktemp("run")
    env = {**os.environ, "IRON_BUILT_SAMPLE": "1", "MAX_VIDEOS": "2", "AUTO_PUBLISH": ""}
    env.pop("YOUTUBE_API_KEY", None)
    for step in STEPS:
        result = subprocess.run(
            [sys.executable, str(ROOT / step)], cwd=work, env=env,
            capture_output=True, text=True,
        )
        assert result.returncode == 0, f"{step} failed:\n{result.stdout}\n{result.stderr}"
    return work


def load(workdir, name):
    return json.loads((workdir / "data" / name).read_text(encoding="utf-8"))


def test_all_expected_files_exist():
    for step in STEPS:
        assert (ROOT / step).is_file(), f"missing {step}"


def test_queue_and_scripts(workdir):
    assert len(load(workdir, "content_queue.json")) == 2
    scripts = load(workdir, "video_scripts.json")
    assert len(scripts) == 2
    assert all(s["narration"] for s in scripts)


def test_audio_and_captions(workdir):
    audio = load(workdir, "audio_manifest.json")
    assert len(audio) == 2
    for item in audio:
        assert (workdir / item["audio_file"]).stat().st_size > 1000
        assert item["duration_seconds"] > 5
    captions = load(workdir, "caption_manifest.json")
    srt = (workdir / captions[0]["caption_file"]).read_text(encoding="utf-8")
    assert "-->" in srt


def test_videos_render_and_pass_quality(workdir):
    review = load(workdir, "review_manifest.json")
    assert len(review) == 2
    for item in review:
        assert item["production_status"] == "READY_FOR_REVIEW", item
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
             "-of", "json", str(workdir / item["video_file"])],
            capture_output=True, text=True, check=True,
        )
        streams = json.loads(probe.stdout)["streams"]
        video = next(s for s in streams if s["codec_type"] == "video")
        assert (video["width"], video["height"]) == (1080, 1920)
        assert any(s["codec_type"] == "audio" for s in streams)


def test_live_discovery_without_key_gives_clear_error(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("YOUTUBE_API_KEY", "IRON_BUILT_SAMPLE")}
    result = subprocess.run(
        [sys.executable, str(ROOT / "discovery/trending.py")], cwd=tmp_path, env=env,
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "YOUTUBE_API_KEY is not set" in result.stderr


def test_youtube_error_explanations():
    sys.path.insert(0, str(ROOT / "discovery"))
    import trending
    body = json.dumps({"error": {"message": "x", "errors": [{"reason": "quotaExceeded"}]}})
    assert "quota" in trending.explain_error(body).lower()


def test_upload_metadata_is_safe_by_default():
    sys.path.insert(0, str(ROOT / "publishing"))
    import upload_youtube
    meta = upload_youtube.build_metadata({"title": "T" * 200, "tags": ["a"]}, "private")
    assert len(meta["snippet"]["title"]) <= 100
    assert meta["status"]["privacyStatus"] == "private"
