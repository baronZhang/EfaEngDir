from src.arrangement.deduplicator import (
    DEFAULT_TOPIC,
    Deduplicator,
    VocabularyItem,
    resolve_primary_topic,
)


def _item(
    sense_id: str,
    *,
    word: str | None = None,
    primary_topic: str | None = None,
    topics: tuple[str, ...] = (),
    gse: int | None = None,
) -> VocabularyItem:
    return VocabularyItem(
        sense_id=sense_id,
        word=word or sense_id,
        primary_topic=primary_topic,
        topics=topics,
        gse=gse,
    )


class TestDeduplicateBySense:
    def test_removes_duplicate_sense_id(self):
        deduplicator = Deduplicator()
        items = [
            _item("s-1", primary_topic="Travel", topics=("Travel",), gse=20),
            _item("s-1", primary_topic="Travel", topics=("Travel",), gse=25),
        ]

        deduped = deduplicator.deduplicate(items)

        assert len(deduped) == 1
        assert deduped[0].sense_id == "s-1"

    def test_keeps_polysemous_word_senses(self):
        deduplicator = Deduplicator()
        items = [
            _item("right-1", word="right", primary_topic="Law"),
            _item("right-2", word="right", primary_topic="Direction"),
        ]

        deduped = deduplicator.deduplicate(items)

        assert len(deduped) == 2
        assert {item.sense_id for item in deduped} == {"right-1", "right-2"}

    def test_explicit_primary_topic_wins_when_conflicted(self):
        deduplicator = Deduplicator()
        items = [
            _item("s-1", primary_topic=None, topics=("Food",), gse=30),
            _item("s-1", primary_topic="Travel", topics=("Food",), gse=30),
        ]

        deduped = deduplicator.deduplicate(items)

        assert len(deduped) == 1
        assert resolve_primary_topic(deduped[0]) == "Travel"


class TestPrimaryTopicGrouping:
    def test_group_by_primary_topic_assigns_each_sense_once(self):
        deduplicator = Deduplicator()
        items = [
            _item("s-1", primary_topic="Travel", topics=("Travel",)),
            _item("s-1", primary_topic="Travel", topics=("Travel", "Food")),
            _item("s-2", primary_topic="Food", topics=("Food",)),
        ]

        grouped = deduplicator.group_by_primary_topic(items)
        all_senses = [item.sense_id for group in grouped.values() for item in group]

        assert len(all_senses) == 2
        assert sorted(all_senses) == ["s-1", "s-2"]

    def test_group_by_primary_topic_uses_default_when_missing(self):
        deduplicator = Deduplicator()
        grouped = deduplicator.group_by_primary_topic([_item("s-1")])

        assert list(grouped.keys()) == [DEFAULT_TOPIC]
        assert grouped[DEFAULT_TOPIC][0].sense_id == "s-1"


class TestAssignmentTracking:
    def test_mark_assigned_blocks_duplicate(self):
        deduplicator = Deduplicator()

        assert deduplicator.mark_assigned("s-1") is True
        assert deduplicator.mark_assigned("s-1") is False
        assert deduplicator.is_assigned("s-1") is True

    def test_mark_items_assigned_returns_only_new(self):
        deduplicator = Deduplicator()
        items = [_item("s-1"), _item("s-2"), _item("s-1")]

        newly_assigned = deduplicator.mark_items_assigned(items)

        assert [item.sense_id for item in newly_assigned] == ["s-1", "s-2"]

    def test_reset_clears_assignment_tracking(self):
        deduplicator = Deduplicator()
        _ = deduplicator.mark_assigned("s-1")

        deduplicator.reset()

        assert deduplicator.is_assigned("s-1") is False
