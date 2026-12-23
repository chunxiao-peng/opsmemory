# OpsMemory benchmark results

- Backend: **local-fallback (not Meko)**  (local fallback — NOT a Meko measurement)
- Tasks: 10, runs per task per path: 10
- Cost assumption: $0.003 per 1K context tokens

| Path | Runs | Total ctx tokens (est) | Mean ctx tokens | Mean latency (ms) | Quality (rule hit) | Est. cost (USD) |
|---|---|---|---|---|---|---|
| Baseline (full context) | 100 | 182420 | 1824.2 | 0.011 | 1.0 | 0.54726 |
| Retrieval (local-fallback (not Meko)) | 100 | 28910 | 289.1 | 0.061 | 1.0 | 0.08673 |

Token reduction factor: **6.31x**

| Task | Agent | Baseline tok | Retrieval tok | Baseline quality | Retrieval quality |
|---|---|---|---|---|---|
| t01 | listing | 1824 | 317 | 1.0 | 1.0 |
| t02 | listing | 1828 | 288 | 1.0 | 1.0 |
| t03 | ads | 1824 | 287 | 1.0 | 1.0 |
| t04 | campaign | 1830 | 297 | 1.0 | 1.0 |
| t05 | campaign | 1827 | 310 | 1.0 | 1.0 |
| t06 | ads | 1818 | 290 | 1.0 | 1.0 |
| t07 | listing | 1822 | 269 | 1.0 | 1.0 |
| t08 | listing | 1820 | 279 | 1.0 | 1.0 |
| t09 | campaign | 1829 | 297 | 1.0 | 1.0 |
| t10 | ads | 1820 | 257 | 1.0 | 1.0 |

## Shared-memory demo

- Written by: Ads Agent
- Decision: Decision by Ads Agent (2026-12-23): clearance series for synthetic SKUs A, B, and C are capped at 8 credits/day total; any series spending 30-40 credits with no orders gets paused and its listing checked before any budget increase.
- Asked by: Campaign/Inventory Agent (fresh session)
- Recalled correctly: **True**

## Notes
- Token counts are chars/4 estimates of assembled prompt context.
- Quality = share of expected rules present in context.
- Fallback backend results are not Meko measurements.
