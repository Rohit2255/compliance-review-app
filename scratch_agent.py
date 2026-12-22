import os

from dotenv import load_dotenv

from app.inspection.agent import analyze_document
from app.llm.masked_client import MaskedLlmClient
from app.pii.detector import build_analyzer
from app.pii.masker import mask
from app.pii.store import save_mapping
from app.rules.loader import load_rules

load_dotenv()
model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

analyzer = build_analyzer()
text = open("fixtures/sample_agreement.txt", encoding="ascii").read()
masked = mask(text, analyzer)
save_mapping("doc-demo", masked.mapping)

client = MaskedLlmClient(analyzer, os.environ["GROQ_API_KEY"], model)
valid, discarded = analyze_document("doc-demo", masked.masked_text, client, load_rules())

print("VALID FLAGS:")
for f in valid:
    print(f)
    print("   highlighted text:", masked.masked_text[f["start"]:f["end"]])
print("\nDISCARDED:", discarded)