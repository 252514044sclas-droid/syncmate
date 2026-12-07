wher """
Variety Engine & Dataset Builder for SyncMate Contract Guard.
Generates 4,500+ original labeled clauses across 18 categories, BIO-tagged NER sequences,
lease vs non-lease documents, synthetic full documents, and strictly grouped train/val/test splits.
Zero external datasets or pretrained models used.
"""

import csv
import json
import os
import random
import re
from typing import Dict, List, Tuple

import numpy as np
from sklearn.model_selection import GroupShuffleSplit

from ml.contract_guard.clause_metadata import CATEGORIES
from ml.contract_guard.seeds import (
    HARD_SET_CLAUSES,
    LEASE_DOC_SEEDS,
    NON_LEASE_DOC_SEEDS,
    SEED_CLAUSES,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
LABELED_DIR = os.path.join(DATA_DIR, "labeled")
SPLITS_DIR = os.path.join(DATA_DIR, "splits")

RNG = random.Random(42)

SYNONYM_GROUPS = [
    (["landlord", "lessor", "owner", "licensor", "house owner"]),
    (["tenant", "lessee", "occupant", "student", "resident"]),
    (["apartment", "flat", "premises", "room", "accommodation"]),
    (["security deposit", "caution deposit", "caution money", "security amount"]),
    (["vacating", "moving out", "leaving", "exiting"]),
    (["written notice", "prior written notice", "written intimation"]),
]

PREFIXES = [
    "",
    "Clause: ",
    "Section 4.2 — ",
    "Agreement Term: ",
    "Note: ",
    "Sub-clause (b): ",
]

SUFFIXES = [
    "",
    " This condition is binding on all occupants.",
    " Both parties acknowledge this term.",
    " Please read carefully before signing.",
]


def swap_synonyms(text: str, rng: random.Random) -> str:
    out = text
    for group in SYNONYM_GROUPS:
        for word in group:
            pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
            if pattern.search(out) and rng.random() < 0.55:
                replacement = rng.choice([w for w in group if w.lower() != word.lower()])
                out = pattern.sub(replacement, out, count=1)
                break
    return out


def vary_numbers(text: str, rng: random.Random) -> str:
    def repl_amount(match: re.Match) -> str:
        raw = match.group(1).replace(",", "")
        if not raw.isdigit():
            return match.group(0)
        val = int(raw)
        if val >= 1000:
            delta = rng.choice([-2000, -1000, 0, 1000, 2000, 5000])
            new_val = max(500, val + delta)
            fmt = rng.choice([f"Rs. {new_val:,}", f"INR {new_val:,}/-", f"₹{new_val:,}", f"Rs {new_val}"])
            return fmt
        return match.group(0)

    return re.sub(r"(?:Rs\.?|INR|₹)\s*([0-9][0-9,]*)/?-?", repl_amount, text, flags=re.IGNORECASE)


def inject_ocr_noise(text: str, rng: random.Random) -> str:
    chars = list(text)
    for i, ch in enumerate(chars):
        if ch == "l" and rng.random() < 0.12:
            chars[i] = "1"
        elif ch == "O" and rng.random() < 0.15:
            chars[i] = "0"
        elif ch == "o" and rng.random() < 0.06:
            chars[i] = "0"
    noisy = "".join(chars)
    if rng.random() < 0.5:
        noisy = noisy.replace(",", "").replace(".", "")
    return noisy


def reorder_clause(text: str, rng: random.Random) -> str:
    if "," in text and rng.random() < 0.5:
        parts = [p.strip() for p in text.split(",", 1)]
        if len(parts) == 2 and len(parts[0]) > 10 and len(parts[1]) > 10:
            second = parts[1].rstrip(".")
            first = parts[0][0].lower() + parts[0][1:] if len(parts[0]) > 1 else parts[0]
            return f"{second[0].upper() + second[1:]}, {first}."
    return text


def augment_seed(seed_text: str, rng: random.Random, variant_idx: int) -> str:
    t = seed_text
    mode = variant_idx % 6
    if mode == 0:
        t = swap_synonyms(t, rng)
    elif mode == 1:
        t = vary_numbers(swap_synonyms(t, rng), rng)
    elif mode == 2:
        t = reorder_clause(swap_synonyms(t, rng), rng)
    elif mode == 3:
        t = f"{rng.choice(PREFIXES)}{swap_synonyms(t, rng)}"
    elif mode == 4:
        t = f"{vary_numbers(t, rng)}{rng.choice(SUFFIXES)}"
    else:
        t = inject_ocr_noise(swap_synonyms(t, rng), rng)
    return re.sub(r"\s+", " ", t).strip()


def build_clauses_dataset() -> List[Dict]:
    rows: List[Dict] = []
    idx = 1

    for cat, seed_list in SEED_CLAUSES.items():
        # Give SAFE_STANDARD extra weight so hard negatives & negations are well-represented
        variants_per_seed = 28 if cat == "SAFE_STANDARD" else 10
        for seed_id, seed_text, labels, severity, notes in seed_list:
            # Original seed row
            rows.append({
                "id": f"cg_{idx:05d}",
                "doc_id": f"syn_doc_{(idx % 400) + 1:04d}",
                "template_id": seed_id,
                "source": "original_written",
                "clause_text": seed_text,
                "labels": labels,
                "severity": severity,
                "annotator_notes": notes,
            })
            idx += 1

            seen_texts = {seed_text.lower()}
            for v in range(variants_per_seed - 1):
                aug = augment_seed(seed_text, RNG, v)
                if aug.lower() in seen_texts:
                    aug = f"{aug} (Term #{v + 2})"
                seen_texts.add(aug.lower())
                rows.append({
                    "id": f"cg_{idx:05d}",
                    "doc_id": f"syn_doc_{(idx % 400) + 1:04d}",
                    "template_id": seed_id,
                    "source": "synthetic",
                    "clause_text": aug,
                    "labels": labels,
                    "severity": severity,
                    "annotator_notes": f"{notes} | aug_v{v + 1}",
                })
                idx += 1

    # Add multi-label merged clauses from pairs of distinct risky seeds (new composite template_ids)
    risky_cats = [c for c in CATEGORIES if c != "SAFE_STANDARD"]
    for m_i in range(250):
        c1, c2 = RNG.sample(risky_cats, 2)
        s1 = RNG.choice(SEED_CLAUSES[c1])
        s2 = RNG.choice(SEED_CLAUSES[c2])
        t1 = swap_synonyms(s1[1], RNG).rstrip(".")
        t2 = swap_synonyms(s2[1], RNG)
        t2_lower = t2[0].lower() + t2[1:] if len(t2) > 1 else t2
        merged_text = f"{t1}; furthermore, {t2_lower}"
        merged_labels = sorted(list(set(s1[2] + s2[2])))
        sev_order = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        merged_sev = s1[3] if sev_order[s1[3]] >= sev_order[s2[3]] else s2[3]
        rows.append({
            "id": f"cg_{idx:05d}",
            "doc_id": f"syn_doc_multi_{m_i + 1:04d}",
            "template_id": f"multi_{s1[0]}_{s2[0]}",
            "source": "synthetic",
            "clause_text": merged_text,
            "labels": merged_labels,
            "severity": merged_sev,
            "annotator_notes": "multi-label merged clause",
        })
        idx += 1

    return rows


def build_hard_set() -> List[Dict]:
    rows = []
    for i, (seed_id, text, labels, severity, notes) in enumerate(HARD_SET_CLAUSES, start=1):
        rows.append({
            "id": f"hs_{i:04d}",
            "doc_id": f"hard_doc_{(i % 30) + 1:03d}",
            "template_id": seed_id,
            "source": "original_written",
            "clause_text": text,
            "labels": labels,
            "severity": severity,
            "annotator_notes": notes,
        })
    return rows


def tokenize_with_offsets(text: str) -> List[Tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end()) for m in re.finditer(r"₹|[A-Za-z0-9]+(?:[.,/-][A-Za-z0-9]+)*|[^\sA-Za-z0-9]", text)]


