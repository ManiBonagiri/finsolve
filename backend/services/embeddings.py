"""
FinSolve Technologies — Embeddings Service
==========================================
Handles query embedding and similarity search against ChromaDB collections.
Matches the same embedding function used in ingest.py.
"""

import os
from pathlib import Path
from functools import lru_cache

os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"]     = "False"

import chromadb
from chromadb.utils import embedding_functions

# ── Config ────────────────────────────────────────────────────────────────────

BASE_DIR   = Path(__file__).parent.parent.parent
CHROMA_DIR = BASE_DIR / "embeddings"

TOP_K = 5  # Number of chunks to retrieve per query

DEPT_COLLECTIONS = {
    "finance":     "dept_finance",
    "hr":          "dept_hr",
    "marketing":   "dept_marketing",
    "engineering": "dept_engineering",
    "general":     "dept_general",
}

# ── Singleton Client ──────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_chroma_client() -> chromadb.PersistentClient:
    """Return a cached ChromaDB client."""
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


@lru_cache(maxsize=1)
def get_embedding_fn():
    """Return the same DefaultEmbeddingFunction used during ingestion."""
    return embedding_functions.DefaultEmbeddingFunction()


# ── Core Retrieval ────────────────────────────────────────────────────────────

def query_collection(collection_name: str, query: str, top_k: int = TOP_K) -> list[dict]:
    """
    Query a single ChromaDB collection and return ranked chunks.

    Returns:
        List of dicts: { text, source, dept, chunk_index, distance }
    """
    try:
        client       = get_chroma_client()
        embedding_fn = get_embedding_fn()

        collection = client.get_collection(
            name=collection_name,
            embedding_function=embedding_fn,
        )

        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        chunks = []
        docs      = results["documents"][0]
        metas     = results["metadatas"][0]
        distances = results["distances"][0]

        for doc, meta, dist in zip(docs, metas, distances):
            chunks.append({
                "text":        doc,
                "source":      meta.get("source", "unknown"),
                "dept":        meta.get("dept", "unknown"),
                "chunk_index": meta.get("chunk_index", 0),
                "distance":    round(dist, 4),   # Lower = more similar (cosine)
            })

        return chunks

    except Exception as e:
        print(f"[embeddings] Error querying '{collection_name}': {e}")
        return []


def retrieve_chunks(query: str, allowed_depts: list[str], top_k: int = TOP_K) -> list[dict]:
    """
    Retrieve relevant chunks from all departments the user is allowed to access.

    Args:
        query:         The user's natural language question.
        allowed_depts: List of department keys the user's role can access.
        top_k:         Chunks to pull per department.

    Returns:
        Merged, distance-sorted list of chunks across all allowed departments.
    """
    all_chunks = []

    # Always include general knowledge for every role
    depts_to_query = list(set(allowed_depts + ["general"]))

    for dept in depts_to_query:
        collection_name = DEPT_COLLECTIONS.get(dept)
        if not collection_name:
            print(f"[embeddings] Unknown dept key: '{dept}', skipping.")
            continue

        chunks = query_collection(collection_name, query, top_k=top_k)
        all_chunks.extend(chunks)

    # Sort by distance ascending (most relevant first)
    all_chunks.sort(key=lambda x: x["distance"])

    # Deduplicate by text content
    seen  = set()
    unique_chunks = []
    for chunk in all_chunks:
        key = chunk["text"][:80]   # First 80 chars as fingerprint
        if key not in seen:
            seen.add(key)
            unique_chunks.append(chunk)

    return unique_chunks


# ── Context Builder ───────────────────────────────────────────────────────────

def build_context_string(chunks: list[dict], max_chunks: int = 8) -> str:
    """
    Convert retrieved chunks into a formatted context string for the LLM prompt.

    Args:
        chunks:     Sorted list of chunk dicts from retrieve_chunks().
        max_chunks: Hard cap to avoid exceeding LLM context window.

    Returns:
        A formatted multi-section string ready to be injected into a prompt.
    """
    if not chunks:
        return "No relevant information found in the knowledge base."

    sections = []
    for i, chunk in enumerate(chunks[:max_chunks], 1):
        header = f"[Source {i}: {chunk['source']} | Dept: {chunk['dept'].upper()}]"
        sections.append(f"{header}\n{chunk['text']}")

    return "\n\n---\n\n".join(sections)


# ── Health Check ──────────────────────────────────────────────────────────────

def list_available_collections() -> list[str]:
    """Return all collection names currently in ChromaDB (for health checks)."""
    try:
        client = get_chroma_client()
        return [c.name for c in client.list_collections()]
    except Exception as e:
        print(f"[embeddings] Could not list collections: {e}")
        return []