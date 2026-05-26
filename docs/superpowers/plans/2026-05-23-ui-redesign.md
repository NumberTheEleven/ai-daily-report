# UI 设计升级 — 柔蓝碧绿 · 温暖极简 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 AI 日报 UI 从冷色调海军蓝全面升级为暖蓝绿渐变（#2563eb → #05b6a2）配色，配合暖象牙白底、border-left 卡片、精致排版。

**Architecture:** 修改 3 个文件 — 日报 HTML（CSS 变量 + 所有组件样式）、播放器模板（颜色同步）、批处理脚本（生成 prompt 更新）。纯 CSS 重构，不改 HTML 结构或 JS 逻辑。

**Tech Stack:** CSS custom properties, linear-gradient, backdrop-filter, WebKit scrollbar pseudo-elements

---

### Task 1: 更新 CSS 变量（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:8-18`

- [ ] **Step 1: 替换 :root CSS 变量块**

将旧的冷色变量全部替换为暖蓝绿色系：

```css
  :root {
    --bg: #faf8f5; --card-bg: #fffdfb; --text: #111827; --text-secondary: #78716c;
    --text-muted: #9ca3af; --accent: #2563eb; --accent-green: #05b6a2; --accent-light: #e0f2fe;
    --border: #e7e5e4; --sidebar-w: 220px; --topbar-h: 52px;
    --tag-bg: #e0f2fe; --tag-text: #1d4ed8; --hot-bg: #fef2f2; --hot-text: #dc2626;
    --new-bg: #f0fdf4; --new-text: #16a34a; --hero-border: #05b6a2; --hero-bg: #f0fdfa;
    --must-bg: #fff7ed; --must-border: #ea580c; --must-text: #c2410c;
    --rec-bg: #f0fdfa; --rec-border: #05b6a2;
    --info-bg: #f8fafc; --info-border: #e2e8f0;
    --opinion-bg: #fefce8; --opinion-border: #d4a017;
  }
```

- [ ] **Step 2: 更新 body 背景色**

```css
  body { ... background: var(--bg); ... }
```
`--bg` 已改为 `#faf8f5`，此步骤无需额外操作（变量自动生效）。

- [ ] **Step 3: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: update CSS variables to warm blue-green palette"
```

---

### Task 2: 更新 Header + Sidebar CSS（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:21-27`

- [ ] **Step 1: 更新 header 渐变和阴影**

将 `.topbar` 的 background 和 box-shadow 从海军蓝改为蓝绿渐变：

```css
  .topbar { position: fixed; top: 0; left: 0; right: 0; z-index: 100; height: var(--topbar-h); background: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%); display: flex; align-items: center; justify-content: center; padding: 0 20px; box-shadow: 0 2px 8px rgba(37,99,235,0.2); }
```

- [ ] **Step 2: 更新侧边栏链接渐变色**

将 sidebar-nav 链接中的 `rgba(21,36,64,X)` 替换为 `rgba(37,99,235,X)`：

```css
  .sidebar-nav a { display: block; padding: 7px 16px 7px 20px; margin: 1px 0; font-size: 0.8em; color: var(--text-secondary); text-decoration: none; transition: all 0.15s; background: linear-gradient(90deg, rgba(37,99,235,0.04) 0%, rgba(37,99,235,0.01) 30%, transparent 100%); }
  .sidebar-nav a:hover { color: var(--text); background: linear-gradient(90deg, rgba(37,99,235,0.08) 0%, rgba(5,182,162,0.03) 35%, transparent 100%); }
  .sidebar-nav a.active { color: var(--text); background: linear-gradient(90deg, rgba(37,99,235,0.1) 0%, rgba(5,182,162,0.04) 40%, transparent 100%); font-weight: 600; }
```

- [ ] **Step 3: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: update header to blue-green gradient, sidebar to blue-green activation"
```

---

### Task 3: 更新卡片 CSS — border-left + 颜色 + hover（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:47-52` (card styles)
- Modify: `output/2026-05-23-ai-daily-report.html` (hero-card, card-why, card-quote)

- [ ] **Step 1: 替换 .card 基础样式 — border-top → border-left**

