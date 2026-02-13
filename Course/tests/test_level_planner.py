from src.arrangement.deduplicator import VocabularyItem
from src.arrangement.lesson_builder import GrammarItem
from src.arrangement.level_planner import LevelPlanner


def _vocab_items(
    count: int,
    *,
    start: int = 0,
    topic_count: int = 12,
    sub_level: str | None = "A2",
) -> list[VocabularyItem]:
    items: list[VocabularyItem] = []
    for offset in range(count):
        idx = start + offset
        topic = f"Topic-{idx % topic_count}"
        items.append(
            VocabularyItem(
                sense_id=f"sense-{idx}",
                word=f"word-{idx}",
                primary_topic=topic,
                topics=(topic,),
                gse=10 + (idx % 80),
                sub_level=sub_level,
            )
        )
    return items


def _grammar_items(
    count: int,
    *,
    categories: list[str] | None = None,
) -> list[GrammarItem]:
    if categories is None:
        categories = ["MODALITY"]
    items: list[GrammarItem] = []
    for idx in range(count):
        cat = categories[idx % len(categories)]
        items.append(
            GrammarItem(
                grammar_id=f"g-{idx}",
                super_category=cat,
                sub_category=f"sub-{idx}",
                cefr_level="B1",
                can_do_statement=f"Can do {idx}",
            )
        )
    return items


