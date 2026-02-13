"""Group EGP grammar items into unit-sized groups by super-category.

Groups grammar items by ``super_category``, then consolidates tiny groups
and splits oversized ones so that every group maps cleanly to one or more
units.  Each input grammar item appears in exactly one output group.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from src.arrangement.lesson_builder import GrammarItem

DEFAULT_SUPER_CATEGORY = "GENERAL"
_CONSOLIDATED_LABEL = "MIXED"


@dataclass(frozen=True, slots=True)
class GrammarUnitGroup:
    """A batch of grammar items sized to feed one or more units.

    ``estimated_lessons`` is ``ceil(len(grammar_items) / max_grammar_per_lesson)``.
    """

    super_category: str
    sub_categories: tuple[str, ...]
    grammar_items: tuple[GrammarItem, ...]
    estimated_lessons: int


def _grammar_sort_key(item: GrammarItem) -> tuple[str, str, str]:
    sc = (item.super_category or "").upper()
    sub = (item.sub_category or "").upper()
    return (sc, sub, item.grammar_id)


def _sorted_grammar(items: Sequence[GrammarItem]) -> list[GrammarItem]:
    return sorted(items, key=_grammar_sort_key)


def _resolve_super_category(item: GrammarItem) -> str:
    raw = item.super_category
    if raw is None:
        return DEFAULT_SUPER_CATEGORY
    cleaned = raw.strip().upper()
    return cleaned if cleaned else DEFAULT_SUPER_CATEGORY


def _group_by_super_category(
    items: Sequence[GrammarItem],
) -> dict[str, list[GrammarItem]]:
    groups: dict[str, list[GrammarItem]] = {}
    for item in items:
        key = _resolve_super_category(item)
        groups.setdefault(key, []).append(item)
    return {k: _sorted_grammar(v) for k, v in groups.items()}


def _sub_categories(items: Sequence[GrammarItem]) -> tuple[str, ...]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        sub = (item.sub_category or "").strip()
        if sub and sub not in seen:
            seen.add(sub)
            ordered.append(sub)
    return tuple(sorted(ordered, key=str.upper))


def _estimate_lessons(item_count: int, max_grammar_per_lesson: int) -> int:
    if item_count == 0:
        return 0
    return math.ceil(item_count / max_grammar_per_lesson)


def _make_group(
    super_category: str,
    items: Sequence[GrammarItem],
    max_grammar_per_lesson: int,
) -> GrammarUnitGroup:
    return GrammarUnitGroup(
        super_category=super_category,
        sub_categories=_sub_categories(items),
        grammar_items=tuple(items),
        estimated_lessons=_estimate_lessons(len(items), max_grammar_per_lesson),
    )


def _split_into_groups(
    label: str,
    items: list[GrammarItem],
    max_group_size: int,
    max_grammar_per_lesson: int,
) -> list[GrammarUnitGroup]:
    groups: list[GrammarUnitGroup] = []
    for chunk_idx in range(0, len(items), max_group_size):
        chunk = items[chunk_idx : chunk_idx + max_group_size]
        part_number = chunk_idx // max_group_size + 1
        groups.append(
            _make_group(f"{label} ({part_number})", chunk, max_grammar_per_lesson)
        )
    return groups


def build_grammar_tree(
    items: Sequence[GrammarItem],
    *,
    max_grammar_per_lesson: int = 3,
    min_group_size: int = 3,
    max_group_size: int | None = None,
) -> list[GrammarUnitGroup]:
    """Build a deterministic list of :class:`GrammarUnitGroup` from raw items.

    Parameters
    ----------
    items:
        All grammar items to distribute.  Every item appears exactly once
        in the returned groups.
    max_grammar_per_lesson:
        Controls ``estimated_lessons`` on each group.
    min_group_size:
        Categories with fewer items are consolidated into a ``MIXED`` group.
    max_group_size:
        Categories with more items are split into numbered sub-groups.
        Defaults to ``max_grammar_per_lesson * 7`` (one full unit of 7 lessons).
    """
    if max_group_size is None:
        max_group_size = max_grammar_per_lesson * 7

    grouped = _group_by_super_category(items)

    result_groups: list[GrammarUnitGroup] = []
    tiny_items: list[GrammarItem] = []

    for category in sorted(grouped.keys()):
        cat_items = grouped[category]
        if len(cat_items) < min_group_size:
            tiny_items.extend(cat_items)
        elif len(cat_items) > max_group_size:
            result_groups.extend(
                _split_into_groups(
                    category,
                    _sorted_grammar(cat_items),
                    max_group_size,
                    max_grammar_per_lesson,
                )
            )
        else:
            result_groups.append(
                _make_group(category, cat_items, max_grammar_per_lesson)
            )

    if tiny_items:
        consolidated = _sorted_grammar(tiny_items)
        if len(consolidated) > max_group_size:
            result_groups.extend(
                _split_into_groups(
                    _CONSOLIDATED_LABEL,
                    consolidated,
                    max_group_size,
                    max_grammar_per_lesson,
                )
            )
        else:
            result_groups.append(
                _make_group(_CONSOLIDATED_LABEL, consolidated, max_grammar_per_lesson)
            )

    result_groups.sort(key=lambda g: g.super_category)
    return result_groups


__all__ = [
    "DEFAULT_SUPER_CATEGORY",
    "GrammarUnitGroup",
    "build_grammar_tree",
]
