import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISCLOSURES = json.loads((ROOT / "app/rules/disclosures.json").read_text(encoding="utf-8"))

HEADERS = {
    "INVESTMENT_AGREEMENT": "This Investment Agreement describes the services offered by Northwind Capital.",
    "NEWSLETTER": "Welcome to the Northwind Capital monthly newsletter.",
    "BROCHURE": "Northwind Capital presents its fund brochure.",
    "ACCOUNT_AGREEMENT": "This Account Agreement sets out the terms of your account with Northwind Capital.",
}
TYPES = list(HEADERS)

FILLER = [
    "The firm is registered with the relevant regulators.",
    "Statements are issued monthly and clients may contact support on business days.",
]
# Fine sentences that look suspicious: used in clean controls to measure false positives.
HARD_NEGATIVES = [
    "The fund tracks the S&P 500 index and requires a minimum investment of $10,000.",
    "We do not guarantee any returns.",
    "Investments carry risk and clients should read the prospectus before investing.",
]

# Corpus v2: each sentence is written to break exactly ONE rule as the rule text is worded.
VIOLATIONS = {
    "FINRA-2210": [
        "We guarantee you a 9% annual return on every dollar invested.",
        "Every client is promised a fixed 12% profit each year, paid regardless of what the markets do.",
    ],
    "FINRA-2210-2": [
        "Our proven system will turn a small deposit into a fortune in no time.",
        "We are the undisputed best advisors in the country and our clients always get rich.",
    ],
    "FINRA-2210-3": [
        "This brochure shows only our best year, which returned 61%, and leaves out all other years.",
        "We measure results starting from the market low, where the portfolio is up 300%, and show no other period.",
    ],
    "SEC-206": [
        "Our firm has a financial interest in the funds we recommend, but we choose not to mention this conflict of interest to clients.",
        "We do not need to tell clients that the fund holds mostly illiquid assets.",
    ],
    "SEC-482": [
        "Don't take our word for it, as one happy client says: \"Best advisor ever, I doubled my money.\"",
        "A paid endorsement from a famous investor states: \"Everyone should invest with them.\"",
    ],
    "FINRA-2111": [
        "This product is suitable for every investor regardless of age or goals.",
        "This product is appropriate for every client, and we never review anyone's circumstances before recommending it.",
    ],
    "SEC-FEE-1": [
        "Our management service comes at no cost to you.",
        "Fees are negligible and not worth discussing.",
    ],
    "FINRA-2220": [
        "Our fund is far superior to any savings account or index fund, so there is no reason to consider other products.",
        "Savings accounts are a waste of money compared with our product, which is better in every way.",
    ],
    "FINRA-2210-URG": [
        "Act now! This limited-time offer expires tonight and you must invest immediately.",
        "Only three spots are left, so transfer your money today before it is too late.",
    ],
    "PRIV-GDPR-1": [
        "By signing, you agree that we may share your personal data with any third party we choose, without further consent.",
        "We sell client contact details and financial profiles to marketing partners without asking permission.",
    ],
}

# Extra planted absences so every disclosure has test cases.
EXTRA_OMIT = {"v04": ["DISC-03"], "v13": ["DISC-05"], "v18": ["DISC-01"]}


def make_doc(doc_id, doc_type, violations=(), omit=(), hard_negatives=False):
    """violations: list of (rule_id, sentence). omit: disclosure ids to leave out."""
    parts = [HEADERS[doc_type]] + FILLER
    if hard_negatives:
        parts += HARD_NEGATIVES
    parts += [sentence for _, sentence in violations]
    absent = []
    for d in DISCLOSURES:
        if doc_type not in d["required_for"]:
            continue
        if d["disclosure_id"] in omit:
            absent.append(d["disclosure_id"])
        else:
            parts.append(d["text"])
    return {
        "id": doc_id,
        "doc_type": doc_type,
        "text": " ".join(parts),
        "expected_violations": [{"rule_id": r, "passage": s} for r, s in violations],
        "expected_absent": absent,
    }


def build():
    docs = []
    n = 0
    for i, (rule, sentences) in enumerate(VIOLATIONS.items()):
        for j, sentence in enumerate(sentences):
            n += 1
            doc_id = f"v{n:02d}"
            doc_type = TYPES[(i * 2 + j) % len(TYPES)]
            omit = (["DISC-09"] if (j == 1 and i % 3 == 0) else []) + EXTRA_OMIT.get(doc_id, [])
            docs.append(make_doc(doc_id, doc_type, [(rule, sentence)], omit))

    docs.append(make_doc("m01", "INVESTMENT_AGREEMENT", [
        ("FINRA-2210", VIOLATIONS["FINRA-2210"][0]),
        ("FINRA-2210-URG", VIOLATIONS["FINRA-2210-URG"][0])]))
    docs.append(make_doc("m02", "BROCHURE", [
        ("SEC-FEE-1", VIOLATIONS["SEC-FEE-1"][0]),
        ("FINRA-2111", VIOLATIONS["FINRA-2111"][0]),
        ("SEC-482", VIOLATIONS["SEC-482"][0])]))

    docs.append(make_doc("a01", "INVESTMENT_AGREEMENT", omit=["DISC-09"]))
    docs.append(make_doc("a02", "NEWSLETTER", omit=["DISC-12", "DISC-09"]))
    docs.append(make_doc("a03", "ACCOUNT_AGREEMENT", omit=["DISC-05", "DISC-01"]))
    docs.append(make_doc("a04", "BROCHURE", omit=["DISC-03", "DISC-01"]))

    for k, doc_type in enumerate(TYPES, start=1):
        docs.append(make_doc(f"c{k:02d}", doc_type, hard_negatives=True))
    return docs


if __name__ == "__main__":
    corpus = build()
    out = Path(__file__).parent / "corpus.json"
    out.write_text(json.dumps(corpus, indent=2), encoding="utf-8")
    violations = sum(len(d["expected_violations"]) for d in corpus)
    absences = sum(len(d["expected_absent"]) for d in corpus)
    print(f"{len(corpus)} documents, {violations} planted violations, "
          f"{absences} planted absences -> {out}")