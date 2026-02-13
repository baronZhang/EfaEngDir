import math

from src.arrangement.grammar_tree_builder import (
    DEFAULT_SUPER_CATEGORY,
    GrammarUnitGroup,
    build_grammar_tree,
)
from src.arrangement.lesson_builder import GrammarItem


def _item(
    grammar_id: str,
    *,
    super_category: str | None = None,
    sub_category: str | None = None,
) -> GrammarItem:
    return GrammarItem(
        grammar_id=grammar_id,
        super_category=super_category,
        sub_category=sub_category,
    )


def _items_for_category(
    super_category: str,
    count: int,
    *,
    sub_category: str | None = None,
    id_prefix: str | None = None,
) -> list[GrammarItem]:
    prefix = id_prefix or super_category.lower().replace(" ", "_")
    return [
        _item(
            f"{prefix}-{i}",
            super_category=super_category,
            sub_category=sub_category,
        )
        for i in range(count)
    ]


def _all_grammar_ids(groups: list[GrammarUnitGroup]) -> list[str]:
    return [item.grammar_id for group in groups for item in group.grammar_items]


class TestBasicGrouping:
    def test_single_category_produces_one_group(self):
        items = _items_for_category("VERBS", 10)
        groups = build_grammar_tree(items)

        assert len(groups) == 1
        assert groups[0].super_category == "VERBS"
        assert len(groups[0].grammar_items) == 10

    def test_multiple_categories_produce_separate_groups(self):
        items = (
            _items_for_category("VERBS", 5)
            + _items_for_category("NOUNS", 5)
            + _items_for_category("ADJECTIVES", 5)
        )
        groups = build_grammar_tree(items)

        categories = [g.super_category for g in groups]
        assert "ADJECTIVES" in categories
        assert "NOUNS" in categories
        assert "VERBS" in categories

    def test_none_super_category_resolves_to_default(self):
        items = [_item("g-1"), _item("g-2"), _item("g-3")]
        groups = build_grammar_tree(items)

        assert len(groups) == 1
        assert groups[0].super_category == DEFAULT_SUPER_CATEGORY

    def test_whitespace_super_category_resolves_to_default(self):
        items = [
            _item("g-1", super_category="  "),
            _item("g-2", super_category="  "),
            _item("g-3", super_category="  "),
        ]
        groups = build_grammar_tree(items)

        assert len(groups) == 1
        assert groups[0].super_category == DEFAULT_SUPER_CATEGORY

    def test_case_normalization_groups_together(self):
        items = [
            _item("g-1", super_category="verbs"),
            _item("g-2", super_category="VERBS"),
            _item("g-3", super_category="Verbs"),
        ]
        groups = build_grammar_tree(items)

        assert len(groups) == 1
        assert groups[0].super_category == "VERBS"

    def test_sub_categories_collected_and_sorted(self):
        items = [
            _item("g-1", super_category="VERBS", sub_category="tense"),
            _item("g-2", super_category="VERBS", sub_category="aspect"),
            _item("g-3", super_category="VERBS", sub_category="tense"),
        ]
        groups = build_grammar_tree(items)

        assert groups[0].sub_categories == ("aspect", "tense")

    def test_estimated_lessons_uses_ceiling_division(self):
        items = _items_for_category("VERBS", 10)
        groups = build_grammar_tree(items, max_grammar_per_lesson=3)

        assert groups[0].estimated_lessons == math.ceil(10 / 3)

    def test_groups_sorted_alphabetically(self):
        items = (
            _items_for_category("VERBS", 5)
            + _items_for_category("ADJECTIVES", 5)
            + _items_for_category("NOUNS", 5)
        )
        groups = build_grammar_tree(items)

        categories = [g.super_category for g in groups]
        assert categories == sorted(categories)


class TestTinyCategoryConsolidation:
    def test_categories_below_min_group_size_are_consolidated(self):
        items = (
            _items_for_category("FOCUS", 2)
            + _items_for_category("NEGATION", 2)
            + _items_for_category("VERBS", 10)
        )
        groups = build_grammar_tree(items, min_group_size=3)

        categories = [g.super_category for g in groups]
        assert "MIXED" in categories
        assert "FOCUS" not in categories
        assert "NEGATION" not in categories
        assert "VERBS" in categories

    def test_consolidated_group_contains_all_tiny_items(self):
        focus = _items_for_category("FOCUS", 2)
        negation = _items_for_category("NEGATION", 1)
        verbs = _items_for_category("VERBS", 10)
        items = focus + negation + verbs

        groups = build_grammar_tree(items, min_group_size=3)

        mixed = [g for g in groups if g.super_category == "MIXED"]
        assert len(mixed) == 1
        assert len(mixed[0].grammar_items) == 3

    def test_single_tiny_category_still_consolidates(self):
        items = _items_for_category("FOCUS", 1) + _items_for_category("VERBS", 5)
        groups = build_grammar_tree(items, min_group_size=3)

        categories = [g.super_category for g in groups]
        assert "MIXED" in categories
        assert "FOCUS" not in categories

    def test_exact_min_group_size_is_not_tiny(self):
        items = _items_for_category("FOCUS", 3) + _items_for_category("VERBS", 5)
        groups = build_grammar_tree(items, min_group_size=3)

        categories = [g.super_category for g in groups]
        assert "FOCUS" in categories
        assert "MIXED" not in categories


