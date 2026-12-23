import json
import logging
import time

import httpx

from app.pii.masker import mask
from app.pii.store import load_mapping, save_mapping

logger = logging.getLogger("masked_llm")

RETRY_STATUS = {429, 500, 502, 503, 504}


class PiiLeakError(Exception):
    """Raised when raw PII is found in an outbound payload. Never includes the value."""


class LlmUnavailableError(Exception):
    """Raised when the LLM still fails after all retries."""


class MaskedLlmClient:
    def __init__(self, analyzer, api_key: str, model: str,
                 base_url: str = "https://api.groq.com/openai/v1", transport=None,
                 max_retries: int = 4, sleep=time.sleep):
        self.analyzer = analyzer
        self.model = model
        self.max_retries = max_retries
        self.sleep = sleep
        self.http = httpx.Client(
            base_url=base_url,
            transport=transport,
            timeout=30,
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
        )

    def _post_with_retry(self, body: str):
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.http.post("/chat/completions", content=body)
            except httpx.TransportError:  # includes timeouts
                resp = None
            if resp is not None and resp.status_code not in RETRY_STATUS:
                resp.raise_for_status()  # non-retryable errors (e.g. 401, 404) raise here
                return resp
            if attempt == self.max_retries:
                break
            delay = 2 ** attempt  # 1s, 2s, 4s, 8s
            if resp is not None and resp.headers.get("retry-after"):
                try:
                    delay = max(delay, float(resp.headers["retry-after"]))
                except ValueError:
                    pass
            logger.warning("LLM call failed (attempt %d), retrying in %ss", attempt + 1, delay)
            self.sleep(delay)
        raise LlmUnavailableError("LLM request failed after retries")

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

        body = json.dumps({"model": self.model, "temperature": 0,
                           "messages": masked_messages})

        # Fail closed: if any known raw value survived, do not send.
        if any(value in body for value in mapping.values()):
            logger.error("Blocked outbound request for document %s: unmasked PII detected",
                         document_id)
            raise PiiLeakError("Unmasked PII detected in outbound payload; request blocked.")

        logger.info("Outbound LLM request for document %s: %s", document_id, body)
        resp = self._post_with_retry(body)
        return resp.json()["choices"][0]["message"]["content"]  # still masked