from app.verify import cited_numbers, verify
from ingestion.store import Hit


def hit(section, text):
    return Hit(chunk_id=f"x-s{section}", citation=f"Example Act, Section {section}",
               url="u", text=text, distance=0.1, section=section)


HITS = [
    hit("2", "2. Deposit kept by owner.—The owner may keep a deposit."),
    hit("2A", "2A. Return of deposit.—Subject to section 9, the owner shall return it."),
]


def test_good_answer_passes():
    result = verify("The owner must return the deposit [2]. Section 2A says so [2].", HITS)
    assert result.ok
    assert result.cited == [2]


def test_answer_without_citations_is_blocked():
    assert verify("The owner must return the deposit.", HITS).problems == [
        "The answer has no citations."
    ]


def test_citation_number_out_of_range_is_blocked():
    result = verify("Return it [3].", HITS)
    assert not result.ok
    assert "Citation [3]" in result.problems[0]


def test_invented_section_is_blocked():
    result = verify("Under Section 21 the owner pays interest [1].", HITS)
    assert not result.ok
    assert "Section 21" in result.problems[0]


def test_section_mentioned_inside_a_retrieved_passage_is_allowed():
    assert verify("This is subject to section 9 [2].", HITS).ok


def test_grouped_citations_are_read():
    assert cited_numbers("A [1, 2]. B [2][1].") == [1, 2]
