from app.pii.detector import build_analyzer
from app.pii.masker import mask, unmask
from app.pii.store import save_mapping, load_mapping

text = open("fixtures/sample_agreement.txt", encoding="ascii").read()
result = mask(text, build_analyzer())

save_mapping("doc-001", result.mapping)
loaded = load_mapping("doc-001")

print("mapping survived DB:", loaded == result.mapping)
print("rehydrated ok:", unmask(result.masked_text, loaded) == text)