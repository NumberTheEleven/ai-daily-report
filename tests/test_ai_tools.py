from datetime import date, datetime, timezone
from unittest.mock import patch, MagicMock
from collectors.ai_tools import AIToolsCollector


MOCK_PH_DATA = {
    "data": {
        "posts": {
            "edges": [
                {
                    "node": {
                        "name": "AI Writer Pro",
                        "tagline": "Write better with AI",
                        "url": "https://producthunt.com/posts/ai-writer-pro",
                        "createdAt": "2026-05-19T08:00:00Z",
                        "votesCount": 450,
                    }
                }
            ]
        }
    }
}

MOCK_RSS_ENTRIES = [
    {
        "title": "New AI coding assistant launches",
        "link": "https://example.com/ai-coding-tool",
        "summary": "A new AI-powered coding tool",
        "published": "Mon, 19 May 2026 10:00:00 +0000",
        "published_parsed": (2026, 5, 19, 10, 0, 0, 0, 139, 0),
    },
]


def test_tools_collector_parses_ph():
    collector = AIToolsCollector()
    items = collector._parse_producthunt(MOCK_PH_DATA)
    assert len(items) == 1
    assert items[0]["name"] == "AI Writer Pro"
    assert items[0]["source"] == "producthunt"
    assert items[0]["stars"] == 450


def test_tools_collector_parses_empty_ph():
    collector = AIToolsCollector()
    items = collector._parse_producthunt({
        "data": {"posts": {"edges": []}}
    })
    assert items == []


def test_tools_collector_filters_rss():
    collector = AIToolsCollector()
    items = collector._parse_rss(MOCK_RSS_ENTRIES, date(2026, 5, 20))
    assert len(items) == 1
    assert items[0]["source"] == "rss"
    assert "AI coding" in items[0]["name"]


@patch("collectors.ai_tools.requests.post")
@patch("collectors.ai_tools.feedparser.parse")
def test_tools_collector_success(mock_feedparse, mock_post):
    mock_ph_resp = MagicMock()
    mock_ph_resp.json.return_value = MOCK_PH_DATA
    mock_ph_resp.raise_status = MagicMock()
    mock_post.return_value = mock_ph_resp

    mock_feed = MagicMock()
    mock_feed.entries = MOCK_RSS_ENTRIES
    mock_feed.bozo = 0
    mock_feedparse.return_value = mock_feed

    collector = AIToolsCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert result.source == "ai_tools"
    assert len(result.items) >= 1


@patch("collectors.ai_tools.requests.post")
@patch("collectors.ai_tools.feedparser.parse")
def test_tools_collector_ph_error_rss_ok(mock_feedparse, mock_post):
    mock_post.side_effect = Exception("PH API down")

    mock_feed = MagicMock()
    mock_feed.entries = MOCK_RSS_ENTRIES
    mock_feed.bozo = 0
    mock_feedparse.return_value = mock_feed

    collector = AIToolsCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert len(result.items) >= 1  # RSS still works
    assert len(result.errors) >= 1  # PH error recorded
