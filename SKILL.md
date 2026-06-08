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

### 第五步：质量检查（必须执行）

生成 HTML 后**必须**执行以下检查。这些是从真实 bug 中总结的教训，跳过会导致移动端/朗读功能不可用。

#### 5.1 JS 语法检查（Critical — 不通过则日报不可用）

用 Playwright 或浏览器 DevTools 打开生成的 HTML，确认 Console **零 error**。

**常见陷阱：**

| 陷阱 | 症状 | 检测方法 | 修复 |
|------|------|---------|------|
| **Smart quotes 污染** | AI 生成的 JS 中 `''` (U+2018/U+2019) 替代了 ASCII `'` | Console 报 `Invalid or unexpected token`；或用脚本扫描 `<script>` 块中的非 ASCII 非 CJK 字符 | 全部替换为 ASCII 单引号 `'` |
| **IIFE 作用域泄漏** | TTS 检测代码写在 IIFE `})();` **外部**，却引用内部变量 (`loadVoices`, `showError`, `playlistEl`, `itemEls`) | Console 报 `ReferenceError: xxx is not defined` | 将 `checkTTSSupport()` + `ttsSupported` 变量 + `onvoiceschanged` 回调全部移入 IIFE 内部，放在 `updateUI()` 之前 |

**自动化检测命令（在生成后运行）：**
```bash
python -c "
import re, sys
with open('output/<date>-ai-daily-report.html', 'r', encoding='utf-8') as f:
    html = f.read()
errors = []
# Check 1: Smart quotes in script blocks
for m in re.finditer(r'<script>(.*?)</script>', html, re.DOTALL):
    s = m.group(1)
    if s.strip().startswith('{'): continue  # skip JSON
    sq = sum(1 for c in s if ord(c) in (0x2018, 0x2019))
    if sq: errors.append(f'Smart quotes ({sq}个) at script pos {m.start()}')
# Check 2: onvoiceschanged outside IIFE
if re.search(r'\}\)\(\);\s*\n\s*//.*TTS', html):
    errors.append('TTS code outside IIFE scope')
if errors:
    for e in errors: print(f'FAIL: {e}')
    sys.exit(1)
else:
    print('PASS: All JS syntax checks passed')
"
```

#### 5.2 移动端功能验证（Critical — 手机用户核心场景）

在 Chrome DevTools 切换到 iPhone 14 (375×812) 视图，逐项检查：

| 检查项 | 预期结果 | 对应 Bug |
|--------|---------|---------|
| 点击 🔊 按钮 | 播放面板从底部滑入（非瞬间出现） | toggleCard 缺少移动端动画 |
| 面板宽度 | 100vw 贴边，底部对齐 | CSS mobile override 未生效 |
| 点击播放按钮 | `speechSynthesis.speaking === true` | TTS 守卫/初始化阻断 |
| 关闭按钮 | 面板向下滑出消失（有过渡） | 同上 |
| Console 错误数 | 0 | 5.1 中任一陷阱未修复 |

**toggleCard 必须包含移动端分支：**
```javascript
function toggleCard() {
  var hidden = card.classList.contains('hidden');
  var isMobile = window.innerWidth <= 768;
  if (hidden) {
    card.classList.remove('hidden');
    if (isMobile) { card.style.transform = 'translateY(0)'; }  // ← 必须
    if (currentIndex >= 0) scrollToCurrent();
  } else {
    if (isMobile) {                                              // ← 必须
      card.style.transform = 'translateY(100%)';
      setTimeout(function() { card.classList.add('hidden'); }, 300);
    } else { card.classList.add('hidden'); }
  }
}
```

#### 5.3 模板同步检查

每次修复 output 中的 bug 后，**必须同步到模板**：
- `templates/player-snippet.html` 是所有未来日报的源头
- 修改模板后验证：模板中不存在 5.1 和 5.2 中的任何已知问题

## 完成

五步完成后，告诉用户日报已生成：
- HTML 日报：`output/<date>-ai-daily-report.html`
- 历史索引：`output/index.html`
- 数据文件：`data/<date>-collector-results.json`、`data/<date>-narration.json`
- 质量检查：JS 零错误 + 移动端播放器可用

可以用浏览器打开 HTML 文件查看效果。建议在手机上实测朗读功能。
