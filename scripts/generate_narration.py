#!/usr/bin/env python3
"""Generate narration.json — AI podcast-style read-aloud script.

Reads collector-results.json, calls Claude CLI to write a natural-language
narration script, validates the output, and saves to data/<date>-narration.json.

Usage:
    python generate_narration.py --date 2026-05-23
    python generate_narration.py --date 2026-05-23 --dry-run  # print prompt only
    python generate_narration.py --date 2026-05-23 --retries 3
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))

VALID_TYPES = {"intro", "tldr", "section_header", "article", "transition", "outro"}
REQUIRED_TOP_KEYS = {"date", "title", "total_duration_estimate", "paragraphs"}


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
        # PROJECT_DIR 是 scripts/ 目录，数据在项目根目录的 data/ 下
        data_dir = PROJECT_DIR.parent / "data"

    recent: list[dict] = []
    try:
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        return []

    for delta in range(lookback_days, 0, -1):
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


def validate_narration(narration: dict) -> dict:
    """Validate narration.json. Returns {errors: [...], warnings: [...]}.

    errors: structural issues that must be fixed (missing fields, index gaps, duplicate refs)
    warnings: quality concerns that don't break playback (short text, order anomalies)
    """
    errors = []
    warnings = []

    # --- Top-level keys ---
    for key in REQUIRED_TOP_KEYS:
        if key not in narration:
            errors.append(f"Missing top-level key: {key}")

    paragraphs = narration.get("paragraphs", [])
    if not isinstance(paragraphs, list):
        errors.append("paragraphs must be a list")
        return {"errors": errors, "warnings": warnings}
    if len(paragraphs) == 0:
        errors.append("paragraphs must be non-empty")
        return {"errors": errors, "warnings": warnings}

    # --- Per-paragraph schema checks ---
    articles = []
    for i, para in enumerate(paragraphs):
        if not isinstance(para, dict):
            errors.append(f"paragraphs[{i}] must be an object")
            continue
        ptype = para.get("type", "")
        if ptype not in VALID_TYPES:
            errors.append(f"paragraphs[{i}]: invalid type '{ptype}'")
            continue

        if ptype == "article":
            for key in ("text", "section", "ref", "index"):
                if key not in para:
                    errors.append(f"paragraphs[{i}] article missing key: {key}")
            if "index" in para and not isinstance(para["index"], int):
                errors.append(
                    f"paragraphs[{i}] article index must be int, "
                    f"got {type(para['index']).__name__}"
                )
            # --- recency 字段校验 ---
            recency = para.get("recency")
            if recency is not None and recency not in ("new", "update", "major"):
                errors.append(
                    f"paragraphs[{i}] article has invalid recency '{recency}'; "
                    f"must be 'new', 'update', 'major', or omitted"
                )
            articles.append((i, para))
        else:
            for key in ("text",):
                if key not in para:
                    errors.append(f"paragraphs[{i}] missing key: {key}")

    # --- Index continuity per section ---
    section_indices: dict[str, list[tuple[int, int]]] = {}
    for i, para in articles:
        sec = para.get("section", "")
        idx = para.get("index")
        if isinstance(idx, int):
            section_indices.setdefault(sec, []).append((i, idx))

    for sec, entries in section_indices.items():
        indices = [idx for _, idx in entries]
        expected = list(range(1, len(indices) + 1))
        if sorted(indices) != expected:
            gaps = sorted(set(expected) - set(indices))
            dups = [n for n in indices if indices.count(n) > 1]
            msg = f"Section '{sec}' index mismatch: got {sorted(indices)}"
            if gaps:
                msg += f", missing {gaps}"
            if dups:
                msg += f", duplicates {list(set(dups))}"
            errors.append(msg)

    # --- Duplicate refs ---
    refs_seen: dict[str, list[int]] = {}
    for i, para in articles:
        ref = para.get("ref", "")
        if ref:
            refs_seen.setdefault(ref, []).append(i)
    for ref, positions in refs_seen.items():
        if len(positions) > 1:
            errors.append(f"Duplicate ref '{ref}' at paragraphs {positions}")

    # --- Text length (article paragraphs should be >= 80 chars) ---
    for i, para in articles:
        text = para.get("text", "")
        if len(text) < 80:
            warnings.append(
                f"paragraphs[{i}] article text is short ({len(text)} chars, min 80)"
            )

    # --- Paragraph ordering ---
    type_order = [p.get("type", "") for p in paragraphs if isinstance(p, dict)]
    if type_order and "intro" not in type_order[:2]:
        warnings.append("intro should appear within the first 2 paragraphs")
    if type_order and type_order[-1] != "outro":
        warnings.append("outro should be the final paragraph")
    if "tldr" in type_order and "section_header" in type_order:
        if type_order.index("tldr") > type_order.index("section_header"):
            warnings.append("tldr should appear before the first section_header")

    return {"errors": errors, "warnings": warnings}


def _summarize_items(items: list, keys: list[str], max_items: int = 20) -> list[dict]:
    """Keep only essential keys, trim to max_items."""
    result = []
    for item in items[:max_items]:
        entry = {}
        for k in keys:
            if k in item:
                val = item[k]
                if isinstance(val, str) and len(val) > 300:
                    val = val[:300] + "..."
                entry[k] = val
        if entry:
            result.append(entry)
    return result


def build_prompt(collector_results: dict, target_date: str) -> str:
    """Build the Claude prompt for narration generation."""
    meta = collector_results.get("_meta", {})
    total_items = meta.get("total_items", 0)

    # === 加载近日已报道文章标题（用于跨天去重参考）===
    recent_articles = _load_recent_articles(target_date)

    # Summarize each section
    sections = {}
    for name in ["github_trending", "model_updates", "ai_tools", "thought_leaders", "leaderboard", "links"]:
        data = collector_results.get(name, {})
        items = data.get("items", []) if isinstance(data, dict) else []
        if not items:
            sections[name] = "(无数据)"
            continue

        if name == "github_trending":
            sections[name] = _summarize_items(items, ["name", "description", "stars"])
        elif name == "model_updates":
            sections[name] = _summarize_items(items, ["name", "summary"])
        elif name == "ai_tools":
            sections[name] = _summarize_items(items, ["name", "description"])
        elif name == "thought_leaders":
            sections[name] = _summarize_items(items, ["title"], max_items=30)
        elif name == "leaderboard":
            sections[name] = _summarize_items(items, ["rank", "model", "score", "category", "change"])
        elif name == "links":
            sections[name] = _summarize_items(items, ["title"], max_items=10)

    data_summary = {
        "date": target_date,
        "total_items": total_items,
        "sections": {},
    }
    for k, v in sections.items():
        if isinstance(v, list):
            data_summary["sections"][k] = {"count": len(collector_results.get(k, {}).get("items", [])),
                                             "sample": v}
        else:
            data_summary["sections"][k] = v

    # === 构建「近日已报道」上下文块 ===
    recent_context_block = ""
    if recent_articles:
        lines = ["## 近日已报道内容（供去重参考）",
                 "以下是最近 2 天日报中已经报道过的文章，选材时请参考："]
        for item in recent_articles:
            lines.append(f'- [{item["date"]}] {item["section"]}: "{item["title"]}"')
        lines.append(f"\n（共 {len(recent_articles)} 条）\n")
        recent_context_block = "\n".join(lines) + "\n"

    prompt = f"""你是一位专业的科技播客主持人"小 A"。请根据以下 AI 日报采集数据，生成一份博客式朗读脚本。

