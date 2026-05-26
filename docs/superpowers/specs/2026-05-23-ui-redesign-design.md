# UI 设计升级 — 柔蓝碧绿 · 温暖极简

**日期**: 2026-05-23
**状态**: 已确认
**目标**: 全面升级 AI 日报的 UI 设计，从冷色调海军蓝转向温暖活力的蓝绿配色，同时提升排版、卡片、交互细节的设计感。

---

## 1. 设计方向

- **设计语言**: 精致极简（克制、细节驱动）
- **配色调性**: 清新、活力、温暖 — 每天打开有期待感
- **主渐变**: `#2563eb` → `#05b6a2`（柔蓝 → 碧绿）

---

## 2. 配色系统（CSS 变量）

```css
:root {
  --bg: #faf8f5;              /* 暖象牙白页面背景 */
  --card-bg: #fffdfb;         /* 微暖卡片底色 */
  --text: #111827;            /* 主文字 */
  --text-secondary: #78716c;  /* 次要文字（warm gray） */
  --text-muted: #9ca3af;      /* 辅助文字 */
  --accent: #2563eb;          /* 品牌蓝 */
  --accent-green: #05b6a2;    /* 品牌绿 */
  --accent-light: #e0f2fe;    /* 浅蓝底 */
  --border: #e7e5e4;          /* 暖灰边框 */
  --sidebar-w: 220px;
  --topbar-h: 52px;

  /* 卡片级别色 */
  --must-border: #ea580c;     /* 必读橙红 */
  --must-bg: #fff7ed;
  --must-text: #c2410c;
  --rec-border: #05b6a2;      /* 推荐碧绿 */
  --rec-bg: #f0fdfa;
  --rec-text: #0f766e;
  --info-border: #e2e8f0;     /* 通用灰 */
  --info-bg: #f8fafc;
  --opinion-border: #d4a017;  /* 观点琥珀金 */
  --opinion-bg: #fefce8;
  --opinion-text: #92400e;

  /* 标签 */
  --tag-bg: #e0f2fe;
  --tag-text: #1d4ed8;
  --hot-bg: #fef2f2;
  --hot-text: #dc2626;
}
```

---

## 3. Header 导航栏

- **渐变**: `linear-gradient(135deg, #2563eb, #05b6a2)`
- **高度**: 52px
- **阴影**: `0 2px 8px rgba(37,99,235,0.2)`
- **品牌字**: `font-weight: 600`, `color: #fff`, `letter-spacing: -0.3px`
- **布局**: 居中，无 Tab 或按钮
- **品牌名**: 「AI 日报」（无 emoji）

---

## 4. 侧边栏

- **位置**: `position: fixed; top: 52px; left: 0; bottom: 0;`
- **宽度**: 220px
- **背景**: transparent（浮层，不影响主内容居中）
- **链接**: 方形、无边角、左侧紧贴边缘
  - 默认: `background: linear-gradient(90deg, rgba(37,99,235,0.04), transparent)`
  - Hover: `background: linear-gradient(90deg, rgba(37,99,235,0.08), rgba(5,182,162,0.03) 40%, transparent)`
  - 激活: `background: linear-gradient(90deg, rgba(37,99,235,0.1), rgba(5,182,162,0.04) 40%, transparent); font-weight: 600`
- **字号**: 0.8em · `padding: 7px 16px 7px 20px`
- **导航项**: 平铺，不分组（无"核心/详情"等标签）
- **交互**: Scroll spy（基于 scroll + requestAnimationFrame）

---

## 5. 内容卡片

### 级别区分（border-left 侧边条）

| 级别 | border-left | 背景 | 标签样式 |
|------|------------|------|---------|
| 必读 | 3px solid #ea580c | #fffdfb | bg #fff7ed, text #c2410c |
| 推荐 | 3px solid #05b6a2 | #fffdfb | bg #f0fdfa, text #0f766e |
| 通用 | 3px solid #05b6a2 | #fffdfb | bg #f0fdfa, text #0f766e |
| 观点 | 3px solid #d4a017 | #fffdf7 | bg #fefce8, text #92400e |

### 样式参数

- **圆角**: 10px
- **内边距**: 18px 22px
- **间距**: margin-bottom: 14px
- **默认阴影**: `0 1px 2px rgba(0,0,0,0.03)`
- **Hover 阴影**: `0 3px 12px rgba(0,0,0,0.06)` + `transform: translateY(-1px)`
- **Hero 卡片** (必读头条): 同样样式但 padding 略大 (20px 24px)，标题 1.15em

