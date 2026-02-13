import pytest

from src.models.cefr import (
    CEFR_LEVELS,
    GSE_CEFR_MAPPING,
    cefr_to_parent,
    gse_to_cefr,
    gse_to_sub_level,
    normalize_cefr,
    sub_level_sort_key,
)


class TestNormalizeCefr:
    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("A1", "A1"),
            ("A2", "A2"),
            ("A2+", "A2+"),
            ("B1", "B1"),
            ("B1+", "B1+"),
            ("B2", "B2"),
            ("B2+", "B2+"),
            ("C1", "C1"),
            ("C2", "C2"),
            ("<A1", "<A1"),
        ],
    )
    def test_standard_codes(self, raw, expected):
        assert normalize_cefr(raw) == expected

    @pytest.mark.parametrize(
        "raw, expected",
        [
            ("B2 (59-66)", "B2"),
            ("C1 (76-84)", "C1"),
            ("A2+ (36–42)", "A2+"),
        ],
    )
    def test_parenthesized_range_stripped(self, raw, expected):
        assert normalize_cefr(raw) == expected

    @pytest.mark.parametrize("raw", [" a2+ ", "  b1  ", " c2 "])
    def test_whitespace_and_case(self, raw):
        result = normalize_cefr(raw)
        assert result is not None
        assert result in GSE_CEFR_MAPPING

    def test_less_than_a1_with_space(self):
        assert normalize_cefr("< A1") == "<A1"

    @pytest.mark.parametrize("raw", [None, "", "N/A", "NA", "none", "NONE"])
    def test_empty_na_returns_none(self, raw):
        assert normalize_cefr(raw) is None

    @pytest.mark.parametrize("raw", ["D1", "Z99", "random", "123"])
    def test_unrecognized_returns_none(self, raw):
        assert normalize_cefr(raw) is None


class TestCefrToParent:
    @pytest.mark.parametrize(
        "sub, parent",
        [
            ("<A1", "A1"),
            ("A1", "A1"),
            ("A2", "A2"),
            ("A2+", "A2"),
            ("B1", "B1"),
            ("B1+", "B1"),
            ("B2", "B2"),
            ("B2+", "B2"),
            ("C1", "C1"),
            ("C2", "C2"),
        ],
    )
    def test_all_sub_levels(self, sub, parent):
        assert cefr_to_parent(sub) == parent

    def test_unknown_returns_none(self):
        assert cefr_to_parent("X9") is None


class TestGseToCefr:
    @pytest.mark.parametrize(
        "score, expected",
        [
            (10, "A1"),
            (21, "A1"),
            (22, "A1"),
            (29, "A1"),
            (30, "A2"),
            (42, "A2"),
            (43, "B1"),
            (58, "B1"),
            (59, "B2"),
            (75, "B2"),
            (76, "C1"),
            (84, "C1"),
            (85, "C2"),
            (90, "C2"),
        ],
    )
    def test_boundary_scores(self, score, expected):
        assert gse_to_cefr(score) == expected

    def test_none_returns_none(self):
        assert gse_to_cefr(None) is None

    @pytest.mark.parametrize("score", [0, 9, 91, 100, -1])
    def test_out_of_range_returns_none(self, score):
        assert gse_to_cefr(score) is None


class TestGseToSubLevel:
    @pytest.mark.parametrize(
        "score, expected",
        [
            (10, "<A1"),
            (25, "A1"),
            (36, "A2+"),
            (55, "B1+"),
            (70, "B2+"),
            (80, "C1"),
            (88, "C2"),
        ],
    )
    def test_sub_level_mapping(self, score, expected):
        assert gse_to_sub_level(score) == expected

    def test_none_returns_none(self):
        assert gse_to_sub_level(None) is None


class TestSubLevelSortKey:
    def test_ordering_is_monotonic(self):
        codes = list(GSE_CEFR_MAPPING.keys())
        keys = [sub_level_sort_key(c) for c in codes]
        assert keys == sorted(keys)

    def test_unknown_gets_high_key(self):
        assert sub_level_sort_key("ZZZ") == 999
        assert sub_level_sort_key(None) == 999


class TestConstants:
    def test_cefr_levels_count(self):
        assert len(CEFR_LEVELS) == 6

    def test_gse_mapping_has_ten_entries(self):
        assert len(GSE_CEFR_MAPPING) == 10

    def test_all_parent_levels_covered(self):
        parents = {v["level"] for v in GSE_CEFR_MAPPING.values()}
        assert parents == set(CEFR_LEVELS)
