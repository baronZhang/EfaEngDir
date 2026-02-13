from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from src.arrangement.deduplicator import (
    VocabularyItem,
    resolve_primary_topic,
    sort_vocabulary,
)
from src.models.cefr import cefr_to_parent, gse_to_cefr
from src.vocabulary.scorer import LessonScoringContext, score_vocabulary
from src.vocabulary.selector import select_diverse


@dataclass(frozen=True, slots=True)
class VocabularyLesson:
    lesson_id: int
    sort_order: int
    cefr_level: str
    lesson_topic: str | None = None
    related_topics: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class LessonVocabAssignment:
    lesson_id: int
    new_vocabulary: tuple[VocabularyItem, ...]
    review_vocabulary: tuple[VocabularyItem, ...]

    @property
    def vocabulary(self) -> tuple[VocabularyItem, ...]:
        return (*self.new_vocabulary, *self.review_vocabulary)


@dataclass(frozen=True, slots=True)
class RedistributionConfig:
    min_new_per_lesson: int = 3
    max_new_per_lesson: int = 5
    min_review_per_lesson: int = 2
    max_review_per_lesson: int = 3
    c2_min_new_per_lesson: int = 1
    c2_max_new_per_lesson: int = 3
    c2_min_review_per_lesson: int = 3
    c2_max_review_per_lesson: int = 5
    lambda_param: float = 0.75
    c2_lambda_param: float = 0.60
    review_spacing_steps: tuple[int, ...] = (1, 3, 7, 21, 60)


