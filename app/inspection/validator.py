REQUIRED_FIELDS = ("rule_id", "passage", "reason")


def validate_flags(flags: list, text: str, rules: dict) -> tuple[list, list]:
    """Returns (valid_flags, discarded). Offsets are positions in `text`."""
    valid, discarded = [], []
    for f in flags:
        if not isinstance(f, dict):
            discarded.append({"flag": f, "why": "not an object"})
            continue

        missing = [k for k in REQUIRED_FIELDS
                   if not isinstance(f.get(k), str) or not f[k].strip()]
        if missing:
            discarded.append({"flag": f, "why": f"missing or empty: {missing}"})
            continue

        rule = rules.get(f["rule_id"])
        if rule is None:
            discarded.append({"flag": f, "why": "unknown rule_id"})
            continue

        start = text.find(f["passage"])
        if start == -1:
            discarded.append({"flag": f, "why": "passage not found verbatim"})
            continue

        valid.append({
            "rule_id": f["rule_id"],
            "passage": f["passage"],
            "reason": f["reason"].strip(),
            "severity": rule["severity"],  # the rule decides severity, not the AI
            "start": start,
            "end": start + len(f["passage"]),
        })
    return valid, discarded