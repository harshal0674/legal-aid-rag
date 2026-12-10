from app.providers import HashingEmbedder
from ingestion.chunking import chunk_by_section
from ingestion.store import SectionStore
from tests.fixtures import FAKE_ACT


def make_store(tmp_path):
    store = SectionStore(str(tmp_path), "test", HashingEmbedder())
    store.add(chunk_by_section("fake", "Example Tenancy Act", "https://example.test", FAKE_ACT))
    return store


def test_search_returns_the_relevant_section_first(tmp_path):
    hits = make_store(tmp_path).search("when must the owner return the deposit after renter leaves", k=2)
    assert hits[0].citation == "Example Tenancy Act, Section 2A (Return of deposit)"
    assert hits[0].url == "https://example.test"


def test_ingesting_twice_does_not_duplicate(tmp_path):
    store = make_store(tmp_path)
    store.add(chunk_by_section("fake", "Example Tenancy Act", "https://example.test", FAKE_ACT))
    assert store.count() == 3


def test_empty_store_returns_no_hits(tmp_path):
    assert SectionStore(str(tmp_path), "empty", HashingEmbedder()).search("anything") == []
