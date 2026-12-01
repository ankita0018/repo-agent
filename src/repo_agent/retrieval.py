"""Retrieval with embeddings: find repo chunks by MEANING, not exact words.

    "what Python version?"  ──embed──►  [0.12, -0.40, ...]  ┐
                                                            ├─ cosine similarity → closest chunks
    pyproject.toml lines    ──embed──►  [0.10, -0.38, ...]  ┘

An embedding is a list of numbers (768 here). Texts with similar meaning get similar numbers,
so "Python version" lands near `requires-python = ">=3.12"` even though the words differ.
"""
import math
import os

import httpx

from repo_agent.tools import ROOT, iter_repo_files

EMBED_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "nomic-embed-text"
CHUNK_LINES = 20   # each file is cut into pieces of this many lines
TOP_K = 4          # how many chunks to put in front of the model

_index: list[tuple[str, list[float]]] | None = None  # (chunk text, its vector), built once


def embed(texts: list[str]) -> list[list[float]]:
    resp = httpx.post(EMBED_URL, json={"model": EMBED_MODEL, "input": texts}, timeout=300)
    return resp.json()["embeddings"]


def chunk_repo() -> list[str]:
    """Cut every readable file into 20-line pieces, each labelled with its path and lines."""
    chunks = []
    for rel in iter_repo_files():
        try:
            with open(os.path.join(ROOT, rel), errors="ignore") as f:
                lines = f.readlines()
        except OSError:
            continue
        for start in range(0, len(lines), CHUNK_LINES):
            body = "".join(lines[start:start + CHUNK_LINES]).strip()
            if body:
                chunks.append(f"{rel} (lines {start + 1}-{start + CHUNK_LINES}):\n{body}")
    return chunks


def build_index() -> list[tuple[str, list[float]]]:
    chunks = chunk_repo()
    # nomic-embed-text wants a task prefix: "search_document" for what we store...
    vectors = embed(["search_document: " + c for c in chunks])
    return list(zip(chunks, vectors))


def cosine(a: list[float], b: list[float]) -> float:
    """1.0 = same direction (same meaning), 0 = unrelated."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def retrieve(question: str, k: int = TOP_K) -> list[tuple[float, str]]:
    global _index
    if _index is None:
        _index = build_index()
    q = embed(["search_query: " + question])[0]  # ...and "search_query" for what we ask
    scored = sorted(((cosine(q, v), c) for c, v in _index), reverse=True)
    return scored[:k]
