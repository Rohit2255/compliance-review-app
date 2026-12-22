import json

from fastapi.testclient import TestClient

import app.main as main
from app.llm.masked_client import LlmUnavailableError

client = TestClient(main.app)
SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()
PASSAGE = "We guarantee [CLIENT_1] an 18% annual return on investment without any market risk."


class FakeClient:
    def __init__(self):
        self.calls = 0

    def complete(self, document_id, messages):
        self.calls += 1
        return json.dumps([{"rule_id": "FINRA-2210", "passage": PASSAGE,
                            "reason": "Guaranteed return."}])


class DownClient:
    def complete(self, document_id, messages):
        raise LlmUnavailableError("down")


def upload():
    return client.post("/documents", json={"text": SAMPLE}).json()["document_id"]


def test_flag_offsets_match_rehydrated_text(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: FakeClient())
    body = client.post(f"/documents/{upload()}/analyze").json()
    f = body["flags"][0]
    assert body["text"][f["start"]:f["end"]] == f["passage"]
    assert f["passage"].startswith("We guarantee Jane Smith")
    assert f["start"] == 75  # shifted from 73 because the tokens were replaced


def test_second_analyze_uses_cache(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(main, "get_client", lambda: fake)
    doc_id = upload()
    first = client.post(f"/documents/{doc_id}/analyze").json()
    second = client.post(f"/documents/{doc_id}/analyze").json()
    assert fake.calls == 1
    assert first["from_cache"] is False and second["from_cache"] is True
    assert first["flags"] == second["flags"]


def test_ai_failure_degrades_gracefully(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: DownClient())
    r = client.post(f"/documents/{upload()}/analyze")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ai_unavailable"
    assert body["flags"] == []
    assert "Jane Smith" in body["text"]  # the officer can still read the document