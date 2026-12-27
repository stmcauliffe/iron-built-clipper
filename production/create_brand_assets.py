
import json
from pathlib import Path

BRAND_FILE = Path("data/brand_config.json")

BRAND = {
    "name": "IRON BUILT",
    "tagline": "BUILT THROUGH ADVERSITY",
    "colors": {
        "background": "#101820",
        "primary": "#F2F2F2",
        "accent": "#D97732",
        "secondary": "#778899"
    },
    "video": {
        "width": 1080,
        "height": 1920,
        "format": "vertical",
        "frames_per_second": 30
    },
    "typography": {
        "font": "DejaVu Sans",
        "title_weight": "bold",
        "caption_weight": "bold"
    },
    "layout": {
        "brand_position": "top",
        "caption_position": "center",
        "tagline_position": "bottom"
    }
}

def main():
    BRAND_FILE.parent.mkdir(parents=True, exist_ok=True)

    BRAND_FILE.write_text(
        json.dumps(BRAND, indent=2),
        encoding="utf-8"
    )

    print("Iron Built brand configuration created.")
    print(f"Saved to: {BRAND_FILE}")

if __name__ == "__main__":
    main()
