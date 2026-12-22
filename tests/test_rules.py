from app.rules.loader import load_rules


def test_ten_rules_load_with_required_fields():
    rules = load_rules()
    assert len(rules) == 10
    for r in rules.values():
        assert {"rule_id", "title", "severity", "description"} <= r.keys()
    assert rules["FINRA-2210"]["severity"] == "CRITICAL"