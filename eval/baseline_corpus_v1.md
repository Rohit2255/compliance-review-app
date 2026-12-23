# Evaluation Results

- Date: 2026-12-23
- Model: `openai/gpt-oss-120b`, prompt version: `v3`
- Documents scored: 28 of 28
- Absence threshold (similarity): 0.75
- AI flags discarded by the substring validator: 0

## Violation detection, per rule

| Rule | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| FINRA-2111 | 2 | 0 | 1 | 1.00 | 0.67 |
| FINRA-2210 | 3 | 4 | 0 | 0.43 | 1.00 |
| FINRA-2210-2 | 1 | 2 | 1 | 0.33 | 0.50 |
| FINRA-2210-3 | 0 | 2 | 2 | 0.00 | 0.00 |
| FINRA-2210-URG | 3 | 0 | 0 | 1.00 | 1.00 |
| FINRA-2220 | 1 | 0 | 1 | 1.00 | 0.50 |
| PRIV-GDPR-1 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-206 | 2 | 0 | 0 | 1.00 | 1.00 |
| SEC-482 | 3 | 0 | 0 | 1.00 | 1.00 |
| SEC-FEE-1 | 2 | 1 | 1 | 0.67 | 0.67 |
| **Overall** | 19 | 9 | 6 | 0.68 | 0.76 |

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

- FALSE POSITIVE  v02: rule FINRA-2210-2
- FALSE POSITIVE  v03: rule FINRA-2210
- MISSED          v03: rule FINRA-2210-2
- FALSE POSITIVE  v04: rule FINRA-2210
- FALSE POSITIVE  v05: rule FINRA-2210
- MISSED          v05: rule FINRA-2210-3
- FALSE POSITIVE  v06: rule FINRA-2210
- MISSED          v06: rule FINRA-2210-3
- FALSE POSITIVE  v07: rule SEC-FEE-1
- FALSE POSITIVE  v12: rule FINRA-2210-2
- MISSED          v12: rule FINRA-2111
- FALSE POSITIVE  v15: rule FINRA-2210-3
- MISSED          v15: rule FINRA-2220
- FALSE POSITIVE  m02: rule FINRA-2210-3
- MISSED          m02: rule SEC-FEE-1
