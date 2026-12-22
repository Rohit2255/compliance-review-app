import argparse
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from app.embeddings import embed
from app.inspection.agent import PROMPT_VERSION, analyze_document
from app.llm.masked_client import MaskedLlmClient
from app.pii import store
from app.pii.detector import build_analyzer
from app.pii.masker import mask
from app.rules.absence import THRESHOLD, check_absences, load_disclosures
from app.rules.loader import load_rules

CORPUS_PATH = ROOT / "eval" / "corpus.json"
CACHE_PATH = ROOT / "eval" / ".llm_cache.json"
REPORT_PATH = ROOT / "EVAL_RESULTS.md"


def prf(tp, fp, fn):
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    return p, r


def render(title, stats):
    def cell(v):
        return "-" if v is None else f"{v:.2f}"

    lines = [f"| {title} | TP | FP | FN | Precision | Recall |",
             "|---|---|---|---|---|---|"]
    total = {"tp": 0, "fp": 0, "fn": 0}
    for key in sorted(stats):
        s = stats[key]
        p, r = prf(s["tp"], s["fp"], s["fn"])
        lines.append(f"| {key} | {s['tp']} | {s['fp']} | {s['fn']} | {cell(p)} | {cell(r)} |")
        for k in total:
            total[k] += s[k]
    p, r = prf(total["tp"], total["fp"], total["fn"])
    lines.append(f"| **Overall** | {total['tp']} | {total['fp']} | {total['fn']} "
                 f"| {cell(p)} | {cell(r)} |")
    return "\n".join(lines)


def score(stats, key, predicted, expected, details, doc_id, kind):
    if key in predicted and key in expected:
        stats[key]["tp"] += 1
    elif key in predicted:
        stats[key]["fp"] += 1
        details.append(f"FALSE POSITIVE  {doc_id}: {kind} {key}")
    elif key in expected:
        stats[key]["fn"] += 1
        details.append(f"MISSED          {doc_id}: {kind} {key}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-cache", action="store_true", help="ignore saved LLM answers")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between LLM calls")
    ap.add_argument("--limit", type=int, default=0, help="only run the first N documents")
    args = ap.parse_args()

    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    if args.limit:
        corpus = corpus[:args.limit]
    rules = load_rules()
    disclosures = load_disclosures()
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    store.DB_PATH = str(Path(tempfile.mkdtemp()) / "eval.db")  # never touch compliance.db
    analyzer = build_analyzer()
    client = MaskedLlmClient(analyzer, os.environ["GROQ_API_KEY"], model)

    cache = {}
    if CACHE_PATH.exists() and not args.no_cache:
        cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))

    viol = {r: {"tp": 0, "fp": 0, "fn": 0} for r in rules}
    absn = {d["disclosure_id"]: {"tp": 0, "fp": 0, "fn": 0} for d in disclosures}
    details, failed = [], []
    discarded_total = 0
    scored_docs = 0

    for i, doc in enumerate(corpus, 1):
        masked = mask(doc["text"], analyzer)
        key = f"{doc['id']}|{PROMPT_VERSION}|{model}"

        if key in cache:
            entry, note = cache[key], "cached"
        else:
            store.save_mapping(doc["id"], masked.mapping)
            try:
                valid, discarded = analyze_document(
                    doc["id"], masked.masked_text, client, rules)
            except Exception as e:
                failed.append(f"{doc['id']} ({type(e).__name__})")
                print(f"[{i}/{len(corpus)}] {doc['id']}  FAILED: {type(e).__name__}")
                continue
            entry = {"rules": sorted({f["rule_id"] for f in valid}),
                     "discarded": len(discarded)}
            cache[key] = entry
            CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")
            note = "live"
            time.sleep(args.delay)

        print(f"[{i}/{len(corpus)}] {doc['id']}  {note}")
        scored_docs += 1
        discarded_total += entry["discarded"]

        predicted = set(entry["rules"])
        expected = {v["rule_id"] for v in doc["expected_violations"]}
        for rule_id in rules:
            score(viol, rule_id, predicted, expected, details, doc["id"], "rule")

        pred_abs = {f["disclosure_id"] for f in
                    check_absences(masked.masked_text, doc["doc_type"], embed)}
        exp_abs = set(doc["expected_absent"])
        for d in disclosures:
            if doc["doc_type"] in d["required_for"]:
                score(absn, d["disclosure_id"], pred_abs, exp_abs, details, doc["id"],
                      "disclosure")

    if scored_docs == 0:
        print("\nNo documents were scored (all calls failed). Check the key, model and network.")
        return

    report = [
        "# Evaluation Results", "",
        f"- Date: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        f"- Model: `{model}`, prompt version: `{PROMPT_VERSION}`",
        f"- Documents scored: {scored_docs} of {len(corpus)}"
        + (f" (failed: {', '.join(failed)})" if failed else ""),
        f"- Absence threshold (similarity): {THRESHOLD}",
        f"- AI flags discarded by the substring validator: {discarded_total}", "",
        "## Violation detection, per rule", "", render("Rule", viol), "",
        "## Missing-disclosure detection, per disclosure", "", render("Disclosure", absn), "",
        "## Mismatches", "",
    ]
    report += [f"- {d}" for d in details] or ["- none"]
    
    text = "\n".join(report)
    REPORT_PATH.write_text(text + "\n", encoding="utf-8")
    print("\n" + text)
    print(f"\nSaved to {REPORT_PATH}")


if __name__ == "__main__":
    main()