"""Vocabulary de-duplication and primary-topic assignment utilities."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

DEFAULT_TOPIC = "General"


@dataclass(frozen=True, slots=True)
class VocabularyItem:
    """Vocabulary candidate used by arrangement algorithms.

    ``sense_id`` is the unique identity key for assignment de-duplication.
    Different senses of the same word are intentionally distinct.
    """

    sense_id: str
    word: str
    primary_topic: str | None = None
    topics: tuple[str, ...] = ()
    gse: int | None = None
    sub_level: str | None = None


def normalize_topic(topic: str | None) -> str | None:
    if topic is None:
        return None
    cleaned = topic.strip()
    if not cleaned:
        return None
    return cleaned


def resolve_primary_topic(item: VocabularyItem, fallback: str = DEFAULT_TOPIC) -> str:
    explicit = normalize_topic(item.primary_topic)
    if explicit is not None:
        return explicit

    for topic in item.topics:
        normalized = normalize_topic(topic)
        if normalized is not None:
            return normalized

    return fallback


def vocabulary_sort_key(item: VocabularyItem) -> tuple[int, str, str]:
    gse = item.gse if item.gse is not None else 10_000
    return (gse, item.word.lower(), item.sense_id)


def sort_vocabulary(items: Sequence[VocabularyItem]) -> list[VocabularyItem]:
    return sorted(items, key=vocabulary_sort_key)


class Deduplicator:
    """Tracks assigned senses and deduplicates topic assignments."""

    def __init__(self) -> None:
        self._assigned_sense_ids: set[str] = set()

    def reset(self) -> None:
        self._assigned_sense_ids.clear()

    def is_assigned(self, sense_id: str) -> bool:
        return sense_id in self._assigned_sense_ids

    def mark_assigned(self, sense_id: str) -> bool:
        if sense_id in self._assigned_sense_ids:
            return False
        self._assigned_sense_ids.add(sense_id)
        return True

    def mark_items_assigned(
        self, items: Iterable[VocabularyItem]
    ) -> list[VocabularyItem]:
        newly_assigned: list[VocabularyItem] = []
        for item in items:
            if self.mark_assigned(item.sense_id):
                newly_assigned.append(item)
        return newly_assigned

    def deduplicate(self, items: Sequence[VocabularyItem]) -> list[VocabularyItem]:
        """Keep one deterministic record per sense ID.

        When duplicates disagree on topic fields, explicit ``primary_topic`` wins.
        """

        best_by_sense: dict[str, VocabularyItem] = {}
        for item in items:
            current = best_by_sense.get(item.sense_id)
            if current is None:
                best_by_sense[item.sense_id] = item
                continue

            if self._candidate_key(item) < self._candidate_key(current):
                best_by_sense[item.sense_id] = item

        return sort_vocabulary(list(best_by_sense.values()))

    def group_by_primary_topic(
        self, items: Sequence[VocabularyItem]
    ) -> dict[str, list[VocabularyItem]]:
        grouped: dict[str, list[VocabularyItem]] = {}
        for item in self.deduplicate(items):
            topic = resolve_primary_topic(item)
            grouped.setdefault(topic, []).append(item)

        sorted_grouped: dict[str, list[VocabularyItem]] = {}
        for topic in sorted(grouped.keys(), key=str.lower):
            sorted_grouped[topic] = sort_vocabulary(grouped[topic])
        return sorted_grouped

    def _candidate_key(self, item: VocabularyItem) -> tuple[int, str, int, int, str]:
        explicit_penalty = 0 if normalize_topic(item.primary_topic) is not None else 1
        topic = resolve_primary_topic(item).lower()
        gse_missing_penalty = 0 if item.gse is not None else 1
        gse = item.gse if item.gse is not None else 10_000
        return (explicit_penalty, topic, gse_missing_penalty, gse, item.word.lower())


__all__ = [
    "DEFAULT_TOPIC",
    "Deduplicator",
    "VocabularyItem",
    "normalize_topic",
    "resolve_primary_topic",
    "sort_vocabulary",
    "vocabulary_sort_key",
]
