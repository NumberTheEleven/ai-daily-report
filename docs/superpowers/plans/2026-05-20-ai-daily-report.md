# AI Daily Report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python pipeline that collects AI news from 4 sources daily, filters/enriches via AI, and renders a Chinese HTML report.

**Architecture:** Modular collectors (each independently runnable) → aggregator produces unified JSON → AI filter selects and polishes → Jinja2 renders single-file HTML. Each collector handles its own error recovery; pipeline degrades gracefully if any step fails.

**Tech Stack:** Python 3.11+, requests, feedparser, Jinja2, Anthropic Python SDK, pytest with unittest.mock

---

### Task 1: Project scaffold

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `collectors/__init__.py`
- Create: `pipeline/__init__.py`
- Create: `render/__init__.py`
- Create: `data/.gitkeep`
- Create: `output/.gitkeep`
- Create: `tests/__init__.py`

- [ ] **Step 1: Write requirements.txt**

```text
requests>=2.31.0
feedparser>=6.0.11
jinja2>=3.1.4
anthropic>=0.49.0
python-dateutil>=2.9.0
```

- [ ] **Step 2: Write config.py**

```python
import os
from datetime import datetime, timezone, timedelta

# --- API Keys (set via environment variables) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
PRODUCT_HUNT_TOKEN = os.getenv("PRODUCT_HUNT_TOKEN", "")

# --- Timezone ---
TZ = timezone(timedelta(hours=8))  # UTC+8

# --- Collector settings ---
COLLECTOR_TIMEOUT = 30  # seconds per collector
COLLECTOR_RETRIES = 2
COLLECTOR_RETRY_DELAY = 3  # seconds

# --- GitHub collector ---
GITHUB_TOPICS = ["ai", "machine-learning", "llm", "generative-ai"]
GITHUB_LOOKBACK_DAYS = 3
GITHUB_MIN_STARS = 10

# --- Model updates collector ---
HF_API_URL = "https://huggingface.co/api/models"
HF_MODELS_LIMIT = 20
RSS_FEEDS_MODELS = [
    "https://openai.com/blog/rss.xml",
    "https://www.anthropic.com/blog/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://ai.meta.com/blog/feed/",
    "https://deepmind.google/blog/feed/",
]

# --- AI tools collector ---
PH_API_URL = "https://api.producthunt.com/v2/api/graphql"
RSS_FEEDS_TOOLS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
]

# --- Leaderboard collector ---
LEADERBOARD_HISTORY_FILE = "data/leaderboard_history.json"
OPEN_LLM_LEADERBOARD_URL = "https://huggingface.co/api/datasets/open-llm-leaderboard/parquet"

# --- AI Filter ---
AI_FILTER_MODEL = "claude-sonnet-4-6"
AI_FILTER_MAX_ITEMS_PER_CATEGORY = 10
AI_FILTER_MIN_ITEMS_PER_CATEGORY = 5

# --- Output ---
OUTPUT_DIR = "output"
DATA_DIR = "data"
REPORT_FILENAME_TEMPLATE = "ai-daily-report-{date}.html"
```

- [ ] **Step 3: Create directory structure and empty init files**

```bash
mkdir -p collectors pipeline render data output tests
touch collectors/__init__.py pipeline/__init__.py render/__init__.py tests/__init__.py data/.gitkeep output/.gitkeep
```

- [ ] **Step 4: Commit**

```bash
git add requirements.txt config.py collectors/__init__.py pipeline/__init__.py render/__init__.py tests/__init__.py data/.gitkeep output/.gitkeep
git commit -m "feat: project scaffold with config and directory structure"
```

---

### Task 2: Collector base class

**Files:**
- Create: `collectors/base.py`
- Create: `tests/test_collector_base.py`

- [ ] **Step 1: Write the test**

```python
import json
import pytest
from unittest.mock import patch, MagicMock
from collectors.base import BaseCollector, CollectorResult

class FakeCollector(BaseCollector):
    def collect(self, date=None):
        return CollectorResult(
            source="fake",
            items=[{"name": "test", "url": "https://example.com"}],
            errors=[]
        )

def test_collector_result_to_dict():
    result = CollectorResult(
        source="test_source",
        items=[{"a": 1}, {"b": 2}],
        errors=["err1"]
    )
    d = result.to_dict()
    assert d["source"] == "test_source"
    assert len(d["items"]) == 2
    assert d["errors"] == ["err1"]

def test_collector_result_serialization():
    result = CollectorResult(
        source="test",
        items=[{"name": "foo"}],
        errors=[]
    )
    json_str = json.dumps(result.to_dict())
    assert "test" in json_str

def test_base_collector_run_success():
    collector = FakeCollector()
    result = collector.run()
    assert result.source == "fake"
    assert len(result.items) == 1
    assert result.errors == []

def test_base_collector_run_with_date():
    from datetime import date
    collector = FakeCollector()
    result = collector.run(date=date(2026, 5, 20))
    assert result.source == "fake"

def test_base_collector_run_handles_exception():
    class FailCollector(BaseCollector):
        def collect(self, date=None):
            raise RuntimeError("API down")

    collector = FailCollector()
    result = collector.run()
    assert result.source == "FailCollector"
    assert len(result.items) == 0
    assert len(result.errors) == 1
    assert "API down" in result.errors[0]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_collector_base.py -v
```
Expected: FAIL (module not found)

- [ ] **Step 3: Write collectors/base.py**

