from src.arrangement.deduplicator import VocabularyItem
from src.vocabulary.redistributor import (
    RedistributionConfig,
    VocabularyLesson,
    redistribute,
)

TOPICS = ("Travel", "Food", "Work", "Health")


def _lesson(
    lesson_id: int,
    sort_order: int,
    *,
    level: str,
    topic: str,
) -> VocabularyLesson:
    return VocabularyLesson(
        lesson_id=lesson_id,
        sort_order=sort_order,
        cefr_level=level,
        lesson_topic=topic,
        related_topics=(topic,),
    )


def _item(
    sense_id: str,
    *,
    topic: str,
    gse: int,
    sub_level: str,
) -> VocabularyItem:
    return VocabularyItem(
        sense_id=sense_id,
        word=sense_id,
        primary_topic=topic,
        topics=(topic,),
        gse=gse,
        sub_level=sub_level,
    )


def _pool(
    count: int,
    *,
    sub_level: str,
    gse_start: int,
    start_index: int = 0,
) -> list[VocabularyItem]:
    items: list[VocabularyItem] = []
    for offset in range(count):
        idx = start_index + offset
        topic = TOPICS[idx % len(TOPICS)]
        items.append(
            _item(
                f"sense-{idx}",
                topic=topic,
                gse=gse_start + (idx % 6),
                sub_level=sub_level,
            )
        )
    return items


class TestRedistributor:
    def test_non_c2_quota_enforcement(self):
        lessons = [
            _lesson(idx, idx, level="A2", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 5)
        ]
        pool = _pool(48, sub_level="A2", gse_start=30)

        assignments = redistribute(lessons, pool)

        assert len(assignments) == 4
        assert len(assignments[0].review_vocabulary) == 0
        for assignment in assignments:
            assert 3 <= len(assignment.new_vocabulary) <= 5
        for assignment in assignments[1:]:
            assert 2 <= len(assignment.review_vocabulary) <= 3

    def test_c2_quota_enforcement(self):
        lessons = [
            _lesson(idx, idx, level="C2", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 5)
        ]
        c2_pool = _pool(20, sub_level="C2", gse_start=85)
        c1_high_pool = _pool(12, sub_level="C1", gse_start=76, start_index=200)

        assignments = redistribute(lessons, [*c2_pool, *c1_high_pool])

        assert len(assignments) == 4
        for assignment in assignments:
            assert 1 <= len(assignment.new_vocabulary) <= 3
        for assignment in assignments[1:]:
            assert 3 <= len(assignment.review_vocabulary) <= 5

    def test_lambda_default_and_c2_override(self):
        config = RedistributionConfig()

        assert abs(config.lambda_param - 0.75) < 1e-9
        assert abs(config.c2_lambda_param - 0.60) < 1e-9

    def test_review_words_are_from_earlier_lessons_only(self):
        lessons = [
            _lesson(idx, idx, level="B1", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 6)
        ]
        pool = _pool(64, sub_level="B1", gse_start=45)

        assignments = redistribute(lessons, pool)
        lesson_order = {lesson.lesson_id: lesson.sort_order for lesson in lessons}
        first_introduction: dict[str, int] = {}

        for assignment in assignments:
            current_order = lesson_order[assignment.lesson_id]
            for item in assignment.new_vocabulary:
                if item.sense_id not in first_introduction:
                    first_introduction[item.sense_id] = current_order
            for item in assignment.review_vocabulary:
                assert item.sense_id in first_introduction
                assert first_introduction[item.sense_id] < current_order

    def test_prevents_duplicate_terms_within_lesson(self):
        lessons = [
            _lesson(idx, idx, level="A2", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 4)
        ]
        pool = _pool(30, sub_level="A2", gse_start=30)
        pool.append(_item("sense-1", topic="Travel", gse=33, sub_level="A2"))
        pool.append(_item("sense-2", topic="Food", gse=34, sub_level="A2"))

        assignments = redistribute(lessons, pool)

        for assignment in assignments:
            lesson_senses = [item.sense_id for item in assignment.vocabulary]
            assert len(lesson_senses) == len(set(lesson_senses))

    def test_new_words_are_introduced_once_globally(self):
        lessons = [
            _lesson(idx, idx, level="A2", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 5)
        ]
        pool = _pool(52, sub_level="A2", gse_start=30)

        assignments = redistribute(lessons, pool)
        all_new = [item.sense_id for a in assignments for item in a.new_vocabulary]

        assert len(all_new) == len(set(all_new))

    def test_review_does_not_cross_cefr_levels(self):
        lessons = [
            _lesson(1, 1, level="A2", topic="Travel"),
            _lesson(2, 2, level="B1", topic="Travel"),
        ]
        pool = [
            *_pool(12, sub_level="A2", gse_start=30),
            *_pool(12, sub_level="B1", gse_start=45, start_index=100),
        ]

        assignments = redistribute(lessons, pool)
        by_lesson_id = {assignment.lesson_id: assignment for assignment in assignments}

        assert len(by_lesson_id[2].review_vocabulary) == 0

    def test_c2_uses_c1_high_fallback_when_c2_pool_thin(self):
        lessons = [_lesson(1, 1, level="C2", topic="Work")]
        c2_pool = [
            _item("c2-1", topic="Work", gse=86, sub_level="C2"),
            _item("c2-2", topic="Travel", gse=87, sub_level="C2"),
        ]
        c1_high_pool = [
            _item("c1-1", topic="Work", gse=80, sub_level="C1"),
            _item("c1-2", topic="Travel", gse=81, sub_level="C1"),
            _item("c1-3", topic="Food", gse=82, sub_level="C1"),
            _item("c1-4", topic="Health", gse=83, sub_level="C1"),
        ]

        assignments = redistribute(lessons, [*c2_pool, *c1_high_pool])

        first_lesson_new = assignments[0].new_vocabulary
        assert len(first_lesson_new) == 3
        assert any(item.sub_level == "C1" for item in first_lesson_new)

    def test_custom_config_is_honored(self):
        lessons = [
            _lesson(idx, idx, level="A2", topic=TOPICS[idx % len(TOPICS)])
            for idx in range(1, 4)
        ]
        pool = _pool(24, sub_level="A2", gse_start=30)
        config = RedistributionConfig(
            min_new_per_lesson=2,
            max_new_per_lesson=2,
            min_review_per_lesson=1,
            max_review_per_lesson=1,
        )

        assignments = redistribute(lessons, pool, config=config)

        for assignment in assignments:
            assert len(assignment.new_vocabulary) == 2
        for assignment in assignments[1:]:
            assert len(assignment.review_vocabulary) == 1
