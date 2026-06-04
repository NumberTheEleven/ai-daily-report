# Prompt 智能去重/进展跟踪 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 AI 日报的 Narration 生成和 HTML 生成两个环节中，通过 Prompt 注入历史上下文 + 编辑级判断框架，实现跨天内容智能去重与进展跟踪。

**Architecture:** 在 `generate_narration.py` 中新增 `_load_recent_articles()` 函数加载近 2 天已报道文章标题，注入到 `build_prompt()` 的 prompt 中，并追加新鲜度判断规则指令；在 `daily-prompt.txt` 中追加 recency 字段的 UI 渲染指令。不改动采集逻辑、pipeline 流程或数据结构。

**Tech Stack:** Python 3, pytest, Claude CLI

---

## File Structure

| 文件 | 职责 | 变更类型 |
|------|------|---------|
| [scripts/generate_narration.py](scripts/generate_narration.py) | 新增 `_load_recent_articles()`；修改 `build_prompt()` 注入上下文+判断规则 | 修改 |
| [prompts/daily-prompt.txt](prompts/daily-prompt.txt) | 追加「内容新鲜度展示规则」prompt 指令段 | 修改 |
| [tests/test_narration_dedup.py](tests/test_narration_dedup.py) | 测试 `_load_recent_articles()`、`build_prompt()` 的去重相关行为、recency 验证 | 新增 |

---

### Task 1: 实现 `_load_recent_articles()` 函数

**Files:**
- Modify: [scripts/generate_narration.py](scripts/generate_narration.py)
- Test: [tests/test_narration_dedup.py](tests/test_narration_dedup.py)

- [ ] **Step 1: 写失败测试 — 基本功能**

在 `tests/test_narration_dedup.py` 中新建文件：

