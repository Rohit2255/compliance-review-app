import json
from pathlib import Path

from app.rules.absence import _cosine

PRECEDENTS_PATH = Path(__file__).parent / "precedents.json"


def load_precedents() -> list[dict]:
    return json.loads(PRECEDENTS_PATH.read_text(encoding="utf-8"))


def find_similar(masked_text: str, embed, k: int = 3) -> list[dict]:
    """Top-k most similar past reviews. Read-only: used for display only,
    never as input to flag detection."""
    precedents = load_precedents()
    if not precedents:
        return []
    vectors = embed([masked_text] + [p["text"] for p in precedents])
    doc_vec, prec_vecs = vectors[0], vectors[1:]
    scored = sorted(
        ((_cosine(doc_vec, v), p) for v, p in zip(prec_vecs, precedents)),
        key=lambda x: x[0], reverse=True)
    return [{
        "doc_id": p["doc_id"], "title": p["title"], "decision": p["decision"],
        "officer": p["officer"], "note": p["note"], "excerpt": p["text"][:160],
        "similarity": round(sim, 3),
    } for sim, p in scored[:k]]