# Evaluation Results

- Date: 2026-12-22
- Model: `openai/gpt-oss-120b`, prompt version: `v2`
- Documents scored: 28 of 28
- Absence threshold (similarity): 0.75
- AI flags discarded by the substring validator: 0

## Violation detection, per rule

| Rule | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| FINRA-2111 | 2 | 0 | 1 | 1.00 | 0.67 |
| FINRA-2210 | 3 | 4 | 0 | 0.43 | 1.00 |
| FINRA-2210-2 | 2 | 0 | 0 | 1.00 | 1.00 |
| FINRA-2210-3 | 1 | 1 | 1 | 0.50 | 0.50 |
| FINRA-2210-URG | 3 | 0 | 0 | 1.00 | 1.00 |
| FINRA-2220 | 2 | 0 | 0 | 1.00 | 1.00 |
| PRIV-GDPR-1 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-206 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-482 | 3 | 0 | 0 | 1.00 | 1.00 |
| SEC-FEE-1 | 2 | 1 | 1 | 0.67 | 0.67 |
| **Overall** | 22 | 6 | 3 | 0.79 | 0.88 |

## Missing-disclosure detection, per disclosure

| Disclosure | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| DISC-01 | 0 | 0 | 0 | - | - |
| DISC-03 | 0 | 0 | 0 | - | - |
| DISC-05 | 0 | 0 | 0 | - | - |
| DISC-09 | 4 | 0 | 0 | 1.00 | 1.00 |
| DISC-12 | 1 | 0 | 0 | 1.00 | 1.00 |
| **Overall** | 5 | 0 | 0 | 1.00 | 1.00 |

## Mismatches

- FALSE POSITIVE  v03: rule FINRA-2210
- FALSE POSITIVE  v05: rule FINRA-2210
- FALSE POSITIVE  v06: rule FINRA-2210
- MISSED          v06: rule FINRA-2210-3
- FALSE POSITIVE  v07: rule SEC-FEE-1
- FALSE POSITIVE  v12: rule FINRA-2210
- MISSED          v12: rule FINRA-2111
- MISSED          v13: rule SEC-FEE-1
- FALSE POSITIVE  v15: rule FINRA-2210-3