```python
import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import config

logger = logging.getLogger(__name__)


@dataclass
class CollectorResult:
    source: str
    items: list[dict[str, Any]]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "items": self.items,
            "errors": self.errors,
        }


class BaseCollector:
    """每个采集模块继承此类，实现 collect() 方法。"""

    def collect(self, date: date | None = None) -> CollectorResult:
        raise NotImplementedError

    def run(self, date: date | None = None) -> CollectorResult:
        for attempt in range(config.COLLECTOR_RETRIES + 1):
            try:
                return self.collect(date=date)
            except Exception as e:
                logger.warning(
                    "%s attempt %d failed: %s", self.__class__.__name__, attempt + 1, e
                )
                if attempt < config.COLLECTOR_RETRIES:
                    import time

                    time.sleep(config.COLLECTOR_RETRY_DELAY)
        logger.error("%s failed after all retries", self.__class__.__name__)
        return CollectorResult(
            source=self.__class__.__name__,
            items=[],
            errors=[f"Collector failed after {config.COLLECTOR_RETRIES + 1} attempts"],
        )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_collector_base.py -v
```
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add collectors/base.py tests/test_collector_base.py
git commit -m "feat: add collector base class with retry logic"
```

---

### Task 3: GitHub trending collector

**Files:**
- Create: `collectors/github_trending.py`
- Create: `tests/test_github_trending.py`

- [ ] **Step 1: Write the test**

```python
import json
from datetime import date, datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
import pytest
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
    assert "stars:>=10" in query
    assert "created:2026-05-17" in query


def test_github_collector_parses_response():
    collector = GitHubTrendingCollector()
    items = collector._parse_response(MOCK_GITHUB_RESPONSE)
    assert len(items) == 2  # low-star (5 stars < 10 min) filtered out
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
    result = collector.run(date=date(2026, 5, 20))

    assert result.source == "github_trending"
    assert len(result.items) >= 1
    assert result.errors == []


@patch("collectors.github_trending.requests.get")
def test_github_collector_api_error(mock_get):
    mock_get.side_effect = Exception("Network error")

    collector = GitHubTrendingCollector()
    result = collector.run(date=date(2026, 5, 20))

    assert result.source == "GitHubTrendingCollector"
    assert result.items == []
    assert len(result.errors) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_github_trending.py -v
```
Expected: FAIL (module not found)

- [ ] **Step 3: Write collectors/github_trending.py**

```python
import logging
from datetime import date, timedelta

import requests

import config
from collectors.base import BaseCollector, CollectorResult

logger = logging.getLogger(__name__)


class GitHubTrendingCollector(BaseCollector):
    def _build_query(self, target_date: date) -> str:
        since = target_date - timedelta(days=config.GITHUB_LOOKBACK_DAYS)
        topics_q = " ".join(f"topic:{t}" for t in config.GITHUB_TOPICS)
        return (
            f"{topics_q} "
            f"stars:>={config.GITHUB_MIN_STARS} "
            f"created:{since.isoformat()}..{target_date.isoformat()}"
        )

    def _parse_response(self, data: dict) -> list[dict]:
        items = []
        for repo in data.get("items", []):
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

    def collect(self, date: date | None = None) -> CollectorResult:
        target_date = date or date.today()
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_github_trending.py -v
```
Expected: PASS (6 tests)

- [ ] **Step 5: Commit**

```bash
git add collectors/github_trending.py tests/test_github_trending.py
git commit -m "feat: add GitHub trending collector"
```

---

### Task 4: Model updates collector

**Files:**
- Create: `collectors/model_updates.py`
- Create: `tests/test_model_updates.py`

- [ ] **Step 1: Write the test**

```python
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
    # only models modified within 7 days of target date
    items = collector._parse_hf_models(MOCK_HF_RESPONSE, date(2026, 5, 20))
    names = [i["name"] for i in items]
    assert "Meta-Llama-4" in names
    assert "gemma-3" in names
    assert "not-recent" not in names


def test_model_collector_filters_rss_entries():
    collector = ModelUpdatesCollector()
    items = collector._filter_rss_entries(MOCK_RSS_ENTRIES, date(2026, 5, 20))
    # "unrelated post" should be filtered; real implementation uses keyword matching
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
    result = collector.run(date=date(2026, 5, 20))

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
    result = collector.run(date=date(2026, 5, 20))

    # Should still have HF items even if RSS failed
    assert len(result.items) >= 1
    assert len(result.errors) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_model_updates.py -v
```
Expected: FAIL

- [ ] **Step 3: Write collectors/model_updates.py**

```python
import logging
from datetime import date, datetime, timedelta, timezone

import requests
import feedparser

