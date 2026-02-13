"""GSE topic parsing and primary-topic selection utilities.

Parses the JSONB ``topics`` column from ``gse_vocabulary`` which has the
structure ``[[{id, level, description}, ...], ...]`` and extracts the
Level-1 topic entries deterministically.
"""

from __future__ import annotations

import json
from typing import Any, Optional


def parse_topics_payload(raw: Any) -> list[list[dict[str, Any]]]:
    """Parse a GSE topics JSONB payload into a list of topic chains.

    Each chain is a list of ``{"id": int, "level": str, "description": str}``
    dicts ordered from L1 → L3.

    Accepts: Python list (already parsed), JSON string, or ``None``.
    Returns an empty list for ``None``, empty, or malformed input.
    """
    if raw is None:
        return []

    if isinstance(raw, str):
        raw = raw.strip()
        if not raw:
            return []
        try:
            raw = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            return []

    if not isinstance(raw, list):
        return []

    chains: list[list[dict[str, Any]]] = []
    for item in raw:
        if isinstance(item, list):
            chain = [
                entry
                for entry in item
                if isinstance(entry, dict)
                and "level" in entry
                and "description" in entry
            ]
            if chain:
                chains.append(chain)
        elif isinstance(item, dict) and "level" in item and "description" in item:
            chains.append([item])

    return chains


def extract_l1_topics(raw: Any) -> list[dict[str, Any]]:
    """Extract all Level-1 topic entries from a GSE topics payload.

    Returns a list of dicts with at least ``"description"`` and ``"level"``
    keys, where ``level`` equals ``"1"``.  Duplicates (by description) are
    removed while preserving order.
    """
    chains = parse_topics_payload(raw)
    seen: set[str] = set()
    result: list[dict[str, Any]] = []

    for chain in chains:
        for entry in chain:
            if str(entry.get("level", "")) == "1":
                desc = entry.get("description", "").strip()
                if desc and desc not in seen:
                    seen.add(desc)
                    result.append(entry)

    return result


def primary_topic(raw: Any) -> Optional[str]:
    """Choose a single deterministic primary topic description from a topics payload.

    Strategy: return the description of the *first* L1 topic entry
    encountered (stable across calls for the same input).
    Returns ``None`` when no L1 topic can be extracted.
    """
    l1s = extract_l1_topics(raw)
    if not l1s:
        return None
    return l1s[0].get("description", "").strip() or None
