import httpx
import pytest

from app.llm.masked_client import MaskedLlmClient, RateLimitedError

OK = httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
MSG = [{"role": "user", "content": "Hello"}]


def make(analyzer, responses):
    calls, sleeps = [], []

    def handler(request):
        calls.append(1)
        return responses[min(len(calls) - 1, len(responses) - 1)]

    client = MaskedLlmClient(analyzer, "k", "m", transport=httpx.MockTransport(handler),
                             sleep=sleeps.append)
    return client, calls, sleeps


def test_long_retry_after_fails_fast_without_sleeping(analyzer):
    client, calls, sleeps = make(
        analyzer, [httpx.Response(429, headers={"retry-after": "864"})])
    with pytest.raises(RateLimitedError) as exc:
        client.complete("rl1", MSG)
    assert exc.value.retry_after == 864
    assert len(calls) == 1 and sleeps == []


def test_short_retry_after_is_still_honoured(analyzer):
    client, calls, sleeps = make(
        analyzer, [httpx.Response(429, headers={"retry-after": "5"}), OK])
    assert client.complete("rl2", MSG) == "ok"
    assert sleeps == [5.0]