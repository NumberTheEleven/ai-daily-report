# AI 日报自动生成系统 — 设计文档

## 概述

每天自动搜集 AI 相关最新信息，整理为中文 HTML 日报。包含四个维度：模型动态、AI 工具发布、GitHub 趋势项目、排行榜变化。

## 技术选型

- **语言**：Python 3.11+
- **依赖管理**：pip + requirements.txt
- **HTML 渲染**：Jinja2
- **AI 调用**：Anthropic API（Claude）用于筛选润色
- **HTTP 客户端**：requests + feedparser（RSS）
- **数据存储**：JSON 文件（当日采集数据 + 历史排行榜数据）

## 项目结构

```
ai-daily-report/
├── generate_report.py          # 主入口：编排采集→AI→渲染全流程
├── requirements.txt
├── config.py                   # API keys、阈值、RSS 源列表等配置
├── collectors/
│   ├── __init__.py
│   ├── base.py                 # 基类：统一的采集接口定义
│   ├── github_trending.py      # GitHub API：AI 相关高星新项目
│   ├── model_updates.py        # HF API + 官方博客 RSS
│   ├── ai_tools.py             # Product Hunt API + 科技媒体 RSS
│   └── leaderboard.py          # LMSYS 抓取 + Open LLM Leaderboard API
├── pipeline/
│   ├── __init__.py
│   ├── aggregator.py           # 汇总四个模块数据为统一 JSON
│   └── ai_filter.py            # 调用 AI 做筛选、摘要、排序
├── render/
│   ├── __init__.py
│   ├── template.html           # Jinja2 日报模板
│   └── renderer.py             # 渲染 HTML
├── data/                       # 运行时数据目录（JSON 缓存、历史排行榜）
├── output/                     # 生成的 HTML 日报输出目录
└── docs/superpowers/specs/     # 设计文档
```

## 数据源与采集策略

### 1. GitHub 趋势 (`collectors/github_trending.py`)
- **来源**：GitHub REST API (`/search/repositories`)
- **策略**：按 `topic:ai` + `topic:machine-learning` + `topic:llm` 搜索，按 stars 排序，筛选近 3 天创建的项目
- **输出字段**：name, url, stars, description, language, created_at

### 2. 模型动态 (`collectors/model_updates.py`)
- **来源**：Hugging Face Models API（按日期筛选最新） + 官方博客 RSS（OpenAI, Anthropic, Google DeepMind, Meta AI 等）
- **策略**：HF API 获取最新模型 + feedparser 解析 RSS，合并去重
- **输出字段**：name, provider, release_date, url, summary, type（release/update）

### 3. AI 工具发布 (`collectors/ai_tools.py`)
- **来源**：Product Hunt API（AI 分类） + 科技媒体 RSS（TechCrunch, VentureBeat AI 板块等）
- **策略**：PH 获取近期上榜 AI 产品 + RSS 筛选工具/产品类新闻
- **输出字段**：name, url, description, source, date

### 4. 排行榜变化 (`collectors/leaderboard.py`)
- **来源**：LMSYS Chatbot Arena（网页抓取） + Open LLM Leaderboard（HF API）
- **策略**：获取最新排名，与本地上次记录 diff，标记升降和新上榜
- **输出字段**：name, rank, change（up/down/new/-）, score, benchmark

## 统一数据 Schema

所有采集模块输出统一格式，汇总为一个 JSON 文件：

```json
{
  "date": "2026-05-20",
  "generated_at": "2026-05-20T08:00:00+08:00",
  "sources": {
    "github_trending": [{ "name": "...", "url": "...", "stars": 0, ... }],
    "model_updates": [{ "name": "...", "provider": "...", ... }],
    "ai_tools": [{ "name": "...", "url": "...", ... }],
    "leaderboard": [{ "name": "...", "rank": 0, "change": "up", ... }]
  }
}
```

## AI 处理管线

### 输入
- 上述统一 JSON

### AI 职责
1. **去噪**：过滤无关或低质量条目
2. **精选**：每个维度选 5-10 条当日最值得关注的信息
3. **撰写**：每条生成中文标题 + 一句话摘要（包含关键数据）
4. **排序**：按重要性排列，重磅消息前置

### 输出
精炼后的结构化数据，结构同输入，附加精选摘要字段，直接用于模板渲染。

### 降级策略
AI 调用失败时，跳过 AI 筛选环节，直接用采集模块的原始数据进行渲染，标记「AI 精选步骤未执行」。

## HTML 日报

### 模板设计
- 单文件 HTML，内联 CSS，浏览器直接打开
- 响应式布局，适合桌面阅读
- 颜色方案：浅色背景，分区块用不同色调区分四个维度
- 每条信息为卡片式：标题 + 摘要 + 原文链接（新标签页打开）
- 页脚：生成时间 + 数据来源说明

### 文件命名
`output/ai-daily-report-YYYY-MM-DD.html`

## 主流程

```
python generate_report.py [--date YYYY-MM-DD]
```

执行步骤：
1. 依次运行四个采集模块（每个超时 30s，失败不阻塞其他）
2. 汇总为统一 JSON 写入 `data/raw-YYYY-MM-DD.json`
3. 调用 AI 管线做精选润色
4. 渲染 HTML 写入 `output/`
5. 更新排行榜历史记录（用于次日 diff）

## 错误处理

- 单个采集模块失败：记录错误日志，该维度标记为空，其他维度继续
- AI 调用失败：降级为原始数据渲染
- 网络异常：重试 2 次，间隔 3s，仍失败则跳过

## 待定项

- 定时任务方案（先手动运行）
- 是否需要邮件/消息发送（当前仅输出本地 HTML）
