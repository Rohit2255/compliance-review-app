import json

import httpx

from app.llm.masked_client import MaskedLlmClient


def test_requests_use_temperature_zero(analyzer):
    captured = []

    def handler(request):
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "[]"}}]})

    client = MaskedLlmClient(analyzer, "k", "m", transport=httpx.MockTransport(handler))
    client.complete("det1", [{"role": "user", "content": "Hello"}])
    assert captured[0]["temperature"] == 0