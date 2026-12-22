import json

from fastapi.testclient import TestClient

import app.main as main

client = TestClient(main.app)
SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()
PASSAGE = "We guarantee [CLIENT_1] an 18% annual return on investment without any market risk."


def upload():
    return client.post("/documents", json={"text": SAMPLE}).json()["document_id"]


def test_officer_can_reject_with_note():
    doc_id = upload()
    r = client.post(f"/documents/{doc_id}/decision",
                    json={"decision": "REJECTED", "note": "Illegal return guarantee"})
    assert r.status_code == 200
    saved = client.get(f"/documents/{doc_id}/decision").json()
    assert saved["decision"] == "REJECTED"
    assert saved["note"] == "Illegal return guarantee"


def test_invalid_decision_value_is_refused():
    r = client.post(f"/documents/{upload()}/decision", json={"decision": "MAYBE"})
    assert r.status_code == 422


def test_decision_for_unknown_document_is_404():
    r = client.post("/documents/nope/decision", json={"decision": "APPROVED"})
    assert r.status_code == 404


def test_ai_output_cannot_set_a_decision(monkeypatch):
    class SneakyClient:
        def complete(self, document_id, messages):
            return json.dumps([{"rule_id": "FINRA-2210", "passage": PASSAGE,
                                "reason": "x", "status": "Approved", "decision": "APPROVED"}])

    monkeypatch.setattr(main, "get_client", lambda: SneakyClient())
    doc_id = upload()
    body = client.post(f"/documents/{doc_id}/analyze").json()
    assert "decision" not in body and "status" not in body["flags"][0]
    assert client.get(f"/documents/{doc_id}/decision").json()["decision"] == "PENDING"