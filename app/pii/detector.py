import re

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider

# Types Presidio's analyzer is asked to find.
ANALYZER_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN",
                     "ACCOUNT_NUMBER", "ADDRESS"]

account_recognizer = PatternRecognizer(
    supported_entity="ACCOUNT_NUMBER",
    patterns=[Pattern("account_id", r"#?\b[A-Z]{2,4}-\d{4,10}\b", 0.85)],
)

address_recognizer = PatternRecognizer(
    supported_entity="ADDRESS",
    patterns=[Pattern(
        "us_street_address",
        r"\b\d{1,6}\s+(?:[A-Z][a-z]+\s+){1,3}"
        r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct)\b",
        0.85,
    )],
)

# A dollar amount is only PII when it sits right after a person's name
# (same sentence, within 80 characters). Fund terms like "$10,000 minimum" stay.
DOLLAR_RE = re.compile(r"\$\d[\d,]*(?:\.\d+)?")


def build_analyzer() -> AnalyzerEngine:
    provider = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    })
    analyzer = AnalyzerEngine(
        nlp_engine=provider.create_engine(),
        supported_languages=["en"],
    )
    analyzer.registry.add_recognizer(account_recognizer)
    analyzer.registry.add_recognizer(address_recognizer)
    return analyzer


def detect(text: str, analyzer: AnalyzerEngine):
    results = analyzer.analyze(text=text, language="en", entities=ANALYZER_ENTITIES)
    people = [r for r in results if r.entity_type == "PERSON"]
    for m in DOLLAR_RE.finditer(text):
        for p in people:
            gap = text[p.end:m.start()]
            if 0 <= m.start() - p.end <= 80 and not re.search(r"[.!?]\s", gap):
                results.append(RecognizerResult("AMOUNT", m.start(), m.end(), 0.80))
                break
    return results