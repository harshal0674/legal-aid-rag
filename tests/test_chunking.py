from ingestion.chunking import chunk_by_section, split_long
from tests.fixtures import FAKE_ACT


def chunks():
    return chunk_by_section("fake", "Example Tenancy Act", "https://example.test", FAKE_ACT)


def test_one_chunk_per_section_and_table_of_contents_skipped():
    assert [c.section for c in chunks()] == ["1", "2", "2A"]


def test_headings_are_captured_without_trailing_full_stop():
    assert [c.heading for c in chunks()] == ["Short title", "Deposit kept by owner", "Return of deposit"]


def test_section_body_keeps_subsections_together():
    section_2 = chunks()[1]
    assert "(1) The owner may keep" in section_2.text
    assert "(2) The deposit is held in trust." in section_2.text
    assert "Return of deposit" not in section_2.text


def test_citation_names_act_and_section():
    assert chunks()[2].citation == "Example Tenancy Act, Section 2A (Return of deposit)"


def test_text_without_sections_gives_no_chunks():
    assert chunk_by_section("x", "X", "u", "just some text with no sections") == []


def test_long_section_is_split_into_parts_with_unique_ids():
    long_text = "5. Long section.—" + "\n".join(["word " * 50] * 30)
    parts = chunk_by_section("x", "X", "u", long_text)
    assert len(parts) > 1
    assert {p.section for p in parts} == {"5"}
    assert len({p.chunk_id for p in parts}) == len(parts)
    assert parts[1].citation.endswith("part 2")


def test_split_long_leaves_short_text_alone():
    assert split_long("short", max_chars=100) == ["short"]


def test_hyphen_inside_heading_is_not_mistaken_for_the_dash():
    text = "7. Sub-letting of premises.—No renter shall sub-let."
    [chunk] = chunk_by_section("x", "X", "u", text)
    assert chunk.heading == "Sub-letting of premises"