import config
from collectors.base import BaseCollector, CollectorResult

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
            items.append({
                "name": model_id.split("/")[-1] if "/" in model_id else model_id,
                "provider": provider,
                "url": f"https://huggingface.co/{model_id}",
                "description": model.get("pipeline_tag", ""),
                "release_date": modified_str,
                "source": "huggingface",
                "downloads": model.get("downloads", 0),
                "likes": model.get("likes", 0),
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
            try:
                published = datetime(*entry.get("published_parsed", ())[:6], tzinfo=timezone.utc) \
                    if entry.get("published_parsed") else None
            except (ValueError, TypeError):
                published = None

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

    def collect(self, date: date | None = None) -> CollectorResult:
        target_date = date or date.today()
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_model_updates.py -v
```
Expected: PASS (6 tests)

- [ ] **Step 5: Commit**

```bash
git add collectors/model_updates.py tests/test_model_updates.py
git commit -m "feat: add model updates collector (HF API + RSS)"
```

---

### Task 5: AI tools collector

**Files:**
- Create: `collectors/ai_tools.py`
- Create: `tests/test_ai_tools.py`

- [ ] **Step 1: Write the test**

```python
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
    result = collector.run(date=date(2026, 5, 20))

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
    result = collector.run(date=date(2026, 5, 20))

    assert len(result.items) >= 1  # RSS still works
    assert len(result.errors) >= 1  # PH error recorded
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_ai_tools.py -v
```
Expected: FAIL

- [ ] **Step 3: Write collectors/ai_tools.py**

```python
import logging
from datetime import date, datetime, timedelta, timezone

import requests
import feedparser

import config
from collectors.base import BaseCollector, CollectorResult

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

    def collect(self, date: date | None = None) -> CollectorResult:
        target_date = date or date.today()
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_ai_tools.py -v
```
Expected: PASS (6 tests)

- [ ] **Step 5: Commit**

```bash
git add collectors/ai_tools.py tests/test_ai_tools.py
git commit -m "feat: add AI tools collector (Product Hunt + RSS)"
```

---

### Task 6: Leaderboard collector

**Files:**
- Create: `collectors/leaderboard.py`
- Create: `tests/test_leaderboard.py`

- [ ] **Step 1: Write the test**

```python
import json
import os
from datetime import date
from unittest.mock import patch, MagicMock
import pytest
from collectors.leaderboard import LeaderboardCollector


MOCK_OPEN_LLM_DATA = [
    {
        "model": "meta-llama/Meta-Llama-4-8B",
        "IFEval": 42.5,
        "BBH": 55.1,
        "MATH Lvl 5": 20.3,
        "GPQA": 35.2,
        "MUSR": 42.1,
        "MMLU-PRO": 38.9,
    },
    {
        "model": "google/gemma-3-27B",
        "IFEval": 40.0,
        "BBH": 50.0,
        "MATH Lvl 5": 18.0,
        "GPQA": 30.0,
        "MUSR": 40.0,
        "MMLU-PRO": 35.0,
    },
]


def test_leaderboard_parses_data():
    collector = LeaderboardCollector()
    items = collector._parse_leaderboard(MOCK_OPEN_LLM_DATA, "open_llm")
    assert len(items) == 2
    assert items[0]["name"] == "Meta-Llama-4-8B"
    assert items[0]["rank"] == 1
    assert items[0]["benchmark"] == "open_llm"
    assert isinstance(items[0]["score"], float)


def test_leaderboard_empty():
    collector = LeaderboardCollector()
    assert collector._parse_leaderboard([], "open_llm") == []


def test_leaderboard_diff(tmp_path, monkeypatch):
    """Test that diff against stored history marks changes correctly."""
    history_file = str(tmp_path / "history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    # Write old history
    old_history = {
        "open_llm": {
            "updated": "2026-05-19T00:00:00",
            "models": {"meta-llama/Meta-Llama-4-8B": 2, "google/gemma-3-27B": 1},
        }
    }
    os.makedirs(tmp_path / "data", exist_ok=True)
    with open(history_file, "w") as f:
        json.dump(old_history, f)

    collector = LeaderboardCollector()
    items = collector._diff_with_history(MOCK_OPEN_LLM_DATA, "open_llm")

    # gemma-3-27B was rank 1, now rank 2 -> down
    gemma = next(i for i in items if "gemma" in i["name"])
    assert gemma["change"] == "down"

    # Meta-Llama-4 was rank 2, now rank 1 -> up
    llama = next(i for i in items if "Llama" in i["name"])
    assert llama["change"] == "up"


def test_leaderboard_no_history(tmp_path, monkeypatch):
    """No prior history -> all models marked as 'new'"""
    history_file = str(tmp_path / "no_history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    collector = LeaderboardCollector()
    items = collector._diff_with_history(MOCK_OPEN_LLM_DATA, "open_llm")
    assert all(i["change"] == "new" for i in items)


@patch("collectors.leaderboard.requests.get")
def test_leaderboard_success(mock_get, tmp_path, monkeypatch):
    history_file = str(tmp_path / "history.json")
    monkeypatch.setattr("collectors.leaderboard.config.LEADERBOARD_HISTORY_FILE", history_file)

    mock_resp = MagicMock()
    mock_resp.json.return_value = MOCK_OPEN_LLM_DATA
    mock_resp.raise_status = MagicMock()
    mock_get.return_value = mock_resp

    collector = LeaderboardCollector()
    result = collector.run(date=date(2026, 5, 20))

    assert result.source == "leaderboard"
    assert len(result.items) >= 1
    assert result.errors == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_leaderboard.py -v
```
Expected: FAIL

- [ ] **Step 3: Write collectors/leaderboard.py**

```python
import json
import logging
import os
from datetime import date, datetime, timezone

import requests

import config
from collectors.base import BaseCollector, CollectorResult

logger = logging.getLogger(__name__)


class LeaderboardCollector(BaseCollector):
    def _fetch_leaderboard_data(self) -> list[dict]:
        """Fetch Open LLM Leaderboard parquet data."""
        resp = requests.get(config.OPEN_LLM_LEADERBOARD_URL, timeout=config.COLLECTOR_TIMEOUT)
        resp.raise_for_status()
        return resp.json()

    def _parse_leaderboard(self, data: list, benchmark: str) -> list[dict]:
        items = []
        for rank, model in enumerate(data, start=1):
            scores = {k: v for k, v in model.items() if isinstance(v, (int, float)) and k != "rank"}
            avg_score = sum(scores.values()) / len(scores) if scores else 0
            items.append({
                "name": model.get("model", "").split("/")[-1],
                "full_name": model.get("model", ""),
                "rank": rank,
                "score": round(avg_score, 2),
                "details": scores,
                "benchmark": benchmark,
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

    def _diff_with_history(self, data: list, benchmark: str) -> list[dict]:
        """Compare current rankings with stored history to detect changes."""
        items = self._parse_leaderboard(data, benchmark)
        history = self._load_history()
        prev = history.get(benchmark, {}).get("models", {})

        # Build current model->rank map
        current_map = {}
        for item in items:
            full_name = item["full_name"]
            current_map[full_name] = item["rank"]

        for item in items:
            full_name = item["full_name"]
            if full_name not in prev:
                item["change"] = "new"
            else:
                prev_rank = prev[full_name]
                if item["rank"] < prev_rank:
                    item["change"] = "up"
                elif item["rank"] > prev_rank:
                    item["change"] = "down"
                else:
                    item["change"] = "-"

        # Update history
        history[benchmark] = {
            "updated": datetime.now(timezone.utc).isoformat(),
            "models": current_map,
        }
        self._save_history(history)

        # Only return items with changes or top 15
        changed = [i for i in items if i["change"] != "-"]
        unchanged_top = [i for i in items if i["change"] == "-"][:5]
        return (changed + unchanged_top)[:20]

    def collect(self, date: date | None = None) -> CollectorResult:
        items = []
        errors = []

        try:
            data = self._fetch_leaderboard_data()
            items = self._diff_with_history(data, "open_llm")
            logger.info("Leaderboard: %d items", len(items))
        except Exception as e:
            errors.append(f"Leaderboard error: {e}")
            logger.warning("Leaderboard fetch failed: %s", e)

        return CollectorResult(source="leaderboard", items=items, errors=errors)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_leaderboard.py -v
```
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add collectors/leaderboard.py tests/test_leaderboard.py
git commit -m "feat: add leaderboard collector with change tracking"
```

---

### Task 7: Aggregator

**Files:**
- Create: `pipeline/aggregator.py`
- Create: `tests/test_aggregator.py`

- [ ] **Step 1: Write the test**

```python
import json
import os
from datetime import date, datetime
from pipeline.aggregator import Aggregator
from collectors.base import CollectorResult


def test_aggregator_combines_sources():
    agg = Aggregator()
    results = {
        "github_trending": CollectorResult(source="gt", items=[{"name": "repo1"}], errors=[]),
        "model_updates": CollectorResult(source="mu", items=[{"name": "model1"}], errors=["RSS failed"]),
    }
    combined = agg.combine(results, date(2026, 5, 20))
    assert combined["date"] == "2026-05-20"
    assert len(combined["sources"]["github_trending"]) == 1
    assert len(combined["sources"]["model_updates"]) == 1
    assert "generated_at" in combined


def test_aggregator_handles_empty():
    agg = Aggregator()
    combined = agg.combine({}, date(2026, 5, 20))
    assert combined["sources"] == {}


def test_aggregator_save_and_load(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.aggregator.config.DATA_DIR", str(tmp_path))
    agg = Aggregator()
    data = {
        "date": "2026-05-20",
        "generated_at": "2026-05-20T08:00:00",
        "sources": {"github_trending": [{"name": "test"}]},
    }
    path = agg.save_raw(data, date(2026, 5, 20))
    assert os.path.exists(path)

    loaded = agg.load_raw(date(2026, 5, 20))
    assert loaded == data
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_aggregator.py -v
```
Expected: FAIL

- [ ] **Step 3: Write pipeline/aggregator.py**

```python
import json
import logging
import os
from datetime import date, datetime

import config

logger = logging.getLogger(__name__)


class Aggregator:
    def combine(self, collector_results: dict, target_date: date) -> dict:
        sources = {}
        for key, result in collector_results.items():
            sources[key] = result.items if result else []

        return {
            "date": target_date.isoformat(),
            "generated_at": datetime.now(config.TZ).isoformat(),
            "sources": sources,
        }

    def save_raw(self, data: dict, target_date: date) -> str:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        filename = f"raw-{target_date.isoformat()}.json"
        path = os.path.join(config.DATA_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("Raw data saved to %s", path)
        return path

    def load_raw(self, target_date: date) -> dict:
        filename = f"raw-{target_date.isoformat()}.json"
        path = os.path.join(config.DATA_DIR, filename)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_aggregator.py -v
```
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add pipeline/aggregator.py tests/test_aggregator.py
git commit -m "feat: add aggregator to combine collector outputs"
```

---

### Task 8: AI filter pipeline

**Files:**
- Create: `pipeline/ai_filter.py`
- Create: `tests/test_ai_filter.py`

- [ ] **Step 1: Write the test**

```python
import json
from datetime import date
from unittest.mock import patch, MagicMock
import pytest
from pipeline.ai_filter import AIFilter


SAMPLE_INPUT = {
    "date": "2026-05-20",
    "generated_at": "2026-05-20T08:00:00",
    "sources": {
        "github_trending": [
            {"name": "cool-ai", "url": "https://gh.com/cool", "stars": 500, "description": "Amazing AI tool"}
        ],
        "model_updates": [
            {"name": "GPT-5.1", "provider": "OpenAI", "url": "https://openai.com/gpt5", "description": "New model"}
        ],
        "ai_tools": [],
        "leaderboard": [],
    },
}


def test_ai_filter_builds_prompt():
    ai_filter = AIFilter()
    prompt = ai_filter._build_prompt(SAMPLE_INPUT)
    assert "2026-05-20" in prompt
    assert "github_trending" in prompt
    assert "cool-ai" in prompt
    assert "GPT-5.1" in prompt
    assert "中文" in prompt or "Chinese" in prompt


@patch("pipeline.ai_filter.Anthropic")
def test_ai_filter_success(mock_anthropic):
    mock_client = MagicMock()
    mock_anthropic.return_value = mock_client

    filtered_output = {
        "date": "2026-05-20",
        "generated_at": "2026-05-20T08:00:00",
        "sources": {
            "github_trending": [
                {"name": "cool-ai", "url": "https://gh.com/cool", "stars": 500,
                 "description": "Amazing AI tool", "title_cn": "cool-ai: 强大的AI工具",
                 "summary_cn": "一个功能强大的AI工具", "importance": 1}
            ],
            "model_updates": [],
            "ai_tools": [],
            "leaderboard": [],
        },
    }

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=json.dumps(filtered_output, ensure_ascii=False))]
    mock_client.messages.create.return_value = MagicMock(content=[mock_message.content[0]])

    ai_filter = AIFilter()
    result = ai_filter.filter(SAMPLE_INPUT)

    assert result is not None
    assert "sources" in result


@patch("pipeline.ai_filter.Anthropic")
def test_ai_filter_api_error_returns_none(mock_anthropic):
    mock_anthropic.side_effect = Exception("API key invalid")

    ai_filter = AIFilter()
    result = ai_filter.filter(SAMPLE_INPUT)
    assert result is None


def test_ai_filter_no_api_key():
    import pipeline.ai_filter as mod
    with patch.object(mod.config, "ANTHROPIC_API_KEY", ""):
        ai_filter = AIFilter()
        result = ai_filter.filter(SAMPLE_INPUT)
        assert result is None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_ai_filter.py -v
```
Expected: FAIL

- [ ] **Step 3: Write pipeline/ai_filter.py**

```python
import json
import logging

from anthropic import Anthropic

import config

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an AI news editor. Your job is to curate a daily Chinese AI news digest.

Given raw data from multiple sources, you must:
1. Filter out low-quality, irrelevant, or duplicate entries
2. Select {min_items}-{max_items} most important items per category
3. For each item, write:
   - title_cn: A concise Chinese title (15 chars max)
   - summary_cn: One-sentence Chinese summary with key data (80 chars max)
4. Sort items within each category by importance (1 = most important)
5. Keep the original fields, add the new ones

Return ONLY valid JSON with this exact structure:
{{
  "date": "original date",
  "generated_at": "original timestamp",
  "sources": {{
    "github_trending": [...],
    "model_updates": [...],
    "ai_tools": [...],
    "leaderboard": [...]
  }}
}}
"""


class AIFilter:
    def __init__(self):
        self.client = None
        if config.ANTHROPIC_API_KEY:
            self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

    def _build_prompt(self, data: dict) -> str:
        prompt = SYSTEM_PROMPT.format(
            min_items=config.AI_FILTER_MIN_ITEMS_PER_CATEGORY,
            max_items=config.AI_FILTER_MAX_ITEMS_PER_CATEGORY,
        )
        prompt += f"\n\nRaw data:\n{json.dumps(data, ensure_ascii=False, indent=2)}"
        return prompt

    def filter(self, data: dict) -> dict | None:
        if not self.client:
            logger.warning("ANTHROPIC_API_KEY not set, skipping AI filter")
            return None

        try:
            prompt = self._build_prompt(data)
            message = self.client.messages.create(
                model=config.AI_FILTER_MODEL,
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}],
            )
            text = message.content[0].text
            # Extract JSON from response (may be wrapped in markdown code block)
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            return json.loads(text.strip())
        except Exception as e:
            logger.warning("AI filter failed: %s", e)
            return None
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_ai_filter.py -v
```
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add pipeline/ai_filter.py tests/test_ai_filter.py
git commit -m "feat: add AI filter pipeline with fallback"
```

---

### Task 9: HTML template and renderer

**Files:**
- Create: `render/template.html`
- Create: `render/renderer.py`
- Create: `tests/test_renderer.py`

- [ ] **Step 1: Write the test**

```python
import os
from datetime import date
from render.renderer import Renderer


SAMPLE_DATA = {
    "date": "2026-05-20",
    "generated_at": "2026-05-20T08:00:00+08:00",
    "sources": {
        "github_trending": [
            {"name": "cool-ai", "url": "https://gh.com/cool", "stars": 500,
             "description": "Amazing AI tool", "title_cn": "cool-ai: 强大的AI工具",
             "summary_cn": "一个功能强大的AI工具"}
        ],
        "model_updates": [
            {"name": "GPT-5.1发布", "url": "https://openai.com", "description": "New model",
             "title_cn": "OpenAI发布GPT-5.1", "summary_cn": "新一代旗舰模型，MMLU达到92.3%"}
        ],
        "ai_tools": [],
        "leaderboard": [
            {"name": "Meta-Llama-4", "rank": 1, "change": "up", "score": 85.5,
             "benchmark": "open_llm", "title_cn": "Llama-4升至榜首", "summary_cn": "超越Gemma-3排名第一"}
        ],
    },
}


def test_renderer_creates_html_file(tmp_path):
    renderer = Renderer()
    path = renderer.render(SAMPLE_DATA, output_dir=str(tmp_path))

    assert os.path.exists(path)
    assert path.endswith("ai-daily-report-2026-05-20.html")

    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    assert "<!DOCTYPE html>" in html
    assert "2026-05-20" in html
    assert "cool-ai" in html
    assert "GPT-5.1" in html
    assert "Llama-4" in html


def test_renderer_handles_empty_sections():
    renderer = Renderer()
    data = {
        "date": "2026-05-20",
        "generated_at": "2026-05-20T08:00:00",
        "sources": {"github_trending": [], "model_updates": [], "ai_tools": [], "leaderboard": []},
    }
    path = renderer.render(data)
    assert os.path.exists(path)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    assert "暂无数据" in html


def test_renderer_degrade_mode():
    """When AI filter failed, show a notice."""
    renderer = Renderer()
    data = {
        "date": "2026-05-20",
        "generated_at": "2026-05-20T08:00:00",
        "sources": {"github_trending": [], "model_updates": [], "ai_tools": [], "leaderboard": []},
        "_ai_filtered": False,
    }
    path = renderer.render(data)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    assert "AI 精选步骤未执行" in html or "未过滤" in html
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_renderer.py -v
```
Expected: FAIL

- [ ] **Step 3: Write render/template.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 日报 - {{ date }}</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    background: #f5f7fa;
    color: #333;
    line-height: 1.6;
    padding: 20px;
    max-width: 900px;
    margin: 0 auto;
  }
  .header {
    text-align: center;
    padding: 40px 0 30px;
  }
  .header h1 {
    font-size: 2em;
    color: #1a1a2e;
    margin-bottom: 8px;
  }
  .header .date { color: #888; font-size: 0.95em; }
  .section {
    background: #fff;
    border-radius: 12px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }
  .section h2 {
    font-size: 1.25em;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .section.github h2 { color: #24292e; }
  .section.models h2 { color: #e36209; }
  .section.tools h2 { color: #6f42c1; }
  .section.leaderboard h2 { color: #22863a; }
  .card {
    padding: 14px 0;
    border-bottom: 1px solid #f0f0f0;
  }
  .card:last-child { border-bottom: none; }
  .card .title {
    font-weight: 600;
    font-size: 1.05em;
    margin-bottom: 4px;
  }
  .card .title a {
    color: #1a0dab;
    text-decoration: none;
  }
  .card .title a:hover { text-decoration: underline; }
  .card .summary { color: #555; font-size: 0.95em; margin-bottom: 4px; }
  .card .meta { font-size: 0.85em; color: #999; }
  .card .meta span { margin-right: 12px; }
  .badge {
    display: inline-block;
    padding: 1px 8px;
    border-radius: 10px;
    font-size: 0.8em;
    font-weight: 600;
  }
  .badge.up { background: #dcffe4; color: #22863a; }
  .badge.down { background: #ffeef0; color: #cb2431; }
  .badge.new { background: #dbedff; color: #0366d6; }
  .empty { color: #aaa; font-style: italic; padding: 10px 0; }
  .notice {
    background: #fff3cd;
    border: 1px solid #ffc107;
    border-radius: 8px;
    padding: 12px 20px;
    margin-bottom: 20px;
    font-size: 0.9em;
    color: #856404;
  }
  .footer {
    text-align: center;
    color: #aaa;
    font-size: 0.85em;
    padding: 30px 0;
  }
</style>
</head>
<body>

<div class="header">
  <h1>🤖 AI 日报</h1>
  <div class="date">{{ date }}</div>
</div>

{% if not _ai_filtered %}
<div class="notice">⚠️ 本期日报未经过 AI 精选步骤（AI 调用失败或未配置），数据可能包含较多噪音。</div>
{% endif %}

<div class="section models">
  <h2>🔥 模型动态</h2>
  {% for item in sources.model_updates %}
  <div class="card">
    <div class="title">
      <a href="{{ item.url }}" target="_blank">{{ item.get('title_cn', item.name) }}</a>
    </div>
    <div class="summary">{{ item.get('summary_cn', item.description) }}</div>
    <div class="meta">
      <span>{{ item.provider }}</span>
      {% if item.downloads %}<span>📥 {{ item.downloads }}</span>{% endif %}
      {% if item.likes %}<span>❤️ {{ item.likes }}</span>{% endif %}
    </div>
  </div>
  {% else %}
  <div class="empty">暂无模型动态</div>
  {% endfor %}
</div>

<div class="section tools">
  <h2>🛠️ AI 工具 / 产品</h2>
  {% for item in sources.ai_tools %}
  <div class="card">
    <div class="title">
      <a href="{{ item.url }}" target="_blank">{{ item.get('title_cn', item.name) }}</a>
    </div>
    <div class="summary">{{ item.get('summary_cn', item.description) }}</div>
    <div class="meta">
      <span>{{ item.source }}</span>
      {% if item.stars %}<span>▲ {{ item.stars }}</span>{% endif %}
    </div>
  </div>
  {% else %}
  <div class="empty">暂无工具动态</div>
  {% endfor %}
</div>

<div class="section github">
  <h2>📈 GitHub 趋势</h2>
  {% for item in sources.github_trending %}
  <div class="card">
    <div class="title">
      <a href="{{ item.url }}" target="_blank">{{ item.get('title_cn', item.name) }}</a>
    </div>
    <div class="summary">{{ item.get('summary_cn', item.description) }}</div>
    <div class="meta">
      <span>⭐ {{ item.stars }}</span>
      <span>{{ item.language }}</span>
    </div>
  </div>
  {% else %}
  <div class="empty">暂无 GitHub 趋势项目</div>
  {% endfor %}
</div>

<div class="section leaderboard">
  <h2>🏆 排行榜变化</h2>
  {% for item in sources.leaderboard %}
  <div class="card">
    <div class="title">
      <a href="{{ item.url or '#' }}" target="_blank">{{ item.get('title_cn', item.name) }}</a>
      {% if item.change == 'up' %}<span class="badge up">↑{{ item.rank }}</span>
      {% elif item.change == 'down' %}<span class="badge down">↓{{ item.rank }}</span>
      {% elif item.change == 'new' %}<span class="badge new">NEW</span>
      {% endif %}
    </div>
    <div class="summary">{{ item.get('summary_cn', '') }}</div>
    <div class="meta">
      <span>排名 #{{ item.rank }}</span>
      <span>分数 {{ item.score }}</span>
      <span>{{ item.benchmark }}</span>
    </div>
  </div>
  {% else %}
  <div class="empty">暂无排行榜数据</div>
  {% endfor %}
</div>

<div class="footer">
  <p>生成时间: {{ generated_at }}</p>
  <p>数据来源: GitHub, Hugging Face, Product Hunt, RSS Feeds, Open LLM Leaderboard</p>
</div>

</body>
</html>
```

- [ ] **Step 4: Write render/renderer.py**

```python
import logging
import os
from datetime import date

from jinja2 import Environment, FileSystemLoader, select_autoescape

import config

logger = logging.getLogger(__name__)

_TEMPLATE_DIR = os.path.dirname(os.path.abspath(__file__))


class Renderer:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(_TEMPLATE_DIR),
            autoescape=select_autoescape(["html"]),
        )

    def render(self, data: dict, target_date: date | None = None, output_dir: str | None = None) -> str:
        if target_date is None:
            target_date = date.fromisoformat(data["date"])

        output_dir = output_dir or config.OUTPUT_DIR
        os.makedirs(output_dir, exist_ok=True)

        template = self.env.get_template("template.html")

        # Ensure _ai_filtered flag
        data.setdefault("_ai_filtered", True)

        html = template.render(**data)

        filename = config.REPORT_FILENAME_TEMPLATE.format(date=target_date.isoformat())
        path = os.path.join(output_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)

        logger.info("Report rendered to %s", path)
        return path
```

- [ ] **Step 5: Run test to verify it passes**

```bash
python -m pytest tests/test_renderer.py -v
```
Expected: PASS (3 tests)

- [ ] **Step 6: Commit**

```bash
git add render/template.html render/renderer.py tests/test_renderer.py
git commit -m "feat: add HTML template and Jinja2 renderer"
```

---

### Task 10: Main entry script (generate_report.py)

**Files:**
- Create: `generate_report.py`

- [ ] **Step 1: Write generate_report.py**

```python
#!/usr/bin/env python3
"""AI Daily Report Generator.

Usage:
    python generate_report.py              # Generate for today
    python generate_report.py --date 2026-05-19  # Generate for specific date
"""

import argparse
import logging
import sys
from datetime import date, datetime, timedelta

import config
from collectors.github_trending import GitHubTrendingCollector
from collectors.model_updates import ModelUpdatesCollector
from collectors.ai_tools import AIToolsCollector
from collectors.leaderboard import LeaderboardCollector
from pipeline.aggregator import Aggregator
from pipeline.ai_filter import AIFilter
from render.renderer import Renderer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("generate_report")


def parse_args():
    parser = argparse.ArgumentParser(description="Generate AI daily report")
    parser.add_argument("--date", type=str, default=None,
                        help="Target date in YYYY-MM-DD format (default: today)")
    return parser.parse_args()


def run_collectors(target_date: date) -> dict:
    """Run all collectors, each isolated from others' failures."""
    collectors = {
        "github_trending": GitHubTrendingCollector(),
        "model_updates": ModelUpdatesCollector(),
        "ai_tools": AIToolsCollector(),
        "leaderboard": LeaderboardCollector(),
    }

    results = {}
    for key, collector in collectors.items():
        logger.info("Running %s...", key)
        results[key] = collector.run(date=target_date)
        if results[key].errors:
            logger.warning("%s completed with %d errors", key, len(results[key].errors))
        else:
            logger.info("%s completed: %d items", key, len(results[key].items))
    return results


def main():
    args = parse_args()
    target_date = date.fromisoformat(args.date) if args.date else date.today()
    logger.info("Generating AI daily report for %s", target_date.isoformat())

    # 1. Collect
    logger.info("=== Phase 1: Data Collection ===")
    results = run_collectors(target_date)

    # 2. Aggregate
    logger.info("=== Phase 2: Aggregation ===")
    aggregator = Aggregator()
    raw_data = aggregator.combine(results, target_date)
    aggregator.save_raw(raw_data, target_date)

    # 3. AI Filter
    logger.info("=== Phase 3: AI Filter ===")
    ai_filter = AIFilter()
    filtered = ai_filter.filter(raw_data)
    if filtered:
        report_data = filtered
    else:
        logger.warning("AI filter unavailable, using raw data")
        raw_data["_ai_filtered"] = False
        report_data = raw_data

    # 4. Render
    logger.info("=== Phase 4: Render ===")
    renderer = Renderer()
    path = renderer.render(report_data, target_date)

    logger.info("=== Done ===")
    logger.info("Report: %s", path)
    print(f"\n✅ AI 日报已生成: {path}")

    total_items = sum(len(v) for v in report_data.get("sources", {}).values())
    print(f"   共覆盖 {total_items} 条信息\n")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke test with --help**

```bash
python generate_report.py --help
```
Expected: prints usage information

- [ ] **Step 3: Commit**

```bash
git add generate_report.py
git commit -m "feat: add main entry script generate_report.py"
```

---

### Task 11: Integration smoke test

**Files:**
- Create: `tests/test_integration.py`

- [ ] **Step 1: Write integration test (mock all API calls)**

```python
"""End-to-end smoke test with mocked external APIs."""
import json
import os
from datetime import date
from unittest.mock import patch, MagicMock
import pytest

# Mock all external API dependencies
@pytest.fixture
def mock_env(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")


MOCK_GITHUB = {
    "items": [
        {"full_name": "test/cool-ai", "html_url": "https://gh.com/cool-ai",
         "description": "Cool AI tool", "stargazers_count": 500,
         "language": "Python", "created_at": "2026-05-19T10:00:00Z", "topics": ["ai"]},
    ]
}

MOCK_HF = [
    {"modelId": "test/gpt-test", "lastModified": "2026-05-19T12:00:00.000Z",
     "pipeline_tag": "text-generation", "downloads": 1000, "likes": 50},
]


def test_full_pipeline(tmp_path, monkeypatch, mock_env):
    """Run the full pipeline with all external calls mocked."""
    monkeypatch.setattr("config.DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr("config.OUTPUT_DIR", str(tmp_path / "output"))
    monkeypatch.setattr("config.ANTHROPIC_API_KEY", "")

    # Mock all HTTP calls
    with patch("requests.get") as mock_get, \
         patch("requests.post") as mock_post, \
         patch("feedparser.parse") as mock_feed:

        # GitHub API response
        def get_side_effect(url, *args, **kwargs):
            resp = MagicMock()
            if "api.github.com" in url:
                resp.json.return_value = MOCK_GITHUB
            elif "huggingface.co/api/models" in url:
                resp.json.return_value = MOCK_HF
            elif "huggingface.co/api/datasets" in url:
                resp.json.return_value = []  # leaderboard
            else:
                resp.json.return_value = []
            resp.raise_status = MagicMock()
            return resp

        mock_get.side_effect = get_side_effect

        # Product Hunt response
        mock_ph_resp = MagicMock()
        mock_ph_resp.json.return_value = {"data": {"posts": {"edges": []}}}
        mock_ph_resp.raise_status = MagicMock()
        mock_post.return_value = mock_ph_resp

        # RSS response
        mock_feed = MagicMock()
        mock_feed.entries = []
        mock_feed.bozo = 0
        mock_feed.return_value = mock_feed

        from generate_report import run_collectors
        from pipeline.aggregator import Aggregator
        from render.renderer import Renderer

        target_date = date(2026, 5, 20)

        # Phase 1: Collect
        results = run_collectors(target_date)
        assert "github_trending" in results
        assert results["github_trending"].items[0]["name"] == "cool-ai"

        # Phase 2: Aggregate
        aggregator = Aggregator()
        raw = aggregator.combine(results, target_date)
        assert raw["sources"]["github_trending"][0]["stars"] == 500

        # Phase 3: Skip (no API key) -> raw data
        raw["_ai_filtered"] = False

        # Phase 4: Render
        renderer = Renderer()
        path = renderer.render(raw, target_date, output_dir=str(tmp_path / "output"))
        assert os.path.exists(path)

        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        assert "cool-ai" in html
```

- [ ] **Step 2: Run integration test**

```bash
python -m pytest tests/test_integration.py -v -s
```
Expected: PASS

- [ ] **Step 3: Run all tests**

```bash
python -m pytest tests/ -v
```
Expected: ALL tests pass

- [ ] **Step 4: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration smoke test for full pipeline"
```

---

### Task 12: Add .env.example and README

**Files:**
- Create: `.env.example`
- Create: `.gitignore`

- [ ] **Step 1: Write .env.example**

```text
# Required: Anthropic API key for AI filtering
ANTHROPIC_API_KEY=sk-ant-...

# Optional: GitHub token (higher rate limit)
GITHUB_TOKEN=ghp_...

# Optional: Product Hunt API token
PRODUCT_HUNT_TOKEN=...
```

- [ ] **Step 2: Write .gitignore**

```text
__pycache__/
*.pyc
.env
output/*.html
data/*.json
.idea/
```

- [ ] **Step 3: Commit**

```bash
git add .env.example .gitignore
git commit -m "chore: add .env.example and .gitignore"
```

## Plan Self-Review

**Coverage check against spec:**
- [x] Project structure (Task 1)
- [x] Collector base class (Task 2)
- [x] GitHub trending collector (Task 3)
- [x] Model updates collector (Task 4)
- [x] AI tools collector (Task 5)
- [x] Leaderboard collector (Task 6)
- [x] Aggregator (Task 7)
- [x] AI filter pipeline with fallback (Task 8)
- [x] HTML template + renderer (Task 9)
- [x] Main entry script (Task 10)
- [x] Integration test (Task 11)
- [x] Error handling: per-collector isolation, retry, AI fallback — covered in collector base + AI filter + main flow
- [x] Config: API keys, thresholds, RSS feeds — Task 1 config.py

**Placeholder check:** No TBD, TODO, or incomplete sections.

**Type consistency:**
- CollectorResult: same fields used across all collectors (source, items, errors)
- Aggregator.combine accepts `dict[str, CollectorResult]`, returns `dict` with same schema used by AIFilter and Renderer
- AIFilter.filter accepts `dict` with `sources` key, returns same shape or None
- Renderer.render accepts `dict` with `sources`, `date`, `generated_at` keys — consistent throughout
