import json
import os

from dotenv import load_dotenv

from app.inspection.agent import build_messages, parse_flags
from app.inspection.sectioner import split_sections
from app.llm.masked_client import MaskedLlmClient
from app.pii.detector import build_analyzer
from app.pii.masker import mask
from app.pii.store import save_mapping
from app.rules.loader import load_rules

load_dotenv()
corpus = json.load(open("eval/corpus.json", encoding="utf-8"))
doc = next(d for d in corpus if d["id"] == "v13")

analyzer = build_analyzer()
masked = mask(doc["text"], analyzer)
save_mapping("dbg-v13", masked.mapping)
client = MaskedLlmClient(analyzer, os.environ["GROQ_API_KEY"],
                         os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"))
rules = load_rules()

for s in split_sections(masked.masked_text):
    raw = client.complete("dbg-v13", build_messages(s, rules))
    print("RAW REPLY:", repr(raw))
    print("PARSED   :", parse_flags(raw))