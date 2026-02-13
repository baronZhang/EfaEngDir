from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from src.arrangement.deduplicator import VocabularyItem, resolve_primary_topic
from src.models.cefr import CEFR_LEVELS, GSE_CEFR_MAPPING


@dataclass(frozen=True, slots=True)
class ScoreWeights:
    scenario_relevance: float = 0.45
    utility: float = 0.25
    teachability: float = 0.20
    coverage_bonus: float = 0.10


@dataclass(frozen=True, slots=True)
class LessonScoringContext:
    cefr_level: str
    lesson_topic: str | None = None
    related_topics: tuple[str, ...] = ()
    topic_coverage: Mapping[str, int] | None = None


@dataclass(frozen=True, slots=True)
class ScoreBreakdown:
    scenario_relevance: float
    utility: float
    teachability: float
    coverage_bonus: float
    total: float


DEFAULT_WEIGHTS = ScoreWeights()


def score_vocabulary(
    item: VocabularyItem,
    context: LessonScoringContext,
    *,
    weights: ScoreWeights = DEFAULT_WEIGHTS,
) -> float:
    return score_breakdown(item, context, weights=weights).total


def score_breakdown(
    item: VocabularyItem,
    context: LessonScoringContext,
    *,
    weights: ScoreWeights = DEFAULT_WEIGHTS,
) -> ScoreBreakdown:
    scenario_relevance = scenario_relevance_score(item, context)
    utility = utility_score(item, context)
    teachability = teachability_score(item, context)
    coverage_bonus = coverage_bonus_score(item, context)

    total = (
        (weights.scenario_relevance * scenario_relevance)
        + (weights.utility * utility)
        + (weights.teachability * teachability)
        + (weights.coverage_bonus * coverage_bonus)
    )

    return ScoreBreakdown(
        scenario_relevance=scenario_relevance,
        utility=utility,
        teachability=teachability,
        coverage_bonus=coverage_bonus,
        total=_clamp(total),
    )


def scenario_relevance_score(
    item: VocabularyItem,
    context: LessonScoringContext,
) -> float:
    lesson_topic = _normalize_topic(context.lesson_topic)
    if lesson_topic is None:
        return 0.5

    item_topics = _item_topics(item)
    if lesson_topic in item_topics:
        return 1.0

    related_topics = {
        normalized
        for normalized in (_normalize_topic(topic) for topic in context.related_topics)
        if normalized is not None
    }
    if item_topics & related_topics:
        return 0.5

    return 0.1


def utility_score(item: VocabularyItem, context: LessonScoringContext) -> float:
    if item.gse is None:
        return 0.5

    level_range = _parent_gse_range(context.cefr_level)
    if level_range is None:
        return 0.5

    low, high = level_range
    gse = float(item.gse)
    if low <= gse <= high:
        midpoint = (low + high) / 2.0
        half_span = max((high - low) / 2.0, 1.0)
        distance = abs(gse - midpoint) / half_span
        return _clamp(1.0 - (0.25 * distance))

    if gse < low:
        delta = low - gse
    else:
        delta = gse - high

    return _clamp(0.75 - (delta / 40.0), low=0.1)


def teachability_score(item: VocabularyItem, context: LessonScoringContext) -> float:
    level_rank = _cefr_rank(context.cefr_level)
    word_length = len(item.word.strip()) if item.word.strip() else 12

    ideal_length = 4 + level_rank
    length_score = _clamp(1.0 - (abs(word_length - ideal_length) / 8.0))

    if item.gse is None:
        gse_score = 0.5
    else:
        normalized_gse = _clamp((item.gse - 10) / 80.0)
        if level_rank <= 1:
            gse_score = 1.0 - normalized_gse
        elif level_rank >= 4:
            gse_score = normalized_gse
        else:
            gse_score = 1.0 - (2.0 * abs(normalized_gse - 0.5))

    return _clamp((0.6 * length_score) + (0.4 * gse_score))


def coverage_bonus_score(item: VocabularyItem, context: LessonScoringContext) -> float:
    if not context.topic_coverage:
        return 0.5

    topic = _normalize_topic(resolve_primary_topic(item))
    if topic is None:
        return 0.5

    normalized_counts: dict[str, int] = {}
    for raw_topic, raw_count in context.topic_coverage.items():
        normalized = _normalize_topic(raw_topic)
        if normalized is None:
            continue
        normalized_counts[normalized] = normalized_counts.get(normalized, 0) + max(
            int(raw_count), 0
        )

    if not normalized_counts:
        return 0.5

    max_count = max(normalized_counts.values())
    if max_count <= 0:
        return 1.0

    topic_count = normalized_counts.get(topic, 0)
    return _clamp((max_count - topic_count) / max_count)


def _item_topics(item: VocabularyItem) -> set[str]:
    topics: set[str] = set()

    primary = _normalize_topic(item.primary_topic)
    if primary is not None:
        topics.add(primary)

    for topic in item.topics:
        normalized = _normalize_topic(topic)
        if normalized is not None:
            topics.add(normalized)

    return topics


def _parent_gse_range(level_code: str) -> tuple[float, float] | None:
    lowered = level_code.strip().upper()
    ranges: dict[str, tuple[float, float]] = {}

    for raw_entry in GSE_CEFR_MAPPING.values():
        raw_level = raw_entry.get("level")
        raw_low = raw_entry.get("low")
        raw_high = raw_entry.get("high")

        if not isinstance(raw_level, str):
            continue
        if not isinstance(raw_low, (int, float)):
            continue
        if not isinstance(raw_high, (int, float)):
            continue

        level = raw_level.upper()
        low = float(raw_low)
        high = float(raw_high)
        current = ranges.get(level)
        if current is None:
            ranges[level] = (low, high)
            continue
        ranges[level] = (min(current[0], low), max(current[1], high))

    return ranges.get(lowered)


def _cefr_rank(level_code: str) -> int:
    normalized = level_code.strip().upper()
    for index, level in enumerate(CEFR_LEVELS):
        if normalized == level:
            return index
    return len(CEFR_LEVELS) // 2


def _normalize_topic(topic: str | None) -> str | None:
    if topic is None:
        return None
    cleaned = topic.strip().lower()
    if not cleaned:
        return None
    return cleaned


def _clamp(value: float, *, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


__all__ = [
    "DEFAULT_WEIGHTS",
    "LessonScoringContext",
    "ScoreBreakdown",
    "ScoreWeights",
    "coverage_bonus_score",
    "scenario_relevance_score",
    "score_breakdown",
    "score_vocabulary",
    "teachability_score",
    "utility_score",
]
