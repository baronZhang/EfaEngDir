"""Unit construction from grammar-category groups and vocabulary inventories."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from src.arrangement.deduplicator import (
    Deduplicator,
    VocabularyItem,
    sort_vocabulary,
)
from src.arrangement.grammar_tree_builder import GrammarUnitGroup
from src.arrangement.lesson_builder import GrammarItem
from src.models.cefr import sub_level_sort_key


@dataclass(frozen=True, slots=True)
class UnitPlan:
    """A single unit in a level, organised by grammar category."""

    level_code: str
    unit_code: str
    title: str
    grammar_category: str
    sort_order: int
    sub_level: str | None
    lesson_target: int
    vocabulary: tuple[VocabularyItem, ...]
    grammar_items: tuple[GrammarItem, ...]
    topic: str = ""
    learning_objective_id: str | None = None
    grammar_sub_category: str | None = None


class UnitBuilder:
    """Builds deterministic unit plans grouped by grammar category.

    Each :class:`GrammarUnitGroup` from the grammar tree becomes one
    :class:`UnitPlan`.  Vocabulary is distributed proportionally across
    the grammar-based units; topic is no longer the primary organiser.
    """

    min_lessons_per_unit: int
    max_lessons_per_unit: int
    min_vocab_per_lesson: int
    max_vocab_per_lesson: int
    _deduplicator: Deduplicator

    def __init__(
        self,
        *,
        min_lessons_per_unit: int = 5,
        max_lessons_per_unit: int = 7,
        min_vocab_per_lesson: int = 5,
        max_vocab_per_lesson: int = 7,
        deduplicator: Deduplicator | None = None,
    ) -> None:
        self.min_lessons_per_unit = min_lessons_per_unit
        self.max_lessons_per_unit = max_lessons_per_unit
        self.min_vocab_per_lesson = min_vocab_per_lesson
        self.max_vocab_per_lesson = max_vocab_per_lesson
        self._deduplicator = deduplicator or Deduplicator()

    def build_units(
        self,
        *,
        level_code: str,
        grammar_groups: Sequence[GrammarUnitGroup],
        vocabulary_items: Sequence[VocabularyItem],
    ) -> list[UnitPlan]:
        """Build one :class:`UnitPlan` per grammar group.

        Parameters
        ----------
        level_code:
            CEFR level code (e.g. ``"A2"``).
        grammar_groups:
            Pre-built grammar groups from :func:`build_grammar_tree`.
            Each group maps to exactly one unit.  Every grammar item
            appears in exactly one group (and therefore one unit).
        vocabulary_items:
            All vocabulary for this level.  Deduplicated internally and
            distributed proportionally across units.
        """
        if not grammar_groups:
            return []

        deduplicated_vocab = self._deduplicator.deduplicate(vocabulary_items)
        sorted_vocab = sort_vocabulary(deduplicated_vocab)

        ordered_groups = sorted(grammar_groups, key=lambda g: g.super_category)

        vocab_allotments = self._distribute_vocabulary(ordered_groups, sorted_vocab)

        unsorted_units: list[UnitPlan] = []
        for group, vocab_chunk in zip(ordered_groups, vocab_allotments, strict=True):
            ordered_vocab = sort_vocabulary(vocab_chunk)
            lesson_target = self._choose_lesson_target(len(ordered_vocab))
            sub_level = self._unit_sub_level(ordered_vocab)
            grammar_sub_cat = group.sub_categories[0] if group.sub_categories else None
            unsorted_units.append(
                UnitPlan(
                    level_code=level_code,
                    unit_code="",
                    title=group.super_category,
                    grammar_category=group.super_category,
                    sort_order=0,
                    sub_level=sub_level,
                    lesson_target=lesson_target,
                    vocabulary=tuple(ordered_vocab),
                    grammar_items=group.grammar_items,
                    grammar_sub_category=grammar_sub_cat,
                )
            )

        ordered_units = sorted(
            unsorted_units,
            key=lambda u: (
                sub_level_sort_key(u.sub_level),
                u.grammar_category,
            ),
        )

        finalized: list[UnitPlan] = []
        for index, unit in enumerate(ordered_units, start=1):
            finalized.append(
                UnitPlan(
                    level_code=unit.level_code,
                    unit_code=f"{level_code}-U{index:02d}",
                    title=unit.title,
                    grammar_category=unit.grammar_category,
                    sort_order=index,
                    sub_level=unit.sub_level,
                    lesson_target=unit.lesson_target,
                    vocabulary=unit.vocabulary,
                    grammar_items=unit.grammar_items,
                    topic=unit.topic,
                    learning_objective_id=unit.learning_objective_id,
                    grammar_sub_category=unit.grammar_sub_category,
                )
            )

        return finalized

    def _distribute_vocabulary(
        self,
        groups: Sequence[GrammarUnitGroup],
        vocabulary: Sequence[VocabularyItem],
    ) -> list[list[VocabularyItem]]:
        """Distribute vocabulary with floor guarantee per unit.

        Floor = min_lessons_per_unit * min_vocab_per_lesson.
        When total vocab >= units * floor, each unit gets at least floor
        items; surplus is proportional to estimated_lessons.
        """
        n = len(groups)
        if n == 0:
            return []

        allotments: list[list[VocabularyItem]] = [[] for _ in range(n)]

        total_lessons = sum(g.estimated_lessons for g in groups)
        if total_lessons <= 0:
            for idx, item in enumerate(vocabulary):
                allotments[idx % n].append(item)
            return allotments

        vocab_list = list(vocabulary)
        total_vocab = len(vocab_list)

        floor = self.min_lessons_per_unit * self.min_vocab_per_lesson

        if total_vocab >= n * floor:
            targets: list[int] = [floor] * n
            remaining_vocab = total_vocab - n * floor

            allocated_surplus = 0
            for i, group in enumerate(groups):
                if i == n - 1:
                    targets[i] += remaining_vocab - allocated_surplus
                else:
                    share = round(
                        remaining_vocab * group.estimated_lessons / total_lessons
                    )
                    targets[i] += share
                    allocated_surplus += share
        else:
            allocated = 0
            targets = []
            for i, group in enumerate(groups):
                if i == n - 1:
                    targets.append(total_vocab - allocated)
                else:
                    share = round(total_vocab * group.estimated_lessons / total_lessons)
                    targets.append(share)
                    allocated += share

        cursor = 0
        for i, target in enumerate(targets):
            count = max(0, min(target, total_vocab - cursor))
            allotments[i] = vocab_list[cursor : cursor + count]
            cursor += count

        return allotments

    def _unit_sub_level(self, vocabulary: Sequence[VocabularyItem]) -> str | None:
        for item in vocabulary:
            if item.sub_level is not None:
                return item.sub_level
        return None

    def _choose_lesson_target(self, vocab_count: int) -> int:
        if vocab_count <= 0:
            return self.min_lessons_per_unit

        for lessons in range(self.min_lessons_per_unit, self.max_lessons_per_unit + 1):
            minimum = lessons * self.min_vocab_per_lesson
            maximum = lessons * self.max_vocab_per_lesson
            if minimum <= vocab_count <= maximum:
                return lessons

        if vocab_count > self.max_lessons_per_unit * self.max_vocab_per_lesson:
            return self.max_lessons_per_unit
        return self.min_lessons_per_unit


__all__ = ["UnitBuilder", "UnitPlan"]
