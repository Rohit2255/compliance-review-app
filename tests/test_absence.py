import re
import zlib

from app.rules.absence import check_absences

SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()


def fake_embed(texts):
    """Bag-of-words vectors: identical sentences match, unrelated ones do not."""
    vecs = []
    for t in texts:
        v = [0.0] * 256
        for w in re.findall(r"[a-z]+", t.lower()):
            v[zlib.crc32(w.encode()) % 256] += 1
        vecs.append(v)
    return vecs


def ids(flags):
    return {f["disclosure_id"] for f in flags}


def test_present_disclosure_is_not_flagged():
    text = SAMPLE + "\nPast performance does not guarantee future results.\n"
    assert "DISC-09" not in ids(check_absences(text, "INVESTMENT_AGREEMENT", fake_embed))


def test_missing_disclosure_gives_absence_flag_with_closest_passage():
    flags = check_absences(SAMPLE, "INVESTMENT_AGREEMENT", fake_embed)
    f = next(x for x in flags if x["disclosure_id"] == "DISC-09")
    assert f["type"] == "ABSENCE" and f["passage"] is None
    assert SAMPLE[f["start"]:f["end"]] == f["closest_passage"]
    assert 0 < f["semantic_distance"] <= 1


def test_only_required_disclosures_for_doc_type_are_checked():
    inv = ids(check_absences(SAMPLE, "INVESTMENT_AGREEMENT", fake_embed))
    news = ids(check_absences(SAMPLE, "NEWSLETTER", fake_embed))
    assert "DISC-12" in news and "DISC-12" not in inv


def test_unknown_doc_type_requires_nothing():
    assert check_absences(SAMPLE, "MENU", fake_embed) == []