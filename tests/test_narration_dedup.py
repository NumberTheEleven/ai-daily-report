"""Tests for cross-day deduplication: _load_recent_articles() and prompt enrichment."""

import json
import os
import pytest
from datetime import datetime, timedelta
from pathlib import Path

from generate_narration import _load_recent_articles, build_prompt, validate_narration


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


def test_load_recent_invalid_date_returns_empty(tmp_path):
    """非法日期格式应返回空列表"""
    result = _load_recent_articles("not-a-date", lookback_days=2, data_dir=tmp_path)
    assert result == []

    result = _load_recent_articles("2026/06/04", lookback_days=2, data_dir=tmp_path)
    assert result == []


def test_load_recent_paragraphs_not_list_skipped(tmp_path):
    """paragraphs 不是列表时应跳过该文件"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    narr = {
        "date": "2026-06-03", "title": "t",
        "total_duration_estimate": "1",
        "paragraphs": "this is a string, not a list"
    }
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(narr, f, ensure_ascii=False)

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    assert result == []


def test_load_recent_non_dict_paragraph_skipped(tmp_path):
    """paragraphs 中非 dict 元素应被跳过"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    narr = {
        "date": "2026-06-03", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            "not a dict",
            {"type": "article", "section": "headlines", "ref": "ok", "index": 1,
             "title": "有效文章", "text": "内容" * 10},
            None,
        ]
    }
    with open(data_dir / "2026-06-03-narration.json", "w", encoding="utf-8") as f:
        json.dump(narr, f, ensure_ascii=False)

    result = _load_recent_articles("2026-06-04", lookback_days=2, data_dir=data_dir)
    assert len(result) == 1
    assert result[0]["title"] == "有效文章"


# --- build_prompt dedup enrichment tests ---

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
    assert "新鲜度" in prompt or "recency" in prompt.lower()
    # 检查判断分类关键词
    assert ("首次报道" in prompt or "UPDATE" in prompt or "update" in prompt.lower())
    assert "SKIP" in prompt or "跳过" in prompt
    assert "MAJOR" in prompt or "持续关注" in prompt


def test_build_prompt_no_history_degrades_gracefully():
    """没有历史文件时，prompt 仍能正常生成"""
    collector = {
        "_meta": {"total_items": 1, "date": "2026-06-04"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }
    prompt = build_prompt(collector, "2026-06-04")
    assert len(prompt) > 100  # prompt 仍应有实质内容
    assert "JSON" in prompt or "json" in prompt  # 核心结构仍在
    # 不应包含空的历史上下文块
    assert "共 0 条" not in prompt


def test_build_prompt_includes_recent_context_with_history():
    """当存在历史 narration 时，prompt 应包含「近日已报道」上下文块"""
    import unittest.mock as mock

    fake_articles = [
        {"date": "2026-06-03", "section": "headlines", "title": "GPT-5 发布", "ref": "h-1"},
        {"date": "2026-06-03", "section": "opinions", "title": "AI 编程变革", "ref": "o-1"},
    ]

    collector = {
        "_meta": {"total_items": 5, "date": "2026-06-04"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }

    with mock.patch('generate_narration._load_recent_articles', return_value=fake_articles):
        prompt = build_prompt(collector, "2026-06-04")

    # 验证上下文块存在
    assert "近日已报道内容" in prompt
    assert "供去重参考" in prompt
    # 验证文章条目格式
    assert '[2026-06-03] headlines: "GPT-5 发布"' in prompt
    assert '[2026-06-03] opinions: "AI 编程变革"' in prompt
    # 验证计数行
    assert "共 2 条" in prompt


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
