import json

from fastapi.testclient import TestClient

import app.main as main

client = TestClient(main.app)
SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()
PASSAGE = "We guarantee [CLIENT_1] an 18% annual return on investment without any market risk."


class FakeClient:
    def complete(self, document_id, messages):
        return json.dumps([{"rule_id": "FINRA-2210", "passage": PASSAGE, "reason": "x"}])


def run(doc_type=None):
    doc_id = client.post("/documents", json={"text": SAMPLE}).json()["document_id"]
    url = f"/documents/{doc_id}/analyze" + (f"?doc_type={doc_type}" if doc_type else "")
    return client.post(url).json()


def test_response_has_violation_and_absence_flags(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: FakeClient())
    body = run()
    kinds = {f.get("type", "VIOLATION") for f in body["flags"]}
    assert kinds == {"VIOLATION", "ABSENCE"}
    assert any(f.get("disclosure_id") == "DISC-09" for f in body["flags"])


def test_absence_offsets_match_rehydrated_text(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: FakeClient())
    body = run()
    for f in body["flags"]:
        if f.get("type") == "ABSENCE":
            assert f["passage"] is None
            assert body["text"][f["start"]:f["end"]] == f["closest_passage"]


def test_doc_type_changes_required_disclosures(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: FakeClient())
    inv = {f.get("disclosure_id") for f in run("INVESTMENT_AGREEMENT")["flags"]}
    news = {f.get("disclosure_id") for f in run("NEWSLETTER")["flags"]}
    assert "DISC-12" in news and "DISC-12" not in inv