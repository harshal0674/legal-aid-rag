"""Answer a question using only retrieved sections, with numbered citations.

Why numbered sources: the model only has to write [1] or [2], which is easy
to get right, and our own code (not the model) turns each number into the
exact Act and section. The model never types a section number itself, so it
cannot invent one in the citation list.
"""

from dataclasses import dataclass

from app.providers import LLM
from ingestion.store import Hit, SectionStore

DISCLAIMER = "This is legal information, not legal advice."
NOT_COVERED = (
    "The loaded documents do not cover this question. Please consult a lawyer "
    "or your District Legal Services Authority (DLSA)."
)

PROMPT = """You are a legal information assistant for tenants in India.
Answer the question using ONLY the numbered sources below.
Rules:
1. After every legal statement, cite the source number in square brackets, like [1].
2. Do not mention any Act, section, case or deadline that is not in the sources.
3. If the sources do not answer the question, reply exactly: NOT_COVERED
4. Use plain, simple English.

Sources:
{sources}

Question: {question}
Answer:"""


@dataclass
class Answer:
    text: str
    sources: list[Hit]


def format_sources(hits: list[Hit]) -> str:
    return "\n\n".join(f"[{i}] {hit.citation}\n{hit.text}" for i, hit in enumerate(hits, start=1))


def answer_question(question: str, store: SectionStore, llm: LLM, k: int = 4) -> Answer:
    hits = store.search(question, k=k)
    if not hits:
        return Answer(text=NOT_COVERED, sources=[])
    reply = llm.generate(PROMPT.format(sources=format_sources(hits), question=question)).strip()
    if not reply or "NOT_COVERED" in reply:
        return Answer(text=NOT_COVERED, sources=[])
    return Answer(text=reply, sources=hits)


def render(answer: Answer) -> str:
    lines = [answer.text, ""]
    if answer.sources:
        lines.append("Sources:")
        for i, hit in enumerate(answer.sources, start=1):
            lines.append(f"  [{i}] {hit.citation}")
            lines.append(f"      {hit.url}")
        lines.append("")
    lines.append(DISCLAIMER)
    return "\n".join(lines)
