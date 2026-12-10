"""Download the official PDFs listed in data/sources.json into data/raw.

Why a script and not committed PDFs: the Acts come straight from the
government sites, so anyone can check our copy against the original, and the
repo stays small. Run: python -m ingestion.fetch_sources
"""

import urllib.request
from pathlib import Path

from app.config import RAW_DIR, SOURCES_PATH
from ingestion.loaders import read_sources


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "legal-aid-rag"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def fetch_all(sources_path: Path = SOURCES_PATH, raw_dir: Path = RAW_DIR, downloader=download) -> list[str]:
    """Download each missing PDF. Returns the titles that failed.

    Why carry on after a failure: government sites are sometimes slow or down,
    and one bad link should not stop the other Acts from downloading.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    failed = []
    for source in read_sources(sources_path):
        target = raw_dir / source["filename"]
        if target.exists():
            print(f"Already have {target.name}")
            continue
        print(f"Downloading {source['title']} from {source['url']}")
        try:
            data = downloader(source["url"])
        except OSError as error:  # covers timeouts, HTTP errors and network errors
            print(f"  FAILED: {error}")
            failed.append(source["title"])
            continue
        # Write only after the whole file arrived, so a failure never leaves a broken PDF.
        target.write_bytes(data)

    if failed:
        print("\nThese downloads failed. Try again later, or open the link in a browser")
        print(f"and save the PDF in {raw_dir} with the filename from data/sources.json:")
        for title in failed:
            print(f"  {title}")
    return failed


if __name__ == "__main__":
    fetch_all()
