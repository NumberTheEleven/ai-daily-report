import json
from datetime import date, datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
from collectors.github_trending import GitHubTrendingCollector


MOCK_GITHUB_RESPONSE = {
    "items": [
        {
            "full_name": "owner/cool-ai-project",
            "html_url": "https://github.com/owner/cool-ai-project",
            "description": "An awesome AI project",
            "stargazers_count": 1200,
            "language": "Python",
            "created_at": "2026-05-19T10:00:00Z",
            "topics": ["ai", "llm"],
        },
        {
            "full_name": "owner/ml-toolkit",
            "html_url": "https://github.com/owner/ml-toolkit",
            "description": None,
            "stargazers_count": 340,
            "language": "TypeScript",
            "created_at": "2026-05-18T08:00:00Z",
            "topics": ["machine-learning"],
        },
        {
            "full_name": "owner/low-star-repo",
            "html_url": "https://github.com/owner/low-star-repo",
            "description": "Low stars",
            "stargazers_count": 5,
            "language": "Python",
            "created_at": "2026-05-19T10:00:00Z",
            "topics": ["ai"],
        },
    ]
}


def test_github_collector_builds_query():
    collector = GitHubTrendingCollector()
    query = collector._build_query(date(2026, 5, 20))
    assert "topic:ai" in query
    assert "stars:>=50" in query
    assert "pushed:>=2026-05-13" in query


def test_github_collector_parses_response():
    collector = GitHubTrendingCollector()
    items = collector._parse_response(MOCK_GITHUB_RESPONSE)
    assert len(items) == 2
    assert items[0]["name"] == "cool-ai-project"
    assert items[0]["url"] == "https://github.com/owner/cool-ai-project"
    assert items[0]["stars"] == 1200
    assert items[0]["language"] == "Python"
    assert items[0]["description"] == "An awesome AI project"


def test_github_collector_handles_empty_response():
    collector = GitHubTrendingCollector()
    items = collector._parse_response({"items": []})
    assert items == []


def test_github_collector_handles_missing_topics():
    collector = GitHubTrendingCollector()
    items = collector._parse_response({
        "items": [
            {
                "full_name": "x/repo",
                "html_url": "https://github.com/x/repo",
                "description": "test",
                "stargazers_count": 100,
                "language": "Go",
                "created_at": "2026-05-19T10:00:00Z",
                "topics": [],
            }
        ]
    })
    assert len(items) == 1


@patch("collectors.github_trending.requests.get")
def test_github_collector_success(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = MOCK_GITHUB_RESPONSE
    mock_resp.raise_status = MagicMock()
    mock_get.return_value = mock_resp

    collector = GitHubTrendingCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert result.source == "github_trending"
    assert len(result.items) >= 1
    assert result.errors == []


@patch("collectors.github_trending.requests.get")
def test_github_collector_api_error(mock_get):
    mock_get.side_effect = Exception("Network error")

    collector = GitHubTrendingCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert result.source == "GitHubTrendingCollector"
    assert result.items == []
    assert len(result.errors) >= 1
