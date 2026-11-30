# SyncMate Contract Guard — Model Card

## Model Overview
Contract Guard is an **in-house, self-trained ML pipeline** built from scratch using open-source libraries (`scikit-learn`, `sklearn-crfsuite`, `numpy`, `pandas`, `joblib`). It uses **no pretrained third-party language models** and **no external AI APIs**.

It consists of 5 coordinated models:
1. **Lease vs. Not-a-Lease Classifier**: TF-IDF + Calibrated Logistic Regression.
2. **Multi-Label Clause Risk Classifier**: TF-IDF (word 1–2 grams + char 3–5 grams) with per-category tuned thresholds across 18 categories.
3. **Clause Severity Classifier**: Multi-class (`NONE`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) calibrated classifier.
4. **CRF Field Extractor**: `sklearn-crfsuite` BIO sequence tagger for `RENT_AMOUNT`, `DEPOSIT_AMOUNT`, `NOTICE_PERIOD`, `LEASE_TERM`, `ESCALATION_PERCENT`, `LOCK_IN_PERIOD`, and `LATE_FEE`.
5. **Document Risk Model**: Gradient Boosted Regressor & Classifier over document-level risk signals.

## Intended Use
- Educational and informational screening of student residential lease and sublease drafts in India.
- **Not legal advice**: This tool is an automated review assistant and does not replace a qualified lawyer.

## Data Sources
- **Original & Synthetic Seed Corpus**: 4,836+ originally authored clauses across 18 categories (formal legal, plain English, Hinglish, numbered, OCR-noisy, and hard-negative fair clauses).
- **Hard Set**: 120+ independently authored evaluation clauses in distinct phrasing styles.
- **User Feedback Queue**: Opt-in anonymized user feedback reviewed by a human before promotion (`review_feedback.py`).

## Known Weaknesses & Limitations
- Trained primarily on Indian student rental terminology (INR, Model Tenancy Act, Hinglish phrases); may underperform on commercial leases or non-Indian jurisdictions.
- Scanned/photographed contracts rely on Tesseract OCR quality; blurry or skewed photos degrade downstream clause classification.
- Sequence tagger may return `null` ("Not mentioned") for unusual phrasing of rent or deposit amounts.