```css
  .card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 10px; padding: 18px 22px; margin-bottom: 14px; transition: box-shadow 0.2s, transform 0.2s; position: relative; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
  .card:hover { box-shadow: 0 3px 12px rgba(0,0,0,0.06); transform: translateY(-1px); }
```

注意：移除了旧的 `.card:hover { box-shadow: 0 2px 8px rgba(0,0,0,0.08); }`，增加了 transform。

- [ ] **Step 2: 替换卡片级别样式 — border-top → border-left**

```css
  .card.must { border-left: 3px solid var(--must-border); background: var(--card-bg); }
  .card.rec { border-left: 3px solid var(--rec-border); background: var(--card-bg); }
  .card.info { border-left: 3px solid var(--info-border); background: var(--card-bg); }
  .card.opinion { border-left: 3px solid var(--opinion-border); background: #fffdf7; }
```

- [ ] **Step 3: 更新 hero-card 样式**

```css
  .hero-card { border: 1px solid var(--border); border-left: 3px solid var(--hero-border); border-radius: 10px; padding: 20px 24px; margin-bottom: 16px; background: var(--card-bg); box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
  .hero-card:hover { box-shadow: 0 3px 12px rgba(0,0,0,0.06); transform: translateY(-1px); }
```

- [ ] **Step 4: 更新 card-why 背景色**

```css
  .card-why { background: var(--accent-light); border-radius: 6px; padding: 6px 10px; font-size: 0.83em; color: #1d4ed8; margin-top: 10px; }
  .card-why strong { color: #1e40af; }
```

- [ ] **Step 5: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: convert cards to border-left accent bars, add hover lift effect"
```

---

### Task 4: 更新 TL;DR、Section 标题、信源面板 CSS（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:36-45` (tldr, section-header)
- Modify: `output/2026-05-23-ai-daily-report.html:32` (src-panel)

- [ ] **Step 1: 更新 TL;DR 样式 — 蓝绿浅渐变代替 amber**

```css
  .tldr { background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 100%); border: 1px solid #a5f3fc; border-left: 3px solid #06b6d4; border-radius: 10px; padding: 14px 18px; margin-bottom: 20px; font-size: 0.85em; }
  .tldr .tldr-title { font-weight: 700; color: #0e7490; font-size: 0.9em; margin-bottom: 6px; display: flex; align-items: center; gap: 8px; }
  .tldr .tldr-title .tldr-time { font-weight: 400; font-size: 0.82em; color: #0891b2; }
  .tldr ul { list-style: none; }
  .tldr ul li { padding: 3px 0; color: #164e63; }
  .tldr ul li::before { content: "▸ "; color: #06b6d4; font-weight: 700; }
```

- [ ] **Step 2: 更新 section-header 样式 — 增加底部装饰线、增大字号**

```css
  .section-header { display: flex; align-items: center; gap: 10px; margin: 28px 0 14px; padding-bottom: 8px; border-bottom: 1px solid #f0ebe3; }
  .section-header h2 { font-size: 1.25em; font-weight: 700; color: var(--text); }
```

- [ ] **Step 3: 更新 src-panel 信源面板**

```css
  .src-panel { background: var(--card-bg); border: 1px solid var(--border); border-radius: 10px; padding: 12px 16px; margin-bottom: 16px; font-size: 0.8em; color: var(--text-secondary); display: flex; align-items: center; gap: 16px; flex-wrap: wrap; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
  .src-panel .src-stat .n { font-weight: 700; font-size: 1.1em; color: #2563eb; }
```

- [ ] **Step 4: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: update TL;DR to cyan-blue gradient, add section dividers, refresh src-panel"
```

---

### Task 5: 更新浮动按钮 + 滚动条 CSS（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:98-115` (back-to-top, scrollbar)
- The player button CSS is in the embedded template; it'll be handled in Task 7

- [ ] **Step 1: 更新 back-to-top 回到顶部按钮 hover 颜色**

```css
  .back-to-top:hover { color: #2563eb; box-shadow: 0 2px 8px rgba(0,0,0,0.1); transform: translateY(-1px); }
```

- [ ] **Step 2: 更新 scrollbar hover 颜色引用**

