from datetime import date
from unittest.mock import patch, MagicMock
from collectors.model_updates import ModelUpdatesCollector


MOCK_HF_RESPONSE = [
    {
        "modelId": "meta-llama/Meta-Llama-4",
        "lastModified": "2026-05-19T12:00:00.000Z",
        "pipeline_tag": "text-generation",
        "downloads": 50000,
        "likes": 320,
    },
    {
        "modelId": "google/gemma-3",
        "lastModified": "2026-05-18T08:00:00.000Z",
        "pipeline_tag": "text-generation",
        "downloads": 30000,
        "likes": 200,
    },
    {
        "modelId": "some-user/not-recent",
        "lastModified": "2026-05-10T08:00:00.000Z",
        "pipeline_tag": "text-classification",
        "downloads": 100,
        "likes": 5,
    },
]

MOCK_RSS_ENTRIES = [
    {
        "title": "Introducing GPT-5.1",
        "link": "https://openai.com/blog/gpt-5-1",
        "summary": "A new model with improved reasoning",
        "published": "Mon, 19 May 2026 10:00:00 +0000",
    },
    {
        "title": "Some unrelated post",
        "link": "https://openai.com/blog/something-else",
        "summary": "Not about a model",
        "published": "Mon, 19 May 2026 10:00:00 +0000",
    },
]


def test_model_collector_parses_hf():
    collector = ModelUpdatesCollector()
    items = collector._parse_hf_models(MOCK_HF_RESPONSE, date(2026, 5, 20))
    assert len(items) >= 1
    assert items[0]["name"] == "Meta-Llama-4"
    assert items[0]["provider"] == "meta-llama"
    assert items[0]["source"] == "huggingface"


def test_model_collector_filters_by_date():
    collector = ModelUpdatesCollector()
    items = collector._parse_hf_models(MOCK_HF_RESPONSE, date(2026, 5, 20))
    names = [i["name"] for i in items]
    assert "Meta-Llama-4" in names
    assert "gemma-3" in names
    assert "not-recent" not in names


def test_model_collector_filters_rss_entries():
    collector = ModelUpdatesCollector()
    items = collector._filter_rss_entries(MOCK_RSS_ENTRIES, date(2026, 5, 20))
    assert len(items) >= 1
    assert any("GPT" in item["name"] or "GPT" in item["description"] for item in items)


def test_model_collector_empty_hf():
    collector = ModelUpdatesCollector()
    assert collector._parse_hf_models([], date(2026, 5, 20)) == []


@patch("collectors.model_updates.requests.get")
@patch("collectors.model_updates.feedparser.parse")
def test_model_collector_success(mock_feedparse, mock_requests):
    mock_hf_resp = MagicMock()
    mock_hf_resp.json.return_value = MOCK_HF_RESPONSE
    mock_hf_resp.raise_status = MagicMock()
    mock_requests.return_value = mock_hf_resp

    mock_feed = MagicMock()
    mock_feed.entries = MOCK_RSS_ENTRIES
    mock_feed.bozo = 0
    mock_feedparse.return_value = mock_feed

    collector = ModelUpdatesCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert result.source == "model_updates"
    assert len(result.items) >= 1
    assert result.errors == []


@patch("collectors.model_updates.requests.get")
@patch("collectors.model_updates.feedparser.parse")
def test_model_collector_partial_failure(mock_feedparse, mock_requests):
    mock_hf_resp = MagicMock()
    mock_hf_resp.json.return_value = MOCK_HF_RESPONSE
    mock_hf_resp.raise_status = MagicMock()
    mock_requests.return_value = mock_hf_resp

    mock_feedparse.side_effect = Exception("RSS parse error")

    collector = ModelUpdatesCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert len(result.items) >= 1
    assert len(result.errors) >= 1
