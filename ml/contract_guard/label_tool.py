"""
Labeling, Anonymization, and CSV/Document Import Tool for SyncMate Contract Guard.
Usage:
  python -m ml.contract_guard.label_tool --interactive path/to/raw_contract.txt --doc-id real_001
  python -m ml.contract_guard.label_tool --import-csv path/to/my_labeled.csv --source licensed_real
  python -m ml.contract_guard.label_tool --import-docs path/to/real_docs.csv
"""

import argparse
import csv
import json
import os
import re
from typing import Dict, List

from ml.contract_guard.clause_metadata import CATEGORIES, SEVERITY_LEVELS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LABELED_DIR = os.path.join(BASE_DIR, "data", "labeled")
CLAUSES_JSONL = os.path.join(LABELED_DIR, "clauses.jsonl")
DOCS_JSONL = os.path.join(LABELED_DIR, "documents.jsonl")


def anonymize_text(text: str) -> str:
    """
    Masks PII before storing real or user-submitted clauses:
    - Emails, Indian phone numbers, Aadhaar (12 digits), PAN, street addresses, and party names.
    """
    out = text
    # Emails
    out = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL]", out)
    # Indian phone numbers (+91 / 10-digit)
    out = re.sub(r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b", "[PHONE]", out)
    # Aadhaar (12 digits, optionally space/hyphen separated)
    out = re.sub(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "[AADHAAR]", out)
    # PAN (ABCDE1234F)
    out = re.sub(r"\b[A-Z]{5}\d{4}[A-Z]\b", "[PAN]", out)
    # Honorific names (Mr./Ms./Mrs./Shri/Smt. Firstname Lastname)
    out = re.sub(
        r"\b(?:Mr|Mrs|Ms|Dr|Shri|Smt)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?",
        "[PERSON]",
        out,
    )
    # Flat / Door / Plot numbers with street addresses
    out = re.sub(
        r"\b(?:Flat|Door|Apt|Plot|House)\s*(?:No\.?|#)?\s*[A-Z0-9/-]+,\s*[^.,;\n]{4,50}",
        "[ADDRESS]",
        out,
        flags=re.IGNORECASE,
    )
    return out


def _next_id(path: str, prefix: str = "imp") -> int:
    if not os.path.exists(path):
        return 1
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f) + 1


def import_labeled_csv(csv_path: str, source: str = "licensed_real", anonymize: bool = True) -> int:
    """
    Imports a user-provided CSV with columns:
      clause_text, labels (pipe or comma separated), severity, [doc_id], [template_id], [annotator_notes]
    """
    os.makedirs(LABELED_DIR, exist_ok=True)
    added = 0
    idx = _next_id(CLAUSES_JSONL)

    with open(csv_path, "r", encoding="utf-8") as f_in, open(CLAUSES_JSONL, "a", encoding="utf-8") as f_out:
        reader = csv.DictReader(f_in)
        for row in reader:
            raw_text = (row.get("clause_text") or "").strip()
            if not raw_text:
                continue
            text = anonymize_text(raw_text) if anonymize else raw_text
            raw_labels = (row.get("labels") or "SAFE_STANDARD").strip()
            labels = [lbl.strip().upper() for lbl in re.split(r"[|,;]", raw_labels) if lbl.strip()]
            labels = [lbl for lbl in labels if lbl in CATEGORIES] or ["SAFE_STANDARD"]

            severity = (row.get("severity") or ("NONE" if labels == ["SAFE_STANDARD"] else "MEDIUM")).strip().upper()
            if severity not in SEVERITY_LEVELS:
                severity = "MEDIUM"

            doc_id = (row.get("doc_id") or f"{source}_doc_{idx:04d}").strip()
            template_id = (row.get("template_id") or f"{doc_id}_tpl_{idx:04d}").strip()
            notes = (row.get("annotator_notes") or "").strip()

            record = {
                "id": f"cg_{idx:05d}",
                "doc_id": doc_id,
                "template_id": template_id,
                "source": source,
                "clause_text": text,
                "labels": labels,
                "severity": severity,
                "annotator_notes": notes,
            }
            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
            idx += 1
            added += 1

    print(f"[*] Imported {added} clauses into {CLAUSES_JSONL} (source={source}, anonymized={anonymize}).")
    return added