## 风格要求
- 口语化、自然、有温度，像朋友在聊天而不是新闻播音
- 板块之间用过渡语自然衔接（如"接下来我们看看 GitHub 上的热门项目"）
- 新闻之间用连接词（如"第二则消息是关于..."、"紧接着"）
- 从 thought_leaders 中挑选 8-10 条最有价值的观点，AI 圈和传统行业各占一半
- 为每条观点写 80-150 字的解读（先概括核心观点，再给出为什么重要的背景分析）
- GitHub 趋势只念 Top 3，Leaderboard 只念 Top 5
- 每条头条文章朗读 150-250 字，包含核心信息和"为什么重要"
- 总朗读时长控制在 10-15 分钟

## 输出格式
输出 **纯 JSON**（不要 markdown 代码块），格式：
{{
  "date": "{target_date}",
  "title": "AI 日报 · {target_date}年X月X日",
  "total_duration_estimate": "约 X 分钟",
  "paragraphs": [
    {{"type": "intro", "title": "开场：欢迎收听 AI 日报", "text": "各位好，欢迎收听 AI 日报，我是小A。今天是...（开场白，介绍日期和今日概况）"}},
    {{"type": "tldr", "title": "今日速览", "text": "今天的五大要点：第一...（30秒看完今日要闻）"}},
    {{"type": "section_header", "section": "headlines", "title": "头条要闻", "text": "接下来，让我们深入看看今天的头条要闻。"}},
    {{"type": "article", "section": "headlines", "ref": "唯一标识", "index": 1, "title": "文章标题", "text": "第一条头条是关于..."}},
    {{"type": "transition", "title": "过渡标题", "text": "从...转向..."}},
    {{"type": "section_header", "section": "opinions", "title": "AI 观点", "text": "接下来听听行业大佬们的观点。"}},
    {{"type": "article", "section": "opinions", "ref": "opinion-ref", "index": 1, "title": "观点标题", "text": "观点解读..."}},
    {{"type": "section_header", "section": "tools", "title": "工具与资源", "text": "快速过一下工具和资源板块。"}},
    {{"type": "article", "section": "tools", "ref": "ref", "index": 1, "title": "标题", "text": "..."}},
    {{"type": "section_header", "section": "github", "title": "GitHub 趋势", "text": "GitHub 趋势板块。"}},
    {{"type": "article", "section": "github", "ref": "gh-trending", "index": 1, "title": "标题", "text": "..."}},
    {{"type": "section_header", "section": "leaderboard", "title": "LLM 排行榜", "text": "排行榜板块。"}},
    {{"type": "article", "section": "leaderboard", "ref": "lb-top", "index": 1, "title": "标题", "text": "..."}},
    {{"type": "section_header", "section": "links", "title": "更多", "text": "最后扫一眼其他值得关注的内容。"}},
    {{"type": "article", "section": "links", "ref": "links-1", "index": 1, "title": "标题", "text": "标题简述..."}},
    {{"type": "outro", "title": "结束语", "text": "以上就是今天的 AI 日报全部内容..."}}
  ]
}}

