import pytest

from app import config
from app.providers import HashingEmbedder
from app.qa import DISCLAIMER, NOT_COVERED, answer_question, render
from ingestion.chunking import chunk_by_section
from ingestion.store import SectionStore
from tests.fixtures import FAKE_ACT


class FakeLLM:
    """Records the prompt and returns a fixed reply, so no API call is made."""

    def __init__(self, reply):
        self.reply = reply
        self.prompt = None

    def generate(self, prompt):
        self.prompt = prompt
        return self.reply


@pytest.fixture
def store(tmp_path):
    s = SectionStore(str(tmp_path), "qa_test", HashingEmbedder())
    s.add(chunk_by_section("fake", "Example Tenancy Act", "https://example.test", FAKE_ACT))
    return s


def test_prompt_contains_numbered_sources_and_question(store):
    llm = FakeLLM("The owner must return it [1].")
    answer_question("return of deposit", store, llm, k=2)
    assert "[1] Example Tenancy Act, Section" in llm.prompt
    assert "Question: return of deposit" in llm.prompt


def test_render_lists_sources_and_disclaimer(store):
    answer = answer_question("return of deposit", store, FakeLLM("Return it [1]."), k=2)
    output = render(answer)
    assert "Sources:" in output
    assert "[1] Example Tenancy Act, Section" in output
    assert output.endswith(DISCLAIMER)


def test_model_saying_not_covered_gives_safe_reply(store):
    answer = answer_question("divorce law", store, FakeLLM("NOT_COVERED"))
    assert answer.text == NOT_COVERED
    assert answer.sources == []


def test_empty_store_does_not_call_the_model(tmp_path):
    llm = FakeLLM("should not be used")
    answer = answer_question("anything", SectionStore(str(tmp_path), "none", HashingEmbedder()), llm)
    assert answer.text == NOT_COVERED
    assert llm.prompt is None


def test_missing_api_key_gives_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        config.gemini_api_key()


def test_answer_with_invented_section_is_blocked(store):
    answer = answer_question("return of deposit", store, FakeLLM("Section 99 says return it [1]."), k=2)
    assert answer.sources == []
    assert "Section 99" in answer.problems[0]
    output = render(answer)
    assert "could not verify the citations" in output
    assert "Problems found:" in output


def test_only_cited_sources_are_listed(store):
    answer = answer_question("return of deposit", store, FakeLLM("Return it [2]."), k=2)
    output = render(answer)
    assert "[2] Example Tenancy Act" in output
    assert "[1] Example Tenancy Act" not in output
