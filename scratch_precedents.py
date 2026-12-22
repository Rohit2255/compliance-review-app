from app.embeddings import embed
from app.rules.precedents import find_similar

masked = open("fixtures/sample_agreement.txt", encoding="ascii").read().replace(
    "Jane Smith", "[CLIENT_1]").replace("987-65-4321", "[SSN_1]").replace(
    "#AC-99120", "[ACCOUNT_1]")

for p in find_similar(masked, embed):
    print(p["similarity"], p["doc_id"], p["decision"], p["officer"], "-", p["note"])