class TestOversizedCategorySplitting:
    def test_category_exceeding_max_group_size_is_split(self):
        items = _items_for_category("MODALITY", 25)
        groups = build_grammar_tree(items, max_group_size=10)

        assert len(groups) == 3
        assert groups[0].super_category == "MODALITY (1)"
        assert groups[1].super_category == "MODALITY (2)"
        assert groups[2].super_category == "MODALITY (3)"

    def test_split_chunk_sizes_are_correct(self):
        items = _items_for_category("MODALITY", 25)
        groups = build_grammar_tree(items, max_group_size=10)

        sizes = [len(g.grammar_items) for g in groups]
        assert sizes == [10, 10, 5]

    def test_exact_max_group_size_is_not_split(self):
        items = _items_for_category("VERBS", 10)
        groups = build_grammar_tree(items, max_group_size=10)

        assert len(groups) == 1
        assert groups[0].super_category == "VERBS"

    def test_split_estimated_lessons_per_chunk(self):
        items = _items_for_category("MODALITY", 25)
        groups = build_grammar_tree(items, max_grammar_per_lesson=3, max_group_size=10)

        assert groups[0].estimated_lessons == math.ceil(10 / 3)
        assert groups[2].estimated_lessons == math.ceil(5 / 3)

    def test_consolidated_tiny_group_split_when_oversized(self):
        items = (
            _items_for_category("A_CAT", 2, id_prefix="a")
            + _items_for_category("B_CAT", 2, id_prefix="b")
            + _items_for_category("C_CAT", 2, id_prefix="c")
            + _items_for_category("D_CAT", 2, id_prefix="d")
            + _items_for_category("E_CAT", 2, id_prefix="e")
            + _items_for_category("VERBS", 5)
        )
        groups = build_grammar_tree(items, min_group_size=3, max_group_size=4)

        mixed_groups = [g for g in groups if "MIXED" in g.super_category]
        assert len(mixed_groups) >= 2
        total_mixed = sum(len(g.grammar_items) for g in mixed_groups)
        assert total_mixed == 10


class TestUniquenessGuarantee:
    def test_every_item_appears_exactly_once(self):
        items = (
            _items_for_category("VERBS", 15)
            + _items_for_category("NOUNS", 8)
            + _items_for_category("FOCUS", 2)
            + _items_for_category("ADJECTIVES", 30)
        )
        groups = build_grammar_tree(items, min_group_size=3, max_group_size=10)

        all_ids = _all_grammar_ids(groups)
        input_ids = [item.grammar_id for item in items]

        assert len(all_ids) == len(input_ids)
        assert sorted(all_ids) == sorted(input_ids)

    def test_no_duplicates_across_groups(self):
        items = (
            _items_for_category("VERBS", 15)
            + _items_for_category("NOUNS", 8)
            + _items_for_category("FOCUS", 2)
            + _items_for_category("ADJECTIVES", 30)
        )
        groups = build_grammar_tree(items, min_group_size=3, max_group_size=10)

        all_ids = _all_grammar_ids(groups)
        assert len(all_ids) == len(set(all_ids))

    def test_empty_input_produces_empty_output(self):
        groups = build_grammar_tree([])
        assert groups == []

    def test_single_item_goes_to_mixed(self):
        items = [_item("g-1", super_category="VERBS")]
        groups = build_grammar_tree(items, min_group_size=3)

        assert len(groups) == 1
        assert groups[0].super_category == "MIXED"
        assert len(groups[0].grammar_items) == 1


class TestDeterminism:
    def test_identical_output_across_runs(self):
        items = (
            _items_for_category("VERBS", 15)
            + _items_for_category("NOUNS", 8)
            + _items_for_category("FOCUS", 2)
            + _items_for_category("ADJECTIVES", 12)
        )

        run1 = build_grammar_tree(items, min_group_size=3, max_group_size=10)
        run2 = build_grammar_tree(items, min_group_size=3, max_group_size=10)

        assert len(run1) == len(run2)
        for g1, g2 in zip(run1, run2, strict=True):
            assert g1.super_category == g2.super_category
            assert g1.grammar_items == g2.grammar_items
            assert g1.estimated_lessons == g2.estimated_lessons

    def test_input_order_does_not_affect_output(self):
        items_ordered = _items_for_category("VERBS", 5) + _items_for_category(
            "NOUNS", 5
        )
        items_reversed = list(reversed(items_ordered))

        groups_a = build_grammar_tree(items_ordered)
        groups_b = build_grammar_tree(items_reversed)

        assert len(groups_a) == len(groups_b)
        for g1, g2 in zip(groups_a, groups_b, strict=True):
            assert g1.super_category == g2.super_category
            assert g1.grammar_items == g2.grammar_items