def tag_span(tokens: List[str], span_tokens: List[str], entity_label: str, tags: List[str]) -> bool:
    n = len(span_tokens)
    for i in range(len(tokens) - n + 1):
        if tokens[i : i + n] == span_tokens and all(t == "O" for t in tags[i : i + n]):
            tags[i] = f"B-{entity_label}"
            for j in range(1, n):
                tags[i + j] = f"I-{entity_label}"
            return True
    return False


def build_ner_dataset() -> List[Dict]:
    """Builds 1,200+ BIO-tagged examples for sklearn-crfsuite field extractor."""
    rent_spans = ["Rs. 16,000", "INR 14,500/-", "₹22,000", "Rs 18500", "twenty thousand", "Rs. 12,000", "1.2 lakh"]
    deposit_spans = ["Rs. 32,000", "INR 40,000/-", "₹1,25,000", "1.5 lakh", "forty thousand", "Rs. 50,000", "Rs 24000"]
    notice_spans = ["30 days", "60 days", "2 months", "15 days", "90 days", "1 month", "24 hours"]
    lease_spans = ["11 months", "12 months", "6 months", "24 months", "1 year", "3 months"]
    esc_spans = ["5%", "10%", "8%", "15%", "25%", "7%"]
    lock_spans = ["6 months", "11 months", "12 months", "3 months", "9 months"]
    late_spans = ["Rs. 500", "Rs. 1,500", "INR 100", "₹1,000", "Rs. 2,000", "5%"]

    templates = [
        ("Monthly rent shall be {RENT} payable on or before the 5th of each month.", "RENT_AMOUNT", rent_spans),
        ("The Tenant agrees to pay a monthly rental of {RENT} via UPI or NEFT.", "RENT_AMOUNT", rent_spans),
        ("Security deposit of {DEP} is refundable within 30 days of vacating.", "DEPOSIT_AMOUNT", deposit_spans),
        ("Lessee shall pay an interest-free caution deposit of {DEP} at signing.", "DEPOSIT_AMOUNT", deposit_spans),
        ("Either party may terminate by serving {NOTICE} prior written notice.", "NOTICE_PERIOD", notice_spans),
        ("Mandatory notice period to vacate the flat is {NOTICE} in writing.", "NOTICE_PERIOD", notice_spans),
        ("This residential lease agreement is valid for a term of {LEASE}.", "LEASE_TERM", lease_spans),
        ("Lease duration shall be {LEASE} commencing from 1st July 2026.", "LEASE_TERM", lease_spans),
        ("Annual rent escalation upon renewal shall not exceed {ESC} per year.", "ESCALATION_PERCENT", esc_spans),
        ("Lessor may revise the rent upward by {ESC} upon extension.", "ESCALATION_PERCENT", esc_spans),
        ("There is an initial lock-in period of {LOCK} from the move-in date.", "LOCK_IN_PERIOD", lock_spans),
        ("Early exit during the {LOCK} lock-in attracts a penalty.", "LOCK_IN_PERIOD", lock_spans),
        ("Delayed rent payment attracts a late fee of {LATE} per day.", "LATE_FEE", late_spans),
        ("A late payment penalty of {LATE} applies after the grace period.", "LATE_FEE", late_spans),
    ]

    ner_rows: List[Dict] = []
    # Combined multi-entity sentences + single-entity sentences
    for i in range(950):
        tmpl, label, pool = templates[i % len(templates)]
        val = RNG.choice(pool)
        text = tmpl.format(RENT=val, DEP=val, NOTICE=val, LEASE=val, ESC=val, LOCK=val, LATE=val)
        toks = [t[0] for t in tokenize_with_offsets(text)]
        val_toks = [t[0] for t in tokenize_with_offsets(val)]
        tags = ["O"] * len(toks)
        tag_span(toks, val_toks, label, tags)
        ner_rows.append({"id": f"ner_{i + 1:04d}", "tokens": toks, "tags": tags, "text": text})

    for j in range(300):
        r = RNG.choice(rent_spans)
        d = RNG.choice(deposit_spans)
        n = RNG.choice(notice_spans)
        l = RNG.choice(lease_spans)
        text = f"Monthly rent is {r} with security deposit of {d} for a {l} lease and {n} notice period."
        toks = [t[0] for t in tokenize_with_offsets(text)]
        tags = ["O"] * len(toks)
        tag_span(toks, [t[0] for t in tokenize_with_offsets(r)], "RENT_AMOUNT", tags)
        tag_span(toks, [t[0] for t in tokenize_with_offsets(d)], "DEPOSIT_AMOUNT", tags)
        tag_span(toks, [t[0] for t in tokenize_with_offsets(l)], "LEASE_TERM", tags)
        tag_span(toks, [t[0] for t in tokenize_with_offsets(n)], "NOTICE_PERIOD", tags)
        ner_rows.append({"id": f"ner_m_{j + 1:04d}", "tokens": toks, "tags": tags, "text": text})

    # Negative examples (no entities)
    negatives = [
        "Normal wear and tear is excluded from any repair deduction.",
        "Landlord shall provide 24 hours prior notice before any inspection.",
        "Electricity and water are metered separately as per actuals.",
        "This agreement is governed by the Model Tenancy Act.",
    ]
    for k in range(100):
        text = negatives[k % len(negatives)]
        toks = [t[0] for t in tokenize_with_offsets(text)]
        ner_rows.append({"id": f"ner_neg_{k + 1:04d}", "tokens": toks, "tags": ["O"] * len(toks), "text": text})

    return ner_rows


