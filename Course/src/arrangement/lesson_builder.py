"""Lesson construction: grammar-first assignment, topic-rotating vocabulary."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from src.arrangement.deduplicator import (
    VocabularyItem,
    resolve_primary_topic,
    sort_vocabulary,
)


@dataclass(frozen=True, slots=True)
class GrammarItem:
    grammar_id: str
    super_category: str | None = None
    sub_category: str | None = None
    cefr_level: str | None = None
    can_do_statement: str | None = None
    guideword: str | None = None
    example: str | None = None
    gse: int | None = None


@dataclass(frozen=True, slots=True)
class LessonPlan:
    lesson_code: str
    sort_order: int
    lesson_type: str
    vocabulary: tuple[VocabularyItem, ...]
    grammar: tuple[GrammarItem, ...]
    topic: str | None = None


@dataclass(frozen=True, slots=True)
class LessonBuildResult:
    lessons: tuple[LessonPlan, ...]
    supplementary_vocabulary: tuple[VocabularyItem, ...]


class LessonBuilder:
    """Grammar-first lesson builder with topic-rotating vocabulary assignment."""

    min_lessons: int
    max_lessons: int
    min_vocab_per_lesson: int
    max_vocab_per_lesson: int
    min_grammar_per_lesson: int
    max_grammar_per_lesson: int

    def __init__(
        self,
        *,
        min_lessons: int = 5,
        max_lessons: int = 7,
        min_vocab_per_lesson: int = 5,
        max_vocab_per_lesson: int = 7,
        min_grammar_per_lesson: int = 1,
        max_grammar_per_lesson: int = 3,
    ) -> None:
        self.min_lessons = min_lessons
        self.max_lessons = max_lessons
        self.min_vocab_per_lesson = min_vocab_per_lesson
        self.max_vocab_per_lesson = max_vocab_per_lesson
        self.min_grammar_per_lesson = min_grammar_per_lesson
        self.max_grammar_per_lesson = max_grammar_per_lesson

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_lessons(
        self,
        *,
        unit_code: str,
        vocabulary_items: Sequence[VocabularyItem],
        grammar_items: Sequence[GrammarItem],
    ) -> LessonBuildResult:
        if not grammar_items:
            raise ValueError("At least one grammar item is required per unit")

        # --- Step 1: Grammar-first lesson count ---
        sorted_grammar = sorted(grammar_items, key=self._grammar_sort_key)
        lesson_count = self._grammar_driven_lesson_count(
            len(sorted_grammar), vocabulary_items
        )
        grammar_per_lesson = self._distribute_grammar(sorted_grammar, lesson_count)

        # --- Step 2: De-duplicate and group vocab by topic ---
        unique_vocab, duplicate_vocab = self._unique_vocabulary(vocabulary_items)
        topic_buckets = self._group_by_topic(unique_vocab)
        topic_order = sorted(topic_buckets.keys(), key=str.lower)

        # --- Step 3: Topic-rotating vocabulary assignment ---
        vocab_per_lesson, unassigned_vocab = self._rotate_vocab_into_lessons(
            topic_buckets,
            topic_order,
            lesson_count,
        )

        # --- Step 4: Assemble lesson plans ---
        lessons: list[LessonPlan] = []
        for index in range(1, lesson_count + 1):
            lesson_vocab = vocab_per_lesson[index - 1]
            lesson_grammar = grammar_per_lesson[index - 1]
            lesson_topic = self._dominant_topic(lesson_vocab)
            lesson_type = "review" if index == lesson_count else "learning"

            lessons.append(
                LessonPlan(
                    lesson_code=f"{unit_code}-L{index:02d}",
                    sort_order=index,
                    lesson_type=lesson_type,
                    vocabulary=tuple(lesson_vocab),
                    grammar=tuple(lesson_grammar),
                    topic=lesson_topic,
                )
            )

        supplementary = tuple(sort_vocabulary([*unassigned_vocab, *duplicate_vocab]))
        return LessonBuildResult(
            lessons=tuple(lessons), supplementary_vocabulary=supplementary
        )

    # ------------------------------------------------------------------
    # Grammar distribution
    # ------------------------------------------------------------------

    def _grammar_driven_lesson_count(
        self,
        grammar_count: int,
        vocabulary_items: Sequence[VocabularyItem],
    ) -> int:
        # ceil(grammar / max_per_lesson), clamped to [min_lessons, max_lessons],
        # raised if vocab count requires more lessons to stay within max_vocab_per_lesson
        grammar_driven = math.ceil(grammar_count / self.max_grammar_per_lesson)
        grammar_driven = max(grammar_driven, self.min_lessons)
        grammar_driven = min(grammar_driven, self.max_lessons)

        unique_count = len({v.sense_id for v in vocabulary_items})
        if unique_count > 0:
            vocab_min_lessons = math.ceil(unique_count / self.max_vocab_per_lesson)
            vocab_min_lessons = min(vocab_min_lessons, self.max_lessons)
            grammar_driven = max(grammar_driven, vocab_min_lessons)

        return grammar_driven

    def _distribute_grammar(
        self, sorted_grammar: list[GrammarItem], lesson_count: int
    ) -> list[list[GrammarItem]]:
        counts = self._grammar_counts(len(sorted_grammar), lesson_count)
        grammar_per_lesson: list[list[GrammarItem]] = []
        cursor = 0

        for count in counts:
            lesson_items: list[GrammarItem] = []
            for _ in range(count):
                lesson_items.append(sorted_grammar[cursor % len(sorted_grammar)])
                cursor += 1
            grammar_per_lesson.append(lesson_items)

        return grammar_per_lesson

    def _grammar_counts(self, grammar_count: int, lesson_count: int) -> list[int]:
        total_assignments = max(grammar_count, lesson_count)
        total_assignments = min(
            total_assignments, lesson_count * self.max_grammar_per_lesson
        )

        counts = [self.min_grammar_per_lesson] * lesson_count
        remaining = total_assignments - (lesson_count * self.min_grammar_per_lesson)

        cursor = 0
        while remaining > 0:
            room = self.max_grammar_per_lesson - counts[cursor]
            if room > 0:
                counts[cursor] += 1
                remaining -= 1
            cursor = (cursor + 1) % lesson_count

        return counts

    # ------------------------------------------------------------------
    # Topic-rotating vocabulary
    # ------------------------------------------------------------------

    def _group_by_topic(
        self, items: Sequence[VocabularyItem]
    ) -> dict[str, list[VocabularyItem]]:
        grouped: dict[str, list[VocabularyItem]] = {}
        for item in items:
            topic = resolve_primary_topic(item)
            grouped.setdefault(topic, []).append(item)
        return {k: sort_vocabulary(v) for k, v in grouped.items()}

    def _vocab_target_counts(
        self, unique_vocab_count: int, lesson_count: int
    ) -> list[int]:
        """Compute per-lesson target vocab counts ensuring min-floor when feasible."""
        total_assignable = min(
            unique_vocab_count, lesson_count * self.max_vocab_per_lesson
        )

        if total_assignable >= lesson_count * self.min_vocab_per_lesson:
            # Enough vocab: give every lesson at least min, distribute remainder
            targets = [self.min_vocab_per_lesson] * lesson_count
            remainder = total_assignable - (lesson_count * self.min_vocab_per_lesson)
            cursor = 0
            while remainder > 0:
                room = self.max_vocab_per_lesson - targets[cursor]
                if room > 0:
                    targets[cursor] += 1
                    remainder -= 1
                cursor = (cursor + 1) % lesson_count
        else:
            # Not enough vocab: distribute as evenly as possible
            base = total_assignable // lesson_count
            extra = total_assignable % lesson_count
            targets = [
                min(base + (1 if i < extra else 0), self.max_vocab_per_lesson)
                for i in range(lesson_count)
            ]

        return targets

    def _rotate_vocab_into_lessons(
        self,
        topic_buckets: dict[str, list[VocabularyItem]],
        topic_order: list[str],
        lesson_count: int,
    ) -> tuple[list[list[VocabularyItem]], list[VocabularyItem]]:
        """Round-robin vocab across topics into lessons; returns (per_lesson, unassigned)."""
        if not topic_order:
            return [[] for _ in range(lesson_count)], []

        unique_vocab_count = sum(len(b) for b in topic_buckets.values())
        targets = self._vocab_target_counts(unique_vocab_count, lesson_count)

        # Defensive copy: pop(0) mutates buckets during rotation
        remaining: dict[str, list[VocabularyItem]] = {
            topic: list(items) for topic, items in topic_buckets.items()
        }
        vocab_per_lesson: list[list[VocabularyItem]] = [[] for _ in range(lesson_count)]

        topic_index = 0

        for lesson_idx in range(lesson_count):
            target = targets[lesson_idx]
            items_for_lesson: list[VocabularyItem] = []

            while len(items_for_lesson) < target:
                found = False
                for _ in range(len(topic_order)):
                    topic = topic_order[topic_index % len(topic_order)]
                    topic_index += 1
                    bucket = remaining.get(topic, [])
                    if bucket:
                        items_for_lesson.append(bucket.pop(0))
                        found = True
                        break
                if not found:
                    break

            vocab_per_lesson[lesson_idx] = sort_vocabulary(items_for_lesson)

        unassigned: list[VocabularyItem] = []
        for topic in topic_order:
            unassigned.extend(remaining.get(topic, []))

        return vocab_per_lesson, unassigned

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _unique_vocabulary(
        self, vocabulary_items: Sequence[VocabularyItem]
    ) -> tuple[list[VocabularyItem], list[VocabularyItem]]:
        unique: list[VocabularyItem] = []
        duplicates: list[VocabularyItem] = []
        seen: set[str] = set()

        for item in sort_vocabulary(vocabulary_items):
            if item.sense_id in seen:
                duplicates.append(item)
            else:
                seen.add(item.sense_id)
                unique.append(item)

        return unique, duplicates

    def _grammar_sort_key(self, item: GrammarItem) -> tuple[int, str]:
        gse = item.gse if item.gse is not None else 10_000
        return (gse, item.grammar_id)

    def _dominant_topic(self, items: Sequence[VocabularyItem]) -> str | None:
        if not items:
            return None
        counts: dict[str, int] = {}
        for item in items:
            topic = resolve_primary_topic(item)
            counts[topic] = counts.get(topic, 0) + 1
        return max(sorted(counts.keys(), key=str.lower), key=lambda t: counts[t])


__all__ = ["GrammarItem", "LessonBuildResult", "LessonBuilder", "LessonPlan"]
