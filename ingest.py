"""
FinSolve Technologies — Data Ingestion Pipeline
================================================
Uses ChromaDB's built-in embedding function — no manual model download needed.

Usage:
  python ingest.py
  python ingest.py --reset       # Wipe and re-ingest everything
  python ingest.py --dept hr     # Ingest only one department
"""

import os
import gc
import sys
import csv
import argparse
import time
from pathlib import Path

# Suppress ChromaDB telemetry warnings
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"]     = "False"

import chromadb
from chromadb.utils import embedding_functions

# ── Config ────────────────────────────────────────────────────────────────────

BASE_DIR    = Path(__file__).parent
DATA_DIR    = BASE_DIR / "data"
CHROMA_DIR  = BASE_DIR / "embeddings"

CHUNK_SIZE  = 300
CHUNK_OVERLAP = 30
BATCH_SIZE  = 16   # Small batches — safe on any machine

DEPARTMENTS = ["finance", "hr", "marketing", "engineering", "general"]

# ── Terminal colours ──────────────────────────────────────────────────────────

class C:
    CYAN  = "\033[96m"
    GREEN = "\033[92m"
    YELLOW= "\033[93m"
    RED   = "\033[91m"
    BOLD  = "\033[1m"
    DIM   = "\033[2m"
    RESET = "\033[0m"

def info(msg):    print(f"{C.CYAN}i  {msg}{C.RESET}", flush=True)
def success(msg): print(f"{C.GREEN}OK {msg}{C.RESET}", flush=True)
def warn(msg):    print(f"{C.YELLOW}!  {msg}{C.RESET}", flush=True)
def error(msg):   print(f"{C.RED}ERR {msg}{C.RESET}", flush=True)
def bold(msg):    print(f"{C.BOLD}{msg}{C.RESET}", flush=True)
def dim(msg):     print(f"{C.DIM}   {msg}{C.RESET}", flush=True)

# ── Step 1: Load Documents ────────────────────────────────────────────────────

