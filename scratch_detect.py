from app.pii.detector import build_analyzer, detect

text = open("fixtures/sample_agreement.txt", encoding="ascii").read()
analyzer = build_analyzer()

for r in sorted(detect(text, analyzer), key=lambda r: r.start):
    print(f"{r.entity_type:15} {text[r.start:r.end]!r:20} {r.start}-{r.end} score={r.score:.2f}")