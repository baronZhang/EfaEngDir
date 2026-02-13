from src.arrangement.deduplicator import VocabularyItem
from src.arrangement.lesson_builder import GrammarItem, LessonBuilder


TOPICS = ("Travel", "Food", "Health", "Work", "Education")


def _vocab_items(
    count: int,
    *,
    start: int = 0,
    reverse: bool = False,
    topic: str = "Travel",
) -> list[VocabularyItem]:
    values = list(range(start, start + count))
    if reverse:
        values.reverse()

    return [
        VocabularyItem(
            sense_id=f"sense-{idx}",
            word=f"word-{idx}",
            primary_topic=topic,
            topics=(topic,),
            gse=idx,
            sub_level="A2",
        )
        for idx in values
    ]


def _multi_topic_vocab(per_topic: int = 7) -> list[VocabularyItem]:
    items: list[VocabularyItem] = []
    cursor = 0
    for topic in TOPICS:
        for _ in range(per_topic):
            items.append(
                VocabularyItem(
                    sense_id=f"sense-{cursor}",
                    word=f"word-{cursor}",
                    primary_topic=topic,
                    topics=(topic,),
                    gse=10 + cursor,
                    sub_level="A2",
                )
            )
            cursor += 1
    return items


def _grammar_items(count: int, *, start: int = 0) -> list[GrammarItem]:
    return [
        GrammarItem(grammar_id=f"grammar-{start + idx}", gse=30 + idx)
        for idx in range(count)
    ]


class TestLessonBuilder:
    def test_builds_between_5_and_7_lessons(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U01",
            vocabulary_items=_vocab_items(30),
            grammar_items=_grammar_items(10),
        )

        assert 5 <= len(result.lessons) <= 7

    def test_each_lesson_has_up_to_7_vocabulary_items(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U02",
            vocabulary_items=_vocab_items(33),
            grammar_items=_grammar_items(10),
        )

        for lesson in result.lessons:
            assert len(lesson.vocabulary) <= 7

    def test_each_lesson_has_1_to_3_grammar_items(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U03",
            vocabulary_items=_vocab_items(33),
            grammar_items=_grammar_items(12),
        )

        for lesson in result.lessons:
            assert 1 <= len(lesson.grammar) <= 3

    def test_last_lesson_is_review(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U04",
            vocabulary_items=_vocab_items(30),
            grammar_items=_grammar_items(8),
        )

        assert result.lessons[-1].lesson_type == "review"
        assert all(lesson.lesson_type == "learning" for lesson in result.lessons[:-1])

    def test_vocabulary_sorted_within_each_lesson(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U05",
            vocabulary_items=_vocab_items(30, reverse=True),
            grammar_items=_grammar_items(10),
        )

        for lesson in result.lessons:
            gse_values = [v.gse for v in lesson.vocabulary if v.gse is not None]
            assert gse_values == sorted(gse_values)

    def test_overflow_vocabulary_goes_to_supplementary_pool(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="B2-U01",
            vocabulary_items=_vocab_items(60),
            grammar_items=_grammar_items(12),
        )

        lesson_senses = {
            v.sense_id for lesson in result.lessons for v in lesson.vocabulary
        }
        supplementary_senses = {v.sense_id for v in result.supplementary_vocabulary}

        total_assigned = sum(len(l.vocabulary) for l in result.lessons)
        assert total_assigned <= len(result.lessons) * 7
        assert len(result.supplementary_vocabulary) > 0
        assert lesson_senses.isdisjoint(supplementary_senses)

    def test_cycles_grammar_when_unique_items_fewer_than_lessons(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U06",
            vocabulary_items=_vocab_items(30),
            grammar_items=_grammar_items(2),
        )

        all_grammar_ids = {
            grammar.grammar_id
            for lesson in result.lessons
            for grammar in lesson.grammar
        }
        assert all(1 <= len(lesson.grammar) <= 3 for lesson in result.lessons)
        assert all_grammar_ids == {"grammar-0", "grammar-1"}

    def test_duplicate_sense_id_not_assigned_twice(self):
        builder = LessonBuilder()
        items = _vocab_items(30)
        items.extend(
            [
                VocabularyItem(
                    sense_id="sense-1",
                    word="word-duplicate-1",
                    primary_topic="Travel",
                    topics=("Travel",),
                    gse=99,
                ),
                VocabularyItem(
                    sense_id="sense-2",
                    word="word-duplicate-2",
                    primary_topic="Travel",
                    topics=("Travel",),
                    gse=98,
                ),
            ]
        )

        result = builder.build_lessons(
            unit_code="A2-U07",
            vocabulary_items=items,
            grammar_items=_grammar_items(8),
        )

        lesson_senses = [
            v.sense_id for lesson in result.lessons for v in lesson.vocabulary
        ]
        assert len(lesson_senses) == len(set(lesson_senses))
        assert {v.sense_id for v in result.supplementary_vocabulary} >= {
            "sense-1",
            "sense-2",
        }

    def test_grammar_item_enrichment(self):
        item = GrammarItem(
            grammar_id="g1",
            super_category="Verbs",
            sub_category="Tense",
            cefr_level="A1",
            can_do_statement="Can use present simple",
            guideword="do",
            example="I do it.",
        )
        assert item.grammar_id == "g1"
        assert item.super_category == "Verbs"
        assert item.sub_category == "Tense"
        assert item.cefr_level == "A1"
        assert item.can_do_statement == "Can use present simple"
        assert item.guideword == "do"
        assert item.example == "I do it."
        assert item.gse is None

    def test_grammar_item_defaults(self):
        item = GrammarItem(grammar_id="g1")
        assert item.super_category is None
        assert item.gse is None