def load_txt(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def load_csv(filepath: Path) -> str:
    lines = []
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        lines.append(f"Table: {filepath.stem}")
        lines.append(f"Columns: {', '.join(headers)}")
        lines.append("-" * 40)
        for row in reader:
            row_text = " | ".join(
                f"{k}: {v}" for k, v in row.items() if v and v.strip()
            )
            if row_text:
                lines.append(row_text)
    return "\n".join(lines)


def load_documents(dept: str) -> list:
    dept_path = DATA_DIR / dept
    if not dept_path.exists():
        warn(f"Folder not found: {dept_path}")
        return []

    documents = []
    files = sorted(list(dept_path.glob("*.txt")) + list(dept_path.glob("*.csv")))

    for filepath in files:
        try:
            if filepath.suffix == ".txt":
                content = load_txt(filepath)
            else:
                content = load_csv(filepath)

            if content:
                documents.append({
                    "filename": filepath.name,
                    "content":  content,
                    "dept":     dept,
                })
                dim(f"Loaded: {filepath.name} ({len(content):,} chars)")
        except Exception as e:
            error(f"Could not load {filepath.name}: {e}")

    return documents

# ── Step 2: Chunk Text ────────────────────────────────────────────────────────

def chunk_text(text: str) -> list:
    chunks = []
    start  = 0
    length = len(text)

    while start < length:
        end = min(start + CHUNK_SIZE, length)

        if end < length:
            bp = text.rfind("\n", start, end)
            if bp > start:
                end = bp

        chunk = text[start:end].strip()
        if len(chunk) > 30:
            chunks.append(chunk)

        next_start = end - CHUNK_OVERLAP
        if next_start <= start:
            next_start = end   # Prevent infinite loop
        start = next_start

    return chunks

# ── Step 3 & 4: Store in ChromaDB ────────────────────────────────────────────

def get_chroma_client():
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


def ingest_department(dept, client, embedding_fn, reset=False) -> dict:
    bold(f"\n{'─'*50}")
    bold(f"  Dept: {dept.upper()}")
    bold(f"{'─'*50}")

    info("Loading documents...")
    documents = load_documents(dept)
    if not documents:
        warn(f"Skipping {dept} — no documents found.")
        return {"dept": dept, "files": 0, "chunks": 0, "status": "skipped"}
    success(f"Loaded {len(documents)} file(s)")

    # Reset if requested
    if reset:
        try:
            client.delete_collection(name=f"dept_{dept}")
            info(f"Deleted old '{dept}' collection")
        except Exception:
            pass

    # Create collection with built-in embedding function
    collection = client.get_or_create_collection(
        name=f"dept_{dept}",
        embedding_function=embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )

    total_chunks = 0

    # Process one document at a time
    for doc_num, doc in enumerate(documents, 1):
        info(f"[{doc_num}/{len(documents)}] Processing: {doc['filename']}")

        chunks = chunk_text(doc["content"])
        if not chunks:
            warn(f"No chunks for {doc['filename']}, skipping.")
            continue

        dim(f"{len(chunks)} chunks created")

        # Store in small batches
        for i in range(0, len(chunks), BATCH_SIZE):
            batch_texts = chunks[i : i + BATCH_SIZE]
            batch_ids   = [
                f"{dept}_{doc['filename'].replace('.','_').replace(' ','_')}_{i+j}"
                for j in range(len(batch_texts))
            ]
            batch_meta  = [
                {"dept": dept, "source": doc["filename"], "chunk_index": i + j}
                for j in range(len(batch_texts))
            ]

            # ChromaDB handles embeddings automatically via embedding_fn
            collection.upsert(
                ids=batch_ids,
                documents=batch_texts,
                metadatas=batch_meta,
            )

            total_chunks += len(batch_texts)
            dim(f"Batch stored — total so far: {total_chunks} chunks")

        del chunks
        gc.collect()

    success(f"Done! {total_chunks} chunks stored in 'dept_{dept}' collection.")
    return {"dept": dept, "files": len(documents), "chunks": total_chunks, "status": "success"}

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="FinSolve Ingestion Pipeline")
    parser.add_argument("--reset", action="store_true", help="Wipe and re-ingest")
    parser.add_argument("--dept",  type=str, default=None, help="Single dept only")
    args = parser.parse_args()

    start_time = time.time()

    print(f"\n{C.BOLD}{C.CYAN}")
    print("=" * 50)
    print("   FinSolve RAG — Data Ingestion Pipeline")
    print("=" * 50)
    print(C.RESET, flush=True)

    # Use ChromaDB's built-in embedding function (all-MiniLM-L6-v2)
    # Downloads ~90MB once, then cached — no manual SentenceTransformer needed
    info("Setting up embedding function (may download model on first run)...")
    embedding_fn = embedding_functions.DefaultEmbeddingFunction()
    success("Embedding function ready!")

    info(f"Connecting to ChromaDB at: {CHROMA_DIR}")
    client = get_chroma_client()
    success("ChromaDB ready!")

    depts = [args.dept] if args.dept else DEPARTMENTS
    if args.dept and args.dept not in DEPARTMENTS:
        error(f"Unknown dept '{args.dept}'. Valid: {DEPARTMENTS}")
        sys.exit(1)

    if args.reset:
        warn("--reset: existing collections will be wiped.")

    results = []
    for dept in depts:
        result = ingest_department(dept, client, embedding_fn, reset=args.reset)
        results.append(result)
        gc.collect()

    # Final summary
    elapsed = time.time() - start_time
    print(f"\n{C.BOLD}{C.GREEN}")
    print("=" * 50)
    print("           INGESTION COMPLETE")
    print("=" * 50)
    total_files = total_chunks = 0
    for r in results:
        icon = "OK  " if r["status"] == "success" else "SKIP"
        print(f"  [{icon}] {r['dept']:<12} {r['files']:>2} files  {r['chunks']:>4} chunks")
        total_files  += r["files"]
        total_chunks += r["chunks"]
    print("-" * 50)
    print(f"  TOTAL        {total_files:>2} files  {total_chunks:>4} chunks")
    print(f"  Time taken: {elapsed:.1f}s")
    print("=" * 50)
    print(C.RESET, flush=True)

    success("ChromaDB is ready! Start the backend next:")
    info("uvicorn backend.main:app --reload --port 8000")


if __name__ == "__main__":
    main()