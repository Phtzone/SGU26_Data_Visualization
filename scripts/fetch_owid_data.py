from __future__ import annotations

import argparse
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / ".tmp" / "latest-owid"

OWID_SOURCES: dict[str, str] = {
    "owid-co2-data.csv": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
    "owid-energy-data.csv": "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv",
}


def download_file(url: str, destination: Path, timeout: int = 120) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, stream=True, timeout=timeout)
    response.raise_for_status()
    total_bytes = 0
    with destination.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1024 * 128):
            if chunk:
                handle.write(chunk)
                total_bytes += len(chunk)
    return total_bytes


def fetch_all_owid_data(output_dir: Path = RAW_DATA_DIR, force: bool = False) -> dict[str, Path]:
    downloaded: dict[str, Path] = {}
    for filename, url in OWID_SOURCES.items():
        target = output_dir / filename
        if target.exists() and target.stat().st_size > 0 and not force:
            print(f"[SKIP] {target.name} already exists ({target.stat().st_size:,} bytes)")
            downloaded[filename] = target
            continue
        print(f"[FETCH] Downloading {filename} ...")
        size = download_file(url, target)
        print(f"[OK] Saved {target} ({size:,} bytes)")
        downloaded[filename] = target
    return downloaded


def main() -> int:
    parser = argparse.ArgumentParser(description="Download official OWID CO2 & Energy datasets.")
    parser.add_argument("--output-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--force", action="store_true", help="Re-download even if files already exist.")
    args = parser.parse_args()
    fetch_all_owid_data(output_dir=args.output_dir, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
