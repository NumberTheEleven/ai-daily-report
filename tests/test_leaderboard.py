import json
import os
from datetime import date
from unittest.mock import patch, MagicMock
from collectors.leaderboard import LeaderboardCollector


MOCK_ARENA_TEXT = {
    "meta": {"board": "text", "updated": "2026-05-21T00:00:00"},
    "models": [
        {"rank": 1, "model": "claude-opus-4-6-thinking", "vendor": "Anthropic",
         "score": 1502, "ci": 4, "votes": 27454, "license": "proprietary"},
        {"rank": 2, "model": "gpt-5.5-high", "vendor": "OpenAI",
         "score": 1481, "ci": 6, "votes": 10172, "license": "proprietary"},
        {"rank": 3, "model": "gemini-3.1-pro-preview", "vendor": "Google",
         "score": 1488, "ci": 4, "votes": 34189, "license": "proprietary"},
    ]
}


def test_leaderboard_parses_data():
    collector = LeaderboardCollector()
    items = collector._parse_arena(MOCK_ARENA_TEXT, "text", top_n=5)
    assert len(items) == 3
    assert items[0]["name"] == "claude-opus-4-6-thinking"
    assert items[0]["vendor"] == "Anthropic"
    assert items[0]["rank"] == 1
    assert items[0]["score"] == 1502
    assert items[0]["votes"] == 27454
    assert items[0]["board"] == "text"


def test_leaderboard_empty():
    collector = LeaderboardCollector()
    items = collector._parse_arena({"models": []}, "text")
    assert items == []


def test_leaderboard_diff(tmp_path, monkeypatch):
    history_file = str(tmp_path / "history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    old_history = {
        "text": {
            "updated": "2026-05-19T00:00:00",
            "models": {
                "claude-opus-4-6-thinking": 2,
                "gpt-5.5-high": 1,
            },
        }
    }
    with open(history_file, "w") as f:
        json.dump(old_history, f)

    collector = LeaderboardCollector()
    items = collector._diff_with_history(
        collector._parse_arena(MOCK_ARENA_TEXT, "text"), "text"
    )

    claude = next(i for i in items if "claude" in i["name"])
    assert claude["change"] == "up"  # rank 2 -> 1

    gpt = next(i for i in items if "gpt" in i["name"])
    assert gpt["change"] == "down"  # rank 1 -> 2

    gemini = next(i for i in items if "gemini" in i["name"])
    assert gemini["change"] == "new"


def test_leaderboard_no_history(tmp_path, monkeypatch):
    history_file = str(tmp_path / "no_history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    collector = LeaderboardCollector()
    items = collector._diff_with_history(
        collector._parse_arena(MOCK_ARENA_TEXT, "text"), "text"
    )
    assert all(i["change"] == "new" for i in items)


@patch("collectors.leaderboard.LeaderboardCollector._fetch_arena")
def test_leaderboard_success(mock_fetch, tmp_path, monkeypatch):
    history_file = str(tmp_path / "history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    mock_fetch.return_value = MOCK_ARENA_TEXT

    collector = LeaderboardCollector()
    result = collector.run(target_date=date(2026, 5, 20))

    assert result.source == "leaderboard"
    assert len(result.items) >= 1
    assert result.errors == []
