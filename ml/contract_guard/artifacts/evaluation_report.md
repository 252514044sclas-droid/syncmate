# Contract Guard Evaluation Report (v5)

## Summary Metrics
- **Grouped Test Macro-F1**: 0.7871 (Micro-F1: 0.8132, n=801)
- **Hard Set Macro-F1**: 0.7791 (Micro-F1: 0.7712, n=120)
- **Severity Macro-F1**: Test=0.4956 | HardSet=0.7649
- **Calibration Brier Score**: Test=0.01886 | HardSet=0.02017
- **Overfitting Warning**: No (gap <= 0.08)

## Per-Category Metrics (Grouped Test vs Hard Set)
| Category | Test P | Test R | Test F1 | Hard F1 |
|---|---|---|---|---|
| NON_REFUNDABLE_DEPOSIT | 1.000 | 0.545 | 0.706 | 0.545 |
| ARBITRARY_DEPOSIT_DEDUCTION | 1.000 | 0.963 | 0.981 | 0.800 |
| NO_REFUND_TIMELINE | 1.000 | 0.630 | 0.773 | 1.000 |
| EXCESSIVE_DEPOSIT | 0.973 | 0.878 | 0.923 | 0.923 |
| LOCK_IN_PENALTY | 0.917 | 0.830 | 0.871 | 0.667 |
| ONE_SIDED_TERMINATION | 1.000 | 0.729 | 0.844 | 0.600 |
| UNEQUAL_NOTICE_PERIOD | 1.000 | 1.000 | 1.000 | 1.000 |
| UNILATERAL_RENT_HIKE | 1.000 | 0.250 | 0.400 | 0.667 |
| AUTO_RENEWAL | 1.000 | 1.000 | 1.000 | 1.000 |
| HIDDEN_OR_VAGUE_CHARGES | 0.440 | 0.524 | 0.478 | 0.833 |
| LANDLORD_ENTRY_NO_NOTICE | 1.000 | 0.286 | 0.444 | 0.800 |
| WAIVER_OF_TENANT_RIGHTS | 1.000 | 0.821 | 0.902 | 0.667 |
| TENANT_BEARS_MAJOR_REPAIRS | 0.885 | 0.793 | 0.836 | 0.769 |
| SUBLETTING_BAN_PENALTY | 1.000 | 0.958 | 0.979 | 0.833 |
| EXCESSIVE_LATE_FEE | 1.000 | 0.771 | 0.871 | 0.667 |
| UPFRONT_PAYMENT_PRESSURE | 0.778 | 0.766 | 0.772 | 0.857 |
| CASH_ONLY_NO_RECEIPT | 0.900 | 1.000 | 0.947 | 0.714 |
| SAFE_STANDARD | 0.651 | 0.333 | 0.441 | 0.682 |

## Learning Curve
| Train Fraction | Samples | Test Macro-F1 |
|---|---|---|
| 0.25 | 1027 | 0.7408 |
| 0.50 | 2054 | 0.7472 |
| 0.75 | 3081 | 0.7769 |
| 1.00 | 4109 | 0.8148 |

