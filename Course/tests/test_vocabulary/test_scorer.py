from src.arrangement.deduplicator import VocabularyItem
from src.vocabulary.scorer import (
    LessonScoringContext,
    coverage_bonus_score,
    scenario_relevance_score,
    score_breakdown,
    score_vocabulary,
    teachability_score,
    utility_score,
)


def _item(
    sense_id: str,
    *,
    word: str,
    topic: str,
    gse: int,
    sub_level: str,
    topics: tuple[str, ...] | None = None,
) -> VocabularyItem:
    return VocabularyItem(
        sense_id=sense_id,
        word=word,
        primary_topic=topic,
        topics=topics or (topic,),
        gse=gse,
        sub_level=sub_level,
    )


class TestScorer:
    def test_weighted_formula_matches_component_sum(self):
        context = LessonScoringContext(
            cefr_level="A2",
            lesson_topic="Travel",
            related_topics=("Tourism",),
            topic_coverage={"travel": 4, "food": 1},
        )
        item = _item(
            "sense-food",
            word="menu",
            topic="Food",
            gse=33,
            sub_level="A2",
        )

        breakdown = score_breakdown(item, context)
        expected = (
            (0.45 * breakdown.scenario_relevance)
            + (0.25 * breakdown.utility)
            + (0.20 * breakdown.teachability)
            + (0.10 * breakdown.coverage_bonus)
        )

        assert abs(breakdown.total - expected) < 1e-9

    def test_exact_topic_match_scores_higher_than_unrelated(self):
        context = LessonScoringContext(
            cefr_level="A2",
            lesson_topic="Travel",
            related_topics=("Tourism",),
            topic_coverage={"travel": 2, "food": 2},
        )
        exact_match = _item(
            "sense-exact",
            word="passport",
            topic="Travel",
            gse=34,
            sub_level="A2",
        )
        unrelated = _item(
            "sense-unrelated",
            word="vegetable",
            topic="Food",
            gse=34,
            sub_level="A2",
        )

        assert score_vocabulary(exact_match, context) > score_vocabulary(
            unrelated, context
        )

    def test_related_topic_uses_midpoint_relevance(self):
        context = LessonScoringContext(
            cefr_level="B1",
            lesson_topic="Travel",
            related_topics=("Tourism",),
        )
        related = _item(
            "sense-related",
            word="itinerary",
            topic="Leisure",
            topics=("Tourism", "Leisure"),
            gse=52,
            sub_level="B1+",
        )
        unrelated = _item(
            "sense-unrelated",
            word="fraction",
            topic="Math",
            gse=52,
            sub_level="B1+",
        )

        assert abs(scenario_relevance_score(related, context) - 0.5) < 1e-9
        assert abs(scenario_relevance_score(unrelated, context) - 0.1) < 1e-9

    def test_utility_prefers_in_band_gse(self):
        context = LessonScoringContext(cefr_level="A2", lesson_topic="Travel")
        in_band = _item(
            "sense-in-band",
            word="hotel",
            topic="Travel",
            gse=34,
            sub_level="A2",
        )
        out_of_band = _item(
            "sense-out-band",
            word="jurisdiction",
            topic="Travel",
            gse=82,
            sub_level="C1",
        )

        assert utility_score(in_band, context) > utility_score(out_of_band, context)

    def test_teachability_prefers_shorter_word_at_lower_levels(self):
        context = LessonScoringContext(cefr_level="A1", lesson_topic="Food")
        short_word = _item(
            "sense-short",
            word="apple",
            topic="Food",
            gse=24,
            sub_level="A1",
        )
        long_word = _item(
            "sense-long",
            word="electromagnetic",
            topic="Food",
            gse=24,
            sub_level="A1",
        )

        assert teachability_score(short_word, context) > teachability_score(
            long_word, context
        )

    def test_underrepresented_topic_receives_higher_coverage_bonus(self):
        context = LessonScoringContext(
            cefr_level="B1",
            lesson_topic="Travel",
            topic_coverage={"travel": 5, "food": 1},
        )
        crowded_topic = _item(
            "sense-crowded",
            word="airport",
            topic="Travel",
            gse=49,
            sub_level="B1",
        )
        sparse_topic = _item(
            "sense-sparse",
            word="recipe",
            topic="Food",
            gse=49,
            sub_level="B1",
        )

        assert coverage_bonus_score(sparse_topic, context) > coverage_bonus_score(
            crowded_topic, context
        )
