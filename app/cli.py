"""Command line entry point.

  python -m app.cli fetch                 download the official PDFs
  python -m app.cli ingest                chunk them and store in ChromaDB
  python -m app.cli ask "your question"   answer with citations
"""

import argparse

from app import config
from app.providers import GeminiEmbedder, GeminiLLM
from app.qa import answer_question, render
from ingestion.chunking import chunk_by_section
from ingestion.fetch_sources import fetch_all
from ingestion.loaders import load_documents
from ingestion.store import SectionStore


def make_store() -> SectionStore:
    embedder = GeminiEmbedder(config.gemini_api_key(), config.GEMINI_EMBED_MODEL)
    return SectionStore(str(config.CHROMA_DIR), config.COLLECTION, embedder)


def ingest() -> None:
    store = make_store()
    for doc in load_documents(config.SOURCES_PATH, config.RAW_DIR):
        chunks = chunk_by_section(doc.source_id, doc.title, doc.url, doc.text)
        if not chunks:
            print(f"WARNING: no sections found in {doc.title}. Check the PDF text.")
            continue
        store.add(chunks)
        print(f"{doc.title}: stored {len(chunks)} section chunks")
    print(f"Total chunks in store: {store.count()}")


def ask(question: str) -> None:
    llm = GeminiLLM(config.gemini_api_key(), config.GEMINI_MODEL)
    print(render(answer_question(question, make_store(), llm)))


def main() -> None:
    parser = argparse.ArgumentParser(description="LegalAid RAG command line")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch")
    sub.add_parser("ingest")
    ask_parser = sub.add_parser("ask")
    ask_parser.add_argument("question")
    args = parser.parse_args()

    if args.command == "fetch":
        fetch_all()
    elif args.command == "ingest":
        ingest()
    else:
        ask(args.question)


if __name__ == "__main__":
    main()
