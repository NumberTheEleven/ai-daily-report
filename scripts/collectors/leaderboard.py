import json
import logging
import os
import sys
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

import config
from collectors.base import BaseCollector, CollectorResult, cli_main

logger = logging.getLogger(__name__)


class LeaderboardCollector(BaseCollector):
    """Fetch LMSys Chatbot Arena leaderboard data via api.wulong.dev."""

    def _fetch_arena(self, board_name: str) -> dict:
        url = f"{config.ARENA_AI_API_URL}/leaderboard"
        resp = requests.get(url, params={"name": board_name}, timeout=config.COLLECTOR_TIMEOUT)
        resp.raise_for_status()
        return resp.json()

    def _parse_arena(self, data: dict, board_name: str, top_n: int = 15) -> list[dict]:
        items = []
        for m in data.get("models", [])[:top_n]:
            items.append({
                "name": m.get("model", ""),
                "vendor": m.get("vendor", ""),
                "rank": m.get("rank", 0),
                "score": m.get("score", 0),
                "ci": m.get("ci", 0),
                "votes": m.get("votes", 0),
                "license": m.get("license", ""),
                "board": board_name,
            })
        return items

    def _load_history(self) -> dict:
        if not os.path.exists(config.LEADERBOARD_HISTORY_FILE):
            return {}
        with open(config.LEADERBOARD_HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_history(self, history: dict):
        os.makedirs(os.path.dirname(config.LEADERBOARD_HISTORY_FILE), exist_ok=True)
        with open(config.LEADERBOARD_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    def _diff_with_history(self, items: list[dict], board_name: str) -> list[dict]:
        history = self._load_history()
        prev = history.get(board_name, {}).get("models", {})

        current_map = {}
        for item in items:
            current_map[item["name"]] = item["rank"]

        for item in items:
            name = item["name"]
            if name not in prev:
                item["change"] = "new"
            else:
                prev_rank = prev[name]
                if item["rank"] < prev_rank:
                    item["change"] = "up"
                elif item["rank"] > prev_rank:
                    item["change"] = "down"
                else:
                    item["change"] = "-"

        history[board_name] = {
            "updated": datetime.now(timezone.utc).isoformat(),
            "models": current_map,
        }
        self._save_history(history)

        changed = [i for i in items if i["change"] != "-"]
        unchanged_top = [i for i in items if i["change"] == "-"][:5]
        return (changed + unchanged_top)[:20]

    def collect(self, target_date: date | None = None) -> CollectorResult:
        items = []
        errors = []

        for board_name in config.ARENA_LEADERBOARDS:
            try:
                data = self._fetch_arena(board_name)
                parsed = self._parse_arena(data, board_name)
                diffed = self._diff_with_history(parsed, board_name)
                items.extend(diffed)
                logger.info("Arena %s: %d items", board_name, len(diffed))
            except Exception as e:
                errors.append(f"Arena {board_name} error: {e}")
                logger.warning("Arena %s fetch failed: %s", board_name, e)

        return CollectorResult(source="leaderboard", items=items, errors=errors)


if __name__ == "__main__":
    cli_main(LeaderboardCollector)
