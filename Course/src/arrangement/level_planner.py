"""Level planning for grammar-driven dynamic unit counts."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import math
from dataclasses import dataclass

from src.arrangement.deduplicator import (
    Deduplicator,
    VocabularyItem,
    resolve_primary_topic,
    sort_vocabulary,
)
from src.arrangement.lesson_builder import GrammarItem
from src.models.cefr import CEFR_LEVELS


@dataclass(frozen=True, slots=True)
class LevelPlan:
    level_code: str
    unit_count: int
    lesson_target_per_unit: int
    min_lessons_per_unit: int
    max_lessons_per_unit: int
    core_vocabulary: tuple[VocabularyItem, ...]
    supplementary_vocabulary: tuple[VocabularyItem, ...]
    grammar_count: int
    topic_count: int
    grammar_group_count: int


class LevelPlanner:
    """Grammar-driven per-level planning envelopes."""

    min_lessons_per_unit: int
    max_lessons_per_unit: int
    min_vocab_per_lesson: int
    max_vocab_per_lesson: int
    max_grammar_per_lesson: int
    _deduplicator: Deduplicator

    def __init__(
        self,
        *,
        min_lessons_per_unit: int = 5,
        max_lessons_per_unit: int = 7,
        min_vocab_per_lesson: int = 5,
        max_vocab_per_lesson: int = 7,
        max_grammar_per_lesson: int = 3,
        deduplicator: Deduplicator | None = None,
    ) -> None:
        self.min_lessons_per_unit = min_lessons_per_unit
        self.max_lessons_per_unit = max_lessons_per_unit
        self.min_vocab_per_lesson = min_vocab_per_lesson
        self.max_vocab_per_lesson = max_vocab_per_lesson
        self.max_grammar_per_lesson = max_grammar_per_lesson
        self._deduplicator = deduplicator or Deduplicator()

    def plan_level(
        self,
        *,
        level_code: str,
        vocabulary_items: Sequence[VocabularyItem],
        grammar_items: Sequence[GrammarItem] | int,
        grammar_group_count: int | None = None,
        topic_count: int | None = None,
    ) -> LevelPlan:
        deduplicated_vocab = self._deduplicator.deduplicate(vocabulary_items)
        resolved_topic_count = (
            topic_count
            if topic_count is not None
            else self._count_topics(deduplicated_vocab)
        )

        grammar_count = self._grammar_count(grammar_items)
        resolved_group_count = self._resolve_grammar_group_count(
            grammar_items=grammar_items,
            grammar_group_count=grammar_group_count,
        )

        units = self._choose_unit_count(
            grammar_count=grammar_count,
            grammar_group_count=resolved_group_count,
        )

        max_capacity = units * self.max_lessons_per_unit * self.max_vocab_per_lesson
        ordered_vocab = sort_vocabulary(deduplicated_vocab)
        core_vocabulary = tuple(ordered_vocab[:max_capacity])
        supplementary_vocabulary = tuple(ordered_vocab[max_capacity:])

        lesson_target = self._choose_lesson_target(
            unit_count=units,
            core_vocab_count=len(core_vocabulary),
        )

        return LevelPlan(
            level_code=level_code,
            unit_count=units,
            lesson_target_per_unit=lesson_target,
            min_lessons_per_unit=self.min_lessons_per_unit,
            max_lessons_per_unit=self.max_lessons_per_unit,
            core_vocabulary=core_vocabulary,
            supplementary_vocabulary=supplementary_vocabulary,
            grammar_count=grammar_count,
            topic_count=resolved_topic_count,
            grammar_group_count=resolved_group_count,
        )

    def plan_levels(
        self,
        *,
        vocabulary_by_level: Mapping[str, Sequence[VocabularyItem]],
        grammar_by_level: Mapping[str, Sequence[GrammarItem] | int],
        grammar_group_count_by_level: Mapping[str, int] | None = None,
        topic_count_by_level: Mapping[str, int] | None = None,
    ) -> dict[str, LevelPlan]:
        plans: dict[str, LevelPlan] = {}
        seen_levels: set[str] = set()

        for level in CEFR_LEVELS:
            if level not in vocabulary_by_level and level not in grammar_by_level:
                continue
            seen_levels.add(level)
            plans[level] = self.plan_level(
                level_code=level,
                vocabulary_items=vocabulary_by_level.get(level, ()),
                grammar_items=grammar_by_level.get(level, ()),
                grammar_group_count=self._map_get(level, grammar_group_count_by_level),
                topic_count=self._map_get(level, topic_count_by_level),
            )

        remaining_levels = sorted(
            set(vocabulary_by_level.keys()) | set(grammar_by_level.keys()) - seen_levels
        )
        for level in remaining_levels:
            plans[level] = self.plan_level(
                level_code=level,
                vocabulary_items=vocabulary_by_level.get(level, ()),
                grammar_items=grammar_by_level.get(level, ()),
                grammar_group_count=self._map_get(level, grammar_group_count_by_level),
                topic_count=self._map_get(level, topic_count_by_level),
            )

        return plans

    def _choose_unit_count(
        self, *, grammar_count: int, grammar_group_count: int
    ) -> int:
        if grammar_group_count <= 0:
            return max(1, self._min_units_by_capacity(grammar_count))

        units = grammar_group_count

        min_by_capacity = self._min_units_by_capacity(grammar_count)
        units = max(units, min_by_capacity)

        return max(1, units)

    def _min_units_by_capacity(self, grammar_count: int) -> int:
        if grammar_count <= 0:
            return 1
        max_grammar_per_unit = self.max_lessons_per_unit * self.max_grammar_per_lesson
        return math.ceil(grammar_count / max_grammar_per_unit)

    def _choose_lesson_target(self, *, unit_count: int, core_vocab_count: int) -> int:
        if core_vocab_count <= 0:
            return self.min_lessons_per_unit

        for lessons in range(self.min_lessons_per_unit, self.max_lessons_per_unit + 1):
            max_capacity = unit_count * lessons * self.max_vocab_per_lesson
            if core_vocab_count <= max_capacity:
                return lessons

        return self.max_lessons_per_unit

    def _count_topics(self, vocabulary_items: Sequence[VocabularyItem]) -> int:
        topics = {resolve_primary_topic(item) for item in vocabulary_items}
        return len(topics)

    def _grammar_count(self, grammar_items: Sequence[GrammarItem] | int) -> int:
        if isinstance(grammar_items, int):
            return grammar_items
        return len(grammar_items)

    def _resolve_grammar_group_count(
        self,
        *,
        grammar_items: Sequence[GrammarItem] | int,
        grammar_group_count: int | None,
    ) -> int:
        if grammar_group_count is not None:
            return grammar_group_count

        if isinstance(grammar_items, int):
            return max(1, self._min_units_by_capacity(grammar_items))

        if not grammar_items:
            return 0

        categories: set[str] = set()
        for item in grammar_items:
            categories.add(item.super_category or "_uncategorized")
        return len(categories)

    @staticmethod
    def _map_get(key: str, mapping: Mapping[str, int] | None) -> int | None:
        if mapping is None:
            return None
        return mapping.get(key)


__all__ = ["LevelPlan", "LevelPlanner"]
