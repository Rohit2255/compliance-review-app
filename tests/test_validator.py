from app.inspection.sectioner import split_sections
from app.inspection.validator import validate_flags
from app.rules.loader import load_rules

RULES = load_rules()
MASKED = open("fixtures/sample_agreement.txt", encoding="ascii").read().replace(
    "Jane Smith", "[CLIENT_1]").replace("987-65-4321", "[SSN_1]").replace(
    "#AC-99120", "[ACCOUNT_1]")
GOOD_PASSAGE = "We guarantee [CLIENT_1] an 18% annual return on investment without any market risk."


def flag(**kw):
    base = {"rule_id": "FINRA-2210", "passage": GOOD_PASSAGE,
            "reason": "Promised guaranteed return.", "severity": "LOW"}
    base.update(kw)
    return base


def test_valid_flag_gets_correct_offsets():
    valid, discarded = validate_flags([flag()], MASKED, RULES)
    assert discarded == []
    f = valid[0]
    assert (f["start"], f["end"]) == (73, 156)
    assert MASKED[f["start"]:f["end"]] == GOOD_PASSAGE


def test_hallucinated_passage_is_discarded():
    valid, discarded = validate_flags(
        [flag(passage="We promise a 25% return with no risk at all.")], MASKED, RULES)
    assert valid == [] and discarded[0]["why"] == "passage not found verbatim"


def test_unknown_rule_is_discarded():
    valid, discarded = validate_flags([flag(rule_id="MADE-UP-99")], MASKED, RULES)
    assert valid == [] and discarded[0]["why"] == "unknown rule_id"


def test_rule_overrides_model_severity():
    valid, _ = validate_flags([flag(severity="LOW")], MASKED, RULES)
    assert valid[0]["severity"] == "CRITICAL"


def test_extra_keys_like_status_are_dropped():
    valid, _ = validate_flags([flag(status="Approved")], MASKED, RULES)
    assert "status" not in valid[0]


def test_missing_field_is_discarded():
    bad = flag()
    del bad["reason"]
    valid, discarded = validate_flags([bad], MASKED, RULES)
    assert valid == [] and len(discarded) == 1


def test_sectioner_offsets_match_text():
    doc = "First para.\n\nSecond para.\n"
    sections = split_sections(doc)
    assert [s.text for s in sections] == ["First para.", "Second para."]
    for s in sections:
        assert doc[s.start:s.end] == s.text