# Compliance Document Review App

An AI-assisted pre-screening tool for compliance officers. Upload a client document, and the app masks personal data, checks the text against compliance rules, flags missing mandatory disclosures, shows similar past decisions, and leaves the final Approve or Reject to a human.

All three services from the brief are implemented and tested.

**Demo video:** (link to be added)

## How it works

```
Upload (txt / pdf / docx)
  -> Service 1: mask PII  ("Jane Smith" -> [CLIENT_1]); mapping stored server-side
  -> Service 2: AI checks each section against the rules; every flag is verified
                as a verbatim quote of the document or discarded
  -> Service 3: missing-disclosure check, similar past reviews, evaluation harness
  -> Review screen: real names restored at render time, red highlights,
                    yellow missing-disclosure alerts, precedent cards
  -> Officer clicks Approve or Reject (only a human can set a decision)
```

## Service 1: PII masking and security

- Detection uses Microsoft Presidio (spaCy) plus custom rules for account numbers, addresses, rupee and dollar amounts tied to a named person, and names after trigger words.
- Overlapping detections are resolved; the same person keeps the same token within a document.
- Mapping tables live in SQLite keyed by document ID. Only masked text is stored.
- All LLM calls go through `MaskedLlmClient` (`app/llm/masked_client.py`). It masks every message, then **blocks the request** if any known raw value is still in the outbound body.
- Unicode evasion is neutralised before detection: fullwidth digits, zero-width characters and Latin/Cyrillic lookalike letters.
- Known weak spots are documented in [MASKER_LIMITATIONS.md](MASKER_LIMITATIONS.md).

Acceptance criteria, and the tests that prove them:

| Criterion | Test |
|---|---|
| Outbound request bytes contain zero raw PII | `test_outbound_bytes_contain_zero_raw_pii` |
| Logs contain masked text only | `test_logs_contain_only_masked_text`, `test_leak_block_logs_no_raw_pii` |
| Real values restored in the UI at render time | `test_rehydrated_view_restores_original`, review screen |
| Non-PII such as `S&P 500` survives | `test_non_pii_survives`, `test_fund_terms_not_masked` |

## Service 2: grounded compliance inspection

- Documents are split into sections; each section is checked against the rules with a strict JSON output format.
- The **substring validator** (`app/inspection/validator.py`) discards any flag whose rule ID does not exist or whose quoted passage is not found word for word in the document. Severity comes from the rule, not from the model, and unexpected fields such as `status` are dropped.
- Character offsets are computed on the masked text and then shifted so highlights land correctly on the unmasked text shown to the officer.
- Results are cached by document, prompt version and model. Rate limits (HTTP 429), timeouts and server errors are retried with exponential backoff; a long rate-limit wait fails fast. If the AI is unavailable the officer still sees the document with a banner.
- **Human in the loop:** the AI path never writes a decision. Approve and Reject exist only on the `/decision` endpoint, with an optional note.

## Service 3: absence detection, precedents, evaluation

- **Absence engine:** required disclosures are defined per document type. Each is compared with the document's sentences using a local embedding model; if even the best match is too far away, an absence flag is raised with the closest sentence and a semantic distance score.
- **Precedents:** the three most similar past reviews are shown with the officer's note. This path is read-only and tests prove precedent text never reaches the LLM prompt and does not change the flags.
- **Evaluation harness:** `npm run eval` runs a 30-document corpus (planted violations, missing disclosures, clean controls) through the real pipeline and prints per-rule precision and recall.
- **Red-team tests:** prompt injection, a document trying to close the prompt's `<document>` tag, a hijacked model trying to approve or invent flags, Unicode evasion, and PII hidden in Word headers and footers.

## Evaluation results

Model `openai/gpt-oss-120b`, prompt version v3, 30 documents, 3 runs each with a majority vote. Full tables and mismatches are in [EVAL_RESULTS.md](EVAL_RESULTS.md).

| | Precision | Recall |
|---|---|---|
| Violation detection (10 rules) | 0.88 | 0.92 |
| Missing-disclosure detection (5 disclosures) | 1.00 | 1.00 |

Per rule: 7 of 10 rules scored 1.00 for both; the exceptions are FINRA-2111 (precision 0.75), FINRA-2210 (precision 0.60), FINRA-2210-2 (recall 0.50) and SEC-FEE-1 (recall 0.67).

How to read these numbers honestly:

- The model is not fully deterministic even at temperature 0. In the three-run vote, 79% of flagged (document, rule) pairs appeared in every run, and two identical single runs earlier scored between 0.68 and 0.73 precision. Treat the figures as roughly plus or minus 0.1.
- The corpus is small (25 planted violations) and was revised once after the first run, when several test sentences turned out to break two rules at once. The first-run results are kept in [eval/baseline_corpus_v1.md](eval/baseline_corpus_v1.md).
- The missing-disclosure test is the easy case: a disclosure is either copied in word for word or absent. Paraphrased clauses were only spot-checked (similarity 0.94 to 1.00 against 0.46 to 0.52 for absent ones), and the 0.75 threshold was chosen from those few examples.
- The remaining mismatches are mostly overlaps between neighbouring rules, plus one miss on `SEC-FEE-1` ("comes at no cost to you") that depends on context the document does not contain.

## Run it

Requires Python 3.12. The evaluation wrapper needs Node.js only for the `npm run` command.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m spacy download en_core_web_sm
copy .env.example .env      # then put your Groq API key in .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ for the review screen, or http://127.0.0.1:8000/docs for the API. Set `DEV_MODE=1` to enable the dev-only payload viewer at `/dev/payload/{document_id}`, which shows exactly what would be sent to the AI (tokens only).

```powershell
pytest                       # 88 tests, no network needed
npm run eval                 # full evaluation
npm run eval -- --runs 1     # cheaper: 30 AI calls instead of 90
```

The Groq free tier allows 100 requests per day per model. A full `npm run eval` from a clean checkout uses 90 of them; saved answers are cached locally in `eval/.llm_cache.json` (not committed), so re-runs are free.

## API

| Endpoint | Purpose |
|---|---|
| `POST /documents` | Upload text (JSON) |
| `POST /documents/upload-file` | Upload `.txt`, `.pdf` or `.docx` (10 MB max) |
| `GET /documents/{id}/masked` | What is stored and what the AI sees |
| `GET /documents/{id}/rehydrated` | Officer view with real values |
| `POST /documents/{id}/analyze?doc_type=...` | Violations plus missing disclosures |
| `GET /documents/{id}/precedents` | Three most similar past reviews |
| `POST /documents/{id}/decision` | Human Approve or Reject with a note |

## Project layout

```
app/
  main.py, decisions.py, precedents_api.py, extract.py, embeddings.py
  pii/         detector, masker, normalizer, SQLite store          (Service 1)
  llm/         masked LLM client with retries and leak guard       (Service 1)
  inspection/  sectioner, agent, validator, rehydrate              (Service 2)
  rules/       rules, disclosures, precedents, absence engine      (Service 3)
eval/          corpus generator, corpus, runner
static/        review screen
tests/         88 tests
```

## Limitations

- **All rules, disclosures and precedents are invented mock data** for demonstration. They are not legal text and are not real SEC or FINRA requirements.
- Rule retrieval is a mock: every rule is applied to every section.
- The officer picks the document type; the app trusts the choice.
- Scanned PDFs need OCR, which is not implemented; images are not read.
- English only. Spelled-out obfuscation such as "jane at example dot com" is not masked.
- Mappings are stored unencrypted in SQLite, and there is no login or user management. A production system would need encryption at rest, authentication and audit logging.