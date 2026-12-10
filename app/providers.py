"""Embedding and LLM providers behind two tiny interfaces.

Why: the brief asks for a swappable provider. The rest of the code only
calls embed_documents, embed_query and generate, so moving from Gemini to
another model means writing one new class, nothing else.
"""

import hashlib
import math
import re
from typing import Protocol


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...


class GeminiEmbedder:
    """Gemini embeddings. Documents and queries use different task types,
    which Gemini tunes separately for better retrieval."""

    BATCH = 50

    def __init__(self, api_key: str, model: str):
        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model = model

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        from google.genai import types

        vectors = []
        for start in range(0, len(texts), self.BATCH):
            response = self.client.models.embed_content(
                model=self.model,
                contents=texts[start:start + self.BATCH],
                config=types.EmbedContentConfig(task_type=task_type),
            )
            vectors.extend(e.values for e in response.embeddings)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]


class GeminiLLM:
    def __init__(self, api_key: str, model: str):
        from google import genai
        from google.genai import types

        self.client = genai.Client(api_key=api_key)
        self.model = model
        # Low temperature: we want the model to stick to the retrieved text.
        self.config = types.GenerateContentConfig(temperature=0.1)

    def generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model, contents=prompt, config=self.config
        )
        return response.text or ""


class HashingEmbedder:
    """A tiny offline embedder: counts hashed words into a fixed size vector.

    It is much weaker than a real model, but it needs no network and no key,
    so tests are fast and repeatable. Never use it for real answers.
    """

    def __init__(self, dimensions: int = 256):
        self.dimensions = dimensions

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            index = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dimensions
            vector[index] += 1.0
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)
