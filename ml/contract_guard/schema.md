# Contract Guard Dataset & Annotation Schema

## 1. Clause-Level Labeled Data (`data/labeled/clauses.jsonl` / `.csv`)
Each row represents a single segmented contract clause.

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Unique clause row ID (e.g. `cg_00001`) |
| `doc_id` | `string` | Document identifier (`syn_doc_001`, `real_doc_012`, etc.) |
| `template_id` | `string` | Seed/template group ID used for **grouped train/val/test splitting** to prevent data leakage |
| `source` | `string` | One of: `original_written`, `synthetic`, `user_feedback`, `licensed_real` |
| `clause_text` | `string` | Raw clause text (anonymized if from real/feedback sources) |
| `labels` | `list[string]` | Multi-label list from the 18 Contract Guard categories |
| `severity` | `string` | `NONE`, `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` |
| `annotator_notes` | `string` | Optional context, rationale, or edge-case notes |

## 2. Categories (18 Multi-Label Classes)
1. `NON_REFUNDABLE_DEPOSIT` — Deposit declared non-refundable or forfeited without breach.
2. `ARBITRARY_DEPOSIT_DEDUCTION` — Unitemized/blanket deductions (e.g. mandatory 40% painting/cleaning cut).
3. `NO_REFUND_TIMELINE` — Deposit refund timeline omitted or deferred indefinitely.
4. `EXCESSIVE_DEPOSIT` — Deposit exceeding 2–3 months' rent for residential student housing.
5. `LOCK_IN_PENALTY` — Harsh lock-in requiring full remaining term rent on early exit.
6. `ONE_SIDED_TERMINATION` — Landlord can terminate/evict immediately while tenant is bound.
7. `UNEQUAL_NOTICE_PERIOD` — Asymmetric notice periods favoring the landlord.
8. `UNILATERAL_RENT_HIKE` — Landlord can raise rent mid-lease or at sole discretion.
9. `AUTO_RENEWAL` — Automatic lease renewal with penalty unless cancelled far in advance.
10. `HIDDEN_OR_VAGUE_CHARGES` — Unspecified "miscellaneous", "corpus", or surprise monthly fees.
11. `LANDLORD_ENTRY_NO_NOTICE` — Landlord reserves right to enter at any time without prior notice.
12. `WAIVER_OF_TENANT_RIGHTS` — Forces tenant to waive Rent Control / Model Tenancy Act recourse.
13. `TENANT_BEARS_MAJOR_REPAIRS` — Shifts structural, seepage, plumbing mainline, or masonry repairs to tenant.
14. `SUBLETTING_BAN_PENALTY` — Prohibits subletting/roommate replacement with steep financial penalty.
15. `EXCESSIVE_LATE_FEE` — Punitive daily late-payment fines or utility shutoff threats.
16. `UPFRONT_PAYMENT_PRESSURE` — Demands token/advance wire/UPI before physical inspection.
17. `CASH_ONLY_NO_RECEIPT` — Insists on cash-only rent/deposit without written receipts.
18. `SAFE_STANDARD` — Fair, balanced, or standard clause (including hard negatives mentioning risky terms fairly).

## 3. Sequence Tagging Data (`data/labeled/field_ner.jsonl`)
BIO-tagged token sequences for the `sklearn-crfsuite` CRF field extractor:
- `RENT_AMOUNT`
- `DEPOSIT_AMOUNT`
- `NOTICE_PERIOD`
- `LEASE_TERM`
- `ESCALATION_PERCENT`
- `LOCK_IN_PERIOD`
- `LATE_FEE`

## 4. Document-Level Data (`data/labeled/documents.jsonl`)
Full assembled or real labeled agreements:
- `doc_id`, `source`, `text`, `risk_score` (0–100), `risk_level` (`SAFE`, `SUSPICIOUS`, `HIGH_RISK`), `is_lease` (`true`/`false`).

