import pytest

from src.models.audience import (
    LO_GRAMMAR_AUDIENCES,
    VOCAB_AUDIENCES,
    is_valid_grammar_audience,
    is_valid_lo_audience,
    is_valid_vocab_audience,
)


class TestVocabAudience:
    def test_gl_is_valid(self):
        assert is_valid_vocab_audience("GL") is True

    @pytest.mark.parametrize(
        "val", ["YL", "SSGL", "adult_general", "academic", "professional"]
    )
    def test_non_gl_rejected(self, val):
        assert is_valid_vocab_audience(val) is False

    def test_none_rejected(self):
        assert is_valid_vocab_audience(None) is False

    def test_empty_rejected(self):
        assert is_valid_vocab_audience("") is False

    def test_whitespace_trimmed(self):
        assert is_valid_vocab_audience(" GL ") is True


class TestLoAudience:
    @pytest.mark.parametrize("val", ["adult_general", "academic"])
    def test_valid_audiences(self, val):
        assert is_valid_lo_audience(val) is True

    @pytest.mark.parametrize(
        "val", ["GL", "YL", "professional", "young_learners", "pre_primary"]
    )
    def test_invalid_audiences(self, val):
        assert is_valid_lo_audience(val) is False

    def test_none_rejected(self):
        assert is_valid_lo_audience(None) is False

    def test_whitespace_trimmed(self):
        assert is_valid_lo_audience(" academic ") is True


class TestGrammarAudience:
    @pytest.mark.parametrize("val", ["adult_general", "academic"])
    def test_valid_audiences(self, val):
        assert is_valid_grammar_audience(val) is True

    @pytest.mark.parametrize("val", ["GL", "professional", "young_learners"])
    def test_invalid_audiences(self, val):
        assert is_valid_grammar_audience(val) is False

    def test_none_rejected(self):
        assert is_valid_grammar_audience(None) is False


class TestConstants:
    def test_vocab_audiences_immutable(self):
        assert isinstance(VOCAB_AUDIENCES, frozenset)
        assert "GL" in VOCAB_AUDIENCES

    def test_lo_grammar_audiences_immutable(self):
        assert isinstance(LO_GRAMMAR_AUDIENCES, frozenset)
        assert "adult_general" in LO_GRAMMAR_AUDIENCES
        assert "academic" in LO_GRAMMAR_AUDIENCES

    def test_no_overlap_between_vocab_and_lo(self):
        assert VOCAB_AUDIENCES.isdisjoint(LO_GRAMMAR_AUDIENCES)