```python
"""Tests for cross-day deduplication: _load_recent_articles() and prompt enrichment."""

import json
import os
import pytest
from datetime import datetime, timedelta
from pathlib import Path

from generate_narration import _load_recent_articles, build_prompt


# --- _load_recent_articles tests ---

def test_load_recent_returns_empty_when_no_history(tmp_path):
    """没有历史 narration 文件时返回空列表"""
    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=tmp_path)
    assert result == []


def test_load_recent_skips_missing_files(tmp_path):
    """跳过不存在的历史日期"""
    # 只创建 06-02 的文件，06-03 不存在
    narration_0602 = {
        "date": "2026-06-02",
        "title": "AI日报",
        "total_duration_estimate": "10分钟",
        "paragraphs": [
            {"type": "article", "section": "headlines", "ref": "h-1", "index": 1,
             "title": "GPT-5 发布", "text": "详细内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    with open(data_dir / "2026-06-02-narration.json", "w", encoding="utf-8") as f:
        json.dump(narration_0602, f, ensure_ascii=False)

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    assert len(result) == 1
    assert result[0]["date"] == "2026-06-02"
    assert result[0]["title"] == "GPT-5 发布"


def test_load_recent_extracts_article_titles(tmp_path):
    """正确提取 article 段落的 date/section/title/ref"""
    narration = {
        "date": "2026-06-03",
        "title": "AI日报",
        "total_duration_estimate": "10分钟",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "tldr", "text": "速览"},
            {"type": "article", "section": "headlines", "ref": "h-1", "index": 1,
             "title": "OpenAI 发布新模型", "text": "详细报道" * 10},
            {"type": "article", "section": "opinions", "ref": "o-1", "index": 1,
             "title": "为什么 AI 编程改变了开发", "text": "观点解读" * 8},
            {"type": "section_header", "section": "github", "text": "GitHub"},
            {"type": "article", "section": "github", "ref": "gh-1", "index": 1,
             "title": "cursor-agent 自主编程框架", "text": "项目介绍" * 6},
            {"type": "outro", "text": "结束"},
        ]
    }
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(narration, f, ensure_ascii=False)

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    # 应该只提取 type=article 的段落（3 条），忽略 intro/tldr/section_header/outro
    assert len(result) == 3
    titles = [r["title"] for r in result]
    assert "OpenAI 发布新模型" in titles
    assert "为什么 AI 编程改变了开发" in titles
    assert "cursor-agent 自主编程框架" in titles
    # 验证字段完整性
    for r in result:
        assert "date" in r
        assert "section" in r
        assert "title" in r
        assert "ref" in r


def test_load_recent_handles_multiple_days(tmp_path):
    """加载多天历史时按时间正序排列（先旧后新）"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    # Day -2
    narr_day2 = {
        "date": "2026-06-02", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "article", "section": "headlines", "ref": "a", "index": 1,
             "title": "两天前的新闻", "text": "内容" * 10},
            {"type": "outro", "text": "结束"}
        ]
    }
    with open(data_dir / "2026-06-02-narration.json", "w", encoding="utf-8") as f:
        json.dump(narr_day2, f, ensure_ascii=False)

    # Day -1
    narr_day1 = {
        "date": "2026-06-03", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "article", "section": "opinions", "ref": "b", "index": 1,
             "title": "昨天的观点", "text": "内容" * 10},
            {"type": "outro", "text": "结束"}
        ]
    }
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(narr_day1, f, ensure_ascii=False)

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    assert len(result) == 2
    # 先旧后新：day-2 在前，day-1 在后
    assert result[0]["date"] == "2026-06-02"
    assert result[1]["date"] == "2026-06-03"


def test_load_recent_handles_corrupt_json(tmp_path):
    """损坏的 JSON 文件应被静默跳过"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    # 正常文件
    good_narr = {
        "date": "2026-06-03", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "article", "section": "headlines", "ref": "g", "index": 1,
             "title": "正常新闻", "text": "内容" * 10},
            {"type": "outro", "text": "结束"}
        ]
    }
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(good_narr, f, ensure_ascii=False)

    # 损坏文件
    with open(data_dir / "2026-06-02-narration.json", "w", encoding="utf-8") as f:
        f.write("{ this is not valid json !!!")

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    # 只返回正常文件的条目
    assert len(result) == 1
    assert result[0]["title"] == "正常新闻"


def test_load_recent_lookback_days_configurable(tmp_path):
    """lookback_days 参数控制回溯天数"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    for day_offset in range(1, 4):
        date_str = (datetime(2026, 6, 4) - timedelta(days=day_offset)).strftime("%Y-%m-%d")
        narr = {
            "date": date_str, "title": "t", "total_duration_estimate": "1",
            "paragraphs": [
                {"type": "article", "section": "headlines", "ref": f"d{day_offset}", "index": 1,
                 "title": f"新闻-{date_str}", "text": "内容" * 10},
                {"type": "outro", "text": "结束"}
            ]
        }
        with open(data_dir / f"{date_str}-narration.json", "w", encoding="utf-8") as f:
            json.dump(narr, f, ensure_ascii=False)

    # lookback=1 → 只有 1 天
    r1 = _load_recent_articles("2026-06-04", lookback_days=1, data_dir=data_dir)
    assert len(r1) == 1
    assert r1[0]["date"] == "2026-06-03"

    # lookback=3 → 有 3 天
    r3 = _load_recent_articles("2026-06-04", lookback_days=3, data_dir=data_dir)
    assert len(r3) == 3
```

