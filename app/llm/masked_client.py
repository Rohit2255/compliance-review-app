import json

import httpx

from app.pii.masker import mask
from app.pii.store import load_mapping, save_mapping


class PiiLeakError(Exception):
    """Raised when raw PII is found in an outbound payload. Never includes the value."""


class MaskedLlmClient:
    def __init__(self, analyzer, api_key: str, model: str,
                 base_url: str = "https://api.groq.com/openai/v1", transport=None):
        self.analyzer = analyzer
        self.model = model
        self.http = httpx.Client(
            base_url=base_url,
            transport=transport,
            timeout=30,
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
        )

    def complete(self, document_id: str, messages: list[dict]) -> str:
        try:
            mapping = load_mapping(document_id)
        except KeyError:
            mapping = {}

        masked_messages = []
        for m in messages:
            r = mask(m["content"], self.analyzer, mapping)
            mapping = r.mapping
            masked_messages.append({**m, "content": r.masked_text})
        save_mapping(document_id, mapping)

        body = json.dumps({"model": self.model, "messages": masked_messages})

        # Fail closed: if any known raw value survived, do not send.
        if any(value in body for value in mapping.values()):
            raise PiiLeakError("Unmasked PII detected in outbound payload; request blocked.")

        resp = self.http.post("/chat/completions", content=body)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]  # still masked