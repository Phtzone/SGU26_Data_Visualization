"""Download open-license Wikimedia Commons reference visuals into assets/images/."""
from __future__ import annotations

import json
from pathlib import Path
import urllib.parse
import urllib.request

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "assets" / "images"
API_URL = "https://commons.wikimedia.org/w/api.php"
HEADERS = {
    "User-Agent": "SGU26-DataVisualization-AcademicProject/1.0 (https://github.com/; educational-use)"
}

TARGETS = [
    (
        "File:Vietnam PVOUT Photovoltaic-power-potential-map GlobalSolarAtlas World-Bank-Esmap-Solargis.png",
        "vietnam_solar_potential_solargis.png",
        1000,
    ),
    (
        "File:Bạc Liêu windpower farm.jpg",
        "vietnam_wind_baclieu.jpg",
        1200,
    ),
    (
        "File:Nhà máy nhiệt điện Mông Dương.png",
        "vietnam_coal_mongduong.png",
        1200,
    ),
]


def query_imageinfo(title: str, width: int) -> dict:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": str(width),
            "format": "json",
        }
    )
    req = urllib.request.Request(f"{API_URL}?{params}", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise RuntimeError(f"No imageinfo for {title}: {page}")
    return page["imageinfo"][0]


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# Nguồn và Bản quyền Hình ảnh (Image Attributions)\n"]
    for title, filename, width in TARGETS:
        info = query_imageinfo(title, width)
        dl_url = info.get("thumburl") or info["url"]
        dest = OUT_DIR / filename
        download(dl_url, dest)
        meta = info.get("extmetadata", {})
        license_name = meta.get("LicenseShortName", {}).get("value", "Wikimedia Commons")
        artist = meta.get("Artist", {}).get("value", "Unknown")
        desc_url = info.get("descriptionurl", "")
        print(f"Downloaded {filename} ({dest.stat().st_size:,} bytes) | License: {license_name}")
        lines.append(f"- **`{filename}`** — {title} | Giấy phép: `{license_name}` | Nguồn: {desc_url}")
    (OUT_DIR / "ATTRIBUTION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