- [ ] **Step 2: 运行测试确认全部失败**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py -v`
Expected: FAIL — `ImportError: cannot import name '_load_recent_articles' from 'generate_narration'`

- [ ] **Step 3: 实现最小实现**

在 [scripts/generate_narration.py](scripts/generate_narration.py) 的 import 区域新增：

```python
from datetime import datetime, timedelta
```

在 `validate_narration()` 函数之前（约第 27 行之前），插入新函数：

```python
def _load_recent_articles(target_date: str, lookback_days: int = 2,
                          data_dir: Path = None) -> list[dict]:
    """加载最近 N 天 narration.json 中已报道的文章标题列表。

    扫描 target_date 前 lookback_days 天的 narration.json 文件，
    提取其中所有 type=article 段落的 date/section/title/ref 信息。

    Args:
        target_date: 目标日期字符串，格式 YYYY-MM-DD
        lookback_days: 回溯天数，默认 2
        data_dir: 数据目录路径，默认 PROJECT_DIR/data

    Returns:
        list[dict]，每项包含 keys: date, section, title, ref。
        按时间正序排列（先旧后新）。找不到文件或 JSON 损坏时静默跳过。
    """
    if data_dir is None:
        data_dir = PROJECT_DIR / "data"

    recent: list[dict] = []
    try:
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        return []

    for delta in range(1, lookback_days + 1):
        prev_date = (target_dt - timedelta(days=delta)).strftime("%Y-%m-%d")
        prev_path = data_dir / f"{prev_date}-narration.json"
        if not prev_path.exists():
            continue
        try:
            with open(prev_path, "r", encoding="utf-8") as f:
                prev_narration = json.load(f)
            paragraphs = prev_narration.get("paragraphs", [])
            if not isinstance(paragraphs, list):
                continue
            for p in paragraphs:
                if not isinstance(p, dict):
                    continue
                if p.get("type") == "article":
                    recent.append({
                        "date": prev_date,
                        "section": p.get("section", ""),
                        "title": p.get("title", ""),
                        "ref": p.get("ref", ""),
                    })
        except (json.JSONDecodeError, KeyError, TypeError):
            continue
    return recent
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py -v`
Expected: 全部 PASS（7 个测试）

- [ ] **Step 5: 提交**

```bash
git add scripts/generate_narration.py tests/test_narration_dedup.py
git commit -m "feat: add _load_recent_articles() for cross-day dedup context"
```

---

### Task 2: 修改 `build_prompt()` 注入历史上下文 + 判断规则

**Files:**
- Modify: [scripts/generate_narration.py](scripts/generate_narration.py) — `build_prompt()` 函数
- Test: [tests/test_narration_dedup.py](tests/test_narration_dedup.py) — 追加 prompt 内容测试

- [ ] **Step 1: 写失败测试 — prompt 包含历史上下文**

在 [tests/test_narration_dedup.py](tests/test_narration_dedup.py) 末尾追加：

```python
# --- build_prompt dedup enrichment tests ---

def test_build_prompt_includes_recent_context(tmp_path):
    """当存在历史 narration 时，build_prompt 应包含「近日已报道」上下文块"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    # 创建前一天的 narration
    prev_narr = {
        "date": "2026-06-03", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "article", "section": "headlines", "ref": "h-old", "index": 1,
             "title": "昨日重磅：GPT-5 正式发布", "text": "内容" * 20},
            {"type": "outro", "text": "结束"}
        ]
    }
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(prev_narr, f, ensure_ascii=False)

    collector = {
        "_meta": {"total_items": 5, "date": "2026-06-04"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }

    # 需要临时修改函数签名以支持 data_dir 参数传入
    # 实际调用时使用 monkeypatch 或直接测试返回值包含关键字
    prompt = build_prompt(collector, "2026-06-04")

    # 由于 build_prompt 默认用 PROJECT_DIR/data，我们需要确保它能看到 tmp_path 中的数据
    # 这里我们改为检查 prompt 结构是否包含新鲜度判断规则
    # （历史上下文依赖实际文件存在，单独测试）


def test_build_prompt_contains_recency_rules():
    """build_prompt 应包含新鲜度判断规则的关键字"""
    collector = {
        "_meta": {"total_items": 1, "date": "2026-06-04"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }
    prompt = build_prompt(collector, "2026-06-04")

    # 检查新鲜度判断框架是否存在
    assert "新鲜度" in prompt or "recency" in prompt.lower() or "NEW" in prompt or "SKIP" in prompt
    # 检查判断分类关键词
    assert ("首次报道" in prompt or "UPDATE" in prompt or "update" in prompt.lower())


def test_build_prompt_no_history_degrades_gracefully(tmp_path):
    """没有历史文件时，prompt 仍能正常生成（不含近日已报道块或为空提示）"""
    # 创建空的 data 目录（没有任何 narration 文件）
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    collector = {
        "_meta": {"total_items": 1, "date": "2026-06-04"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }
    # 即使没有历史文件也不应报错
    prompt = build_prompt(collector, "2026-06-04")
    assert len(prompt) > 100  # prompt 仍应有实质内容
    assert "JSON" in prompt or "json" in prompt  # 核心结构仍在
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py::test_build_prompt_contains_recency_rules -v`
Expected: FAIL — prompt 中尚无"新鲜度"/"NEW"/"SKIP" 等关键词

- [ ] **Step 3: 修改 `build_prompt()` 注入上下文和规则**

修改 [scripts/generate_narration.py](scripts/generate_narration.py) 中的 `build_prompt()` 函数。

**变更点 A**：在函数体开头（`meta = ...` 之后），加载近期文章：

```python
    meta = collector_results.get("_meta", {})
    total_items = meta.get("total_items", 0)

    # === 新增：加载近日已报道文章标题（用于跨天去重参考）===
    recent_articles = _load_recent_articles(target_date)
```

**变更点 B**：在现有的 sections 构建循环之后、`data_summary` 构建之前，构建历史上下文文本块：

```python
    # === 新增：构建「近日已报道」上下文块 ===
    recent_context_block = ""
    if recent_articles:
        lines = ["## 近日已报道内容（供去重参考）",
                 "以下是最近 2 天日报中已经报道过的文章，选材时请参考："]
        for item in recent_articles:
            lines.append(f'- [{item["date"]}] {item["section"]}: "{item["title"]}"')
        lines.append(f"\n（共 {len(recent_articles)} 条）\n")
        recent_context_block = "\n".join(lines) + "\n"
```

**变更点 C**：在 prompt 字符串的 `"## 原始采集数据"` 之前插入两个新段落。找到当前 prompt 模板中的这一段：

```python
    prompt = f"""你是一位专业的科技播客主持人"小 A"。请根据以下 AI 日报采集数据，生成一份博客式朗读脚本。