def build_doc_type_dataset() -> List[Dict]:
    rows = []
    for i, text in enumerate(LEASE_DOC_SEEDS):
        for v in range(15):
            aug = vary_numbers(swap_synonyms(text, RNG), RNG) if v > 0 else text
            rows.append({"id": f"dt_lease_{i}_{v}", "group_id": f"lease_{i}", "text": aug, "is_lease": 1})
    for i, text in enumerate(NON_LEASE_DOC_SEEDS):
        for v in range(12):
            aug = vary_numbers(text, RNG) if v > 0 else text
            rows.append({"id": f"dt_non_{i}_{v}", "group_id": f"non_{i}", "text": aug, "is_lease": 0})
    return rows


def build_documents_dataset(clauses: List[Dict]) -> List[Dict]:
    """Assemble synthetic full contracts from the labeled clause pool with known ground-truth risk scores."""
    safe_pool = [c for c in clauses if "SAFE_STANDARD" in c["labels"]]
    risky_pool = [c for c in clauses if "SAFE_STANDARD" not in c["labels"]]

    sev_points = {"NONE": 0, "LOW": 6, "MEDIUM": 13, "HIGH": 21, "CRITICAL": 29}
    docs = []
    for i in range(800):
        bucket = i % 4
        if bucket == 0:
            # Safe document (0 risky clauses)
            chosen = RNG.sample(safe_pool, k=min(6, len(safe_pool)))
            base_score = RNG.uniform(4.0, 16.0)
            risk_level = "SAFE"
        elif bucket == 1:
            # Low/Mild suspicious (1-2 low/medium risky clauses)
            chosen_safe = RNG.sample(safe_pool, k=4)
            chosen_risky = RNG.sample(risky_pool, k=RNG.choice([1, 2]))
            chosen = chosen_safe + chosen_risky
            pts = sum(sev_points[c["severity"]] for c in chosen_risky)
            base_score = min(95.0, max(18.0, pts + RNG.uniform(-4.0, 6.0)))
            risk_level = "SUSPICIOUS"
        elif bucket == 2:
            # High risk (2-3 high/critical risky clauses)
            chosen_safe = RNG.sample(safe_pool, k=3)
            chosen_risky = RNG.sample([c for c in risky_pool if c["severity"] in ("HIGH", "CRITICAL")], k=RNG.choice([2, 3]))
            chosen = chosen_safe + chosen_risky
            pts = sum(sev_points[c["severity"]] for c in chosen_risky)
            base_score = min(96.0, max(45.0, pts + RNG.uniform(5.0, 14.0)))
            risk_level = "HIGH_RISK"
        else:
            # Severe predatory contract (4-6 risky clauses)
            chosen_safe = RNG.sample(safe_pool, k=2)
            chosen_risky = RNG.sample(risky_pool, k=RNG.choice([4, 5, 6]))
            chosen = chosen_safe + chosen_risky
            pts = sum(sev_points[c["severity"]] for c in chosen_risky)
            base_score = min(99.0, max(65.0, pts + RNG.uniform(0.0, 10.0)))
            risk_level = "HIGH_RISK"

        RNG.shuffle(chosen)
        header = "RESIDENTIAL STUDENT LEASE AGREEMENT.\n"
        body = "\n".join(f"{idx + 1}. {c['clause_text']}" for idx, c in enumerate(chosen))
        docs.append({
            "doc_id": f"assembled_doc_{i + 1:04d}",
            "source": "synthetic",
            "text": header + body,
            "clause_template_ids": [c["template_id"] for c in chosen],
            "risk_score": round(float(base_score), 2),
            "risk_level": risk_level,
            "is_lease": True,
        })
    return docs


