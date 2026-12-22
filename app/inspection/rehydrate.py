import re

TOKEN_RE = re.compile(r"\[[A-Z]+_\d+\]")


def rehydrate(masked_text: str, mapping: dict, flags: list) -> tuple[str, list]:
    """Restore real values AND shift every flag's offsets to match the restored text."""
    shifts = []  # (token_start, token_end, change_in_length)
    for m in TOKEN_RE.finditer(masked_text):
        token = m.group(0)
        if token in mapping:
            shifts.append((m.start(), m.end(), len(mapping[token]) - len(token)))

    text = TOKEN_RE.sub(lambda m: mapping.get(m.group(0), m.group(0)), masked_text)

    def convert(pos: int) -> int:
        return pos + sum(delta for _, end, delta in shifts if end <= pos)

    out = []
    for f in flags:
        start, end = convert(f["start"]), convert(f["end"])
        out.append({**f, "start": start, "end": end, "passage": text[start:end]})
    return text, out