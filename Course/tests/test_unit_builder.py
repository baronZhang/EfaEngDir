from src.arrangement.deduplicator import VocabularyItem
from src.arrangement.grammar_tree_builder import GrammarUnitGroup
from src.arrangement.lesson_builder import GrammarItem
from src.arrangement.unit_builder import UnitBuilder


def _vocab(
    idx: int,
    *,
    sub_level: str | None = None,
    topic: str = "General",
    primary_topic: str | None = None,
) -> VocabularyItem:
    return VocabularyItem(
        sense_id=f"sense-{idx}",
        word=f"word-{idx}",
        primary_topic=primary_topic if primary_topic is not None else topic,
        topics=(topic,),
        gse=20 + idx,
        sub_level=sub_level,
    )


def _vocab_batch(
    start: int, count: int, sub_level: str | None = None
) -> list[VocabularyItem]:
    return [_vocab(start + offset, sub_level=sub_level) for offset in range(count)]


def _grammar(idx: int, *, super_category: str = "VERBS") -> GrammarItem:
    return GrammarItem(
        grammar_id=f"g-{idx}",
        super_category=super_category,
    )


def _make_group(
    super_category: str,
    grammar_count: int,
    *,
    start_idx: int = 0,
    estimated_lessons: int = 3,
) -> GrammarUnitGroup:
    items = tuple(
        _grammar(start_idx + i, super_category=super_category)
        for i in range(grammar_count)
    )
    subs = tuple(sorted({(g.sub_category or "") for g in items if g.sub_category}))
    return GrammarUnitGroup(
        super_category=super_category,
        sub_categories=subs,
        grammar_items=items,
        estimated_lessons=estimated_lessons,
    )