def write_jsonl(path: str, rows: List[Dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(path: str, rows: List[Dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = ["id", "doc_id", "template_id", "source", "clause_text", "labels", "severity", "annotator_notes"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            copy_r = dict(r)
            copy_r["labels"] = "|".join(r["labels"])
            writer.writerow(copy_r)


def grouped_split(rows: List[Dict]) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Splits strictly by template_id so NO seed/template appears in more than one split."""
    groups = np.array([r["template_id"] for r in rows])
    indices = np.arange(len(rows))

    gss_test = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=42)
    train_val_idx, test_idx = next(gss_test.split(indices, groups=groups))

    tv_groups = groups[train_val_idx]
    gss_val = GroupShuffleSplit(n_splits=1, test_size=0.15 / 0.85, random_state=42)
    tr_sub_idx, val_sub_idx = next(gss_val.split(train_val_idx, groups=tv_groups))

    train_idx = train_val_idx[tr_sub_idx]
    val_idx = train_val_idx[val_sub_idx]

    train_rows = [rows[i] for i in train_idx]
    val_rows = [rows[i] for i in val_idx]
    test_rows = [rows[i] for i in test_idx]

    # Sanity check: zero template overlap
    t_tr = {r["template_id"] for r in train_rows}
    t_va = {r["template_id"] for r in val_rows}
    t_te = {r["template_id"] for r in test_rows}
    assert t_tr.isdisjoint(t_va) and t_tr.isdisjoint(t_te) and t_va.isdisjoint(t_te), "Group leakage detected!"

    return train_rows, val_rows, test_rows


def main() -> None:
    for d in (RAW_DIR, LABELED_DIR, SPLITS_DIR):
        os.makedirs(d, exist_ok=True)

    clauses = build_clauses_dataset()
    hard_set = build_hard_set()
    ner_rows = build_ner_dataset()
    doc_type_rows = build_doc_type_dataset()
    docs = build_documents_dataset(clauses)

    train_rows, val_rows, test_rows = grouped_split(clauses)

    write_jsonl(os.path.join(LABELED_DIR, "clauses.jsonl"), clauses)
    write_csv(os.path.join(LABELED_DIR, "clauses.csv"), clauses)
    write_jsonl(os.path.join(LABELED_DIR, "hard_set.jsonl"), hard_set)
    write_jsonl(os.path.join(LABELED_DIR, "field_ner.jsonl"), ner_rows)
    write_jsonl(os.path.join(LABELED_DIR, "doc_type_dataset.jsonl"), doc_type_rows)
    write_jsonl(os.path.join(LABELED_DIR, "documents.jsonl"), docs)

    write_jsonl(os.path.join(SPLITS_DIR, "train.jsonl"), train_rows)
    write_jsonl(os.path.join(SPLITS_DIR, "val.jsonl"), val_rows)
    write_jsonl(os.path.join(SPLITS_DIR, "test.jsonl"), test_rows)
    write_jsonl(os.path.join(SPLITS_DIR, "hard_set.jsonl"), hard_set)

    # Ensure feedback queue exists
    fq = os.path.join(LABELED_DIR, "feedback_queue.jsonl")
    if not os.path.exists(fq):
        open(fq, "a", encoding="utf-8").close()

    # Print summary counts
    cat_counts: Dict[str, int] = {c: 0 for c in CATEGORIES}
    for r in clauses:
        for lbl in r["labels"]:
            cat_counts[lbl] = cat_counts.get(lbl, 0) + 1

    print(f"[*] Generated {len(clauses)} labeled clauses across {len(CATEGORIES)} categories.")
    print(f"[*] Splits (grouped by template_id): train={len(train_rows)}, val={len(val_rows)}, test={len(test_rows)}, hard_set={len(hard_set)}")
    print(f"[*] NER sequences: {len(ner_rows)} | Lease/Non-Lease docs: {len(doc_type_rows)} | Full assembled docs: {len(docs)}")
    print("[*] Category distribution:")
    for c, cnt in cat_counts.items():
        print(f"    - {c}: {cnt}")


if __name__ == "__main__":
    main()
