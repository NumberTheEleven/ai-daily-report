# AI 日报 Prompt 智能去重/进展跟踪 设计文档

> **日期**：2026-06-04
> **状态**：已设计，待实现
> **方案**：Prompt 层面智能处理（方案 B）

---

## 1. 背景与问题

### 1.1 现象

AI 日报采集的信息时间窗口为 1-7 天回溯，导致同一条新闻/同一个 GitHub 项目会连续出现在多天的日报中。用户反馈：**"消息连续在 3 天的日报里出现"**。

### 1.2 根因分析

| 去重层级 | 当前状态 |
|---------|---------|
| 单次采集内（同 Collector 多源） | 部分有 — ModelUpdates / ThoughtLeaders 用 URL 去重 |
| 跨 Collector 去重 | 无 — 同一 TechCrunch 文章可能同时出现在 3 个 Collector |
| **跨天去重** | **完全没有任何机制** |
| 标题/内容模糊匹配 | 无 — 只有精确 URL 匹配 |

各 Collector 的数据回溯窗口：

| Collector | 回溯天数 | 重复风险 |
|-----------|---------|---------|
| GitHubTrending | 7 天 | 高 — 同一 repo 连续一周都在 |
| ModelUpdates (HuggingFace) | 7 天 | 高 |
| ModelUpdates (RSS) | 3 天 | 中 |
| AITools (RSS) | 3 天 | 中 |
| ThoughtLeaders | 1-2 天 | 低 |

### 1.3 为什么不完全去重？

重要信息在多天日报中出现**有时是合理的**：
- 重大事件（如 GPT-5 发布）的后续进展值得持续跟踪
- 排行榜、GitHub trending 数据每天都在变
- 用户可能错过前一天的日报

因此目标是**智能判断**而非机械过滤。

---

## 2. 方案概述

**核心思路**：不改采集逻辑，在 Prompt 层面让 Claude 扮演"主编"角色，对每条候选内容做编辑级的新鲜度判断。

**两个改动点**：

1. **Step 2（Narration 生成）**：注入近日已报道上下文 + 新增判断框架指令 + 输出 `recency` 标签
2. **Step 3（HTML 生成）**：根据 `recency` 标签渲染不同的 UI 样式

**不改动**：采集逻辑（collectors）、数据结构（collector-results.json）、pipeline 流程

---

## 3. 详细设计

### 3.1 架构图

```
data/2026-06-02-narration.json ─┐
data/2026-06-03-narration.json ─┤──→ 加载近 2 天 article 标题列表
                                │
data/2026-06-04-collector-results.json ──→ build_prompt()
                                          │
                                          ▼
                              Claude (narration 生成)
                              - 收到原始采集数据
                              - 收到「近日已报道」上下文
                              - 按 NEW/UPDATE/MAJOR/SKIP 框架判断
                              - 输出带 recency 字段的 narration.json
                                          │
                                          ▼
                              data/2026-06-04-narration.json
                              (article 段落含 recency 字段)
                                          │
                                          ▼
                              Claude (HTML 生成)
                              - 读取 narration.json 的 recency 标签
                              - 🆕 正常展示 / 🔄 进展标签 / 📌 持续关注
                                          │
                                          ▼
                              output/2026-06-04-ai-daily-report.html
```

### 3.2 改动点 1：generate_narration.py

#### 3.2.1 新增函数：`_load_recent_articles()`

```python
def _load_recent_articles(target_date: str, lookback_days: int = 2,
                          data_dir: Path = None) -> list[dict]:
    """加载最近 N 天 narration.json 中已报道的文章标题列表。

    Returns:
        list[dict], each with keys: date, section, title, ref
    """
    if data_dir is None:
        data_dir = PROJECT_DIR / "data"
    recent = []
    target = datetime.strptime(target_date, "%Y-%m-%d")
    for delta in range(1, lookback_days + 1):
        prev_date = (target - timedelta(days=delta)).strftime("%Y-%m-%d")
        prev_path = data_dir / f"{prev_date}-narration.json"
        if not prev_path.exists():
            continue
        try:
            with open(prev_path, "r", encoding="utf-8") as f:
                prev_narration = json.load(f)
            for p in prev_narration.get("paragraphs", []):
                if p.get("type") == "article":
                    recent.append({
                        "date": prev_date,
                        "section": p.get("section", ""),
                        "title": p.get("title", ""),
                        "ref": p.get("ref", ""),
                    })
        except (json.JSONDecodeError, KeyError):
            continue  # 跳过损坏的历史文件
    return recent
```

#### 3.2.2 修改函数：`build_prompt()`

在现有 prompt 中新增两个部分：

**(A) 注入「近日已报道」上下文块**：

```python
# 在 build_prompt() 中，构建 data_summary 之后
recent_articles = _load_recent_articles(target_date)

# 追加到 prompt 的"原始采集数据"之前
if recent_articles:
    recent_block = "\n## 近日已报道内容（供去重参考）\n"
    recent_block += "以下是最近 2 天日报中已经报道过的文章，选材时请参考：\n"
    for item in recent_articles:
        recent += f'- [{item["date"]}] {item["section"]}: "{item["title"]}"\n'
    recent_block += f"\n（共 {len(recent_articles)} 条）\n\n"
    # 插入到 prompt 中适当位置
```

