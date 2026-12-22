from app.pii.detector import build_analyzer
from app.pii.masker import mask, unmask

text = open("fixtures/sample_agreement.txt", encoding="ascii").read()
result = mask(text, build_analyzer())

print(result.masked_text)
print(result.mapping)
print("roundtrip ok:", unmask(result.masked_text, result.mapping) == text)
print("guarantee starts at:", result.masked_text.index("We guarantee"))