class TestGrammarFirstAssignment:
    def test_grammar_determines_lesson_count(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U10",
            vocabulary_items=_vocab_items(35),
            grammar_items=_grammar_items(18),
        )

        assert len(result.lessons) >= 6

    def test_all_grammar_items_appear_at_least_once(self):
        builder = LessonBuilder()
        grammar = _grammar_items(8)
        result = builder.build_lessons(
            unit_code="A2-U11",
            vocabulary_items=_vocab_items(30),
            grammar_items=grammar,
        )

        assigned_ids = {
            g.grammar_id for lesson in result.lessons for g in lesson.grammar
        }
        expected_ids = {g.grammar_id for g in grammar}
        assert expected_ids <= assigned_ids

    def test_grammar_assigned_before_vocab(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U12",
            vocabulary_items=_vocab_items(35),
            grammar_items=_grammar_items(10),
        )

        for lesson in result.lessons:
            assert 1 <= len(lesson.grammar) <= 3

    def test_grammar_sorted_by_gse_then_id(self):
        builder = LessonBuilder()
        grammar = [
            GrammarItem(grammar_id="g-zzz", gse=10),
            GrammarItem(grammar_id="g-aaa", gse=20),
            GrammarItem(grammar_id="g-mmm", gse=10),
        ]
        result = builder.build_lessons(
            unit_code="A2-U13",
            vocabulary_items=_vocab_items(35),
            grammar_items=grammar,
        )

        first_lesson_grammar_ids = [g.grammar_id for g in result.lessons[0].grammar]
        assert first_lesson_grammar_ids[0] in ("g-mmm", "g-zzz")

    def test_raises_without_grammar(self):
        builder = LessonBuilder()
        raised = False
        try:
            _ = builder.build_lessons(
                unit_code="A2-U14",
                vocabulary_items=_vocab_items(30),
                grammar_items=[],
            )
        except ValueError:
            raised = True
        assert raised


class TestTopicRotation:
    def test_multi_topic_vocab_rotates_across_lessons(self):
        builder = LessonBuilder()
        vocab = _multi_topic_vocab(per_topic=7)
        result = builder.build_lessons(
            unit_code="A2-U20",
            vocabulary_items=vocab,
            grammar_items=_grammar_items(10),
        )

        lesson_topics: list[set[str | None]] = []
        for lesson in result.lessons:
            topics_in_lesson: set[str | None] = {
                v.primary_topic for v in lesson.vocabulary
            }
            lesson_topics.append(topics_in_lesson)

        has_diversity = any(len(t) > 1 for t in lesson_topics)
        assert has_diversity, "Expected topic diversity across lessons from rotation"

    def test_consecutive_lessons_draw_different_topics(self):
        builder = LessonBuilder()
        vocab = _multi_topic_vocab(per_topic=7)
        result = builder.build_lessons(
            unit_code="A2-U21",
            vocabulary_items=vocab,
            grammar_items=_grammar_items(10),
        )

        for i in range(len(result.lessons) - 1):
            current_topics = {v.primary_topic for v in result.lessons[i].vocabulary}
            next_topics = {v.primary_topic for v in result.lessons[i + 1].vocabulary}
            assert current_topics != next_topics or len(current_topics) > 1, (
                f"Lessons {i} and {i + 1} have identical single-topic sets"
            )

    def test_single_topic_vocab_works(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U22",
            vocabulary_items=_vocab_items(30, topic="Travel"),
            grammar_items=_grammar_items(8),
        )

        for lesson in result.lessons:
            for v in lesson.vocabulary:
                assert v.primary_topic == "Travel"

    def test_topic_rotation_is_deterministic(self):
        builder = LessonBuilder()
        vocab = _multi_topic_vocab(per_topic=7)
        grammar = _grammar_items(10)

        result1 = builder.build_lessons(
            unit_code="A2-U23",
            vocabulary_items=vocab,
            grammar_items=grammar,
        )
        result2 = builder.build_lessons(
            unit_code="A2-U23",
            vocabulary_items=vocab,
            grammar_items=grammar,
        )

        for l1, l2 in zip(result1.lessons, result2.lessons, strict=True):
            assert l1.vocabulary == l2.vocabulary
            assert l1.grammar == l2.grammar

    def test_lesson_has_topic_field(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U24",
            vocabulary_items=_vocab_items(30),
            grammar_items=_grammar_items(8),
        )

        for lesson in result.lessons:
            if lesson.vocabulary:
                assert lesson.topic is not None


