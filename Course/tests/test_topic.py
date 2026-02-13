import pytest

from src.models.topic import extract_l1_topics, parse_topics_payload, primary_topic


WELL_FORMED_PAYLOAD = [
    [
        {"id": 1, "level": "1", "description": "Business and industry"},
        {"id": 2, "level": "2", "description": "Companies"},
        {"id": 3, "level": "3", "description": "Starting a business"},
    ]
]

MULTI_CHAIN_PAYLOAD = [
    [
        {"id": 1, "level": "1", "description": "Travel"},
        {"id": 2, "level": "2", "description": "Destinations"},
    ],
    [
        {"id": 10, "level": "1", "description": "Food and drink"},
        {"id": 11, "level": "2", "description": "Restaurants"},
    ],
]


class TestParseTopicsPayload:
    def test_well_formed(self):
        chains = parse_topics_payload(WELL_FORMED_PAYLOAD)
        assert len(chains) == 1
        assert len(chains[0]) == 3

    def test_multi_chain(self):
        chains = parse_topics_payload(MULTI_CHAIN_PAYLOAD)
        assert len(chains) == 2

    def test_none_returns_empty(self):
        assert parse_topics_payload(None) == []

    def test_empty_string_returns_empty(self):
        assert parse_topics_payload("") == []

    def test_empty_list_returns_empty(self):
        assert parse_topics_payload([]) == []

    def test_invalid_json_string_returns_empty(self):
        assert parse_topics_payload("{bad json") == []

    def test_json_string_input(self):
        import json

        raw = json.dumps(WELL_FORMED_PAYLOAD)
        chains = parse_topics_payload(raw)
        assert len(chains) == 1

    def test_flat_dict_wrapped_in_chain(self):
        payload = [{"id": 5, "level": "1", "description": "Science"}]
        chains = parse_topics_payload(payload)
        assert len(chains) == 1
        assert chains[0][0]["description"] == "Science"

    def test_malformed_entries_skipped(self):
        payload = [
            [
                {"id": 1, "level": "1", "description": "OK"},
                {"id": 2},
                "garbage",
                None,
                {"level": "2", "description": "Also OK"},
            ]
        ]
        chains = parse_topics_payload(payload)
        assert len(chains) == 1
        assert len(chains[0]) == 2

    def test_non_list_input_returns_empty(self):
        assert parse_topics_payload(42) == []
        assert parse_topics_payload(True) == []


class TestExtractL1Topics:
    def test_single_chain(self):
        l1s = extract_l1_topics(WELL_FORMED_PAYLOAD)
        assert len(l1s) == 1
        assert l1s[0]["description"] == "Business and industry"

    def test_multi_chain(self):
        l1s = extract_l1_topics(MULTI_CHAIN_PAYLOAD)
        assert len(l1s) == 2
        descs = [t["description"] for t in l1s]
        assert "Travel" in descs
        assert "Food and drink" in descs

    def test_deduplicates_by_description(self):
        payload = [
            [{"id": 1, "level": "1", "description": "Travel"}],
            [{"id": 99, "level": "1", "description": "Travel"}],
        ]
        l1s = extract_l1_topics(payload)
        assert len(l1s) == 1

    def test_none_returns_empty(self):
        assert extract_l1_topics(None) == []

    def test_no_l1_entries_returns_empty(self):
        payload = [[{"id": 2, "level": "2", "description": "Sub only"}]]
        assert extract_l1_topics(payload) == []

    def test_whitespace_description_skipped(self):
        payload = [[{"id": 1, "level": "1", "description": "  "}]]
        assert extract_l1_topics(payload) == []


class TestPrimaryTopic:
    def test_returns_first_l1(self):
        assert primary_topic(MULTI_CHAIN_PAYLOAD) == "Travel"

    def test_single_chain(self):
        assert primary_topic(WELL_FORMED_PAYLOAD) == "Business and industry"

    def test_none_input(self):
        assert primary_topic(None) is None

    def test_empty_list(self):
        assert primary_topic([]) is None

    def test_no_l1_returns_none(self):
        payload = [[{"id": 2, "level": "2", "description": "Sub"}]]
        assert primary_topic(payload) is None

    def test_deterministic(self):
        r1 = primary_topic(MULTI_CHAIN_PAYLOAD)
        r2 = primary_topic(MULTI_CHAIN_PAYLOAD)
        assert r1 == r2
