import argparse
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Dict

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass
class Chunk:
    path: str
    chunk_id: int
    text: str


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def split_chunks(text: str, size: int = 900, overlap: int = 150) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def discover_files(root: Path) -> List[Path]:
    files = []
    memory_md = root / "MEMORY.md"
    if memory_md.exists():
        files.append(memory_md)
    mem_dir = root / "memory"
    if mem_dir.exists():
        files.extend(sorted(mem_dir.glob("*.md")))
    return files


def build_index(workspace: Path, out_dir: Path, model_name: str):
    files = discover_files(workspace)
    if not files:
        raise RuntimeError("No memory files found (MEMORY.md or memory/*.md).")

    chunks: List[Chunk] = []
    for f in files:
        content = read_text(f)
        for i, c in enumerate(split_chunks(content)):
            chunks.append(Chunk(path=str(f), chunk_id=i, text=c))

    if not chunks:
        raise RuntimeError("No chunks generated from memory files.")

    model = SentenceTransformer(model_name)
    texts = [c.text for c in chunks]
    emb = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    emb = np.array(emb, dtype=np.float32)

    dim = emb.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(emb)

    out_dir.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(out_dir / "memory.faiss"))

    meta = [c.__dict__ for c in chunks]
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "index_info.json").write_text(
        json.dumps(
            {
                "created_at": datetime.utcnow().isoformat() + "Z",
                "workspace": str(workspace),
                "model": model_name,
                "chunks": len(chunks),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Indexed {len(chunks)} chunks from {len(files)} files into {out_dir}")


def search_index(index_dir: Path, query: str, top_k: int, model_name: str):
    idx_path = index_dir / "memory.faiss"
    meta_path = index_dir / "metadata.json"
    if not idx_path.exists() or not meta_path.exists():
        raise RuntimeError("Index not found. Run `index` first.")

    index = faiss.read_index(str(idx_path))
    metadata: List[Dict] = json.loads(meta_path.read_text(encoding="utf-8"))

    model = SentenceTransformer(model_name)
    q = model.encode([query], normalize_embeddings=True, show_progress_bar=False)
    q = np.array(q, dtype=np.float32)

    scores, ids = index.search(q, top_k)
    results = []
    for score, idx in zip(scores[0], ids[0]):
        if idx < 0:
            continue
        m = metadata[idx]
        results.append(
            {
                "score": float(score),
                "path": m["path"],
                "chunk_id": m["chunk_id"],
                "text": m["text"],
            }
        )
    print(json.dumps(results, ensure_ascii=False, indent=2))


def create_handoff(output: Path, objective: str, status: str, next_step: str, decisions: str, tech_log: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    body = f"""# Handoff Summary

Generated: {ts}

## Objective
{objective}

## Current Status
{status}

## Key Decisions
{decisions}

## Next Step
{next_step}

## Technical Log Reference
{tech_log}
"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(body, encoding="utf-8")
    print(f"Handoff written to {output}")


def main():
    parser = argparse.ArgumentParser(description="Local semantic memory + handoff utility")
    parser.add_argument("--workspace", default=str(Path.cwd()), help="Workspace path containing MEMORY.md and memory/*.md")
    parser.add_argument("--index-dir", default="index_store", help="Directory to store FAISS index + metadata")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="SentenceTransformer model")

    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("index", help="Build/rebuild semantic index")

    s = sub.add_parser("search", help="Search semantic memory")
    s.add_argument("query", help="Search query")
    s.add_argument("--top-k", type=int, default=5)

    h = sub.add_parser("handoff", help="Create compact handoff summary")
    h.add_argument("--output", default="handoff/latest.md")
    h.add_argument("--objective", required=True)
    h.add_argument("--status", required=True)
    h.add_argument("--next-step", required=True)
    h.add_argument("--decisions", required=True)
    h.add_argument("--tech-log", default="history/see-latest.md")

    args = parser.parse_args()
    workspace = Path(args.workspace)
    index_dir = Path(args.index_dir)

    if args.cmd == "index":
        build_index(workspace, index_dir, args.model)
    elif args.cmd == "search":
        search_index(index_dir, args.query, args.top_k, args.model)
    elif args.cmd == "handoff":
        create_handoff(Path(args.output), args.objective, args.status, args.next_step, args.decisions, args.tech_log)


if __name__ == "__main__":
    main()
