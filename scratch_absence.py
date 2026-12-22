from app.embeddings import embed
from app.rules.absence import score_disclosures

sample = open("fixtures/sample_agreement.txt", encoding="ascii").read()

compliant = (
    "Investment Agreement for [CLIENT_1]. Please note that past results are no guarantee "
    "of future performance. Investing involves risk, including loss of principal. "
    "Investments are not FDIC insured and may lose value. Fees and expenses will reduce "
    "your returns, see the fee schedule."
)

for name, text in [("SAMPLE (should be missing everything)", sample),
                   ("COMPLIANT (paraphrased, should be present)", compliant)]:
    print("\n" + name)
    for r in score_disclosures(text, "INVESTMENT_AGREEMENT", embed):
        print(f"  {r['disclosure']['disclosure_id']}  similarity={r['similarity']:.2f}")