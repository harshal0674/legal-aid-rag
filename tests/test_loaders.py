import json
from urllib.parse import urlparse

from app.config import SOURCES_PATH
from ingestion.loaders import load_documents, read_sources

OFFICIAL_HOSTS = {"www.indiacode.nic.in", "indiacode.nic.in", "mohua.gov.in"}


def test_every_source_is_from_an_official_government_host():
    for source in read_sources(SOURCES_PATH):
        assert urlparse(source["url"]).hostname in OFFICIAL_HOSTS
        assert {"id", "title", "url", "filename"} <= source.keys()


def test_load_documents_reads_text_and_skips_missing(tmp_path, capsys):
    sources = [
        {"id": "a", "title": "A", "url": "https://indiacode.nic.in/a", "filename": "a.txt"},
        {"id": "b", "title": "B", "url": "https://indiacode.nic.in/b", "filename": "missing.txt"},
    ]
    (tmp_path / "sources.json").write_text(json.dumps(sources))
    (tmp_path / "a.txt").write_text("hello")

    docs = load_documents(tmp_path / "sources.json", tmp_path)

    assert [d.source_id for d in docs] == ["a"]
    assert docs[0].text == "hello"
    assert "Skipping B" in capsys.readouterr().out
