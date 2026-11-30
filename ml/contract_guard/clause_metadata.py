"""
Lookup table of human-authored explanations, titles, and negotiation advice
keyed by Contract Guard category. Used during inference after ML classification.
"""

CATEGORIES = [
    "NON_REFUNDABLE_DEPOSIT",
    "ARBITRARY_DEPOSIT_DEDUCTION",
    "NO_REFUND_TIMELINE",
    "EXCESSIVE_DEPOSIT",
    "LOCK_IN_PENALTY",
    "ONE_SIDED_TERMINATION",
    "UNEQUAL_NOTICE_PERIOD",
    "UNILATERAL_RENT_HIKE",
    "AUTO_RENEWAL",
    "HIDDEN_OR_VAGUE_CHARGES",
    "LANDLORD_ENTRY_NO_NOTICE",
    "WAIVER_OF_TENANT_RIGHTS",
    "TENANT_BEARS_MAJOR_REPAIRS",
    "SUBLETTING_BAN_PENALTY",
    "EXCESSIVE_LATE_FEE",
    "UPFRONT_PAYMENT_PRESSURE",
    "CASH_ONLY_NO_RECEIPT",
    "SAFE_STANDARD",
]

RISK_CATEGORIES = [c for c in CATEGORIES if c != "SAFE_STANDARD"]

SEVERITY_LEVELS = ["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

CATEGORY_METADATA = {
    "NON_REFUNDABLE_DEPOSIT": {
        "title": "Non-Refundable Security Deposit",
        "explanation": "Declares part or all of the security deposit non-refundable regardless of property condition.",
        "recommendation": "Insist on a written clause confirming 100% of the security deposit is refundable upon vacating, subject only to documented unpaid dues or actual damage beyond normal wear and tear.",
    },
    "ARBITRARY_DEPOSIT_DEDUCTION": {
        "title": "Arbitrary Deposit Deduction",
        "explanation": "Allows automatic percentage cuts (such as fixed painting or cleaning deductions) without itemized invoices.",
        "recommendation": "Require itemized bills for any deduction and explicitly exclude normal wear and tear from deposit charges.",
    },
    "NO_REFUND_TIMELINE": {
        "title": "Missing Deposit Refund Timeline",
        "explanation": "Leaves the security deposit refund deadline vague or completely unspecified after move-out.",
        "recommendation": "Add a concrete timeline requiring the landlord to refund the deposit within 15 to 30 days of key handover.",
    },
    "EXCESSIVE_DEPOSIT": {
        "title": "Excessive Security Deposit",
        "explanation": "Demands a security deposit well above standard student housing norms (typically 2 months' rent).",
        "recommendation": "Negotiate the deposit down to 2 months' rent in line with Model Tenancy Act guidelines.",
    },
    "LOCK_IN_PENALTY": {
        "title": "Punitive Lock-In Exit Penalty",
        "explanation": "Requires paying the entire remaining lease term or forfeiting the full deposit if you need to leave early.",
        "recommendation": "Request a reasonable early-exit option (such as 1 month's notice or finding a replacement tenant) after a short initial lock-in.",
    },
    "ONE_SIDED_TERMINATION": {
        "title": "One-Sided Termination / Eviction",
        "explanation": "Grants the landlord summary eviction or lock-change powers while restricting the tenant's right to exit.",
        "recommendation": "Remove any self-help lockout or utility shutoff language and require mutual written notice with due process.",
    },
    "UNEQUAL_NOTICE_PERIOD": {
        "title": "Unequal Notice Period",
        "explanation": "Imposes a significantly longer notice requirement on the tenant than on the landlord.",
        "recommendation": "Make the termination notice period symmetrical (for example, 30 days' written notice for both parties).",
    },
    "UNILATERAL_RENT_HIKE": {
        "title": "Unilateral Rent Increase",
        "explanation": "Permits the landlord to raise rent mid-lease or by an uncapped percentage at sole discretion.",
        "recommendation": "Fix the monthly rent for the entire lease term and cap any renewal increase at a mutually agreed 5%–8%.",
    },
    "AUTO_RENEWAL": {
        "title": "Trap Auto-Renewal Clause",
        "explanation": "Automatically locks you into another lease term with higher rent or penalty unless cancelled early.",
        "recommendation": "Change renewal to require explicit mutual written consent rather than automatic opt-out renewal.",
    },
    "HIDDEN_OR_VAGUE_CHARGES": {
        "title": "Hidden or Vague Extra Charges",
        "explanation": "Includes open-ended fees ('sundry', 'corpus', 'management surcharge') without fixed amounts.",
        "recommendation": "List every recurring and one-time fee explicitly in the agreement and state that no unlisted charges apply.",
    },
    "LANDLORD_ENTRY_NO_NOTICE": {
        "title": "Unannounced Landlord Entry",
        "explanation": "Allows the landlord or agents to enter the rented room/flat at any hour without prior notice.",
        "recommendation": "Require at least 24 hours' prior written or WhatsApp notice before landlord entry, except in genuine emergencies.",
    },
    "WAIVER_OF_TENANT_RIGHTS": {
        "title": "Waiver of Statutory Tenant Rights",
        "explanation": "Attempts to strip you of legal protections, Rent Authority access, or dispute remedies.",
        "recommendation": "Strike any clause waiving statutory rights under the Model Tenancy Act or local rent laws.",
    },
    "TENANT_BEARS_MAJOR_REPAIRS": {
        "title": "Major / Structural Repair Shifting",
        "explanation": "Shifts structural, seepage, plumbing mainline, or electrical wiring overhaul costs onto the tenant.",
        "recommendation": "Limit tenant responsibility to minor day-to-day upkeep and assign structural/plumbing/electrical repairs to the landlord.",
    },
    "SUBLETTING_BAN_PENALTY": {
        "title": "Strict Subletting / Replacement Ban",
        "explanation": "Prohibits finding a replacement roommate or subletting even for academic breaks, with heavy fines.",
        "recommendation": "Ask for permission to transfer or sublet to a verified student replacement with landlord approval not unreasonably withheld.",
    },
    "EXCESSIVE_LATE_FEE": {
        "title": "Excessive Late Payment Penalty",
        "explanation": "Imposes steep daily compounding fines or immediate utility disconnection for minor rent delays.",
        "recommendation": "Negotiate a 3–5 day grace period and a modest, capped late fee rather than daily compounding penalties.",
    },
    "UPFRONT_PAYMENT_PRESSURE": {
        "title": "Upfront Payment / No-Inspection Pressure",
        "explanation": "Pressures you to wire token money or deposit before seeing the property in person or verifying ownership.",
        "recommendation": "Never send UPI/wire/token advances before physically inspecting the property and verifying the owner's ID and title.",
    },
    "CASH_ONLY_NO_RECEIPT": {
        "title": "Cash-Only Without Written Receipts",
        "explanation": "Demands cash payments while refusing formal receipts or bank/UPI trails.",
        "recommendation": "Insist on traceable bank/UPI transfers and signed rent/deposit receipts for every payment.",
    },
    "SAFE_STANDARD": {
        "title": "Fair / Standard Clause",
        "explanation": "Clause reflects balanced residential tenancy terms.",
        "recommendation": "No change needed.",
    },
}

