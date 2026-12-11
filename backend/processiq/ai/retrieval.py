"""Dependency-free chunking, rank fusion and evidence validation."""
import hashlib
import re
from dataclasses import dataclass

CHUNK_VERSION = "paragraph-v1"
RETRIEVAL_VERSION = "rrf60-v1"


@dataclass(frozen=True)
class Chunk:
    citation: str
    document_id: str
    version: int
    ordinal: int
    heading: str
    text: str


def chunk_text(document_id: str, version: int, text: str, size=1400, overlap=160):
    if not (200 <= size <= 4000 and 0 <= overlap < size // 2):
        raise ValueError("Invalid chunk configuration")
    normalized = text.replace("\r\n", "\n").replace("\x00", "").strip()
    heading = "Document"
    chunks = []
    current = ""
    def emit():
        nonlocal current
        if current.strip():
            digest = hashlib.sha256(current.strip().encode()).hexdigest()[:12]
            ordinal = len(chunks)
            chunks.append(Chunk(f"{document_id}:v{version}:c{ordinal}:{digest}",
                                document_id, version, ordinal, heading, current.strip()))
    for paragraph in re.split(r"\n\s*\n", normalized):
        if paragraph.startswith("#"):
            emit()
            current = ""
            heading = paragraph.splitlines()[0].lstrip("# ")[:200]
        # Bound long paragraphs and retain headings/overlap.
        for start in range(0, len(paragraph), size - overlap):
            piece = paragraph[start:start + size]
            if len(current) + len(piece) + 2 > size:
                emit()
                current = current[-overlap:] if overlap else ""
                if len(current) + len(piece) + 2 > size:
                    current = ""
            current = f"{current}\n\n{piece}".strip()
    emit()
    return chunks


def reciprocal_rank_fusion(rankings: list[list[str]], limit=8, constant=60):
    if not 1 <= limit <= 100 or constant < 1:
        raise ValueError("Invalid fusion configuration")
    scores = {}
    for ranking in rankings:
        for rank, identifier in enumerate(dict.fromkeys(ranking), 1):
            scores[identifier] = scores.get(identifier, 0.0) + 1 / (constant + rank)
    return sorted(scores, key=lambda identifier: (-scores[identifier], identifier))[:limit]


def verify_citations(citations: list[str], evidence: list[dict]):
    allowed = {row["citation"] for row in evidence}
    return bool(citations) and len(set(citations)) == len(citations) and set(citations) <= allowed


def retrieval_metrics(ranked: list[str], relevant: set[str], k=5):
    selected = ranked[:k]
    hits = len(set(selected) & relevant)
    return {"recall_at_k": hits / len(relevant) if relevant else 0.0,
            "precision_at_k": hits / len(selected) if selected else 0.0,
            "mrr": next((1 / rank for rank, identifier in enumerate(ranked, 1) if identifier in relevant), 0.0)}