class TestLevelPlanner:
    def test_unit_count_equals_grammar_group_count(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="B1",
            vocabulary_items=_vocab_items(500, topic_count=12),
            grammar_items=_grammar_items(
                30, categories=["MODALITY", "CLAUSES", "VERBS"]
            ),
        )

        assert plan.unit_count == 3
        assert plan.grammar_group_count == 3

    def test_more_grammar_groups_produce_more_units(self):
        planner = LevelPlanner()

        small = planner.plan_level(
            level_code="A1",
            vocabulary_items=_vocab_items(200, topic_count=5),
            grammar_items=_grammar_items(20, categories=["NOUNS", "VERBS"]),
        )
        large = planner.plan_level(
            level_code="B1",
            vocabulary_items=_vocab_items(200, start=1000, topic_count=5),
            grammar_items=_grammar_items(
                60,
                categories=[
                    "MODALITY",
                    "CLAUSES",
                    "VERBS",
                    "NOUNS",
                    "ADJECTIVES",
                    "ADVERBS",
                    "PRONOUNS",
                ],
            ),
        )

        assert large.unit_count > small.unit_count

    def test_explicit_grammar_group_count_overrides_inference(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="A2",
            vocabulary_items=_vocab_items(100, topic_count=3),
            grammar_items=_grammar_items(15, categories=["MODALITY", "CLAUSES"]),
            grammar_group_count=5,
        )

        assert plan.grammar_group_count == 5
        assert plan.unit_count >= 5

    def test_capacity_forces_extra_units_when_groups_few_but_items_many(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="B1",
            vocabulary_items=_vocab_items(200, topic_count=5),
            grammar_items=_grammar_items(100, categories=["MODALITY"]),
        )

        assert plan.grammar_group_count == 1
        max_grammar_per_unit = (
            planner.max_lessons_per_unit * planner.max_grammar_per_lesson
        )
        assert plan.unit_count >= 100 // max_grammar_per_unit

    def test_no_hardcoded_10_to_15_envelope(self):
        planner = LevelPlanner()

        plan_3 = planner.plan_level(
            level_code="A1",
            vocabulary_items=_vocab_items(100, topic_count=3),
            grammar_items=_grammar_items(9, categories=["A", "B", "C"]),
        )
        assert plan_3.unit_count == 3

        plan_20 = planner.plan_level(
            level_code="B1",
            vocabulary_items=_vocab_items(200, start=500, topic_count=10),
            grammar_items=_grammar_items(
                40,
                categories=[f"CAT-{i}" for i in range(20)],
            ),
        )
        assert plan_20.unit_count == 20

    def test_overflow_vocabulary_moves_to_supplementary_pool(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="C1",
            vocabulary_items=_vocab_items(900, topic_count=25),
            grammar_items=_grammar_items(15, categories=["A", "B", "C"]),
        )

        max_cap = (
            plan.unit_count
            * planner.max_lessons_per_unit
            * planner.max_vocab_per_lesson
        )
        assert len(plan.core_vocabulary) <= max_cap
        assert len(plan.core_vocabulary) + len(plan.supplementary_vocabulary) == 900

    def test_deduplicates_before_calculating_supplementary(self):
        planner = LevelPlanner()
        unique = _vocab_items(200, topic_count=10)
        duplicates = [
            VocabularyItem(
                sense_id=f"sense-{idx}",
                word=f"dupe-{idx}",
                primary_topic="Duplicate",
                topics=("Duplicate",),
                gse=90,
            )
            for idx in range(20)
        ]

        plan = planner.plan_level(
            level_code="C1",
            vocabulary_items=[*unique, *duplicates],
            grammar_items=_grammar_items(10, categories=["X", "Y"]),
        )

        assert len(plan.core_vocabulary) + len(plan.supplementary_vocabulary) == 200

    def test_lesson_target_within_5_to_7(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="B2",
            vocabulary_items=_vocab_items(300, topic_count=12),
            grammar_items=_grammar_items(30, categories=["M", "C", "V"]),
        )

        assert (
            planner.min_lessons_per_unit
            <= plan.lesson_target_per_unit
            <= planner.max_lessons_per_unit
        )

    def test_plan_levels_returns_cefr_order(self):
        planner = LevelPlanner()
        plans = planner.plan_levels(
            vocabulary_by_level={
                "B2": _vocab_items(100, topic_count=10),
                "A1": _vocab_items(100, start=1000, topic_count=10),
            },
            grammar_by_level={"A1": 30, "B2": 30},
        )

        assert list(plans.keys()) == ["A1", "B2"]

    def test_topic_count_inferred_from_primary_topics(self):
        planner = LevelPlanner()
        items = [
            VocabularyItem("s-1", "word-1", primary_topic="Travel", topics=("Travel",)),
            VocabularyItem("s-2", "word-2", primary_topic="Food", topics=("Food",)),
            VocabularyItem("s-3", "word-3", primary_topic=None, topics=()),
        ]

        plan = planner.plan_level(
            level_code="A1",
            vocabulary_items=items,
            grammar_items=5,
        )

        assert plan.topic_count == 3

    def test_integer_grammar_items_backward_compatible(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="A1",
            vocabulary_items=_vocab_items(100, topic_count=5),
            grammar_items=42,
        )

        assert plan.grammar_count == 42
        assert plan.unit_count >= 1

    def test_empty_grammar_items_produces_one_unit(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="A1",
            vocabulary_items=_vocab_items(50, topic_count=3),
            grammar_items=[],
        )

        assert plan.unit_count == 1
        assert plan.grammar_count == 0
        assert plan.grammar_group_count == 0

    def test_deterministic_output(self):
        planner = LevelPlanner()
        vocab = _vocab_items(300, topic_count=8)
        grammar = _grammar_items(
            45, categories=["MODALITY", "CLAUSES", "VERBS", "NOUNS"]
        )

        plan_a = planner.plan_level(
            level_code="B1",
            vocabulary_items=vocab,
            grammar_items=grammar,
        )
        plan_b = planner.plan_level(
            level_code="B1",
            vocabulary_items=vocab,
            grammar_items=grammar,
        )

        assert plan_a.unit_count == plan_b.unit_count
        assert plan_a.core_vocabulary == plan_b.core_vocabulary
        assert plan_a.supplementary_vocabulary == plan_b.supplementary_vocabulary
        assert plan_a.grammar_group_count == plan_b.grammar_group_count

    def test_grammar_group_count_on_plan(self):
        planner = LevelPlanner()
        plan = planner.plan_level(
            level_code="B2",
            vocabulary_items=_vocab_items(100, topic_count=5),
            grammar_items=_grammar_items(
                24, categories=["PAST", "PRESENT", "FUTURE", "MODALITY"]
            ),
        )

        assert plan.grammar_group_count == 4

    def test_plan_levels_with_grammar_group_counts(self):
        planner = LevelPlanner()
        plans = planner.plan_levels(
            vocabulary_by_level={
                "A1": _vocab_items(100, topic_count=5),
                "B1": _vocab_items(200, start=500, topic_count=8),
            },
            grammar_by_level={
                "A1": _grammar_items(20, categories=["NOUNS", "VERBS"]),
                "B1": _grammar_items(
                    60, categories=["MODALITY", "CLAUSES", "VERBS", "NOUNS", "PAST"]
                ),
            },
            grammar_group_count_by_level={"A1": 3, "B1": 8},
        )

        assert plans["A1"].grammar_group_count == 3
        assert plans["B1"].grammar_group_count == 8
        assert plans["B1"].unit_count >= plans["A1"].unit_count
