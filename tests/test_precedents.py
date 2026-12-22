import inspect
import json

from fastapi.testclient import TestClient

import app.inspection.agent as agent_module
import app.main as main
import app.rules.precedents as precedents_module
from app.rules.precedents import find_similar
from tests.conftest import fake_embed

client = TestClient(main.app)
SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()
MASKED = SAMPLE.replace("Jane Smith", "[CLIENT_1]").replace(
    "987-65-4321", "[SSN_1]").replace("#AC-99120", "[ACCOUNT_1]")
PASSAGE = "We guarantee [CLIENT_1] an 18% annual return on investment without any market risk."
MARKER = "ZEBRA-MARKER-731"


class RecordingClient:
    def __init__(self):
        self.sent = []

    def complete(self, document_id, messages):
        self.sent.append(json.dumps(messages))
        return json.dumps([{"rule_id": "FINRA-2210", "passage": PASSAGE, "reason": "x"}])


def upload():
    return client.post("/documents", json={"text": SAMPLE}).json()["document_id"]


def test_top_three_most_similar_first():
    found = find_similar(MASKED, fake_embed)
    assert len(found) == 3
    assert found[0]["doc_id"] == "8812"  # the Jane Smith-style guarantee case
    sims = [p["similarity"] for p in found]
    assert sims == sorted(sims, reverse=True)


def test_endpoint_returns_precedents_with_officer_notes():
    body = client.get(f"/documents/{upload()}/precedents").json()
    first = body["precedents"][0]
    assert first["doc_id"] == "8812" and first["officer"] == "Officer Bob"
    assert first["decision"] == "REJECTED" and first["note"]


# ---------- guardrail: precedents never influence flag detection ----------
def test_precedent_text_never_reaches_llm_prompt(monkeypatch):
    seeded = precedents_module.load_precedents() + [{
        "doc_id": "0000", "title": MARKER, "decision": "REJECTED", "officer": MARKER,
        "note": MARKER, "text": f"{MARKER} We guarantee a 12% return."}]
    monkeypatch.setattr(precedents_module, "load_precedents", lambda: seeded)
    rec = RecordingClient()
    monkeypatch.setattr(main, "get_client", lambda: rec)
    doc_id = upload()
    client.get(f"/documents/{doc_id}/precedents")   # precedents are in play...
    client.post(f"/documents/{doc_id}/analyze")      # ...but must not reach the LLM
    assert rec.sent
    assert all(MARKER not in body for body in rec.sent)
    assert all("precedent" not in body.lower() for body in rec.sent)


def test_flags_identical_with_and_without_precedents(monkeypatch):
    monkeypatch.setattr(main, "get_client", lambda: RecordingClient())
    original = precedents_module.load_precedents

    monkeypatch.setattr(precedents_module, "load_precedents", lambda: [])
    without = client.post(f"/documents/{upload()}/analyze").json()["flags"]

    monkeypatch.setattr(precedents_module, "load_precedents", original)
    with_prec = client.post(f"/documents/{upload()}/analyze").json()["flags"]

    assert with_prec == without


def test_inspection_agent_has_no_precedent_dependency():
    source = inspect.getsource(agent_module).lower()
    assert "precedent" not in source