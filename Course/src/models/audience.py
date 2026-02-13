"""Audience type constants and predicates for GSE data filtering."""

from __future__ import annotations

from typing import Optional

VOCAB_AUDIENCES: frozenset[str] = frozenset({"GL"})

LO_GRAMMAR_AUDIENCES: frozenset[str] = frozenset({"adult_general", "academic"})


def is_valid_vocab_audience(audience: Optional[str]) -> bool:
    if audience is None:
        return False
    return audience.strip() in VOCAB_AUDIENCES


def is_valid_lo_audience(audience: Optional[str]) -> bool:
    if audience is None:
        return False
    return audience.strip() in LO_GRAMMAR_AUDIENCES


def is_valid_grammar_audience(audience: Optional[str]) -> bool:
    if audience is None:
        return False
    return audience.strip() in LO_GRAMMAR_AUDIENCES
