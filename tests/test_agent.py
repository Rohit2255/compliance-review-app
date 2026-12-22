import json

from app.inspection.agent import analyze_document, parse_flags
from app.rules.loader import load_rules

RULES = load_rules()
PASSAGE = "We guarantee [CLIENT_1] an 18% return."
DOC = f"Intro paragraph about the account.\n\n{PASSAGE}\n"


class FakeClient:
    def __init__(self, reply: str):
        self.reply = reply

    def complete(self, document_id, messages):
        return self.reply


def good_reply():
    return "```json\n" + json.dumps([{
        "rule_id": "FINRA-2210", "passage": PASSAGE, "reason": "Guaranteed return."}]) + "\n```"


def test_valid_flag_gets_document_level_offsets():
    valid, discarded = analyze_document("d", DOC, FakeClient(good_reply()), RULES)
    assert len(valid) == 1
    f = valid[0]
    assert DOC[f["start"]:f["end"]] == PASSAGE
    # the same reply is also given for section 1, where the quote does not exist
    assert len(discarded) == 1


def test_garbage_reply_gives_no_flags():
    valid, discarded = analyze_document("d", DOC, FakeClient("Sorry, I can't help."), RULES)
    assert valid == [] and discarded == []


def test_parse_flags_handles_fences_and_prose():
    assert parse_flags('Here you go: [{"a": 1}] hope that helps') == [{"a": 1}]
    assert parse_flags("no json here") == []
    assert parse_flags("[not valid json") == []