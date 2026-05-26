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

MODEL_KEYWORDS = [
    "model", "模型", "GPT", "Claude", "Gemini", "Gemma", "Llama", "Mistral",
    "DeepSeek", "Qwen", "released", "launch", "发布", "announcing", "introducing",
]


class ModelUpdatesCollector(BaseCollector):
    def _parse_hf_models(self, data: list, target_date: date) -> list[dict]:
        items = []
        cutoff = target_date - timedelta(days=7)
        for model in data:
            modified_str = model.get("lastModified", "")
            if not modified_str:
                continue
            try:
                modified = datetime.fromisoformat(modified_str.replace("Z", "+00:00"))
            except ValueError:
                continue
            if modified.date() < cutoff:
                continue
            model_id = model.get("modelId", "")
            provider = model_id.split("/")[0] if "/" in model_id else ""
            downloads = model.get("downloads", 0) or 0
            likes = model.get("likes", 0) or 0
            if downloads < config.HF_MIN_DOWNLOADS and likes < config.HF_MIN_LIKES:
                continue
            items.append({
                "name": model_id.split("/")[-1] if "/" in model_id else model_id,
                "provider": provider,
                "url": f"https://huggingface.co/{model_id}",
                "description": model.get("pipeline_tag", ""),
                "release_date": modified_str,
                "source": "huggingface",
                "downloads": downloads,
                "likes": likes,
            })
        return items

    def _filter_rss_entries(self, entries: list, target_date: date) -> list[dict]:
        items = []
        cutoff = target_date - timedelta(days=3)
        for entry in entries:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            published_str = entry.get("published", "")

            # Date check
            published = None
            if entry.get("published_parsed"):
                try:
                    published = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    pass

            if published and published.date() < cutoff:
                continue

            # Keyword relevance check
            text = f"{title} {summary}".lower()
            if not any(kw.lower() in text for kw in MODEL_KEYWORDS):
                continue

            items.append({
                "name": title,
                "provider": "",
                "url": entry.get("link", ""),
                "description": summary[:300] if summary else "",
                "release_date": published_str,
                "source": "rss",
            })
        return items

    def collect(self, target_date: date | None = None) -> CollectorResult:
        target_date = target_date or date.today()
        items = []
        errors = []

        # 1. Hugging Face API
        try:
            resp = requests.get(
                config.HF_API_URL,
                params={"sort": "lastModified", "direction": "-1", "limit": config.HF_MODELS_LIMIT},
                timeout=config.COLLECTOR_TIMEOUT,
            )
            resp.raise_for_status()
            hf_items = self._parse_hf_models(resp.json(), target_date)
            items.extend(hf_items)
            logger.info("HF API: fetched %d new models", len(hf_items))
        except Exception as e:
            errors.append(f"HF API error: {e}")
            logger.warning("HF API failed: %s", e)

        # 2. RSS feeds
        for feed_url in config.RSS_FEEDS_MODELS:
            try:
                feed = feedparser.parse(feed_url)
                rss_items = self._filter_rss_entries(feed.entries, target_date)
                items.extend(rss_items)
                logger.info("RSS %s: %d entries", feed_url, len(rss_items))
            except Exception as e:
                errors.append(f"RSS {feed_url} error: {e}")
                logger.warning("RSS feed %s failed: %s", feed_url, e)

        # Deduplicate by URL
        seen_urls = set()
        deduped = []
        for item in items:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                deduped.append(item)

        return CollectorResult(source="model_updates", items=deduped, errors=errors)


if __name__ == "__main__":
    cli_main(ModelUpdatesCollector)
