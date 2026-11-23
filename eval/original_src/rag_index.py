#!/usr/bin/env python3
"""Vector index over ``chunks.json`` for the baseball hitting RAG.

Offline (once, and again whenever ``chunks.json`` changes)::

    python src/rag_index.py build

This embeds every child chunk and writes ``rag_store/``:

* ``embeddings.npy``: one L2-normalized float32 row per child.
* ``manifest.json``: embedding model, vector dimensions, corpus version
  (SHA-256 of ``chunks.json``), the child-ID order of the rows, and build time.

Parents are not embedded. They stay in ``chunks.json`` and are attached to
search results as context.

At query time ``RagIndex.load()`` checks the manifest against the current
``chunks.json`` and the configured embedding model. Any difference raises
``IndexMismatch`` so the agent can say "rebuild the index" instead of quietly
returning wrong passages. ``RagIndex.search()`` embeds the query, ranks the
children, expands them to their parents, de-duplicates by parent, and returns
excerpts with evidence IDs and source locators.

Try a query from the command line::

    python src/rag_index.py query "How do I hit a high pitch?" --type drill
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
DEFAULT_CHUNKS = PROJECT_ROOT / "chunks.json"
DEFAULT_INDEX_DIR = PROJECT_ROOT / "rag_store"

INDEX_FORMAT = "baseball-rag-index/1"
DEFAULT_EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "text-embedding-3-small")
EMBED_BATCH = 96

# A child must score at least this (cosine similarity) to count as evidence.
# Measured with text-embedding-3-small on 2026-11-17: all 210 golden questions
# scored 0.354-0.752 (median 0.566); unrelated questions (cooking, weather,
# geography, a firewall request) scored 0.11-0.26. Questions from a nearby
# domain (pitching a curveball 0.70, golf swing 0.47) score like real ones, so
# this threshold only screens out the unrelated; the agent's prompt must still
# check that the passages actually answer the question.
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.30"))
# A parent is returned whole when it is this short; otherwise only the
# matching children are returned, to keep the LLM context small.
PARENT_CONTEXT_MAX_WORDS = 450
CANDIDATE_MULTIPLIER = 6

CONTENT_TYPES = ("mechanics", "player_breakdown", "example", "drill")
LEVELS = ("youth", "high_school", "adult_amateur")
EXAMPLE_RE = re.compile(r"\b(example|case study|comparison)\b", re.I)
MECHANICS_RE = re.compile(r"\b(mechanic|mechanism|swing|stance|approach|load|hands?|barrel)\w*", re.I)

# User words -> the equipment names RAG_chunk.py writes into chunks.json.
EQUIPMENT_SYNONYMS = {
    "tee": "batting tee", "tees": "batting tee", "batting tee": "batting tee", "t": "batting tee",
    "net": "hitting net", "nets": "hitting net", "hitting net": "hitting net", "screen": "hitting net",
    "pvc": "PVC pipe", "pipe": "PVC pipe", "pvc pipe": "PVC pipe",
    "tennis ball": "tennis ball", "tennis balls": "tennis ball",
    "basketball": "basketball", "basketballs": "basketball",
    "bosu": "BOSU ball", "bosu ball": "BOSU ball", "balance trainer": "BOSU ball",
    "soft ball": "soft training ball", "soft training ball": "soft training ball",
    "soft training balls": "soft training ball", "wiffle ball": "soft training ball",
    "wiffle balls": "soft training ball", "foam ball": "soft training ball",
    "mirror": "mirror",
    "baseball": "baseball", "baseballs": "baseball", "balls": "baseball", "ball": "baseball",
    "bat": "bat", "bats": "bat",
}


class IndexMismatch(RuntimeError):
    """The saved index does not match the corpus or the embedding model."""

    def __init__(self, reasons: list[str]):
        self.reasons = reasons
        super().__init__("; ".join(reasons))


# --------------------------------------------------------------------------
# OpenAI client and embeddings
# --------------------------------------------------------------------------
def load_env() -> None:
    """Load src/.env and ./.env explicitly (Streamlit changes the working dir)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for path in (SRC_DIR / ".env", PROJECT_ROOT / ".env"):
        if path.exists():
            load_dotenv(path, override=False)


def openai_client():
    from openai import OpenAI

    load_env()
    key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAPI_KEY")
    if not key:
        raise RuntimeError("No OpenAI key: set OPENAI_API_KEY (or OPENAPI_KEY) in src/.env")
    return OpenAI(api_key=key)


