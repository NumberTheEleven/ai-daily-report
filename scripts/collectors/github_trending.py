import logging
import os
import sys
from datetime import date, timedelta

# Allow running this script directly from any directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

import config
from collectors.base import BaseCollector, CollectorResult, cli_main

logger = logging.getLogger(__name__)


class GitHubTrendingCollector(BaseCollector):
    def _build_query(self, target_date: date) -> str:
        since = target_date - timedelta(days=config.GITHUB_LOOKBACK_DAYS)
        topics_q = " ".join(f"topic:{t}" for t in config.GITHUB_TOPICS)
        return (
            f"({topics_q}) "
            f"stars:>={config.GITHUB_MIN_STARS} "
            f"pushed:>={since.isoformat()}"
        )

    def _parse_response(self, data: dict) -> list[dict]:
        items = []
        for repo in data.get("items", []):
            if repo.get("stargazers_count", 0) < config.GITHUB_MIN_STARS:
                continue
            items.append({
                "name": repo["full_name"].split("/")[-1],
                "full_name": repo["full_name"],
                "url": repo["html_url"],
                "stars": repo["stargazers_count"],
                "description": repo.get("description") or "",
                "language": repo.get("language") or "",
                "created_at": repo["created_at"],
            })
        return items

    def collect(self, target_date: date | None = None) -> CollectorResult:
        target_date = target_date or date.today()
        query = self._build_query(target_date)
        url = "https://api.github.com/search/repositories"
        headers = {"Accept": "application/vnd.github+json"}
        if config.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"

        params = {"q": query, "sort": "stars", "order": "desc", "per_page": 30}
        resp = requests.get(url, headers=headers, params=params, timeout=config.COLLECTOR_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()

        items = self._parse_response(data)
        logger.info("GitHub trending: fetched %d repos", len(items))
        return CollectorResult(source="github_trending", items=items, errors=[])


if __name__ == "__main__":
    cli_main(GitHubTrendingCollector)