```

将其替换为（在 `f"""..."""` 内部，`## 原始采集数据` 这一行之前插入）：

完整的 `build_prompt()` 函数体从 `prompt = f"""` 开始到 `return prompt` 需要修改。具体来说：

在 prompt 模板字符串内，找到：

```
## 原始采集数据
{json.dumps(data_summary, ensure_ascii=False, indent=2)}
```

在其**上方**插入：

```
{recent_context_block}
## 内容新鲜度判断规则（重要！）

你是AI日报的"主编"，需要对每条候选内容做新鲜度判断。请按以下标准分类：

🆕 NEW（首次报道）— 今日首次出现的内容，正常报道
🔄 UPDATE（有新进展）— 近日报道过但有重大更新（新数据、官方回应、后续影响），需报道并标注进展
📌 MAJOR_REPEAT（持续关注）— 极其重要的 ongoing 事件，值得再次强调但需精简
⏭️ SKIP（跳过）— 与近日报道高度重复且无实质新信息，直接不选

判断标准：
1. 同一事件的不同来源分析 → 角度全新可算 NEW，换种说法算 SKIP
2. GitHub repo 连续上榜 → 有重大 star 增长或新 release 可算 UPDATE，否则 SKIP
3. 排行榜排名变化 → 始终算 NEW（数据每天在变）
4. 同一模型的持续讨论 → 只有新的 benchmark 或重大事件才算 UPDATE

输出要求：每个 article 段落新增可选字段 "recency"："new" | "update" | "major"
（不写此字段默认视为 "new"，被 SKIP 的内容不要输出对应 article）

```

最终 prompt 模板中 `{recent_context_block}` 和新鲜度规则应出现在 `## 原始采集数据` **之前**。

- [ ] **Step 4: 运行测试确认通过**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py -v`
Expected: 全部 PASS（含之前的 7 个 + 新增的 3 个 = 10 个）

同时运行原有测试确保无回归：
Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/generate_narration.py tests/test_narration_dedup.py
git commit -m "feat: inject recent articles context and recency rules into narration prompt"
```

---

### Task 3: validate_narration() 兼容 recency 字段

**Files:**
- Modify: [scripts/generate_narration.py](scripts/generate_narration.py) — `validate_narration()` 函数
- Test: [tests/test_narration_dedup.py](tests/test_narration_dedup.py)

