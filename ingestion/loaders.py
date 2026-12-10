"""Load legal documents from disk.

Why: every document must come from an official source, so each file is
paired with an entry in data/sources.json that records where it came from.
That record travels with every chunk and becomes the citation.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class Document:
    source_id: str
    title: str
    url: str
    text: str


def read_sources(sources_path: Path) -> list[dict]:
    return json.loads(Path(sources_path).read_text(encoding="utf-8"))


def read_text(path: Path) -> str:
    """Return the plain text of a .pdf or .txt file."""
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8")


def load_documents(sources_path: Path, raw_dir: Path) -> list[Document]:
    """Load every source whose file exists. Missing files are skipped with a note."""
    documents = []
    for source in read_sources(sources_path):
        path = Path(raw_dir) / source["filename"]
        if not path.exists():
            print(f"Skipping {source['title']}: {path} not found. Run the fetch step first.")
            continue
        documents.append(
            Document(
                source_id=source["id"],
                title=source["title"],
                url=source["url"],
                text=read_text(path),
            )
        )
    return documents