def embed_texts(client, texts: list[str], model: str, dimensions: int | None = None) -> np.ndarray:
    rows: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH):
        kwargs = {"model": model, "input": texts[i:i + EMBED_BATCH]}
        if dimensions:
            kwargs["dimensions"] = dimensions
        response = client.embeddings.create(**kwargs)
        rows.extend(item.embedding for item in sorted(response.data, key=lambda d: d.index))
    matrix = np.asarray(rows, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1, norms)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# Build (offline)
# --------------------------------------------------------------------------
def build_index(chunks_path: Path = DEFAULT_CHUNKS, index_dir: Path = DEFAULT_INDEX_DIR,
                model: str = DEFAULT_EMBEDDING_MODEL, dimensions: int | None = None,
                client=None) -> dict:
    corpus = json.loads(chunks_path.read_text(encoding="utf-8"))
    children = corpus["children"]
    texts = [c["embedding_text"] for c in children]
    client = client or openai_client()
    vectors = embed_texts(client, texts, model, dimensions)

    manifest = {
        "format": INDEX_FORMAT,
        "embedding_model": model,
        "dimensions": int(vectors.shape[1]),
        "requested_dimensions": dimensions,
        "normalized": True,
        "embedded_field": "embedding_text",
        "corpus_version": file_sha256(chunks_path),
        "corpus_file": chunks_path.name,
        "corpus_schema_version": corpus.get("schema_version"),
        "child_count": len(children),
        "parent_count": len(corpus["parents"]),
        "child_ids": [c["id"] for c in children],
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    index_dir.mkdir(parents=True, exist_ok=True)
    np.save(index_dir / "embeddings.npy", vectors)
    (index_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


# --------------------------------------------------------------------------
# Helpers for filters
# --------------------------------------------------------------------------
def name_key(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_text.lower())


def name_tokens(text: str) -> frozenset[str]:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return frozenset(t for t in re.split(r"[^a-z0-9]+", ascii_text.lower()) if t and t != "jr")


def normalize_equipment(items: list[str]) -> set[str]:
    out = set()
    for item in items:
        key = re.sub(r"\s+", " ", item.strip().lower())
        out.add(EQUIPMENT_SYNONYMS.get(key, EQUIPMENT_SYNONYMS.get(key.rstrip("s"), key)))
    return out


def content_types_for(child: dict, document: dict) -> list[str]:
    types = []
    headings = " ".join(child["heading_path"][1:] + child["subheadings"])
    if child["chunk_type"] == "drill":
        types.append("drill")
    if document.get("subject_player"):
        types.append("player_breakdown")
    if EXAMPLE_RE.search(headings):
        types.append("example")
    if child["chunk_type"] != "drill" and (not document.get("subject_player") or MECHANICS_RE.search(headings)):
        types.append("mechanics")
    return types


# --------------------------------------------------------------------------
# Query time
# --------------------------------------------------------------------------
@dataclass
class RagIndex:
    manifest: dict
    vectors: np.ndarray
    children: list[dict]  # in the same order as the rows of ``vectors``
    parents: dict[str, dict]
    documents: dict[str, dict]
    players: dict[str, dict]
    client: object = None

    # ---- loading and the mismatch check ---------------------------------
    @classmethod
    def load(cls, index_dir: Path = DEFAULT_INDEX_DIR, chunks_path: Path = DEFAULT_CHUNKS,
             expected_model: str | None = DEFAULT_EMBEDDING_MODEL, client=None) -> "RagIndex":
        manifest_path = index_dir / "manifest.json"
        vectors_path = index_dir / "embeddings.npy"
        if not manifest_path.exists() or not vectors_path.exists():
            raise IndexMismatch([f"no index in {index_dir}; run: python src/rag_index.py build"])
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        vectors = np.load(vectors_path)
        corpus = json.loads(chunks_path.read_text(encoding="utf-8"))

        reasons = []
        if manifest.get("format") != INDEX_FORMAT:
            reasons.append(f"index format {manifest.get('format')!r}, expected {INDEX_FORMAT!r}")
        if manifest.get("corpus_version") != file_sha256(chunks_path):
            reasons.append("chunks.json changed since the index was built (corpus_version differs)")
        if expected_model and manifest.get("embedding_model") != expected_model:
            reasons.append(f"index uses {manifest.get('embedding_model')!r}, "
                           f"query model is {expected_model!r}")
        if vectors.ndim != 2 or vectors.shape != (len(manifest.get("child_ids", [])), manifest.get("dimensions")):
            reasons.append(f"embeddings.npy shape {vectors.shape} does not match the manifest")
        by_id = {c["id"]: c for c in corpus["children"]}
        missing = [i for i in manifest.get("child_ids", []) if i not in by_id]
        if missing:
            reasons.append(f"{len(missing)} indexed children are not in chunks.json")
        if reasons:
            reasons.append("rebuild with: python src/rag_index.py build")
            raise IndexMismatch(reasons)

        documents = {d["doc_id"]: d for d in corpus["documents"]}
        children = []
        for child_id in manifest["child_ids"]:
            child = by_id[child_id]
            child["_content_types"] = content_types_for(child, documents[child["doc_id"]])
            children.append(child)
        return cls(manifest, vectors.astype(np.float32), children,
                   {p["id"]: p for p in corpus["parents"]}, documents, corpus.get("players", {}), client)

    def status(self) -> dict:
        m = self.manifest
        return {k: m.get(k) for k in ("embedding_model", "dimensions", "corpus_version",
                                       "child_count", "parent_count", "built_at")}

    # ---- query helpers ----------------------------------------------------
    def embed_query(self, text: str) -> np.ndarray:
        self.client = self.client or openai_client()
        vector = embed_texts(self.client, [text], self.manifest["embedding_model"],
                             self.manifest.get("requested_dimensions"))[0]
        if vector.shape[0] != self.manifest["dimensions"]:
            raise IndexMismatch([f"query vector has {vector.shape[0]} dimensions, "
                                 f"index has {self.manifest['dimensions']}"])
        return vector

    def resolve_player(self, name: str) -> str | None:
        """Map 'Ohtani', 'Ohtani Shohei' or 'Jung Hoo Lee' to the canonical name."""
        key, tokens = name_key(name), name_tokens(name)
        for canon, info in self.players.items():
            for candidate in [canon, *info.get("aliases", [])]:
                if key == name_key(candidate) or (len(tokens) > 1 and tokens == name_tokens(candidate)):
                    return canon
        return None

    # ---- search ------------------------------------------------------------
    def search(self, query: str, content_types: list[str] | None = None, player_name: str | None = None,
               player_level: str | None = None, available_equipment: list[str] | None = None,
               top_k: int = 5, min_score: float = MIN_SCORE) -> dict:
        notes = []
        mask = np.ones(len(self.children), dtype=bool)

        if content_types:
            wanted = set(content_types)
            mask &= np.array([bool(wanted & set(c["_content_types"])) for c in self.children])

        canonical = None
        if player_name:
            canonical = self.resolve_player(player_name)
            if not canonical:
                return {"status": "insufficient_evidence", "query": query,
                        "message": f"No passage in the index is about {player_name!r}.",
                        "indexed_players": sorted(n for n, p in self.players.items() if p.get("subject_doc_id")),
                        "corpus_version": self.manifest["corpus_version"]}
            mask &= np.array([any(p["name"] == canonical for p in (c["metadata"]["players"] or []))
                              for c in self.children])

        if player_level:
            # Passages that state a different level are dropped; passages that
            # state none are kept (the corpus records level as a gap).
            mask &= np.array([c["metadata"]["level"] in (None, player_level) for c in self.children])
            if not any(c["metadata"]["level"] for c in self.children):
                notes.append("No passage states a playing level; results are not level-specific.")

        if not mask.any():
            return {"status": "insufficient_evidence", "query": query,
                    "message": "No passage matches the requested filters.",
                    "corpus_version": self.manifest["corpus_version"]}

        scores = self.vectors @ self.embed_query(query)
        scores = np.where(mask, scores, -1.0)
        order = np.argsort(-scores)[: top_k * CANDIDATE_MULTIPLIER]
        candidates = [(float(scores[i]), self.children[i]) for i in order if scores[i] >= min_score]
        best = float(scores[order[0]]) if len(order) else None
        if not candidates:
            return {"status": "insufficient_evidence", "query": query,
                    "message": "The index has no passage close enough to this question.",
                    "best_score": round(best, 4) if best is not None else None, "min_score": min_score,
                    "corpus_version": self.manifest["corpus_version"]}

        # Expand to parents and de-duplicate: one result per parent section,
        # carrying every child of that section that matched.
        grouped: dict[str, list[tuple[float, dict]]] = {}
        for score, child in candidates:
            grouped.setdefault(child["parent_id"], []).append((score, child))
        have = normalize_equipment(available_equipment) if available_equipment is not None else None
        # Results stay in relevance order. Equipment is detected by keyword in
        # the source text, so it is reported for the agent to weigh, not used
        # to drop or reorder drills.
        results = [self._result(pid, hits, have) for pid, hits in grouped.items()][:top_k]
        if have is not None and any(r.get("equipment_missing") for r in results):
            notes.append("equipment_missing lists drill equipment the hitter did not say they have.")

        return {
            "status": "ok",
            "query": query,
            "filters": {"content_types": content_types, "player_name": canonical,
                        "player_level": player_level, "available_equipment": available_equipment},
            "corpus_version": self.manifest["corpus_version"],
            "embedding_model": self.manifest["embedding_model"],
            "notes": notes,
            "evidence_ids": [e for r in results for e in r["evidence_ids"]],
            "results": results,
        }

    def _result(self, parent_id: str, hits: list[tuple[float, dict]], have: set[str] | None) -> dict:
        parent = self.parents[parent_id]
        document = self.documents[parent["doc_id"]]
        hits.sort(key=lambda h: (h[1]["line_start"]))
        top_score = max(score for score, _ in hits)
        best_child = max(hits, key=lambda h: h[0])[1]

        if parent["word_count"] <= PARENT_CONTEXT_MAX_WORDS:
            context, scope = parent["text"], "parent"
        else:
            context, scope = "\n\n[...]\n\n".join(c["text"] for _, c in hits), "matched_children"

        meta = best_child["metadata"]
        drills, needed = [], []
        for _, child in hits:
            for drill in child["metadata"]["drills"] or []:
                if drill not in drills:
                    drills.append(drill)
                    needed += [e for e in drill.get("equipment") or [] if e not in needed]
        urls, timestamps, players = [], [], []
        for _, child in hits:
            m = child["metadata"]
            urls += [u for u in m["urls"] or [] if u not in urls]
            timestamps += [t for t in m["timestamps"] or [] if t not in timestamps]
            players += [p["name"] for p in m["players"] or [] if p["name"] not in players]

        result = {
            "evidence_id": best_child["id"],
            "evidence_ids": [c["id"] for _, c in hits],
            "parent_id": parent_id,
            "score": round(top_score, 4),
            "title": document["title"],
            "heading_path": parent["heading_path"],
            "content_types": sorted({t for _, c in hits for t in c["_content_types"]}),
            "excerpt": best_child["text"],
            "context": context,
            "context_scope": scope,
            "source": {
                "file": document["source_file"],
                "child_lines": [[c["line_start"], c["line_end"]] for _, c in hits],
                "parent_lines": [parent["line_start"], parent["line_end"]],
                "source_title": meta["source_title"] or document.get("source_title"),
                "source_name": meta["source_name"] or document.get("source_name"),
                "urls": urls or None,
                "video_timestamps": timestamps or None,
            },
            "players": players or None,
            "level": meta["level"],
            "drills": drills or None,
            "missing_metadata": sorted({f for _, c in hits for f in c["missing_metadata"]}),
            "needs_verification": any(c["metadata"]["needs_verification"] for _, c in hits),
        }
        if drills:
            result["equipment_needed"] = needed or None
            if have is not None:
                result["equipment_missing"] = [e for e in needed if e not in have] or None
        return result


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build or query the baseball RAG index.")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="embed chunks.json into rag_store/")
    b.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS)
    b.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX_DIR)
    b.add_argument("--model", default=DEFAULT_EMBEDDING_MODEL)
    b.add_argument("--dimensions", type=int, default=None, help="shorten vectors (text-embedding-3 only)")
    q = sub.add_parser("query", help="search the index")
    q.add_argument("text")
    q.add_argument("--type", action="append", choices=CONTENT_TYPES, dest="types")
    q.add_argument("--player")
    q.add_argument("--level", choices=LEVELS)
    q.add_argument("--equipment", action="append")
    q.add_argument("--top-k", type=int, default=5)
    sub.add_parser("status", help="check the index against chunks.json")
    args = ap.parse_args(argv)

    if args.command == "build":
        manifest = build_index(args.chunks, args.index_dir, args.model, args.dimensions)
        print(f"Indexed {manifest['child_count']} children with {manifest['embedding_model']} "
              f"({manifest['dimensions']} dims) into {args.index_dir}")
        print(f"corpus_version {manifest['corpus_version'][:16]}...")
        return 0

    try:
        index = RagIndex.load()
    except IndexMismatch as exc:
        print("Index mismatch:\n  " + "\n  ".join(exc.reasons), file=sys.stderr)
        return 2
    if args.command == "status":
        print(json.dumps(index.status(), indent=2))
        return 0
    out = index.search(args.text, args.types, args.player, args.level, args.equipment, args.top_k)
    for r in out.get("results", []):
        r["context"] = r["context"][:300] + ("..." if len(r["context"]) > 300 else "")
        r["excerpt"] = r["excerpt"][:200] + ("..." if len(r["excerpt"]) > 200 else "")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