### 卡片内部元素

- **标题**: 1.05em · font-weight 700 · line-height 1.4
- **元信息行**: 0.78em · color #9ca3af · 标签 + 来源 + 时间
- **摘要**: 0.9em · color #78716c · line-height 1.7
- **Why 框**: bg #e0f2fe · border-radius 6px · 蓝绿色文字
- **引用框**: bg #fefce8 · border-left 3px solid #eab308 · 斜体

---

## 6. TL;DR 速览区

- **背景渐变**: `linear-gradient(135deg, #f0fdfa, #e0f2fe)`
- **边框**: 1px solid #a5f3fc
- **左侧强调条**: 3px solid #06b6d4
- **标题色**: #0e7490
- **正文色**: #164e63
- **圆角**: 10px
- **列表样式**: ▸ 箭头，color #06b6d4

---

## 7. 信源面板 (src-panel)

- **背景**: #fff
- **边框**: 1px solid #e7e5e4
- **圆角**: 10px
- **内容**: 统计数字（蓝绿色高亮）+ 日期，横排 pill 式布局

---

## 8. 浮动按钮

### 朗读播放按钮
- 48px 圆，`position: fixed; bottom: 24px; right: 24px; z-index: 9999`
- **渐变**: `linear-gradient(135deg, #2563eb, #05b6a2)`
- **阴影**: `0 2px 10px rgba(37,99,235,0.25)`
- **图标**: ▶ 白色 20px
- **Hover**: `transform: scale(1.06)` + 阴影加深
- **播放中**: pulse 动画（阴影呼吸）

### 回到顶部按钮
- 36px 圆，`position: fixed; bottom: 88px; right: 24px; z-index: 9998`
- **背景**: `rgba(255,255,255,0.78)` + `backdrop-filter: blur(10px)`
- **边框**: 1px solid rgba(0,0,0,0.06)
- **图标**: ↑ · color #78716c
- **Hover**: color → #2563eb
- **显示条件**: 页面滚动 > 400px

---

## 9. Section 标题

- **布局**: flex · align-items: center · gap: 8px
- **字号**: 1.25em · font-weight 700
- **底部装饰线**: `border-bottom: 1px solid #f0ebe3` · padding-bottom: 8px
- **间距**: margin: 28px 0 14px
- **图标**: 1.1em emoji
- **计数**: 0.78em · color #9ca3af

---

## 10. 滚动条

```css
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.06); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(37,99,235,0.25); }
html { scrollbar-width: thin; scrollbar-color: rgba(0,0,0,0.06) transparent; }
```

---

## 11. 排版

| 元素 | 规格 |
|------|------|
| 正文字号 | 15px · line-height 1.75 |
| 字体栈 | -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif |
| Section 标题 | 1.25em · font-weight 700 |
| 卡片标题 | 1.05em · line-height 1.4 |
| 摘要文字 | 0.9em · color #78716c |
| 元信息 | 0.78em · color #9ca3af |

---

## 12. 布局

- **主内容区**: `margin: 0 auto; max-width: 820px; padding: 20px 28px 60px`
- **侧边栏**: fixed 浮层，不影响主内容全宽度居中
- **移动端** (@media max-width: 768px):
  - 侧边栏隐藏
  - 主内容区 `margin: 0; padding: 16px`
  - 双列网格变为单列

---

## 13. 交互细节

- **Card hover**: 阴影加深 + 微上浮 `translateY(-1px)`
- **链接 hover**: color 过渡到 accent #2563eb
- **侧边栏 Scroll Spy**: scroll 事件 + requestAnimationFrame，找最后一个 `getBoundingClientRect().top <= topbarH + 16` 的区块
- **回到顶部**: `window.scrollTo({ top: 0, behavior: 'smooth' })`

---

## 14. 实现范围

### 修改文件
1. `output/2026-05-23-ai-daily-report.html` — 完整应用新设计
2. `templates/player-snippet.html` — 同步播放器配色
3. `run_daily.bat` — 更新 Claude 生成 prompt 中的样式规范

### 不修改
- `generate_index.py` / `generate_narration.py` / `setup_scheduler.ps1` — 与 UI 无关
- 数据结构 / JSON schema — 不变
