import logging
import os
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import feedparser

import config
from collectors.base import BaseCollector, CollectorResult, cli_main

logger = logging.getLogger(__name__)

TOOL_KEYWORDS = [
    "AI", "LLM", "GPT", "launch", "tool", "product", "release",
    "announce", "插件", "工具", "产品", "发布", "assistant", "agent",
    "copilot", "platform", "automation",
]

PH_QUERY = """
query($first: Int, $after: String) {
  posts(first: $first, after: $after, topic: "artificial-intelligence") {
    edges {
      node {
        name
        tagline
        url
        createdAt
        votesCount
      }
    }
  }
}
"""


class AIToolsCollector(BaseCollector):
    def _parse_producthunt(self, data: dict) -> list[dict]:
        items = []
        edges = data.get("data", {}).get("posts", {}).get("edges", [])
        for edge in edges:
            node = edge.get("node", {})
            items.append({
                "name": node.get("name", ""),
                "url": node.get("url", ""),
                "description": node.get("tagline", ""),
                "source": "producthunt",
                "date": node.get("createdAt", ""),
                "stars": node.get("votesCount", 0),
            })
        return items

    def _parse_rss(self, entries: list, target_date: date) -> list[dict]:
        items = []
        cutoff = target_date - timedelta(days=3)
        for entry in entries:
            title = entry.get("title", "")
            summary = entry.get("summary", "")

            # Date check
            published = None
            if entry.get("published_parsed"):
                try:
                    published = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    pass
            if published and published.date() < cutoff:
                continue

            # Keyword match
            text = f"{title} {summary}".lower()
            if not any(kw.lower() in text for kw in TOOL_KEYWORDS):
                continue

            items.append({
                "name": title,
                "url": entry.get("link", ""),
                "description": summary[:300] if summary else "",
                "source": "rss",
                "date": entry.get("published", ""),
            })
        return items

    def collect(self, target_date: date | None = None) -> CollectorResult:
        target_date = target_date or date.today()
        items = []
        errors = []

        # 1. Product Hunt API
        try:
            headers = {}
            if config.PRODUCT_HUNT_TOKEN:
                headers["Authorization"] = f"Bearer {config.PRODUCT_HUNT_TOKEN}"
            resp = requests.post(
                config.PH_API_URL,
                json={"query": PH_QUERY, "variables": {"first": 20}},
                headers=headers,
                timeout=config.COLLECTOR_TIMEOUT,
            )
            resp.raise_for_status()
            ph_items = self._parse_producthunt(resp.json())
            items.extend(ph_items)
            logger.info("Product Hunt: fetched %d items", len(ph_items))
        except Exception as e:
            if "401" in str(e) and not config.PRODUCT_HUNT_TOKEN:
                logger.info("Product Hunt skipped (no token)")
            else:
                errors.append(f"Product Hunt error: {e}")
                logger.warning("Product Hunt failed: %s", e)

        # 2. RSS feeds
        for feed_url in config.RSS_FEEDS_TOOLS:
            try:
                feed = feedparser.parse(feed_url)
                rss_items = self._parse_rss(feed.entries, target_date)
                items.extend(rss_items)
                logger.info("RSS %s: %d entries", feed_url, len(rss_items))
            except Exception as e:
                errors.append(f"RSS {feed_url} error: {e}")

        return CollectorResult(source="ai_tools", items=items, errors=errors)


if __name__ == "__main__":
    cli_main(AIToolsCollector)