class TestUnitBuilder:
    def test_one_unit_per_grammar_group(self):
        groups = [
            _make_group("ADJECTIVES", 3, start_idx=0),
            _make_group("VERBS", 3, start_idx=10),
            _make_group("NOUNS", 3, start_idx=20),
        ]
        vocab = _vocab_batch(0, 30)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        assert len(units) == 3
        assert [u.grammar_category for u in units] == [
            "ADJECTIVES",
            "NOUNS",
            "VERBS",
        ]

    def test_unit_codes_assigned_sequentially(self):
        groups = [
            _make_group("CLAUSES", 3, start_idx=0),
            _make_group("ADVERBS", 3, start_idx=10),
        ]
        vocab = _vocab_batch(0, 20)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B1",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        assert units[0].unit_code == "B1-U01"
        assert units[1].unit_code == "B1-U02"
        assert units[0].sort_order == 1
        assert units[1].sort_order == 2

    def test_grammar_items_assigned_to_units(self):
        groups = [
            _make_group("FUTURE", 4, start_idx=0),
            _make_group("PAST", 5, start_idx=10),
        ]
        vocab = _vocab_batch(0, 20)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        grammar_ids_per_unit = [[g.grammar_id for g in u.grammar_items] for u in units]
        all_grammar_ids = [gid for ids in grammar_ids_per_unit for gid in ids]

        assert len(all_grammar_ids) == 9
        assert len(set(all_grammar_ids)) == 9

    def test_each_grammar_item_appears_exactly_once(self):
        groups = [
            _make_group("MODALITY", 6, start_idx=0),
            _make_group("NEGATION", 3, start_idx=100),
        ]
        vocab = _vocab_batch(0, 20)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        all_ids = [g.grammar_id for u in units for g in u.grammar_items]
        assert len(all_ids) == len(set(all_ids))

    def test_vocabulary_assigned_to_every_unit(self):
        groups = [
            _make_group("ADJECTIVES", 3, start_idx=0, estimated_lessons=3),
            _make_group("VERBS", 3, start_idx=10, estimated_lessons=3),
        ]
        vocab = _vocab_batch(0, 20)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A1",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        for unit in units:
            assert len(unit.vocabulary) > 0

    def test_vocabulary_distributed_proportionally(self):
        groups = [
            _make_group("SMALL", 2, start_idx=0, estimated_lessons=1),
            _make_group("VERBS", 6, start_idx=10, estimated_lessons=5),
        ]
        vocab = _vocab_batch(0, 30)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        small_unit = next(u for u in units if u.grammar_category == "SMALL")
        verbs_unit = next(u for u in units if u.grammar_category == "VERBS")
        assert len(verbs_unit.vocabulary) > len(small_unit.vocabulary)

    def test_total_vocabulary_equals_deduplicated_input(self):
        groups = [
            _make_group("CLAUSES", 3, start_idx=0, estimated_lessons=2),
            _make_group("PRONOUNS", 3, start_idx=10, estimated_lessons=3),
        ]
        vocab = _vocab_batch(0, 25)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B1",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        total_vocab = sum(len(u.vocabulary) for u in units)
        assert total_vocab == 25

    def test_deterministic_output_regardless_of_input_order(self):
        groups_a = [
            _make_group("VERBS", 3, start_idx=0, estimated_lessons=3),
            _make_group("ADJECTIVES", 3, start_idx=10, estimated_lessons=3),
        ]
        groups_b = list(reversed(groups_a))
        vocab = _vocab_batch(0, 30)

        builder = UnitBuilder()
        units_a = builder.build_units(
            level_code="A2",
            grammar_groups=groups_a,
            vocabulary_items=vocab,
        )
        units_b = builder.build_units(
            level_code="A2",
            grammar_groups=groups_b,
            vocabulary_items=list(reversed(vocab)),
        )

        snap_a = [
            (u.grammar_category, [v.sense_id for v in u.vocabulary]) for u in units_a
        ]
        snap_b = [
            (u.grammar_category, [v.sense_id for v in u.vocabulary]) for u in units_b
        ]
        assert snap_a == snap_b

    def test_empty_grammar_groups_returns_empty(self):
        builder = UnitBuilder()
        units = builder.build_units(
            level_code="C1",
            grammar_groups=[],
            vocabulary_items=_vocab_batch(0, 10),
        )
        assert units == []

    def test_duplicate_vocabulary_deduplicated(self):
        groups = [_make_group("VERBS", 3, start_idx=0)]
        dup_item = VocabularyItem(
            sense_id="sense-0",
            word="word-0-dup",
            primary_topic=None,
            topics=("Food",),
            gse=50,
        )
        vocab = [*_vocab_batch(0, 5), dup_item]

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        all_senses = [v.sense_id for u in units for v in u.vocabulary]
        assert all_senses.count("sense-0") == 1

    def test_title_matches_grammar_category(self):
        groups = [_make_group("MODALITY", 4, start_idx=0)]
        vocab = _vocab_batch(0, 10)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        assert units[0].title == "MODALITY"
        assert units[0].grammar_category == "MODALITY"

    def test_sub_level_derived_from_vocabulary(self):
        groups = [
            _make_group("ADJECTIVES", 3, start_idx=0, estimated_lessons=3),
            _make_group("VERBS", 3, start_idx=10, estimated_lessons=3),
        ]
        vocab_a = _vocab_batch(0, 15, sub_level="A2")
        vocab_b = _vocab_batch(100, 15, sub_level="B1")
        vocab = vocab_a + vocab_b

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B1",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        assert units[0].sub_level == "A2"

    def test_units_sorted_by_sub_level_then_category(self):
        groups = [
            _make_group("VERBS", 3, start_idx=0, estimated_lessons=3),
            _make_group("ADJECTIVES", 3, start_idx=10, estimated_lessons=3),
        ]
        vocab_b1 = _vocab_batch(0, 15, sub_level="B1")
        vocab_a2 = _vocab_batch(100, 15, sub_level="A2")

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B1",
            grammar_groups=groups,
            vocabulary_items=vocab_a2 + vocab_b1,
        )

        sub_levels = [u.sub_level for u in units]
        assert sub_levels == sorted(sub_levels, key=lambda s: (s is None, s or ""))

    def test_lesson_target_computed_from_vocab_count(self):
        groups = [_make_group("VERBS", 3, start_idx=0, estimated_lessons=5)]
        vocab = _vocab_batch(0, 35)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        assert self.min_lessons <= units[0].lesson_target <= self.max_lessons

    min_lessons = 5
    max_lessons = 7

    def test_floor_allocation_prevents_starved_units(self):
        groups = [
            _make_group("SMALL", 2, start_idx=0, estimated_lessons=1),
            _make_group("LARGE", 9, start_idx=10, estimated_lessons=6),
        ]
        vocab = _vocab_batch(0, 75)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="B1",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        floor = builder.min_lessons_per_unit * builder.min_vocab_per_lesson
        for unit in units:
            assert len(unit.vocabulary) >= floor

    def test_floor_allocation_conserves_total_vocab(self):
        groups = [
            _make_group("A", 3, start_idx=0, estimated_lessons=2),
            _make_group("B", 3, start_idx=10, estimated_lessons=5),
            _make_group("C", 3, start_idx=20, estimated_lessons=3),
        ]
        vocab = _vocab_batch(0, 100)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        total_vocab = sum(len(u.vocabulary) for u in units)
        assert total_vocab == 100

    def test_floor_fallback_when_vocab_insufficient(self):
        groups = [
            _make_group("A", 3, start_idx=0, estimated_lessons=2),
            _make_group("B", 3, start_idx=10, estimated_lessons=3),
        ]
        vocab = _vocab_batch(0, 10)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="C2",
            grammar_groups=groups,
            vocabulary_items=vocab,
        )

        total_vocab = sum(len(u.vocabulary) for u in units)
        assert total_vocab == 10

    def test_grammar_sub_category_populated(self):
        items = tuple(
            GrammarItem(
                grammar_id=f"g-{i}",
                super_category="VERBS",
                sub_category=sub,
            )
            for i, sub in enumerate(["Past Simple", "Present Perfect", "Past Simple"])
        )
        group = GrammarUnitGroup(
            super_category="VERBS",
            sub_categories=("Past Simple", "Present Perfect"),
            grammar_items=items,
            estimated_lessons=3,
        )
        vocab = _vocab_batch(0, 30)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=[group],
            vocabulary_items=vocab,
        )

        assert units[0].grammar_sub_category == "Past Simple"

    def test_grammar_sub_category_none_when_empty(self):
        group = _make_group("VERBS", 3, start_idx=0)
        vocab = _vocab_batch(0, 30)

        builder = UnitBuilder()
        units = builder.build_units(
            level_code="A2",
            grammar_groups=[group],
            vocabulary_items=vocab,
        )

        assert units[0].grammar_sub_category is None
