"""Store and search section chunks in ChromaDB.

Why ChromaDB: it runs inside the Python process and saves to a local folder,
so there is no server to set up for step one. We pass our own embeddings in
instead of letting Chroma pick a model, which keeps the provider swappable
and avoids Chroma downloading a default model at runtime.
"""

from dataclasses import dataclass

import chromadb

from app.providers import Embedder
from ingestion.chunking import Chunk


@dataclass
class Hit:
    chunk_id: str
    citation: str
    url: str
    text: str
    distance: float
    section: str = ""


class SectionStore:
    def __init__(self, path: str | None, collection: str, embedder: Embedder):
        # path=None gives an in memory store, handy for tests.
        client = chromadb.PersistentClient(path=path) if path else chromadb.EphemeralClient()
        self.collection = client.get_or_create_collection(
            name=collection,
            embedding_function=None,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedder = embedder

    def add(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        # upsert, not add: running ingestion twice must not create duplicates.
        self.collection.upsert(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=self.embedder.embed_documents([c.text for c in chunks]),
            metadatas=[
                {
                    "source_id": c.source_id,
                    "title": c.title,
                    "url": c.url,
                    "section": c.section,
                    "heading": c.heading,
                    "citation": c.citation,
                }
                for c in chunks
            ],
        )
        return len(chunks)

    def count(self) -> int:
        return self.collection.count()

    def search(self, query: str, k: int = 4) -> list[Hit]:
        if self.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self.embedder.embed_query(query)],
            n_results=min(k, self.count()),
        )
        return [
            Hit(
                chunk_id=chunk_id,
                citation=meta["citation"],
                url=meta["url"],
                text=text,
                distance=distance,
                section=meta.get("section", ""),
            )
            for chunk_id, meta, text, distance in zip(
                result["ids"][0],
                result["metadatas"][0],
                result["documents"][0],
                result["distances"][0],
            )
        ]