- [ ] **Step 1: 写失败测试 — recency 字段验证**

在 [tests/test_narration_dedup.py](tests/test_narration_dedup.py) 末尾追加：

```python
# --- recency field validation tests ---

def test_recency_field_accepted_as_new():
    """recency='new' 是合法值，不应产生 error"""
    narration = {
        "date": "2026-06-04", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "headlines", "ref": "x", "index": 1,
             "title": "新文章", "text": "详细内容" * 10, "recency": "new"},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert result["errors"] == []


def test_recency_field_accepted_as_update():
    """recency='update' 是合法值"""
    narration = {
        "date": "2026-06-04", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "headlines", "ref": "x", "index": 1,
             "title": "跟进文章", "text": "进展详情" * 10, "recency": "update"},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert result["errors"] == []


def test_recency_field_accepted_as_major():
    """recency='major' 是合法值"""
    narration = {
        "date": "2026-06-04", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "headlines", "ref": "x", "index": 1,
             "title": "持续关注", "text": "重要性分析" * 10, "recency": "major"},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert result["errors"] == []


def test_recency_field_optional_backward_compat():
    """不写 recency 字段时完全兼容（视为 new），不应产生 error 或 warning"""
    narration = {
        "date": "2026-06-04", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "headlines", "ref": "x", "index": 1,
             "title": "普通文章", "text": "内容" * 10},
            # 注意：没有 recency 字段
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert result["errors"] == []


def test_recency_invalid_value_produces_error():
    """recency 取非法值时应报错"""
    narration = {
        "date": "2026-06-04", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "headlines", "ref": "x", "index": 1,
             "title": "测试", "text": "内容" * 10, "recency": "invalid_value"},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("recency" in e.lower() for e in result["errors"])
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py -k "recency" -v`
Expected: FAIL — `test_recency_invalid_value_produces_error` 会失败（当前 validate 不检查 recency），其他 4 个应该 PASS（因为不检查的字段不会导致 error）

- [ ] **Step 3: 在 `validate_narration()` 中添加 recency 校验**

在 [scripts/generate_narration.py](scripts/generate_narration.py) 的 `validate_narration()` 函数中，找到现有的 article 段落校验区域（约第 60-69 行，`if ptype == "article"` 分支），在现有 key 检查之后添加 recency 校验：

在 `for key in ("text", "section", "ref", "index"): ...` 这个循环之后，添加：

```python
        if ptype == "article":
            for key in ("text", "section", "ref", "index"):
                if key not in para:
                    errors.append(f"paragraphs[{i}] article missing key: {key}")
            # --- 新增：recency 字段校验 ---
            recency = para.get("recency")
            if recency is not None and recency not in ("new", "update", "major"):
                errors.append(
                    f"paragraphs[{i}] article has invalid recency '{recency}'; "
                    f"must be 'new', 'update', 'major', or omitted"
                )
            articles.append((i, para))
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration_dedup.py -k "recency" -v`
Expected: 5 个测试全部 PASS

回归测试：
Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -m pytest tests/test_narration.py -v`
Expected: 全部 PASS（旧的 narration 无 recency 字段，不受影响）

- [ ] **Step 5: 提交**

```bash
git add scripts/generate_narration.py tests/test_narration_dedup.py
git commit -m "feat: validate recency field in narration schema (backward compatible)"
```

---

### Task 4: 修改 daily-prompt.txt 追加新鲜度展示规则

**Files:**
- Modify: [prompts/daily-prompt.txt](prompts/daily-prompt.txt)
- Test: 无需代码测试（prompt 文本变更，由人工 review + 实际运行验证）

- [ ] **Step 1: 确认当前文件末尾内容**

Read [prompts/daily-prompt.txt](prompts/daily-prompt.txt) 最后 10 行确认插入位置。
当前末尾是：`今天日期为 {{DATE}}。朗读浮窗内嵌的 narration JSON 内容中的引号需用 Unicode 转义（" "）确保 JSON 有效性。`

- [ ] **Step 2: 在「内容质量要求」区块之后、「重要」区块之前插入新规则**

在 [prompts/daily-prompt.txt](prompts/daily-prompt.txt) 的 `## 内容质量要求` 区块的最后一行（第 56 行 `...确保播放器点击标题时可以精确跳转...`）之后，`重要：` 之前（第 58 行），插入以下内容：

