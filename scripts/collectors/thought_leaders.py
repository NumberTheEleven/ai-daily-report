"""Collect AI opinion pieces from influential voices across industries.

Uses broad topic queries (no hardcoded name lists) to find articles where
business/tech leaders share views on AI. The actual curation — who matters
today, what's significant — is done by AI during report generation.

The collector's job: cast a wide net, return raw items with full descriptions.
The AI's job: identify key voices, translate, annotate, structure the report.
"""

import logging
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import feedparser

import config
from collectors.base import BaseCollector, CollectorResult, cli_main

logger = logging.getLogger(__name__)


class ThoughtLeadersCollector(BaseCollector):
    def _search_google_news(self, query: str, target_date: date) -> list[dict]:
        """Search Google News RSS for a topic query, return matching items."""
        url = f"{config.GOOGLE_NEWS_RSS}?q={quote(query)}&hl=en-US&gl=US&ceid=US:en"
        items = []
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                published = self._parse_date(entry)

                if not published:
                    continue
                if published.date() < target_date - timedelta(days=1):
                    continue
                if published.date() > target_date:
                    continue

                if not self._has_opinion_signal(title, summary):
                    continue

                desc = self._clean_summary(summary)
                roles = self._extract_roles(f"{title} {desc}")
                items.append({
                    "title": title,
                    "url": entry.get("link", ""),
                    "description": desc,
                    "source": "google_news",
                    "published": published.isoformat(),
                    "roles_found": roles,
                })
        except Exception as e:
            logger.warning("Google News search failed for '%s': %s", query, e)
        return items

    def _parse_rss_feed(self, feed_url: str, target_date: date) -> list[dict]:
        """Parse a general RSS feed and extract AI opinion articles."""
        items = []
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                published = self._parse_date(entry)

                if not published:
                    continue
                if published.date() < target_date - timedelta(days=1):
                    continue
                if published.date() > target_date:
                    continue

                if not self._has_opinion_signal(title, summary):
                    continue

                desc = self._clean_summary(summary)
                roles = self._extract_roles(f"{title} {desc}")
                items.append({
                    "title": title,
                    "url": entry.get("link", ""),
                    "description": desc,
                    "source": "rss",
                    "published": published.isoformat(),
                    "roles_found": roles,
                })
        except Exception as e:
            logger.warning("RSS feed failed '%s': %s", feed_url, e)
        return items

    def collect(self, target_date: date | None = None) -> CollectorResult:
        target_date = target_date or date.today()
        raw_items = []
        errors = []
        seen_urls = set()

        def add_items(new_items: list[dict]):
            for item in new_items:
                url = item.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    raw_items.append(item)

        # 1. Broad topic-based Google News searches
        for query in config.OPINION_SEARCH_QUERIES:
            time.sleep(0.3)
            items = self._search_google_news(query, target_date)
            add_items(items)

        # 2. RSS feeds from opinion-heavy publications
        for feed_url in config.RSS_FEEDS_OPINIONS:
            items = self._parse_rss_feed(feed_url, target_date)
            add_items(items)

        # Cap to avoid overwhelming the report generator
        raw_items.sort(key=lambda x: x.get("published", ""), reverse=True)
        items = raw_items[:config.MAX_OPINION_ITEMS]

        logger.info(
            "Thought leaders: %d raw items collected, capped to %d for AI curation",
            len(raw_items), len(items),
        )

        return CollectorResult(
            source="thought_leaders",
            items=items,
            errors=errors,
        )

    @staticmethod
    def _parse_date(entry) -> datetime | None:
        if entry.get("published_parsed"):
            try:
                return datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
            except (ValueError, TypeError):
                pass
        return None

    @staticmethod
    def _has_opinion_signal(title: str, summary: str) -> bool:
        """Article passes if: mentions AI AND (has quotes OR has role indicators)."""
        text = f"{title} {summary}".lower()
        has_ai = any(term.lower() in text for term in config.AI_TERMS)
        has_voice = any(ind.lower() in text for ind in config.QUOTE_INDICATORS)
        has_role = any(r.lower() in text for r in config.ROLE_INDICATORS)
        return has_ai and (has_voice or has_role)

    @staticmethod
    def _extract_roles(text: str) -> list[str]:
        """Find role indicators in text to help AI identify who's speaking."""
        text_lower = text.lower()
        return [r for r in config.ROLE_INDICATORS if r.lower() in text_lower]

    @staticmethod
    def _clean_summary(summary: str) -> str:
        """Strip HTML tags, normalize whitespace, return meaningful content."""
        text = re.sub(r"<[^>]+>", "", summary or "")
        text = " ".join(text.split())
        return text[:500]


if __name__ == "__main__":
    cli_main(ThoughtLeadersCollector)
