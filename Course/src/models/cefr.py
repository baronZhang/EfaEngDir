"""CEFR level mapping and normalization utilities.

Handles the 10-level GSE CEFR sub-levels (<A1, A1, A2, A2+, B1, B1+, B2, B2+, C1, C2)
and maps them to the 6 standard CEFR parent levels (A1–C2).
"""

from __future__ import annotations

import re
from typing import Any, Optional

CEFR_LEVELS: list[str] = ["A1", "A2", "B1", "B2", "C1", "C2"]

GSE_CEFR_MAPPING: dict[str, dict[str, Any]] = {
    "<A1": {"level": "A1", "low": 10, "high": 21, "sort": 0},
    "A1": {"level": "A1", "low": 22, "high": 29, "sort": 1},
    "A2": {"level": "A2", "low": 30, "high": 35, "sort": 2},
    "A2+": {"level": "A2", "low": 36, "high": 42, "sort": 3},
    "B1": {"level": "B1", "low": 43, "high": 50, "sort": 4},
    "B1+": {"level": "B1", "low": 51, "high": 58, "sort": 5},
    "B2": {"level": "B2", "low": 59, "high": 66, "sort": 6},
    "B2+": {"level": "B2", "low": 67, "high": 75, "sort": 7},
    "C1": {"level": "C1", "low": 76, "high": 84, "sort": 8},
    "C2": {"level": "C2", "low": 85, "high": 90, "sort": 9},
}

_GSE_RANGES: list[tuple[int, int, str]] = sorted(
    [(v["low"], v["high"], k) for k, v in GSE_CEFR_MAPPING.items()],
    key=lambda x: x[0],
)

# Matches parenthesized GSE ranges like "(59-66)" in "B2 (59-66)"
_PAREN_RE = re.compile(r"\s*\([\d\s\-–]+\)\s*$")


def normalize_cefr(raw: Optional[str]) -> Optional[str]:
    """Normalize a raw CEFR string to one of the 10 recognized sub-level codes.

    Handles variants such as:
      - "B2 (59-66)" → "B2"
      - " a2+ " → "A2+"
      - "<A1" / "< A1" → "<A1"
      - "N/A" / None / "" → None

    Returns ``None`` for unrecognizable or empty/N/A input.
    """
    if raw is None:
        return None

    s = str(raw).strip()
    if not s or s.upper() in ("N/A", "NA", "NONE"):
        return None

    s = _PAREN_RE.sub("", s).strip()
    s = s.replace("< ", "<")
    s_upper = s.upper()

    for code in GSE_CEFR_MAPPING:
        if s_upper == code.upper():
            return code

    return None


def cefr_to_parent(sub_level: str) -> Optional[str]:
    """Map a sub-level code (e.g. 'A2+', '<A1') to its parent CEFR level.

    Returns ``None`` if the sub-level is not recognized.
    """
    entry = GSE_CEFR_MAPPING.get(sub_level)
    if entry is None:
        return None
    return entry["level"]


def gse_to_cefr(score: Optional[int]) -> Optional[str]:
    """Map a numeric GSE score to its parent CEFR level (A1–C2).

    Returns ``None`` for ``None`` or out-of-range scores.
    """
    if score is None:
        return None
    for low, high, _code in _GSE_RANGES:
        if low <= score <= high:
            return GSE_CEFR_MAPPING[_code]["level"]
    return None


def gse_to_sub_level(score: Optional[int]) -> Optional[str]:
    """Map a numeric GSE score to its sub-level code (e.g. 'A2+', 'B1+').

    Returns ``None`` for ``None`` or out-of-range scores.
    """
    if score is None:
        return None
    for low, high, code in _GSE_RANGES:
        if low <= score <= high:
            return code
    return None


def sub_level_sort_key(sub_level: Optional[str]) -> int:
    """Return an integer sort key for a sub-level code.

    Unknown sub-levels get sort key 999 (sorted last).
    """
    if sub_level is None:
        return 999
    entry = GSE_CEFR_MAPPING.get(sub_level)
    if entry is None:
        return 999
    return entry["sort"]
