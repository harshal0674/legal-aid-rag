"""Answer a question using only retrieved sections, with numbered citations.

Why numbered sources: the model only has to write [1] or [2], which is easy
to get right, and our own code (not the model) turns each number into the
exact Act and section. The model never types a section number itself, so it
cannot invent one in the citation list.
"""

from dataclasses import dataclass, field

from app.providers import LLM
from app.verify import verify
from ingestion.store import Hit, SectionStore

DISCLAIMER = "This is legal information, not legal advice."
BLOCKED = (
    "I could not verify the citations in the answer, so I am not showing it. "
    "Please consult a lawyer or your District Legal Services Authority (DLSA)."
)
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
    cited: list[int] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def format_sources(hits: list[Hit]) -> str:
    return "\n\n".join(f"[{i}] {hit.citation}\n{hit.text}" for i, hit in enumerate(hits, start=1))


def answer_question(question: str, store: SectionStore, llm: LLM, k: int = 4) -> Answer:
    hits = store.search(question, k=k)
    if not hits:
        return Answer(text=NOT_COVERED, sources=[])
    reply = llm.generate(PROMPT.format(sources=format_sources(hits), question=question)).strip()
    if not reply or "NOT_COVERED" in reply:
        return Answer(text=NOT_COVERED, sources=[])
    check = verify(reply, hits)
    if not check.ok:
        # Block rather than show a possibly wrong legal claim. Keep the reasons
        # so the user (and later the logs and evaluation) can see why.
        return Answer(text=BLOCKED, sources=[], problems=check.problems)
    return Answer(text=reply, sources=hits, cited=check.cited)


def render(answer: Answer) -> str:
    lines = [answer.text, ""]
    if answer.problems:
        lines.append("Problems found:")
        lines.extend(f"  {problem}" for problem in answer.problems)
        lines.append("")
    if answer.cited:
        # Only list the sources the answer actually used, keeping their numbers.
        lines.append("Sources:")
        for n in answer.cited:
            hit = answer.sources[n - 1]
            lines.append(f"  [{n}] {hit.citation}")
            lines.append(f"      {hit.url}")
        lines.append("")
    lines.append(DISCLAIMER)
    return "\n".join(lines)