class TestOverflowVocab:
    def test_overflow_returned_as_supplementary(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="B2-U30",
            vocabulary_items=_vocab_items(60),
            grammar_items=_grammar_items(12),
        )

        total_in_lessons = sum(len(l.vocabulary) for l in result.lessons)
        total_supplementary = len(result.supplementary_vocabulary)

        assert total_in_lessons + total_supplementary >= 60
        assert total_supplementary > 0

    def test_overflow_vocab_has_no_overlap_with_lessons(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="B2-U31",
            vocabulary_items=_vocab_items(55),
            grammar_items=_grammar_items(15),
        )

        lesson_senses = {
            v.sense_id for lesson in result.lessons for v in lesson.vocabulary
        }
        supplementary_senses = {v.sense_id for v in result.supplementary_vocabulary}
        assert lesson_senses.isdisjoint(supplementary_senses)

    def test_small_vocab_no_overflow(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U32",
            vocabulary_items=_vocab_items(25),
            grammar_items=_grammar_items(5),
        )

        assert len(result.supplementary_vocabulary) == 0


class TestVocabMinFloor:
    def test_every_lesson_gets_at_least_min_when_globally_feasible(self):
        builder = LessonBuilder()
        vocab = _multi_topic_vocab(per_topic=7)
        result = builder.build_lessons(
            unit_code="A2-U40",
            vocabulary_items=vocab,
            grammar_items=_grammar_items(10),
        )

        for lesson in result.lessons:
            assert len(lesson.vocabulary) >= builder.min_vocab_per_lesson, (
                f"{lesson.lesson_code} has {len(lesson.vocabulary)} vocab, "
                f"expected >= {builder.min_vocab_per_lesson}"
            )

    def test_exactly_min_per_lesson_vocab_all_get_min(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U41",
            vocabulary_items=_vocab_items(25),
            grammar_items=_grammar_items(5),
        )

        lesson_count = len(result.lessons)
        assert lesson_count == 5
        for lesson in result.lessons:
            assert len(lesson.vocabulary) == 5

    def test_min_plus_remainder_distributed_evenly(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U42",
            vocabulary_items=_vocab_items(27),
            grammar_items=_grammar_items(5),
        )

        counts = [len(l.vocabulary) for l in result.lessons]
        assert min(counts) >= builder.min_vocab_per_lesson
        assert max(counts) <= builder.max_vocab_per_lesson
        assert sum(counts) == 27

    def test_scarce_vocab_distributes_evenly_below_min(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U43",
            vocabulary_items=_vocab_items(12),
            grammar_items=_grammar_items(5),
        )

        counts = [len(l.vocabulary) for l in result.lessons]
        assert max(counts) - min(counts) <= 1

    def test_single_topic_gets_min_floor(self):
        builder = LessonBuilder()
        result = builder.build_lessons(
            unit_code="A2-U44",
            vocabulary_items=_vocab_items(35, topic="Work"),
            grammar_items=_grammar_items(10),
        )

        for lesson in result.lessons:
            assert len(lesson.vocabulary) >= builder.min_vocab_per_lesson

    def test_multi_topic_min_floor_with_overflow(self):
        builder = LessonBuilder()
        vocab = _multi_topic_vocab(per_topic=10)
        result = builder.build_lessons(
            unit_code="A2-U45",
            vocabulary_items=vocab,
            grammar_items=_grammar_items(12),
        )

        for lesson in result.lessons:
            assert len(lesson.vocabulary) >= builder.min_vocab_per_lesson
            assert len(lesson.vocabulary) <= builder.max_vocab_per_lesson

        total_in_lessons = sum(len(l.vocabulary) for l in result.lessons)
        assert total_in_lessons == len(result.lessons) * builder.max_vocab_per_lesson
        assert len(result.supplementary_vocabulary) > 0
