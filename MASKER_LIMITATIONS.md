# Masker Limitations

The PII masker (Service 1) combines Presidio (spaCy `en_core_web_sm`), custom regex
recognizers and a few heuristics. It is a strong first line of defence, not a guarantee.
A fail-closed guard in `MaskedLlmClient` blocks any request that still contains a
*known* raw value, but it can only check values the masker already identified.

## Known leaks (observed in `scratch_probe.py`)

| Case | Example | Status |
|---|---|---|
| Deliberately obfuscated email | `jane at example dot com` | Not detected. Cannot be reliably caught by pattern. |

## Fixed after adversarial probing

ALL CAPS names, Indian names after a trigger word (`Client`, `Mr`, `Shri`...),
account numbers after the word "Account", Indian street addresses, rupee amounts,
SSNs without dashes, and names split across a newline are all masked and covered by tests.

## Imperfect behaviour (observed)

- **Wrong label, no leak:** in `Flat 4B, Linking Road, Bandra West`, the locality
  `Bandra West` is masked as `[CLIENT_1]` instead of an address token.
- **Amounts are masked only when they follow a person's name** in the same sentence
  (within 80 characters). A bare amount with no named person is treated as a fund term
  and left in place, which is a deliberate trade-off so `$10,000 minimum` survives.

## Expected weaknesses (not yet tested)

- **Names without a trigger word:** uncommon or non-English names that spaCy's small model
  does not recognise leak unless they follow `Client`, `Mr`, etc.
- **Account numbers with no context word**, e.g. a bare `99120045`.
- **Address formats:** only US-style and common Indian suffixes (Road, Marg, Nagar,
  Lane, Society, Colony) are covered. Other formats are not.
- **Name variants:** `Jane` and `Jane Smith` in one document may get different tokens,
  which weakens the LLM's context.
- **Token collision:** a source document that already contains text like `[CLIENT_1]`
  would be ambiguous on unmasking.
- **Non-text sources:** PII in PDF headers/footers, spreadsheets and images is not
  handled yet, because file extraction is not built. Extracted text must pass through
  the masker like any other input.
- **Storage:** mappings are stored in plain SQLite. A production system would need
  encryption at rest and access control.
- **Language:** English only.

## Design guarantees that do hold

- All outbound LLM calls go through `MaskedLlmClient`.
- The request body is checked for known raw values before sending; on a match the
  request is blocked and neither the error nor the log contains the value.
- Logs contain masked text only (tested).
- Tokens are stable per document, so the same person keeps the same token.