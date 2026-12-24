# Evaluation Results

- Date: 2026-12-24
- Model: `openai/gpt-oss-120b`, prompt version: `v3`, temperature 0
- Documents scored: 30 of 30
- Runs per document: 3; a rule counts as flagged on a strict majority of runs
- Run-to-run stability: 22 of 28 flagged (document, rule) pairs were flagged in every run (79%)
- Absence threshold (similarity): 0.75
- AI flags discarded by the substring validator (all runs): 0

## Violation detection, per rule

| Rule | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| FINRA-2111 | 3 | 1 | 0 | 0.75 | 1.00 |
| FINRA-2210 | 3 | 2 | 0 | 0.60 | 1.00 |
| FINRA-2210-2 | 1 | 0 | 1 | 1.00 | 0.50 |
| FINRA-2210-3 | 2 | 0 | 0 | 1.00 | 1.00 |
| FINRA-2210-URG | 3 | 0 | 0 | 1.00 | 1.00 |
| FINRA-2220 | 2 | 0 | 0 | 1.00 | 1.00 |
| PRIV-GDPR-1 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-206 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-482 | 3 | 0 | 0 | 1.00 | 1.00 |
| SEC-FEE-1 | 2 | 0 | 1 | 1.00 | 0.67 |
| **Overall** | 23 | 3 | 2 | 0.88 | 0.92 |

## Missing-disclosure detection, per disclosure

| Disclosure | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| DISC-01 | 3 | 0 | 0 | 1.00 | 1.00 |
| DISC-03 | 2 | 0 | 0 | 1.00 | 1.00 |
| DISC-05 | 2 | 0 | 0 | 1.00 | 1.00 |
| DISC-09 | 4 | 0 | 0 | 1.00 | 1.00 |
| DISC-12 | 1 | 0 | 0 | 1.00 | 1.00 |
| **Overall** | 12 | 0 | 0 | 1.00 | 1.00 |

## Mismatches

- FALSE POSITIVE  v03: rule FINRA-2210
- FALSE POSITIVE  v04: rule FINRA-2210
- MISSED          v04: rule FINRA-2210-2
- MISSED          v13: rule SEC-FEE-1
- FALSE POSITIVE  v15: rule FINRA-2111
