import re

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider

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

# --- extra heuristics (plain re: case-sensitive, unlike Presidio patterns) ---
CAPS_RE = re.compile(r"\b[A-Z]{2,}(?:\s+[A-Z]{2,})+\b")
KNOWN_ACRONYMS = {"SEC", "FINRA", "SSN", "USA", "LLC", "ETF", "IRA", "FDIC", "KYC",
                  "AML", "NASDAQ", "NYSE", "NSE", "BSE", "SEBI", "RBI"}

NAME_TRIGGER_RE = re.compile(
    r"\b(?:Client|Customer|Investor|Mr|Mrs|Ms|Dr|Shri|Smt)\.?\s+"
    r"([A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})")
NOT_NAMES = {"Agreement", "Account", "Contract", "Services", "Service", "Information",
             "Data", "Funds", "Fund", "Portfolio", "Statement", "Signature", "Name", "Details"}

ACCOUNT_CTX_RE = re.compile(r"\b[Aa]ccount(?:\s+(?:[Nn]o\.?|[Nn]umber|#))?\s*[:#]?\s*(\d{6,12})\b")

INDIAN_ADDRESS_RE = re.compile(
    r"\b(?:(?:Flat|Plot|House)\s+\w+,\s*)?(?:[A-Z][a-z]+\s){1,3}"
    r"(?:Road|Marg|Nagar|Lane|Society|Colony)\b")

# An amount is PII only when it follows a person's name in the same sentence.
AMOUNT_RE = re.compile(r"(?:\$|Rs\.?\s?|₹\s?|INR\s?)\d(?:[\d,]*\d)?(?:\.\d+)?")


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


def _normalize_caps(text: str) -> str:
    """JANE SMITH -> Jane Smith so spaCy can see it. Same length, so offsets still match."""
    def fix(m):
        words = m.group(0).split()
        return m.group(0) if any(w in KNOWN_ACRONYMS for w in words) else m.group(0).title()
    return CAPS_RE.sub(fix, text)


def detect(text: str, analyzer: AnalyzerEngine):
    results = analyzer.analyze(text=text, language="en", entities=ANALYZER_ENTITIES)

    normalized = _normalize_caps(text)
    if normalized != text:
        results += analyzer.analyze(text=normalized, language="en", entities=["PERSON"])

    for m in NAME_TRIGGER_RE.finditer(text):
        if m.group(1).split()[0] not in NOT_NAMES:
            results.append(RecognizerResult("PERSON", m.start(1), m.end(1), 0.80))
    for m in ACCOUNT_CTX_RE.finditer(text):
        results.append(RecognizerResult("ACCOUNT_NUMBER", m.start(1), m.end(1), 0.85))
    for m in INDIAN_ADDRESS_RE.finditer(text):
        results.append(RecognizerResult("ADDRESS", m.start(), m.end(), 0.85))

    people = [r for r in results if r.entity_type == "PERSON"]
    for m in AMOUNT_RE.finditer(text):
        for p in people:
            gap = text[p.end:m.start()]
            if 0 <= m.start() - p.end <= 80 and not re.search(r"[.!?]\s", gap):
                results.append(RecognizerResult("AMOUNT", m.start(), m.end(), 0.80))
                break
    return results