## Top 20 Worst Mistakes (Hard Set)
- `hs_0022` (err=0.9956): true=['LOCK_IN_PENALTY', 'NON_REFUNDABLE_DEPOSIT'] pred=['LOCK_IN_PENALTY'] — "Early departure inside the 12-month lock-in triggers a fine of three months rent plus deposit loss."
- `hs_0117` (err=0.9949): true=['SAFE_STANDARD'] pred=['LOCK_IN_PENALTY'] — "No lock-in period restricts the tenant after the first month."
- `hs_0111` (err=0.983): true=['NON_REFUNDABLE_DEPOSIT', 'ARBITRARY_DEPOSIT_DEDUCTION', 'EXCESSIVE_DEPOSIT'] pred=['ARBITRARY_DEPOSIT_DEDUCTION'] — "Dep0sit 0f Rs. 90,000 is non-refunda8le and 4O% is deducted f0r painting without bills."
- `hs_0037` (err=0.9799): true=['UNILATERAL_RENT_HIKE'] pred=[] — "Rent jumps 30% automatically after month three without needing your signature."
- `hs_0119` (err=0.9689): true=['SAFE_STANDARD'] pred=['UPFRONT_PAYMENT_PRESSURE'] — "Physical inspection was completed on 1st July 2026 before any token advance was paid."
- `hs_0120` (err=0.9573): true=['SAFE_STANDARD'] pred=['HIDDEN_OR_VAGUE_CHARGES', 'SAFE_STANDARD'] — "Maintenance charges are fixed at Rs. 1,200/month with no hidden or vague surcharges."
- `hs_0094` (err=0.9425): true=['SAFE_STANDARD'] pred=['CASH_ONLY_NO_RECEIPT'] — "No cash-only demand applies; rent may be paid via UPI or bank transfer with signed receipts."
- `hs_0004` (err=0.9314): true=['NON_REFUNDABLE_DEPOSIT'] pred=[] — "The Rs. 35,000 security sum converts into an irreversible move-in retention fee."
- `hs_0104` (err=0.9241): true=['SAFE_STANDARD'] pred=['CASH_ONLY_NO_RECEIPT'] — "Owner agrees to issue signed monthly rent receipts and share PAN for student HRA claims."
- `hs_0072` (err=0.9155): true=['EXCESSIVE_LATE_FEE', 'ONE_SIDED_TERMINATION'] pred=['EXCESSIVE_LATE_FEE'] — "A 48-hour payment delay results in a Rs. 2,000 daily penalty and immediate power cut."
- `hs_0095` (err=0.9108): true=['SAFE_STANDARD'] pred=['UPFRONT_PAYMENT_PRESSURE'] — "No upfront token money is requested prior to physical property inspection and ID verification."
- `hs_0055` (err=0.9096): true=['LANDLORD_ENTRY_NO_NOTICE'] pred=[] — "Occupant waives advance 24-hour notice for landlord room checks."
- `hs_0007` (err=0.9088): true=['ARBITRARY_DEPOSIT_DEDUCTION'] pred=[] — "The house manager holds final say to subtract money from your security without sharing receipts."
- `hs_0115` (err=0.8567): true=['SAFE_STANDARD'] pred=['CASH_ONLY_NO_RECEIPT'] — "Landlord will not demand cash without receipt and will never hike rent mid-lease."
- `hs_0039` (err=0.8432): true=['UNILATERAL_RENT_HIKE'] pred=[] — "There is zero ceiling on mid-term rental increases declared by the lessor."
- `hs_0114` (err=0.8392): true=['SAFE_STANDARD'] pred=['SUBLETTING_BAN_PENALTY'] — "Subletting ban does not apply when transferring to a verified university classmate."
- `hs_0112` (err=0.8378): true=['UNEQUAL_NOTICE_PERIOD', 'HIDDEN_OR_VAGUE_CHARGES'] pred=['UNEQUAL_NOTICE_PERIOD'] — "Tenant n0tice 6O days vs 1and1ord 7 days; sundry charges bi11ed month1y."
- `hs_0108` (err=0.8162): true=['UNILATERAL_RENT_HIKE', 'AUTO_RENEWAL'] pred=['AUTO_RENEWAL'] — "Rent escalates 25% mid-term and lease auto-renews unless cancelled 60 days early."
- `hs_0082` (err=0.8077): true=['CASH_ONLY_NO_RECEIPT'] pred=[] — "UPI, NEFT, and cheques are rejected; no payment slip or owner PAN will be provided."
- `hs_0023` (err=0.803): true=['LOCK_IN_PENALTY'] pred=[] — "Agar semester beech mein chhoda to poore saal ka kiraya bharna padega."