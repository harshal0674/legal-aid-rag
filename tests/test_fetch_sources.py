import json

from ingestion.fetch_sources import fetch_all

SOURCES = [
    {"id": "a", "title": "Act A", "url": "https://indiacode.nic.in/a.pdf", "filename": "a.pdf"},
    {"id": "b", "title": "Act B", "url": "https://indiacode.nic.in/b.pdf", "filename": "b.pdf"},
    {"id": "c", "title": "Act C", "url": "https://mohua.gov.in/c.pdf", "filename": "c.pdf"},
]


def fake_downloader(url):
    """Pretend the b.pdf link times out and the others work, without using the network."""
    if url.endswith("b.pdf"):
        raise TimeoutError("The read operation timed out")
    return b"%PDF fake bytes"


def setup(tmp_path):
    sources_path = tmp_path / "sources.json"
    sources_path.write_text(json.dumps(SOURCES))
    raw_dir = tmp_path / "raw"
    return sources_path, raw_dir


def test_one_failed_download_does_not_stop_the_others(tmp_path):
    sources_path, raw_dir = setup(tmp_path)
    failed = fetch_all(sources_path, raw_dir, downloader=fake_downloader)
    assert failed == ["Act B"]
    assert (raw_dir / "a.pdf").exists()
    assert (raw_dir / "c.pdf").exists()
    assert not (raw_dir / "b.pdf").exists()


def test_existing_files_are_not_downloaded_again(tmp_path):
    sources_path, raw_dir = setup(tmp_path)
    raw_dir.mkdir()
    for name in ("a.pdf", "b.pdf", "c.pdf"):
        (raw_dir / name).write_bytes(b"already here")

    def must_not_be_called(url):
        raise AssertionError("should not download")

    assert fetch_all(sources_path, raw_dir, downloader=must_not_be_called) == []