class VocabularyRedistributor:
    config: RedistributionConfig

    def __init__(self, *, config: RedistributionConfig | None = None) -> None:
        self.config = config or RedistributionConfig()

    def redistribute(
        self,
        *,
        lessons: Sequence[VocabularyLesson],
        vocabulary_pool: Sequence[VocabularyItem],
    ) -> list[LessonVocabAssignment]:
        ordered_lessons = sorted(
            lessons, key=lambda lesson: (lesson.sort_order, lesson.lesson_id)
        )
        pool_by_sense = self._deduplicated_pool(vocabulary_pool)

        introduced_in_lesson: dict[str, int] = {}
        introduced_sort_order: dict[str, int] = {}
        introduced_level: dict[str, str] = {}
        topic_coverage: dict[str, int] = {}

        assignments: list[LessonVocabAssignment] = []

        for lesson in ordered_lessons:
            level_code = lesson.cefr_level.strip().upper()
            new_min, new_max = self._new_quota_bounds(level_code)
            review_min, review_max = self._review_quota_bounds(level_code)
            lambda_param = self._lambda_for_level(level_code)

            scoring_context = LessonScoringContext(
                cefr_level=level_code,
                lesson_topic=lesson.lesson_topic,
                related_topics=lesson.related_topics,
                topic_coverage=topic_coverage,
            )

            new_candidates = self._new_candidates(
                lesson=lesson,
                pool_by_sense=pool_by_sense,
                introduced_in_lesson=introduced_in_lesson,
            )
            new_target = self._target_count(
                available=len(new_candidates),
                minimum=new_min,
                maximum=new_max,
            )
            new_scores = {
                item.sense_id: score_vocabulary(item, scoring_context)
                for item in new_candidates
            }
            selected_new = sort_vocabulary(
                select_diverse(
                    new_candidates,
                    n=new_target,
                    lambda_param=lambda_param,
                    score_by_sense_id=new_scores,
                )
            )

            used_sense_ids = {item.sense_id for item in selected_new}
            for item in selected_new:
                if item.sense_id not in introduced_in_lesson:
                    introduced_in_lesson[item.sense_id] = lesson.lesson_id
                    introduced_sort_order[item.sense_id] = lesson.sort_order
                    introduced_level[item.sense_id] = level_code

                topic_key = self._topic_key(item)
                if topic_key is not None:
                    topic_coverage[topic_key] = topic_coverage.get(topic_key, 0) + 1

            review_candidates = self._review_candidates(
                lesson=lesson,
                pool_by_sense=pool_by_sense,
                introduced_sort_order=introduced_sort_order,
                introduced_level=introduced_level,
                excluded_sense_ids=used_sense_ids,
            )
            review_target = self._target_count(
                available=len(review_candidates),
                minimum=review_min,
                maximum=review_max,
            )
            review_scores = self._review_scores(
                lesson=lesson,
                review_candidates=review_candidates,
                introduced_sort_order=introduced_sort_order,
                scoring_context=scoring_context,
            )
            selected_review = sort_vocabulary(
                select_diverse(
                    review_candidates,
                    n=review_target,
                    lambda_param=lambda_param,
                    score_by_sense_id=review_scores,
                )
            )
            selected_review = [
                item for item in selected_review if item.sense_id not in used_sense_ids
            ]

            assignments.append(
                LessonVocabAssignment(
                    lesson_id=lesson.lesson_id,
                    new_vocabulary=tuple(selected_new),
                    review_vocabulary=tuple(selected_review),
                )
            )

        return assignments

    def _deduplicated_pool(
        self,
        vocabulary_pool: Sequence[VocabularyItem],
    ) -> dict[str, VocabularyItem]:
        deduplicated: dict[str, VocabularyItem] = {}
        for item in sort_vocabulary(vocabulary_pool):
            if item.sense_id not in deduplicated:
                deduplicated[item.sense_id] = item
        return deduplicated

    def _new_candidates(
        self,
        *,
        lesson: VocabularyLesson,
        pool_by_sense: dict[str, VocabularyItem],
        introduced_in_lesson: dict[str, int],
    ) -> list[VocabularyItem]:
        candidates = [
            item
            for sense_id, item in pool_by_sense.items()
            if sense_id not in introduced_in_lesson
        ]

        level_code = lesson.cefr_level.strip().upper()

        if level_code == "C2":
            c2_candidates = [
                item for item in candidates if self._matches_level(item, "C2")
            ]
            if len(c2_candidates) < self.config.c2_max_new_per_lesson:
                c1_high = [item for item in candidates if self._is_c1_high(item)]
                merged: dict[str, VocabularyItem] = {
                    item.sense_id: item for item in [*c2_candidates, *c1_high]
                }
                return sort_vocabulary(list(merged.values()))
            return sort_vocabulary(c2_candidates)

        level_candidates = [
            item for item in candidates if self._matches_level(item, level_code)
        ]
        return sort_vocabulary(level_candidates)

    def _review_candidates(
        self,
        *,
        lesson: VocabularyLesson,
        pool_by_sense: dict[str, VocabularyItem],
        introduced_sort_order: dict[str, int],
        introduced_level: dict[str, str],
        excluded_sense_ids: set[str],
    ) -> list[VocabularyItem]:
        eligible_sense_ids = sorted(
            introduced_sort_order.keys(),
            key=lambda sense_id: (introduced_sort_order[sense_id], sense_id),
        )
        level_code = lesson.cefr_level.strip().upper()

        candidates: list[VocabularyItem] = []
        for sense_id in eligible_sense_ids:
            if sense_id in excluded_sense_ids:
                continue
            if introduced_level.get(sense_id) != level_code:
                continue
            if introduced_sort_order[sense_id] >= lesson.sort_order:
                continue

            item = pool_by_sense.get(sense_id)
            if item is None:
                continue
            candidates.append(item)

        return sort_vocabulary(candidates)

    def _review_scores(
        self,
        *,
        lesson: VocabularyLesson,
        review_candidates: Sequence[VocabularyItem],
        introduced_sort_order: dict[str, int],
        scoring_context: LessonScoringContext,
    ) -> dict[str, float]:
        scores: dict[str, float] = {}

        for item in review_candidates:
            base_score = score_vocabulary(item, scoring_context)
            distance = lesson.sort_order - introduced_sort_order[item.sense_id]
            due_score = self._review_due_score(distance)
            scores[item.sense_id] = (0.65 * due_score) + (0.35 * base_score)

        return scores

    def _review_due_score(self, distance: int) -> float:
        if distance <= 0:
            return 0.0
        if not self.config.review_spacing_steps:
            return 1.0

        nearest = min(abs(distance - step) for step in self.config.review_spacing_steps)
        return 1.0 / (1.0 + float(nearest))

    def _new_quota_bounds(self, cefr_level: str) -> tuple[int, int]:
        if cefr_level == "C2":
            return self.config.c2_min_new_per_lesson, self.config.c2_max_new_per_lesson
        return self.config.min_new_per_lesson, self.config.max_new_per_lesson

    def _review_quota_bounds(self, cefr_level: str) -> tuple[int, int]:
        if cefr_level == "C2":
            return (
                self.config.c2_min_review_per_lesson,
                self.config.c2_max_review_per_lesson,
            )
        return self.config.min_review_per_lesson, self.config.max_review_per_lesson

    def _lambda_for_level(self, cefr_level: str) -> float:
        if cefr_level == "C2":
            return self.config.c2_lambda_param
        return self.config.lambda_param

    @staticmethod
    def _target_count(*, available: int, minimum: int, maximum: int) -> int:
        if available <= 0:
            return 0
        if available < minimum:
            return available
        return min(available, maximum)

    @staticmethod
    def _matches_level(item: VocabularyItem, level_code: str) -> bool:
        normalized_level = level_code.strip().upper()

        if item.sub_level is not None:
            parent = cefr_to_parent(item.sub_level) or item.sub_level
            if parent.strip().upper() == normalized_level:
                return True

        if item.gse is not None and gse_to_cefr(item.gse) == normalized_level:
            return True

        return False

    @staticmethod
    def _is_c1_high(item: VocabularyItem) -> bool:
        if item.gse is None:
            return False
        if not 76 <= item.gse <= 84:
            return False
        if item.sub_level is None:
            return True
        return cefr_to_parent(item.sub_level) == "C1"

    @staticmethod
    def _topic_key(item: VocabularyItem) -> str | None:
        topic = resolve_primary_topic(item)
        cleaned = topic.strip().lower()
        if not cleaned:
            return None
        return cleaned


def redistribute(
    lessons: Sequence[VocabularyLesson],
    vocabulary_pool: Sequence[VocabularyItem],
    config: RedistributionConfig | None = None,
) -> list[LessonVocabAssignment]:
    redistributor = VocabularyRedistributor(config=config)
    return redistributor.redistribute(lessons=lessons, vocabulary_pool=vocabulary_pool)


__all__ = [
    "LessonVocabAssignment",
    "RedistributionConfig",
    "VocabularyLesson",
    "VocabularyRedistributor",
    "redistribute",
]
