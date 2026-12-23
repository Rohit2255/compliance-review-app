from dataclasses import dataclass

from app.pii.detector import detect
from app.pii.normalize import normalize

TOKEN_LABELS = {
    "PERSON": "CLIENT",
    "US_SSN": "SSN",
    "ACCOUNT_NUMBER": "ACCOUNT",
    "EMAIL_ADDRESS": "EMAIL",
    "PHONE_NUMBER": "PHONE",
    "ADDRESS": "ADDRESS",
    "AMOUNT": "AMOUNT",
}


@dataclass
class MaskResult:
    masked_text: str
    mapping: dict  # token -> original value. Server-side only, never sent outbound.


def resolve_overlaps(results):
    """If two detections overlap, keep the higher score, then the longer span."""
    ordered = sorted(results, key=lambda r: (-r.score, -(r.end - r.start), r.start))
    kept = []
    for r in ordered:
        if all(r.end <= k.start or r.start >= k.end for k in kept):
            kept.append(r)
    return sorted(kept, key=lambda r: r.start)


def mask(text: str, analyzer, existing: dict | None = None) -> MaskResult:
    text = normalize(text)
    mapping = dict(existing or {})
    value_to_token = {}
    counters = {}
    for token, value in mapping.items():
        label, num = token[1:-1].rsplit("_", 1)
        value_to_token[(label, value)] = token
        counters[label] = max(counters.get(label, 0), int(num))

    spans = resolve_overlaps(detect(text, analyzer))
    out = []
    pos = 0
    for s in spans:
        label = TOKEN_LABELS[s.entity_type]
        value = text[s.start:s.end]
        key = (label, value)
        if key not in value_to_token:
            counters[label] = counters.get(label, 0) + 1
            token = f"[{label}_{counters[label]}]"
            value_to_token[key] = token
            mapping[token] = value
        out.append(text[pos:s.start])
        out.append(value_to_token[key])
        pos = s.end
    out.append(text[pos:])
    return MaskResult("".join(out), mapping)

def unmask(text: str, mapping: dict) -> str:
    for token, value in mapping.items():
        text = text.replace(token, value)
    return text