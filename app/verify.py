"""Check an answer's citations before showing it to the user.

Why: even with a strict prompt, a model can still write [7] when there are
only four sources, skip citations, or mention "Section 12" from memory. This
check runs on every answer, and the answer is blocked if any problem is found.
It is plain Python with no model involved, so it is fast, free and repeatable,
and the evaluation step can reuse it to count bad citations.
"""

import re
from dataclasses import dataclass, field

from ingestion.store import Hit

# [1], [2] and also [1, 3] or [1][2]
CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
# "Section 11", "section 11A", "Sec. 11(2)", "s. 106"
SECTION_MENTION = re.compile(r"\b(?:section|sec\.|s\.)\s*(\d{1,3}[A-Z]?)", re.IGNORECASE)


@dataclass
class Verification:
    cited: list[int] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def cited_numbers(answer: str) -> list[int]:
    numbers = []
    for group in CITATION.findall(answer):
        for part in group.split(","):
            n = int(part)
            if n not in numbers:
                numbers.append(n)
    return numbers


def sections_in_sources(hits: list[Hit]) -> set[str]:
    """Every section number a retrieved passage is, or mentions."""
    found = {hit.section.upper() for hit in hits if hit.section}
    for hit in hits:
        found.update(m.upper() for m in SECTION_MENTION.findall(hit.text))
    return found


def verify(answer: str, hits: list[Hit]) -> Verification:
    result = Verification(cited=cited_numbers(answer))

    if not result.cited:
        result.problems.append("The answer has no citations.")

    for n in result.cited:
        if not 1 <= n <= len(hits):
            result.problems.append(f"Citation [{n}] does not match any retrieved source.")

    allowed = sections_in_sources(hits)
    for section in SECTION_MENTION.findall(answer):
        if section.upper() not in allowed:
            result.problems.append(
                f"The answer mentions Section {section}, which is not in the retrieved passages."
            )

    return result