```css
  ::-webkit-scrollbar-thumb:hover { background: rgba(37,99,235,0.25); }
  html { scrollbar-width: thin; scrollbar-color: rgba(0,0,0,0.06) transparent; }
```

同时更新默认 thumb 透明度从 0.08 改为 0.06（更淡）：

```css
  ::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.06); border-radius: 3px; }
```

- [ ] **Step 3: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: update scrollbar and back-to-top button to blue accent"
```

---

### Task 6: 更新卡片内部元素排版（report HTML）

**Files:**
- Modify: `output/2026-05-23-ai-daily-report.html:53-71` (card-header, card-title, card-meta, card-summary, card-why, card-quote, reading-time)

- [ ] **Step 1: 更新卡片标题和元信息字号**

```css
  .card-title { font-weight: 700; font-size: 1.05em; line-height: 1.4; flex: 1; }
  .card-meta { display: flex; align-items: center; gap: 10px; font-size: 0.78em; color: var(--text-muted); margin-bottom: 6px; flex-wrap: wrap; }
  .card-summary { font-size: 0.9em; color: var(--text-secondary); line-height: 1.7; margin-top: 6px; }
```

- [ ] **Step 2: 更新标签颜色**

```css
  .card-tag { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75em; font-weight: 600; }
  .tag-must { background: var(--must-bg); color: var(--must-text); }
  .tag-rec { background: var(--rec-bg); color: #0f766e; }
  .tag-info { background: #f3f4f6; color: #6b7280; }
  .tag-ai { background: #fdf2f8; color: #be185d; }
  .tag-trad { background: #ecfdf5; color: #065f46; }
```

- [ ] **Step 3: 更新 gh-card 和 lb-table 中的 accent 色引用**

```css
  .src-panel .src-stat .n { font-weight: 700; font-size: 1.1em; color: #2563eb; }
  .lb-table .lb-score { font-weight: 600; color: #2563eb; }
```

- [ ] **Step 4: Commit**

```bash
git add output/2026-05-23-ai-daily-report.html
git commit -m "design: refine card typography, tag colors, and accent references"
```

---

### Task 7: 更新播放器模板 (player-snippet.html)

**Files:**
- Modify: `templates/player-snippet.html` (all color references)

颜色映射表：
| 旧值 | 新值 |
|------|------|
| `#152440` | `#2563eb` |
| `#1e3a5f` | `#05b6a2` |
| `rgba(21, 36, 64, X)` | `rgba(37, 99, 235, X)` |
| `rgba(21,36,64,X)` | `rgba(37,99,235,X)` |
| `#eef2ff` | `#e0f2fe` |
| `#1d4ed8` | `#2563eb` |

- [ ] **Step 1: 替换播放按钮颜色**

```css
.narration-player-btn {
  ...
  background: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%);
  ...
  box-shadow: 0 2px 8px rgba(37, 99, 235, 0.3);
  ...
}
.narration-player-btn:hover {
  ...
  box-shadow: 0 4px 16px rgba(37, 99, 235, 0.4);
}
@keyframes np-pulse {
  0%, 100% { box-shadow: 0 2px 8px rgba(37, 99, 235, 0.3); }
  50% { box-shadow: 0 2px 20px rgba(37, 99, 235, 0.5); }
}
```

- [ ] **Step 2: 替换播放卡片 header 颜色**

```css
.np-header {
  background: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%);
  ...
}
```

- [ ] **Step 3: 替换 current-info、play-btn、select focus、voice-badge、playlist 颜色**

```css
.np-current-info {
  ...
  border-left: 3px solid #05b6a2;
  ...
}
.np-current-info .np-section-badge {
  ...
  background: #e0f2fe; color: #2563eb;
  ...
}
```

```css
.np-ctrl-btn.play-btn {
  background: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%);
  color: #fff; box-shadow: 0 2px 8px rgba(37,99,235,0.3);
}
.np-ctrl-btn.play-btn:hover { opacity: 0.9; box-shadow: 0 4px 14px rgba(37,99,235,0.4); ... }
```

```css
.np-select:focus { border-color: #05b6a2; box-shadow: 0 0 0 2px rgba(37,99,235,0.15); }
```

```css
.np-voice-badge {
  background: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%);
  ...
}
```

```css
.np-playlist-item.active { background: #e0f2fe; }
.np-playlist-item.active .np-item-index { color: #05b6a2; font-weight: 700; }
```

```css
.np-vertical-progress {
  background: #05b6a2; ...
}
```

- [ ] **Step 4: Commit**

```bash
git add templates/player-snippet.html
git commit -m "design: sync player template colors to blue-green gradient"
```

---

### Task 8: 更新 run_daily.bat 生成 prompt

**Files:**
- Modify: `run_daily.bat:39-62`

- [ ] **Step 1: 替换「样式规范」段落**

将第 45-52 行替换为新的设计规范：

```bat
## 样式规范
- CSS 变量 --accent: #2563eb; --accent-green: #05b6a2; --accent-light: #e0f2fe; --bg: #faf8f5; --card-bg: #fffdfb
- header 渐变: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%)，阴影 0 2px 8px rgba(37,99,235,0.2)
- 侧边栏链接: 方形无边角、左侧紧贴边缘、横向渐变 background: linear-gradient(90deg, rgba(37,99,235,0.04) 0%, rgba(37,99,235,0.01) 30%, transparent 100%)，hover/active 加深，active 加 font-weight:600
- 卡片用 border-left 彩色侧边条区分级别（3px solid，must=#ea580c, rec=#05b6a2, info=#e2e8f0, opinion=#d4a017），圆角 10px，hover 阴影加深 + translateY(-1px)
- TL;DR 速览区: background: linear-gradient(135deg, #f0fdfa, #e0f2fe)，border: 1px solid #a5f3fc，border-left: 3px solid #06b6d4
- Section 标题: font-size 1.25em，底部 border-bottom: 1px solid #f0ebe3 装饰线
- 朗读按钮: linear-gradient(135deg, #2563eb 0%, #05b6a2 100%)，白色文字，圆角 50%，右下角固定，阴影 rgba(37,99,235,0.25)
- 自定义滚动条: ::-webkit-scrollbar width:6px, thumb rgba(0,0,0,0.06) 平时极淡融入背景 hover 时 rgba(37,99,235,0.25) 品牌色, Firefox scrollbar-width:thin scrollbar-color:rgba(0,0,0,0.06) transparent
- 回到顶部按钮: 圆形 36px、半透明白底、backdrop-filter blur、滚动 >400px 时显示、hover 变 #2563eb
- 次要文字颜色: #78716c (warm gray)，卡片标题 font-size: 1.05em，摘要 0.9em
```

- [ ] **Step 2: Commit**

```bash
git add run_daily.bat
git commit -m "design: update daily pipeline prompt with blue-green design spec"
```

---

### Task 9: 浏览器验证

- [ ] **Step 1: 启动 HTTP 服务器**

```bash
cd D:/codingProjects/ai-daily-report/output && python -m http.server 8766
```

- [ ] **Step 2: 用 Playwright 打开页面并截图**

使用 Playwright MCP 导航到 `http://localhost:8766/2026-05-23-ai-daily-report.html`，截取 fullPage 截图。

- [ ] **Step 3: 逐项检查**

检查清单：
- [ ] Header 显示蓝绿渐变、白色"AI 日报"文字
- [ ] 侧边栏链接为方形、激活态显示蓝绿渐变
- [ ] 卡片用 border-left 侧边条（橙红/碧绿/琥珀）
- [ ] 卡片 hover 有浮起效果
- [ ] TL;DR 为蓝绿浅渐变背景
- [ ] Section 标题有底部装饰线
- [ ] 播放按钮为蓝绿渐变圆按钮
- [ ] 回到顶部按钮显示正常
- [ ] 滚动条为极淡细条
- [ ] 移动端（≤768px）侧边栏隐藏

- [ ] **Step 4: 如有 bug，修复后重新验证**

---

### Task 10: 最终提交

- [ ] **Step 1: 确认所有文件已提交**

```bash
git status
git log --oneline -5
```

- [ ] **Step 2: 如果有遗漏，补充提交**
