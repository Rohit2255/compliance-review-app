import httpx
import pytest

from app.llm.masked_client import LlmUnavailableError, MaskedLlmClient

OK = httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
MSG = [{"role": "user", "content": "Hello"}]


def make(analyzer, responses, max_retries=4):
    """responses: list of httpx.Response (or Exception) returned in order."""
    calls, sleeps = [], []

    def handler(request):
        calls.append(1)
        item = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(item, Exception):
            raise item
        return item

    client = MaskedLlmClient(analyzer, "k", "m", transport=httpx.MockTransport(handler),
                             max_retries=max_retries, sleep=sleeps.append)
    return client, calls, sleeps


def test_retries_on_429_then_succeeds(analyzer):
    client, calls, sleeps = make(analyzer, [httpx.Response(429), httpx.Response(429), OK])
    assert client.complete("r1", MSG) == "ok"
    assert len(calls) == 3
    assert sleeps == [1, 2]  # exponential backoff


def test_retries_on_timeout(analyzer):
    client, calls, _ = make(analyzer, [httpx.ConnectTimeout("slow"), OK])
    assert client.complete("r2", MSG) == "ok"
    assert len(calls) == 2


def test_gives_up_after_max_retries(analyzer):
    client, calls, _ = make(analyzer, [httpx.Response(429)], max_retries=2)
    with pytest.raises(LlmUnavailableError):
        client.complete("r3", MSG)
    assert len(calls) == 3  # first try + 2 retries


def test_client_errors_are_not_retried(analyzer):
    client, calls, _ = make(analyzer, [httpx.Response(404)])
    with pytest.raises(httpx.HTTPStatusError):
        client.complete("r4", MSG)
    assert len(calls) == 1