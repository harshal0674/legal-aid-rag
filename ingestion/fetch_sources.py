"""Download the official PDFs listed in data/sources.json into data/raw.

Why a script and not committed PDFs: the Acts come straight from the
government sites, so anyone can check our copy against the original, and the
repo stays small. Run: python -m ingestion.fetch_sources
"""

import urllib.request
from pathlib import Path

from app.config import RAW_DIR, SOURCES_PATH
from ingestion.loaders import read_sources


def fetch_all(sources_path: Path = SOURCES_PATH, raw_dir: Path = RAW_DIR) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for source in read_sources(sources_path):
        target = raw_dir / source["filename"]
        if target.exists():
            print(f"Already have {target.name}")
            continue
        print(f"Downloading {source['title']} from {source['url']}")
        request = urllib.request.Request(source["url"], headers={"User-Agent": "legal-aid-rag"})
        with urllib.request.urlopen(request, timeout=60) as response:
            target.write_bytes(response.read())


if __name__ == "__main__":
    fetch_all()
