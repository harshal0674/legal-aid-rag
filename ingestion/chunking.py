"""Split an Act into one chunk per section.

Why section based chunking: a legal answer must cite "Section 11", not
"characters 4000 to 5000". Indian Acts print each section body as
"11. Security deposit.—(1) ...", that is a number, a heading ending in a
full stop, then a dash. The table of contents at the top of an Act lists the
same "11. Security deposit." lines but without the dash, so requiring the
dash skips the table of contents.
"""

import re
from dataclasses import dataclass

# A line that starts with a section number like 11 or 11A, then a heading,
# then a full stop and a dash: ".-", ".—" (em dash) or ".–" (en dash).
# The full stop is required so a heading like "Sub-letting" is not cut at its hyphen.
SECTION_START = re.compile(
    r"^\s*(?P<number>\d{1,3}[A-Z]?)\.\s+(?P<heading>[A-Z][^\n]{1,200}?)\.\s*[—–-]",
    re.MULTILINE,
)

# Long sections are split so each chunk fits comfortably in the embedding model.
MAX_CHARS = 3000


@dataclass
class Chunk:
    source_id: str
    title: str
    url: str
    section: str
    heading: str
    part: int
    text: str

    @property
    def chunk_id(self) -> str:
        return f"{self.source_id}-s{self.section}-p{self.part}"

    @property
    def citation(self) -> str:
        label = f"{self.title}, Section {self.section} ({self.heading})"
        return label if self.part == 1 else f"{label}, part {self.part}"


def clean(text: str) -> str:
    """Normalise whitespace that PDF extraction tends to mangle."""
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_long(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Split on paragraph breaks so no piece is longer than max_chars where possible."""
    if len(text) <= max_chars:
        return [text]
    pieces, current = [], ""
    for paragraph in text.split("\n"):
        if current and len(current) + len(paragraph) + 1 > max_chars:
            pieces.append(current.strip())
            current = ""
        current += paragraph + "\n"
    if current.strip():
        pieces.append(current.strip())
    return pieces


def chunk_by_section(source_id: str, title: str, url: str, text: str) -> list[Chunk]:
    text = clean(text)
    matches = list(SECTION_START.finditer(text))
    chunks = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[match.start():end].strip()
        for part, piece in enumerate(split_long(body), start=1):
            chunks.append(
                Chunk(
                    source_id=source_id,
                    title=title,
                    url=url,
                    section=match.group("number"),
                    heading=match.group("heading").strip(),
                    part=part,
                    text=piece,
                )
            )
    return dedupe_ids(chunks)


def dedupe_ids(chunks: list[Chunk]) -> list[Chunk]:
    """If the same section number appears twice (for example in a schedule),
    bump the part number so every chunk id stays unique in the vector store."""
    seen = set()
    for chunk in chunks:
        while chunk.chunk_id in seen:
            chunk.part += 1
        seen.add(chunk.chunk_id)
    return chunks