## 重要规则
- links 板块只念标题（每条 30-50 字简述即可），不需要展开详细解读
- **每个 article 的 ref 必须唯一**：同一 section 内多条 article 请用 ref-1, ref-2, ref-3 区分（如 "gh-trending-1", "gh-trending-2", "gh-trending-3"），绝对不要多条 article 共用同一个 ref
- **只输出 JSON 对象本身**：不要在前面加任何解释、说明、或"以下是..."之类的文字，也不要在 JSON 后面加任何内容。输出的第一个字符必须是 {{，最后一个字符必须是 }}

## 段落类型说明
- intro: 开场白，带 title
- tldr: 今日速览，带 title
- section_header: 板块间过渡，需带 section 字段
- article: 单条内容朗读，需带 section/ref/index/title
- transition: 内容间连接词，带 title
- outro: 结束语，带 title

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

## 原始采集数据
{json.dumps(data_summary, ensure_ascii=False, indent=2)}

请直接输出 JSON，不要任何 markdown 标记。"""
    return prompt


def parse_claude_output(output: str) -> dict:
    """Extract JSON from Claude CLI output.

    Claude sometimes wraps JSON in markdown fences or adds explanatory text.
    Find the outermost { } block and parse that.
    """
    text = output.strip()

    # Remove markdown code fences
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)

    # Find the first { and matching }
    start = text.find("{")
    if start == -1:
        raise json.JSONDecodeError("No JSON object found in output", text, 0)

    # Track brace depth to find the matching closing brace
    depth = 0
    end = -1
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break

    if end == -1:
        raise json.JSONDecodeError("Unmatched braces in output", text, 0)

    return json.loads(text[start:end])


def main():
    parser = argparse.ArgumentParser(description="Generate AI daily report narration script")
    parser.add_argument("--date", required=True, help="Target date YYYY-MM-DD")
    parser.add_argument("--data-dir", default=None, help="Override data directory")
    parser.add_argument("--output", default=None, help="Override output file path")
    parser.add_argument("--dry-run", action="store_true", help="Print prompt without calling Claude")
    parser.add_argument("--retries", type=int, default=2, help="Retries on validation failure")
    args = parser.parse_args()

    data_dir = Path(args.data_dir) if args.data_dir else PROJECT_DIR / "data"
    collector_path = data_dir / f"{args.date}-collector-results.json"

    if not collector_path.exists():
        print(f"ERROR: collector results not found: {collector_path}", file=sys.stderr)
        sys.exit(1)

    with open(collector_path, "r", encoding="utf-8") as f:
        collector_results = json.load(f)

    prompt = build_prompt(collector_results, args.date)

    if args.dry_run:
        print(prompt)
        return

    for attempt in range(args.retries + 1):
        print(f"  [narration] Calling Claude (attempt {attempt + 1}/{args.retries + 1})...", file=sys.stderr)
        result = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True, text=True, encoding="utf-8",
            timeout=900,
            cwd=str(PROJECT_DIR),
        )

        # Debug: save raw output for inspection
        debug_path = PROJECT_DIR / "logs" / f"narration-debug-{attempt}.txt"
        debug_path.parent.mkdir(parents=True, exist_ok=True)
        with open(debug_path, "w", encoding="utf-8") as df:
            df.write(f"=== STDOUT ({len(result.stdout)} chars) ===\n{result.stdout}\n")
            df.write(f"\n=== STDERR ===\n{result.stderr}\n")
            df.write(f"=== Exit code: {result.returncode} ===\n")

        if result.returncode != 0:
            print(f"  [narration] Claude call failed: {result.stderr[:500]}", file=sys.stderr)
            if attempt < args.retries:
                continue
            sys.exit(1)

        try:
            narration = parse_claude_output(result.stdout)
        except json.JSONDecodeError as e:
            print(f"  [narration] JSON parse failed: {e}", file=sys.stderr)
            print(f"  [narration] Raw output ({len(result.stdout)} chars, first 500): {result.stdout[:500]}", file=sys.stderr)
            if attempt < args.retries:
                continue
            sys.exit(1)

        result = validate_narration(narration)
        errors = result["errors"]
        warnings = result["warnings"]
        if warnings:
            print(f"  [narration] Warnings: {warnings}", file=sys.stderr)
        if errors:
            print(f"  [narration] Validation errors: {errors}", file=sys.stderr)
            debug_path = PROJECT_DIR / "logs" / f"narration-debug-{attempt}.txt"
            with open(debug_path, "w", encoding="utf-8") as df:
                json.dump(narration, df, ensure_ascii=False, indent=2)
            if attempt < args.retries:
                prompt = f"前一次输出有 schema 错误：{errors}\n\n请修正后重新输出。\n\n{prompt}"
                continue
            sys.exit(1)

        # Success
        out_path = Path(args.output) if args.output else data_dir / f"{args.date}-narration.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(narration, f, ensure_ascii=False, indent=2)

        para_count = len(narration.get("paragraphs", []))
        print(f"  [narration] Saved {para_count} paragraphs to {out_path}")
        return

    sys.exit(1)


if __name__ == "__main__":
    main()
