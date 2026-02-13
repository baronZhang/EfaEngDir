from src.arrangement.deduplicator import VocabularyItem
from src.vocabulary.selector import candidate_similarity, select_diverse


def _item(
    sense_id: str,
    *,
    topic: str,
    word: str,
    gse: int,
    sub_level: str = "A2",
) -> VocabularyItem:
    return VocabularyItem(
        sense_id=sense_id,
        word=word,
        primary_topic=topic,
        topics=(topic,),
        gse=gse,
        sub_level=sub_level,
    )


class TestSelector:
    def test_select_diverse_avoids_single_topic_cluster(self):
        travel = [
            _item(f"travel-{idx}", topic="Travel", word=f"trip-{idx}", gse=30 + idx)
            for idx in range(4)
        ]
        food = [
            _item(f"food-{idx}", topic="Food", word=f"meal-{idx}", gse=40 + idx)
            for idx in range(2)
        ]
        candidates = [*travel, *food]
        scores = {
            "travel-0": 0.98,
            "travel-1": 0.96,
            "travel-2": 0.95,
            "travel-3": 0.94,
            "food-0": 0.93,
            "food-1": 0.92,
        }

        selected = select_diverse(
            candidates,
            n=3,
            lambda_param=0.75,
            score_by_sense_id=scores,
        )

        selected_topics = {item.primary_topic for item in selected}
        assert len(selected) == 3
        assert selected_topics == {"Travel", "Food"}

    def test_select_diverse_is_deterministic(self):
        candidates = [
            _item("s-1", topic="Travel", word="passport", gse=30),
            _item("s-2", topic="Travel", word="ticket", gse=31),
            _item("s-3", topic="Food", word="menu", gse=32),
            _item("s-4", topic="Food", word="recipe", gse=33),
        ]
        scores = {item.sense_id: 0.9 for item in candidates}

        first = select_diverse(candidates, n=3, score_by_sense_id=scores)
        second = select_diverse(candidates, n=3, score_by_sense_id=scores)

        assert [item.sense_id for item in first] == [item.sense_id for item in second]

    def test_tie_breaking_prefers_vocab_sort_order(self):
        candidates = [
            _item("s-3", topic="Travel", word="zeta", gse=33),
            _item("s-2", topic="Travel", word="beta", gse=22),
            _item("s-1", topic="Travel", word="alpha", gse=11),
        ]
        scores = {item.sense_id: 0.8 for item in candidates}

        selected = select_diverse(candidates, n=1, score_by_sense_id=scores)

        assert selected[0].sense_id == "s-1"

    def test_candidate_similarity_rewards_topic_overlap(self):
        left = _item("s-left", topic="Travel", word="ticket", gse=30)
        same_topic = _item("s-same", topic="Travel", word="airfare", gse=31)
        other_topic = _item("s-other", topic="Food", word="airfare", gse=31)

        assert candidate_similarity(left, same_topic) > candidate_similarity(
            left, other_topic
        )