**(B) 注入新鲜度判断规则**：

```prompt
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

#### 3.2.3 Schema 变更

`narration.json` 的 `article` 段落新增**可选字段**：

```json
{
  "type": "article",
  "section": "headlines",
  "ref": "h-001",
  "index": 1,
  "title": "...",
  "text": "...",
  "recency": "update"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| recency | string | 否 | `"new"` / `"update"` / `"major"`。缺失或空 = `"new"` |

**向后兼容**：`validate_narration()` 不强制检查此字段。旧版 narration.json 不含此字段时一切正常运行。

### 3.3 改动点 2：daily-prompt.txt

在现有 prompt 中追加以下内容（建议放在"内容质量要求"区块之后）：

```prompt
## 内容新鲜度展示规则

narration.json 中的 article 段落可能包含 "recency" 字段，请据此差异化渲染：

- recency="new" 或无此字段 → 正常展示，不加额外标签
- recency="update" → 卡片标题前加 🔄 标签，摘要开头用"【跟进】..."说明最新进展（与昨日报道的区别）
- recency="major" → 卡片标题前加 📌 标签，表示持续关注的重大事件，内容聚焦于"为什么今天仍值得关注"

TL;DR 区域特殊处理：
- 对 recency="update" 或 "major" 的条目，用一句话概括进展
- 格式示例："🔄 昨日提到的 X 事件今日确认了 Y..."
- 不要在 TL;DR 中重复完整报道，只给进展摘要
```

### 3.4 效果对比示例

**改动前**（同一文章连日重复）：

| Day 1 (6/2) | Day 2 (6/3) | Day 3 (6/4) |
|-------------|-------------|-------------|
| OpenAI 发布 GPT-5，支持 100K 上下文...（200字完整报道） | OpenAI 发布 GPT-5，支持 100K 上下文...（200字一字不改） | OpenAI 发布 GPT-5，支持 100K 上下文...（200字一字不改） |

**改动后**（智能判断）：

| Day 1 (6/2) | Day 2 (6/3) | Day 3 (6/4) |
|-------------|-------------|-------------|
| OpenAI 发布 GPT-5...（完整报道） | 🔄 【跟进】GPT-5 生态初现：开发者反馈 API 延迟问题，Anthropic 连发两文回应（聚焦新进展） | （不在头条区出现，TL;DR 中一句带过或不出现） |

---

## 4. 文件变更清单

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `scripts/generate_narration.py` | 修改 | 新增 `_load_recent_articles()` 函数；修改 `build_prompt()` 注入历史上下文和判断规则 |
| `prompts/daily-prompt.txt` | 修改 | 追加「内容新鲜度展示规则」指令段 |
| `tests/test_narration_dedup.py` | 新增 | 测试 `_load_recent_articles()` 函数；测试 prompt 包含历史上下文；测试 recency 字段验证 |

**不变更的文件**：
- 所有 `scripts/collectors/*.py` — 采集逻辑不动
- `scripts/main.py` — pipeline 流程不动
- `scripts/run_claude_step.py` — HTML 生成调用方式不动
- `templates/player-snippet.html` — 播放器模板不动

---

## 5. Token 成本影响

| 项目 | 额外 Token（估算） |
|------|-------------------|
| 近 2 日 narration 标题注入 | ~500-1000 tokens（约 20-40 条标题 × 25 字/条） |
| 新鲜度判断规则指令 | ~300 tokens |
| **合计每日报** | **~800-1300 tokens 额外成本** |

对于 Step 2（narration 生成），当前 prompt 约 3000-5000 tokens，增幅约 **16-26%**，在可接受范围内。

---

## 6. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| Claude 判断不一致 — 同一事件两天都判为 new | 少量重复仍会出现 | 这是可接受的；recency 框架至少能减少大部分重复 |
| 历史 narration.json 不存在（首次运行或断报） | 无历史上下文，退化为原有行为 | `_load_recent_articles()` 容错处理，找不到文件时返回空列表 |
| Token 注入过多导致 prompt 超限 | 生成失败 | lookback_days 默认 2 天可控；只传 title 不传 text |
| recency 字段导致旧版播放器兼容性问题 | 播放器不识别新字段 | 字段可选且向下兼容，播放器忽略未知字段即可 |

---

## 7. 未来迭代方向（不在本次范围）

- **URL 黑名单持久化**：作为确定性保底层，防止 Claude 判断失误导致的明显重复
- **Story Clustering**：将同一事件的多个来源自动聚类为一个"故事"
- **用户反馈闭环**：让用户标记"不想再看"的事件，注入到后续 prompt 中
- **lookback_days 可配置化**：通过 config.py 配置回溯天数

---

## 修订记录

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|---------|
| v1.0 | 2026-06-04 | Claude | 初版设计 |
