import json
import os
import pytest

from generate_narration import validate_narration, build_prompt

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# --- Schema tests (basic) ---

def test_narration_schema_valid():
    """合法的 narration.json 通过检查"""
    narration = {
        "date": "2026-05-22",
        "title": "AI日报 2026年5月22日",
        "total_duration_estimate": "约12分钟",
        "paragraphs": [
            {"type": "intro", "text": "各位好，欢迎收听。"},
            {"type": "tldr", "text": "今天要点..."},
            {"type": "section_header", "section": "headlines", "text": "来看头条。"},
            {"type": "article", "section": "headlines", "ref": "a", "index": 1,
             "text": "第一条新闻，详细报道内容。" * 5},
            {"type": "transition", "text": "下一则..."},
            {"type": "outro", "text": "以上就是今天的全部内容。"}
        ]
    }
    result = validate_narration(narration)
    assert result["errors"] == [], f"Unexpected errors: {result['errors']}"
    # intro not in position 0 is a warning, not an error
    assert len(result["warnings"]) >= 0


def test_missing_top_keys():
    narration = {"date": "2026-05-22"}
    result = validate_narration(narration)
    assert any("title" in e for e in result["errors"])


def test_invalid_paragraph_type():
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [{"type": "invalid_type", "text": "t"}]
    }
    result = validate_narration(narration)
    assert any("invalid_type" in e for e in result["errors"])


def test_article_missing_keys():
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [{"type": "article", "text": "t"}]
    }
    result = validate_narration(narration)
    assert any("article missing key" in e for e in result["errors"])


def test_empty_paragraphs():
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": []
    }
    result = validate_narration(narration)
    assert any("paragraphs" in e for e in result["errors"])


def test_article_index_not_int():
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场白"},
            {"type": "article", "section": "news", "ref": "x", "index": "1",
             "text": "正文内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("index must be int" in e for e in result["errors"])


# --- New deep checks ---

def test_index_gap_detected():
    """编号不连续应被检测到"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "news", "ref": "a", "index": 1,
             "text": "第一条新闻详细内容" * 10},
            {"type": "article", "section": "news", "ref": "b", "index": 3,
             "text": "第三条新闻详细内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("missing" in e and "news" in e for e in result["errors"])


def test_duplicate_index_detected():
    """重复的 index 编号应被检测到"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "news", "ref": "a", "index": 1,
             "text": "第一条新闻详细内容" * 10},
            {"type": "article", "section": "news", "ref": "b", "index": 1,
             "text": "又一条第一条新闻详细内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("duplicates" in e.lower() and "news" in e for e in result["errors"])


def test_duplicate_ref_detected():
    """重复的 ref 标识应被检测到"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "article", "section": "news", "ref": "same-id", "index": 1,
             "text": "第一条新闻详细内容" * 10},
            {"type": "article", "section": "news", "ref": "same-id", "index": 2,
             "text": "第二条新闻详细内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("Duplicate ref" in e for e in result["errors"])


def test_text_too_short_warning():
    """正文太短应有警告"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场白"},
            {"type": "article", "section": "news", "ref": "x", "index": 1, "text": "短"},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("short" in w.lower() for w in result["warnings"])


def test_outro_not_last_warning():
    """结束语不在最后应有警告"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "outro", "text": "结束语提前了"},
            {"type": "article", "section": "news", "ref": "x", "index": 1,
             "text": "一条新闻出现在结束语之后，内容详细" * 10},
        ]
    }
    result = validate_narration(narration)
    assert any("outro" in w.lower() for w in result["warnings"])


def test_tldr_before_first_section_header_warning():
    """tldr 应出现在 section_header 之前"""
    narration = {
        "date": "2026-05-22", "title": "t", "total_duration_estimate": "1",
        "paragraphs": [
            {"type": "intro", "text": "开场"},
            {"type": "section_header", "section": "news", "text": "新闻板块"},
            {"type": "tldr", "text": "速览放得有点晚"},
            {"type": "article", "section": "news", "ref": "x", "index": 1,
             "text": "详细新闻内容" * 10},
            {"type": "outro", "text": "结束"},
        ]
    }
    result = validate_narration(narration)
    assert any("tldr" in w.lower() for w in result["warnings"])


# --- Real file test ---

def test_real_narration_passes():
    """验证已有的 2026-05-23 narration.json 通过检查"""
    data_dir = os.path.join(PROJECT_DIR, "data")
    path = os.path.join(data_dir, "2026-05-23-narration.json")
    if not os.path.exists(path):
        pytest.skip(f"Test data not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    result = validate_narration(data)
    assert result["errors"] == [], f"Real file has errors: {result['errors']}"


# --- build_prompt tests ---

def test_build_prompt_includes_sections():
    """build_prompt 应包含各板块信息"""
    collector = {
        "_meta": {"total_items": 42, "date": "2026-05-22"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": []},
        "leaderboard": {"items": []},
    }
    prompt = build_prompt(collector, "2026-05-22")
    assert "42" in prompt
    assert "narration" in prompt.lower() or "JSON" in prompt
    assert "paragraphs" in prompt


def test_build_prompt_with_data():
    """build_prompt 应包含头条标题"""
    collector = {
        "_meta": {"total_items": 10, "date": "2026-05-22"},
        "github_trending": {"items": [
            {"name": "test/repo", "description": "A test repo", "stars": 100, "language": "Python", "url": "http://a.com"}
        ]},
        "model_updates": {"items": [
            {"name": "GPT-5", "provider": "OpenAI", "summary": "New model", "url": "http://b.com", "release_date": "2026-05-20"}
        ]},
        "ai_tools": {"items": []},
        "thought_leaders": {"items": [
            {"title": "AI is great", "url": "http://c.com", "source": "Twitter"}
        ]},
        "leaderboard": {"items": [
            {"rank": 1, "model": "Claude Opus", "score": 1500, "category": "text", "change": "+0"}
        ]},
    }
    prompt = build_prompt(collector, "2026-05-22")
    assert "test/repo" in prompt
    assert "AI is great" in prompt
    assert "Claude Opus" in prompt


def test_generate_narration_dry_run(tmp_path):
    """generate_narration.py --dry-run 应正常执行"""
    import subprocess
    import sys

    try:
        subprocess.run(["claude", "--version"], capture_output=True, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pytest.skip("claude CLI not available")

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    collector = {
        "_meta": {"date": "2026-05-22", "total_items": 10},
        "github_trending": {"items": [
            {"name": "test/repo", "description": "Test repo", "stars": 100}
        ]},
        "leaderboard": {"items": [
            {"rank": 1, "model": "Test Model", "score": 1500, "category": "text"}
        ]}
    }
    with open(data_dir / "2026-05-22-collector-results.json", "w", encoding="utf-8") as f:
        json.dump(collector, f, ensure_ascii=False)

    result = subprocess.run(
        [sys.executable, os.path.join(PROJECT_DIR, "generate_narration.py"),
         "--date", "2026-05-22", "--data-dir", str(data_dir), "--dry-run"],
        capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0
    assert "AI" in result.stdout or "narration" in result.stdout.lower()
