import argparse
import hashlib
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
from app.llm.masked_client import MaskedLlmClient, RateLimitedError
from app.pii import store
from app.pii.detector import build_analyzer
from app.pii.masker import mask
from app.rules.absence import THRESHOLD, check_absences, load_disclosures
from app.rules.loader import load_rules

CORPUS_PATH = ROOT / "eval" / "corpus.json"
CACHE_PATH = ROOT / "eval" / ".llm_cache.json"
REPORT_PATH = ROOT / "EVAL_RESULTS.md"


def doc_key(doc, model, run):
    """Cache key includes a hash of the text, so an edited document never reuses a stale answer."""
    h = hashlib.sha1(doc["text"].encode("utf-8")).hexdigest()[:10]
    return f"{doc['id']}|{h}|{PROMPT_VERSION}|{model}|run{run}"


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
    ap.add_argument("--runs", type=int, default=3, help="LLM runs per document (majority vote)")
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
    discarded_total = scored_docs = seen_pairs = unanimous_pairs = 0

    for i, doc in enumerate(corpus, 1):
        masked = mask(doc["text"], analyzer)
        store.save_mapping(doc["id"], masked.mapping)

        runs_ok, notes = [], []
        for run in range(1, args.runs + 1):
            key = doc_key(doc, model, run)
            if key in cache and not args.no_cache:
                runs_ok.append(cache[key])
                notes.append("cached")
                continue
            try:
                valid, discarded = analyze_document(
                    doc["id"], masked.masked_text, client, rules)
            except RateLimitedError as e:
                print(f"\nGroq rate limit reached (retry in about {int(e.retry_after)}s). "
                      "Progress is saved: run the same command again later to continue.")
                sys.exit(0)
            except Exception as e:
                notes.append(f"FAILED {type(e).__name__}")
                continue
            entry = {"rules": sorted({f["rule_id"] for f in valid}),
                     "discarded": len(discarded)}
            cache[key] = entry
            CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")
            runs_ok.append(entry)
            notes.append("live")
            time.sleep(args.delay)

        print(f"[{i}/{len(corpus)}] {doc['id']}  {', '.join(notes)}")
        if not runs_ok:
            failed.append(doc["id"])
            continue
        scored_docs += 1

        n_ok = len(runs_ok)
        counts = {}
        for e in runs_ok:
            discarded_total += e["discarded"]
            for r in e["rules"]:
                counts[r] = counts.get(r, 0) + 1
        predicted = {r for r, c in counts.items() if c * 2 > n_ok}  # strict majority
        seen_pairs += len(counts)
        unanimous_pairs += sum(1 for c in counts.values() if c == n_ok)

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

    stability = (f"{unanimous_pairs} of {seen_pairs} flagged (document, rule) pairs were "
                 f"flagged in every run ({100 * unanimous_pairs / seen_pairs:.0f}%)"
                 if seen_pairs else "no flags raised")
    report = [
        "# Evaluation Results", "",
        f"- Date: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        f"- Model: `{model}`, prompt version: `{PROMPT_VERSION}`, temperature 0",
        f"- Documents scored: {scored_docs} of {len(corpus)}"
        + (f" (failed: {', '.join(failed)})" if failed else ""),
        f"- Runs per document: {args.runs}; a rule counts as flagged on a strict majority of runs",
        f"- Run-to-run stability: {stability}",
        f"- Absence threshold (similarity): {THRESHOLD}",
        f"- AI flags discarded by the substring validator (all runs): {discarded_total}", "",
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