"""
Tokenization, CRF feature engineering, and post-tagging number/date normalization
for Contract Guard's sklearn-crfsuite sequence tagger.
Regex/number parsing is ONLY used AFTER the CRF tagger identifies an entity span.
"""

import re
from typing import Dict, List, Optional, Tuple


def tokenize_text(text: str) -> List[str]:
    return re.findall(r"₹|[A-Za-z0-9]+(?:[.,/-][A-Za-z0-9]+)*|[^\sA-Za-z0-9]", text)


def word2features(sent: List[str], i: int) -> Dict:
    word = sent[i]
    w_lower = word.lower()
    features = {
        "bias": 1.0,
        "word.lower()": w_lower,
        "word.isupper()": word.isupper(),
        "word.istitle()": word.istitle(),
        "word.isdigit()": word.isdigit(),
        "has.digit": any(c.isdigit() for c in word),
        "has.comma": "," in word,
        "has.percent": "%" in word,
        "is.currency": w_lower in ("rs", "rs.", "inr", "₹", "rupees", "lakh", "lakhs", "thousand"),
        "is.time_unit": w_lower in ("month", "months", "day", "days", "year", "years", "hour", "hours"),
        "prefix2": w_lower[:2],
        "suffix3": w_lower[-3:],
    }
    for offset, tag in [(-2, "-2"), (-1, "-1"), (1, "+1"), (2, "+2")]:
        idx = i + offset
        if 0 <= idx < len(sent):
            nw = sent[idx].lower()
            features[f"{tag}:word.lower()"] = nw
            features[f"{tag}:has.digit"] = any(c.isdigit() for c in sent[idx])
            features[f"{tag}:is.currency"] = nw in ("rs", "rs.", "inr", "₹", "rupees")
        else:
            features[f"{tag}:BOS_EOS"] = True
    return features


def sent2features(sent: List[str]) -> List[Dict]:
    return [word2features(sent, i) for i in range(len(sent))]


WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}


def parse_indian_number(span_text: str) -> Optional[float]:
    """Normalizes a CRF-extracted currency/number span into a float, or None if unparseable."""
    if not span_text:
        return None
    s = span_text.lower().strip()

    # Handle lakh / lakhs (e.g. "1.5 lakh")
    m_lakh = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*lakhs?", s)
    if m_lakh:
        return round(float(m_lakh.group(1)) * 100000.0, 2)

    # Handle numeric digits (including Indian commas like 1,25,000 or 16,000/-)
    m_num = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", s)
    if m_num:
        cleaned = m_num.group(1).replace(",", "")
        try:
            val = float(cleaned)
            if "thousand" in s or s.endswith("k"):
                val *= 1000.0
            return round(val, 2)
        except ValueError:
            pass

    # Handle number words (e.g. "twenty thousand", "forty thousand")
    total = 0.0
    found_word = False
    for tok in re.findall(r"[a-z]+", s):
        if tok in WORD_NUMS:
            total += WORD_NUMS[tok]
            found_word = True
        elif tok == "thousand" and found_word:
            total *= 1000.0
        elif tok in ("lakh", "lakhs") and found_word:
            total *= 100000.0
    return round(total, 2) if found_word and total > 0 else None


def parse_duration_days(span_text: str) -> Optional[int]:
    """Normalizes a CRF-extracted duration span (days/months/years/hours) into integer days."""
    if not span_text:
        return None
    s = span_text.lower().strip()
    num = parse_indian_number(s)
    if num is None:
        return None
    if "month" in s:
        return int(round(num * 30))
    if "year" in s:
        return int(round(num * 365))
    if "week" in s:
        return int(round(num * 7))
    if "hour" in s:
        return max(1, int(round(num / 24.0)))
    return int(round(num))


def parse_duration_months(span_text: str) -> Optional[int]:
    if not span_text:
        return None
    s = span_text.lower().strip()
    num = parse_indian_number(s)
    if num is None:
        return None
    if "year" in s:
        return int(round(num * 12))
    if "day" in s:
        return max(1, int(round(num / 30.0)))
    return int(round(num))


def parse_percentage(span_text: str) -> Optional[float]:
    if not span_text:
        return None
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%?", span_text)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def extract_spans_from_bio(tokens: List[str], tags: List[str]) -> Dict[str, List[str]]:
    spans: Dict[str, List[str]] = {}
    current_label: Optional[str] = None
    current_tokens: List[str] = []

    for tok, tag in zip(tokens, tags):
        if tag.startswith("B-"):
            if current_label and current_tokens:
                spans.setdefault(current_label, []).append(" ".join(current_tokens))
            current_label = tag[2:]
            current_tokens = [tok]
        elif tag.startswith("I-") and current_label == tag[2:]:
            current_tokens.append(tok)
        else:
            if current_label and current_tokens:
                spans.setdefault(current_label, []).append(" ".join(current_tokens))
            current_label = None
            current_tokens = []

    if current_label and current_tokens:
        spans.setdefault(current_label, []).append(" ".join(current_tokens))

    return spans

