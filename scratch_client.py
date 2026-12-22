import httpx

from app.llm.masked_client import MaskedLlmClient
from app.pii.detector import build_analyzer

captured = []


def handler(request):
    captured.append(request.content)
    return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})


client = MaskedLlmClient(build_analyzer(), api_key="test", model="test-model",
                         transport=httpx.MockTransport(handler))

text = open("fixtures/sample_agreement.txt", encoding="ascii").read()
client.complete("doc-002", [
    {"role": "system", "content": "You are a compliance reviewer."},
    {"role": "user", "content": text},
])

sent = captured[0].decode()
for raw in ["Jane Smith", "987-65-4321", "AC-99120"]:
    print(f"{raw:12}", "LEAKED" if raw in sent else "clean")
print(sent)