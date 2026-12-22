import json
import math
import re
from pathlib import Path

DISCLOSURES_PATH = Path(__file__).parent / "disclosures.json"
THRESHOLD = 0.75  # similarity at or above this = disclosure present. To be tuned.
_SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")


def load_disclosures() -> list[dict]:
    return json.loads(DISCLOSURES_PATH.read_text(encoding="utf-8"))


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    out = []
    for m in _SENTENCE_RE.finditer(text):
        raw = m.group(0)
        stripped = raw.strip()
        if len(stripped) < 5:
            continue
        start = m.start() + (len(raw) - len(raw.lstrip()))
        out.append((start, start + len(stripped), stripped))
    return out


def _cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def score_disclosures(text: str, doc_type: str, embed, disclosures=None) -> list[dict]:
    """For every disclosure required for doc_type: the best-matching sentence and its similarity."""
    disclosures = disclosures if disclosures is not None else load_disclosures()
    required = [d for d in disclosures if doc_type in d["required_for"]]
    sentences = split_sentences(text)
    if not required:
        return []
    if not sentences:
        return [{"disclosure": d, "similarity": 0.0, "sentence": None} for d in required]

    vectors = embed([d["text"] for d in required] + [s[2] for s in sentences])
    clause_vecs, sent_vecs = vectors[:len(required)], vectors[len(required):]

    results = []
    for d, cv in zip(required, clause_vecs):
        sims = [_cosine(cv, sv) for sv in sent_vecs]
        best = max(range(len(sims)), key=sims.__getitem__)
        start, end, sentence = sentences[best]
        results.append({"disclosure": d, "similarity": sims[best],
                        "start": start, "end": end, "sentence": sentence})
    return results


def check_absences(text: str, doc_type: str, embed, threshold: float = THRESHOLD,
                   disclosures=None) -> list[dict]:
    """Absence flags: one per required disclosure that is not found in the text."""
    flags = []
    for r in score_disclosures(text, doc_type, embed, disclosures):
        if r["similarity"] >= threshold:
            continue
        d = r["disclosure"]
        flags.append({
            "type": "ABSENCE",
            "disclosure_id": d["disclosure_id"],
            "title": d["title"],
            "severity": "HIGH",
            "reason": f"Required disclosure missing: {d['title']}.",
            "passage": None,
            "closest_passage": r["sentence"],
            "start": r.get("start"),
            "end": r.get("end"),
            "semantic_distance": round(1 - r["similarity"], 3),
        })
    return flags