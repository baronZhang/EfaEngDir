from __future__ import annotations

from collections.abc import Mapping, Sequence

from src.arrangement.deduplicator import (
    VocabularyItem,
    sort_vocabulary,
    vocabulary_sort_key,
)

_EPSILON = 1e-9


def select_diverse(
    candidates: Sequence[VocabularyItem],
    n: int,
    *,
    lambda_param: float = 0.75,
    score_by_sense_id: Mapping[str, float] | None = None,
) -> list[VocabularyItem]:
    if n <= 0:
        return []

    lambda_clamped = _clamp(lambda_param)
    remaining = _deduplicate(candidates)
    selected: list[VocabularyItem] = []
    score_by_sense_id = score_by_sense_id or {}

    while remaining and len(selected) < n:
        best_index = -1
        best_candidate: VocabularyItem | None = None
        best_mmr = float("-inf")
        best_score = float("-inf")

        for idx, candidate in enumerate(remaining):
            score = float(score_by_sense_id.get(candidate.sense_id, 0.0))
            redundancy = _max_similarity(candidate, selected)
            mmr_score = (lambda_clamped * score) - ((1.0 - lambda_clamped) * redundancy)

            if _is_better_choice(
                candidate=candidate,
                mmr_score=mmr_score,
                score=score,
                best_candidate=best_candidate,
                best_mmr=best_mmr,
                best_score=best_score,
            ):
                best_index = idx
                best_candidate = candidate
                best_mmr = mmr_score
                best_score = score

        if best_index < 0:
            break

        selected.append(remaining.pop(best_index))

    return selected


def candidate_similarity(left: VocabularyItem, right: VocabularyItem) -> float:
    topic_similarity = _topic_similarity(left, right)
    form_similarity = _word_form_similarity(left.word, right.word)
    return _clamp((0.7 * topic_similarity) + (0.3 * form_similarity))


def _deduplicate(candidates: Sequence[VocabularyItem]) -> list[VocabularyItem]:
    unique_by_sense: dict[str, VocabularyItem] = {}
    for item in sort_vocabulary(candidates):
        if item.sense_id not in unique_by_sense:
            unique_by_sense[item.sense_id] = item
    return list(unique_by_sense.values())


def _max_similarity(
    candidate: VocabularyItem, selected: Sequence[VocabularyItem]
) -> float:
    if not selected:
        return 0.0
    return max(candidate_similarity(candidate, other) for other in selected)


def _is_better_choice(
    *,
    candidate: VocabularyItem,
    mmr_score: float,
    score: float,
    best_candidate: VocabularyItem | None,
    best_mmr: float,
    best_score: float,
) -> bool:
    if best_candidate is None:
        return True

    if mmr_score > best_mmr + _EPSILON:
        return True
    if mmr_score < best_mmr - _EPSILON:
        return False

    if score > best_score + _EPSILON:
        return True
    if score < best_score - _EPSILON:
        return False

    return vocabulary_sort_key(candidate) < vocabulary_sort_key(best_candidate)


def _topic_similarity(left: VocabularyItem, right: VocabularyItem) -> float:
    left_topics = _topics(left)
    right_topics = _topics(right)
    if not left_topics or not right_topics:
        return 0.0

    intersection = len(left_topics & right_topics)
    union = len(left_topics | right_topics)
    if union == 0:
        return 0.0

    return intersection / union


def _topics(item: VocabularyItem) -> set[str]:
    topics: set[str] = set()

    primary = _normalize(item.primary_topic)
    if primary is not None:
        topics.add(primary)

    for topic in item.topics:
        normalized = _normalize(topic)
        if normalized is not None:
            topics.add(normalized)

    return topics


def _word_form_similarity(left_word: str, right_word: str) -> float:
    left = left_word.lower().strip()
    right = right_word.lower().strip()

    if not left or not right:
        return 0.0
    if left == right:
        return 1.0
    if left in right or right in left:
        return 0.85

    left_bigrams = _bigrams(left)
    right_bigrams = _bigrams(right)
    if not left_bigrams or not right_bigrams:
        return 0.0

    overlap = len(left_bigrams & right_bigrams)
    union = len(left_bigrams | right_bigrams)
    if union == 0:
        return 0.0

    return overlap / union


def _bigrams(value: str) -> set[str]:
    if len(value) < 2:
        return {value}
    return {value[index : index + 2] for index in range(len(value) - 1)}


def _normalize(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    return cleaned


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


__all__ = ["candidate_similarity", "select_diverse"]
