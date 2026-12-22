from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.nlp_engine import NlpEngineProvider

# Only these types are treated as PII. Everything else Presidio finds is ignored.
PII_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN", "ACCOUNT_NUMBER"]

account_recognizer = PatternRecognizer(
    supported_entity="ACCOUNT_NUMBER",
    patterns=[Pattern(
        name="account_id",
        regex=r"#?\b[A-Z]{2,4}-\d{4,10}\b",
        score=0.85,
    )],
)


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
    return analyzer


def detect(text: str, analyzer: AnalyzerEngine):
    return analyzer.analyze(text=text, language="en", entities=PII_ENTITIES)