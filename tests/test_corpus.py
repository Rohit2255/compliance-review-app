import json
from pathlib import Path

from app.rules.absence import load_disclosures
from app.rules.loader import load_rules

CORPUS = json.loads(Path("eval/corpus.json").read_text(encoding="utf-8"))


def test_size_in_range():
    assert 20 <= len(CORPUS) <= 30


def test_ids_unique_and_rule_ids_valid():
    ids = [d["id"] for d in CORPUS]
    assert len(ids) == len(set(ids))
    rules = load_rules()
    for d in CORPUS:
        for v in d["expected_violations"]:
            assert v["rule_id"] in rules


def test_expected_passages_are_verbatim():
    for d in CORPUS:
        for v in d["expected_violations"]:
            assert v["passage"] in d["text"]


def test_absence_labels_match_text():
    for d in CORPUS:
        for disc in load_disclosures():
            if d["doc_type"] not in disc["required_for"]:
                continue
            present = disc["text"] in d["text"]
            assert present == (disc["disclosure_id"] not in d["expected_absent"])


def test_every_rule_has_at_least_two_positive_docs():
    counts = {}
    for d in CORPUS:
        for v in d["expected_violations"]:
            counts[v["rule_id"]] = counts.get(v["rule_id"], 0) + 1
    assert all(counts.get(rule_id, 0) >= 2 for rule_id in load_rules())


def test_has_clean_controls():
    clean = [d for d in CORPUS if not d["expected_violations"] and not d["expected_absent"]]
    assert len(clean) >= 3