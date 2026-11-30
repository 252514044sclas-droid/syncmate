"""
Feedback Queue Review Tool for SyncMate Contract Guard.
Allows a human reviewer to inspect, approve, or relabel anonymized user feedback
from data/labeled/feedback_queue.jsonl before adding it to data/labeled/clauses.jsonl.
Never auto-trains on raw user feedback.
"""

import json
import os
from typing import Dict, List

from ml.contract_guard.clause_metadata import CATEGORIES, SEVERITY_LEVELS
from ml.contract_guard.label_tool import anonymize_text

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LABELED_DIR = os.path.join(BASE_DIR, "data", "labeled")
FEEDBACK_QUEUE = os.path.join(LABELED_DIR, "feedback_queue.jsonl")
CLAUSES_JSONL = os.path.join(LABELED_DIR, "clauses.jsonl")


def load_queue() -> List[Dict]:
    if not os.path.exists(FEEDBACK_QUEUE):
        return []
    items = []
    with open(FEEDBACK_QUEUE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def save_queue(items: List[Dict]) -> None:
    with open(FEEDBACK_QUEUE, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


def review_feedback_interactive() -> None:
    queue = load_queue()
    if not queue:
        print("[*] Feedback queue is empty. Nothing to review.")
        return

    next_id = 1
    if os.path.exists(CLAUSES_JSONL):
        with open(CLAUSES_JSONL, "r", encoding="utf-8") as f:
            next_id = sum(1 for _ in f) + 1

    remaining = []
    approved_count = 0

    print(f"[*] Reviewing {len(queue)} queued feedback items...")
    for idx, item in enumerate(queue, start=1):
        print(f"\n=== Feedback {idx}/{len(queue)} ===")
        print(f"Type: {item.get('feedback_type')} | Predicted: {item.get('predicted_category')} | Suggested: {item.get('suggested_category')}")
        clause_text = anonymize_text(item.get("clause_text", ""))
        print(f"Clause: {clause_text}")
        action = input("[a]pprove as suggested, [e]dit labels, [r]eject, [s]kip/keep in queue, [q]uit: ").strip().lower()

        if action == "q":
            remaining.extend(queue[idx - 1 :])
            break
        if action == "s":
            remaining.append(item)
            continue
        if action == "r":
            continue

        if action == "a":
            cat = item.get("suggested_category") or item.get("predicted_category") or "SAFE_STANDARD"
            labels = [cat] if cat in CATEGORIES else ["SAFE_STANDARD"]
            sev = "NONE" if labels == ["SAFE_STANDARD"] else "MEDIUM"
        elif action == "e":
            for i, c in enumerate(CATEGORIES):
                print(f"  {i:2d}: {c}")
            sel = input("Enter category indices (comma-separated): ").strip()
            labels = [CATEGORIES[int(p.strip())] for p in sel.split(",") if p.strip().isdigit() and 0 <= int(p.strip()) < len(CATEGORIES)]
            if not labels:
                labels = ["SAFE_STANDARD"]
            sev = input("Severity [NONE/LOW/MEDIUM/HIGH/CRITICAL]: ").strip().upper()
            if sev not in SEVERITY_LEVELS:
                sev = "NONE" if labels == ["SAFE_STANDARD"] else "MEDIUM"
        else:
            remaining.append(item)
            continue

        record = {
            "id": f"cg_{next_id:05d}",
            "doc_id": f"fb_doc_{next_id:04d}",
            "template_id": f"fb_tpl_{next_id:04d}",
            "source": "user_feedback",
            "clause_text": clause_text,
            "labels": labels,
            "severity": sev,
            "annotator_notes": f"approved from feedback ({item.get('feedback_type')})",
        }
        with open(CLAUSES_JSONL, "a", encoding="utf-8") as f_out:
            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")
        next_id += 1
        approved_count += 1

    save_queue(remaining)
    print(f"[*] Approved {approved_count} items into {CLAUSES_JSONL}. Remaining in queue: {len(remaining)}.")


if __name__ == "__main__":
    review_feedback_interactive()

