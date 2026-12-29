"""Print a Markdown summary of the run for the GitHub Actions summary page."""

import json
from pathlib import Path


def load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def main():
    trending = load("data/trending.json")
    review = load("data/review_manifest.json")
    published = load("data/publish_log.json")
    audio = {a["script_number"]: a for a in load("data/audio_manifest.json")}

    print("## Iron Built run summary\n")
    print(f"- Trending videos discovered: **{len(trending)}**")
    ready = sum(r.get("production_status") == "READY_FOR_REVIEW" for r in review)
    print(f"- Videos ready for review: **{ready}/{len(review)}**")
    print(f"- Videos uploaded to YouTube: **{sum(p.get('status') == 'UPLOADED' for p in published)}**\n")

    if review:
        print("| # | Title | Length | Voice | Status |")
        print("|---|---|---|---|---|")
        for r in review:
            a = audio.get(r["script_number"], {})
            title = str(r.get("title", "")).replace("|", "/")
            print(f"| {r['script_number']} | {title} | {a.get('duration_seconds', '?')}s "
                  f"| {a.get('tts_engine', '?')} | {r.get('production_status')} |")

    for p in published:
        if p.get("url"):
            print(f"\n- Uploaded ({p.get('privacy')}): {p['url']}")

    print("\nDownload the videos from **Artifacts** at the bottom of this page.")


if __name__ == "__main__":
    main()