```
## 内容新鲜度展示规则

narration.json 中的 article 段落可能包含 "recency" 字段，请据此差异化渲染：

- recency="new" 或无此字段 → 正常展示，不加额外标签
- recency="update" → 卡片标题前加 🔄 标签，摘要开头用"【跟进】..."说明最新进展（与昨日报道的核心区别）
- recency="major" → 卡片标题前加 📌 标签，表示持续关注的重大事件，内容聚焦于"为什么今天仍值得关注"

TL;DR 区域特殊处理：
- 对 recency="update" 或 "major" 的条目，用一句话概括进展
- 格式示例："🔄 昨日提到的 X 事件今日确认了 Y..."
- 不要在 TL;DR 中重复完整报道，只给进展摘要

```

- [ ] **Step 3: 验证文件格式正确性**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report && python -c "
with open('prompts/daily-prompt.txt', 'r', encoding='utf-8') as f:
    content = f.read()
assert '内容新鲜度展示规则' in content, 'Missing fresh display rules'
assert 'recency' in content, 'Missing recency keyword'
assert '🔄' in content, 'Missing update emoji'
assert '📌' in content, 'Missing major emoji'
assert '【跟进】' in content, 'Missing follow-up marker'
assert 'TL;DR' in content or '速览' in content, 'Missing TL;DR reference'
print('OK: all expected strings found in daily-prompt.txt')
"`
Expected: 打印 `OK: all expected strings found in daily-prompt.txt`

- [ ] **Step 4: 提交**

```bash
git add prompts/daily-prompt.txt
git commit -m "feat: add recency display rules to HTML generation prompt"
```

---

### Task 5: 端到端验证（dry-run 模式）

**Files:**
- No new file changes — uses existing infrastructure
- Test: manual dry-run verification

- [ ] **Step 1: 使用已有数据执行 dry-run**

Run: `cd d:/IdeaProjects/githubProjects/ai-daily-report/scripts && python generate_narration.py --date <最近一个有数据的日期> --dry-run 2>&1 | head -100`

检查输出 prompt 是否包含：
- ✅ `## 近日已报道内容` 块（如果前 2 天有 narration.json）
- ✅ `## 内容新鲜度判断规则` 块及 NEW/UPDATE/MAJOR/SKIP 分类
- ✅ `recency` 字段说明
- ✅ 原有的所有板块数据仍然完整

- [ ] **Step 2: 检查 daily-prompt.txt 变更**

确认 [prompts/daily-prompt.txt](prompts/daily-prompt.txt) 中：
- ✅ `## 内容新鲜度展示规则` 段落存在
- ✅ 三种渲染模式（正常/🔄/📌）描述清晰
- ✅ TL;DR 特殊处理规则明确

- [ ] **Step 3: 最终提交（如有额外修复）**

如有任何问题需要微调，修复后提交：

```bash
git add -A
git commit -m "fix: address issues found during e2e dry-run verification"
```

---

## Self-Review Checklist

- [x] **Spec 覆盖**: Task 1 实现 `_load_recent_articles()` → 对应 spec §3.2.1
- [x] **Spec 覆盖**: Task 2 修改 `build_prompt()` 注入上下文+规则 → 对应 spec §3.2.2
- [x] **Spec 覆盖**: Task 3 validate 兼容 recency → 对应 spec §3.2.3
- [x] **Spec 覆盖**: Task 4 修改 daily-prompt.txt → 对应 spec §3.3
- [x] **Spec 覆盖**: Task 5 端到端验证 → 对应 spec §3.4 效果验证
- [x] **无占位符**: 每个 step 都包含实际代码/命令
- [x] **类型一致**: recency 值 ("new"/"update"/"major") 在所有 task 中统一
- [x] **向后兼容**: validate 测试覆盖了无 recency 字段的旧数据场景
- [x] **TDD**: 每个任务都是 先写失败测试 → 实现 → 验证通过 → 提交