def import_labeled_documents(csv_path: str, source: str = "licensed_real", anonymize: bool = True) -> int:
    """Imports real labeled full documents (doc_id, text, risk_score, risk_level, is_lease) into documents.jsonl."""
    os.makedirs(LABELED_DIR, exist_ok=True)
    added = 0
    with open(csv_path, "r", encoding="utf-8") as f_in, open(DOCS_JSONL, "a", encoding="utf-8") as f_out:
        reader = csv.DictReader(f_in)
        for i, row in enumerate(reader, start=1):
            raw_text = (row.get("text") or "").strip()
            if not raw_text:
                continue
            text = anonymize_text(raw_text) if anonymize else raw_text
            record = {
                "doc_id": (row.get("doc_id") or f"real_doc_{i:04d}").strip(),
                "source": source,
                "text": text,
                "clause_template_ids": [],
                "risk_score": float(row.get("risk_score") or 50.0),
                "risk_level": (row.get("risk_level") or "SUSPICIOUS").strip().upper(),
                "is_lease": str(row.get("is_lease", "true")).lower() in ("true", "1", "yes"),
            }
            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
            added += 1
    print(f"[*] Imported {added} labeled documents into {DOCS_JSONL}.")
    return added


def interactive_label_file(file_path: str, doc_id: str, source: str = "licensed_real") -> None:
    """Interactive terminal labeling tool for a raw contract text file."""
    with open(file_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    anon_text = anonymize_text(raw_text)
    clauses = [c.strip() for c in re.split(r"(?<=[.!?\n])\s+", anon_text) if len(c.strip()) > 15]
    print(f"\n[*] Loaded {len(clauses)} anonymized clauses from {file_path}.")
    print("Categories:")
    for i, cat in enumerate(CATEGORIES):
        print(f"  {i:2d}: {cat}")

    idx = _next_id(CLAUSES_JSONL)
    saved = 0
    with open(CLAUSES_JSONL, "a", encoding="utf-8") as f_out:
        for c_idx, clause in enumerate(clauses, start=1):
            print(f"\n--- Clause {c_idx}/{len(clauses)} ---")
            print(clause)
            sel = input("Category indices (comma-separated, 's'=skip, 'q'=quit): ").strip().lower()
            if sel == "q":
                break
            if sel == "s" or not sel:
                continue
            chosen_labels = []
            for part in sel.split(","):
                if part.strip().isdigit():
                    ci = int(part.strip())
                    if 0 <= ci < len(CATEGORIES):
                        chosen_labels.append(CATEGORIES[ci])
            if not chosen_labels:
                chosen_labels = ["SAFE_STANDARD"]

            sev = input("Severity [NONE/LOW/MEDIUM/HIGH/CRITICAL] (default MEDIUM): ").strip().upper()
            if sev not in SEVERITY_LEVELS:
                sev = "NONE" if chosen_labels == ["SAFE_STANDARD"] else "MEDIUM"
            notes = input("Annotator notes (optional): ").strip()

            rec = {
                "id": f"cg_{idx:05d}",
                "doc_id": doc_id,
                "template_id": f"{doc_id}_c{c_idx}",
                "source": source,
                "clause_text": clause,
                "labels": chosen_labels,
                "severity": sev,
                "annotator_notes": notes,
            }
            f_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            idx += 1
            saved += 1

    print(f"[*] Saved {saved} newly labeled clauses to {CLAUSES_JSONL}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="SyncMate Contract Guard Labeling & Import Tool")
    parser.add_argument("--interactive", type=str, help="Path to raw text contract to label interactively")
    parser.add_argument("--doc-id", type=str, default="real_doc_001", help="Document ID for interactive labeling")
    parser.add_argument("--import-csv", type=str, help="Path to labeled CSV to import")
    parser.add_argument("--import-docs", type=str, help="Path to labeled documents CSV to import")
    parser.add_argument("--source", type=str, default="licensed_real", help="Data source tag")
    parser.add_argument("--no-anonymize", action="store_true", help="Skip PII anonymization")
    args = parser.parse_args()

    if args.interactive:
        interactive_label_file(args.interactive, doc_id=args.doc_id, source=args.source)
    elif args.import_csv:
        import_labeled_csv(args.import_csv, source=args.source, anonymize=not args.no_anonymize)
    elif args.import_docs:
        import_labeled_documents(args.import_docs, source=args.source, anonymize=not args.no_anonymize)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

