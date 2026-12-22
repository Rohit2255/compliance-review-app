import httpx
import pytest

from app.llm.masked_client import MaskedLlmClient, PiiLeakError
from app.pii.masker import mask, unmask

SAMPLE = open("fixtures/sample_agreement.txt", encoding="ascii").read()
RAW_PII = ["Jane Smith", "987-65-4321", "AC-99120"]


# ---------- positive: PII must be masked ----------
def test_masks_all_pii(analyzer):
    r = mask(SAMPLE, analyzer)
    for raw in RAW_PII:
        assert raw not in r.masked_text


def test_same_person_gets_same_token(analyzer):
    r = mask(SAMPLE, analyzer)
    assert r.masked_text.count("[CLIENT_1]") == 2


def test_roundtrip(analyzer):
    r = mask(SAMPLE, analyzer)
    assert unmask(r.masked_text, r.mapping) == SAMPLE


# ---------- negative: non-PII must survive ----------
@pytest.mark.parametrize("term", ["S&P 500", "FINRA-2210", "18% annual return"])
def test_non_pii_survives(analyzer, term):
    text = f"The fund tracks the {term} benchmark."
    assert term in mask(text, analyzer).masked_text


# ---------- integration: outbound bytes ----------
def make_client(analyzer, captured):
    def handler(request):
        captured.append(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
    return MaskedLlmClient(analyzer, "test", "test-model",
                           transport=httpx.MockTransport(handler))


def test_outbound_bytes_contain_zero_raw_pii(analyzer):
    captured = []
    make_client(analyzer, captured).complete(
        "doc-t1", [{"role": "user", "content": SAMPLE}])
    sent = captured[0].decode()
    for raw in RAW_PII:
        assert raw not in sent


def test_tokens_stay_stable_across_calls(analyzer):
    captured = []
    client = make_client(analyzer, captured)
    client.complete("doc-t2", [{"role": "user", "content": SAMPLE}])
    client.complete("doc-t2", [{"role": "user", "content": "Is Jane Smith eligible?"}])
    assert "[CLIENT_1]" in captured[1].decode()
    assert "Jane Smith" not in captured[1].decode()


def test_leak_guard_blocks_request(analyzer, monkeypatch):
    captured = []
    client = make_client(analyzer, captured)
    # Simulate a masker bug: it returns the text unchanged.
    from app.llm import masked_client
    from app.pii.masker import MaskResult
    monkeypatch.setattr(masked_client, "mask",
                        lambda text, a, m=None: MaskResult(text, {"[CLIENT_1]": "Jane Smith"}))
    with pytest.raises(PiiLeakError) as exc:
        client.complete("doc-t3", [{"role": "user", "content": SAMPLE}])
    assert captured == []                  # nothing was sent
    assert "Jane Smith" not in str(exc.value)  # error message does not leak either

# ---------- more PII types ----------
@pytest.mark.parametrize("raw", [
    "robert.chen@example.com",
    "212-456-7890",
    "12 Park Avenue",
    "$250,000",
])
def test_other_pii_types_masked(analyzer, raw):
    text = f"Robert Chen can be reached at {raw}. Robert Chen holds a balance of $250,000."
    masked = mask(text, analyzer).masked_text
    assert raw not in masked


def test_fund_terms_not_masked(analyzer):
    text = "The minimum investment is $10,000 and the fund tracks the S&P 500."
    masked = mask(text, analyzer).masked_text
    assert "$10,000" in masked and "S&P 500" in masked   

import logging


def test_logs_contain_only_masked_text(analyzer, caplog):
    caplog.set_level(logging.DEBUG)
    captured = []
    make_client(analyzer, captured).complete(
        "doc-t4", [{"role": "user", "content": SAMPLE}])
    assert "[CLIENT_1]" in caplog.text            # something was logged
    for raw in RAW_PII:
        assert raw not in caplog.text


def test_leak_block_logs_no_raw_pii(analyzer, caplog, monkeypatch):
    caplog.set_level(logging.DEBUG)
    from app.llm import masked_client
    from app.pii.masker import MaskResult
    monkeypatch.setattr(masked_client, "mask",
                        lambda text, a, m=None: MaskResult(text, {"[CLIENT_1]": "Jane Smith"}))
    with pytest.raises(PiiLeakError):
        make_client(analyzer, []).complete(
            "doc-t5", [{"role": "user", "content": SAMPLE}])
    assert "Jane Smith" not in caplog.text

# ---------- fixes from the adversarial probe ----------
@pytest.mark.parametrize("text,secret", [
    ("Agreement for JANE SMITH today.", "JANE SMITH"),
    ("Client Rajesh Kumar approved the transfer.", "Rajesh Kumar"),
    ("Account 99120045 is overdrawn.", "99120045"),
    ("Lives at Flat 4B, Linking Road, Bandra West.", "Linking Road"),
    ("Rajesh Kumar holds Rs. 5,00,000 in the fund.", "5,00,000"),
])
def test_probe_fixes(analyzer, text, secret):
    assert secret not in mask(text, analyzer).masked_text


@pytest.mark.parametrize("text,survivor", [
    ("Filed with the SEC and FINRA under SEC RULE 2210.", "SEC RULE 2210"),
    ("This Client Agreement was signed.", "Agreement"),
])
def test_new_rules_do_not_overmask(analyzer, text, survivor):
    assert survivor in mask(text, analyzer).masked_text