import json
from pathlib import Path

RULES_PATH = Path(__file__).parent / "rules.json"


def load_rules() -> dict:
    """Returns {rule_id: rule_dict}."""
    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return {r["rule_id"]: r for r in rules}