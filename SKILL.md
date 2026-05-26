---
name: ai-daily-report
description: >
  AI 日报生成器。当用户说"生成日报"、"今天的AI日报"、"每日AI报告"、"ai daily report"、
  或使用 /ai-daily-report 命令时触发。自动采集 AI 领域新闻、GitHub 热门项目、LLM 排行榜、
  大佬观点，生成带朗读功能的中文 HTML 日报。
---

# AI Daily Report

生成一份完整的 AI 日报：数据采集 → 朗读脚本 → HTML 日报 → 历史索引。

## 前置检查

开始前确认：
1. Python 依赖已安装：`pip install -r requirements.txt`（在 skill 根目录执行）
2. 当前工作目录是用户想要生成日报的位置（data/、output/、logs/ 会创建在此）

## 流水线

按顺序执行以下 4 步。

### 第一步：采集数据

```bash
python <skill-root>/scripts/main.py --date <YYYY-MM-DD>
```

脚本会运行 5 个采集器（GitHub Trending、模型更新、AI 工具、大佬观点、LLM 排行榜），结果写入 `data/<date>-collector-results.json`。

如果脚本报错，检查：
- `GITHUB_TOKEN` 环境变量（可选，无 token 每小时 60 次请求）
- 网络连接（部分 RSS 源可能需要代理）

### 第二步：生成朗读脚本

1. 读取 `data/<date>-collector-results.json`
2. 阅读 `<skill-root>/scripts/generate_narration.py` 中的 `build_prompt()` 函数——它定义了朗读脚本的 prompt 模板和输出格式
3. 按照该 prompt 的要求，生成完整的朗读脚本 JSON
4. 使用 `generate_narration.py` 中的 `validate_narration()` 函数相同的验证逻辑检查输出
5. 将 JSON 写入 `data/<date>-narration.json`

关键规则：
- 输出纯 JSON，第一个字符必须是 `{`，最后一个必须是 `}`
- 每个 article 的 ref 必须唯一
- links 板块只念标题（30-50 字简述）
- 总时长控制在 10-15 分钟

### 第三步：生成 HTML 日报

1. 读取以下文件：
   - `data/<date>-collector-results.json`（原始数据）
   - `data/<date>-narration.json`（朗读脚本）
   - `<skill-root>/templates/player-snippet.html`（播放浮窗模板）
   - `<skill-root>/prompts/daily-prompt.txt`（布局与样式规范）

2. 将 `daily-prompt.txt` 中的 `{{DATE}}` 替换为实际日期

3. 按照 prompt 中的全部要求生成完整 HTML，保存到 `output/<date>-ai-daily-report.html`

prompt 中的关键要求摘要（详细规范见 prompt 文件本身）：
- 固定 header + 左侧 sidebar + 居中主内容区
- 所有卡片 border-radius: 0，左侧 3px 彩色边条
- 每张文章卡片必须有 id 属性，值与 narration.json 的 ref 一致
- section 容器需 id="sec-<section>"
- sidebar 支持 scroll spy
- TL;DR 速览区 + 6 个分类板块
- 禁止生成信源统计条，禁止 section-count
- GitHub 项目必须有真实链接
- 排行榜至少前 10 名，必须包含国产模型
- </body> 前嵌入 player-snippet.html + narration JSON

### 第四步：更新历史索引

```bash
python <skill-root>/scripts/generate_index.py
```

这会扫描 `output/` 目录，生成 `output/index.html` 历史索引页。

## 完成

四步完成后，告诉用户日报已生成：
- HTML 日报：`output/<date>-ai-daily-report.html`
- 历史索引：`output/index.html`
- 数据文件：`data/<date>-collector-results.json`、`data/<date>-narration.json`

可以用浏览器打开 HTML 文件查看效果。
