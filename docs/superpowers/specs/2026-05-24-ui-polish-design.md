# UI 细节优化 — 侧边栏 / 锚点 / 播放列表 / 更多朗读

**日期**: 2026-05-24
**状态**: 已确认

---

## 1. 侧边栏位置调整

**现状**: `.sidebar { left: 0 }` 贴屏幕左边缘，与居中主内容区之间有大量空白。

**改动**: 侧边栏右边缘紧靠主内容左边缘，留 24px 间隙。

```css
.sidebar {
  left: calc((100vw - 820px) / 2 - var(--sidebar-w) - 24px);
}

@media (max-width: 1150px) {
  .sidebar { left: 8px; }
}
```

窄屏触发点：`(max-width: 1150px)` 即主内容可达区域开始收缩时，回退到贴左边缘 8px。

涉及文件：`templates/player-snippet.html`（全局样式嵌入在此处），`prompts/daily-prompt.txt`（布局规范中更新 sidebar 的 left 描述）。

---

## 2. 朗读播放器锚点跳转

**现状**: 播放器点击标题调用 `scrollPageToAnchor(index)`，用 `para.ref` 找 `getElementById`。部分文章卡片没有对应 `id`，跳转失败。

**改动**: 在 HTML 生成 prompt 中强制要求每张文章卡片设置 `id` 属性，值与 `narration.json` 对应段落的 `ref` 一致。

在 `prompts/daily-prompt.txt` 的内容质量要求中新增：
```
- **锚点对齐**：每张文章卡片（头条/观点/工具/GitHub/排行榜）的容器元素必须添加 id 属性，id 值必须与 narration.json 中对应 article 段落的 ref 字段完全一致。section_header 对应的 section 区域必须添加 id="sec-<section>"。确保播放器点击标题可以精确跳转。
```

不做兜底模糊匹配，保持逻辑简洁。

涉及文件：`prompts/daily-prompt.txt`。

---

## 3. 播放列表自动滚动

**现状**: `scrollToCurrent()` 使用 `block: 'nearest'`，只有当前项超出可视区域才滚，导致当前项常驻底部。

**改动**: 计算精确滚动位置，使当前项始终保持在列表视口 ~25% 处（上方约 3 个历史项可见，下方约 5-6 个后续项可见）。

```javascript
function scrollToCurrent() {
  var pos = getItemPos(currentIndex);
  if (pos < 0) return;
  var el = itemEls[pos];
  if (!el) return;

  var container = playlistEl;
  var containerHeight = container.clientHeight;
  var elTop = el.offsetTop;

  var targetScroll = elTop - containerHeight * 0.25;
  container.scrollTo({ top: Math.max(0, targetScroll), behavior: 'smooth' });
}
```

替换原有的 `el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })`。

涉及文件：`templates/player-snippet.html`。

---

## 4. "更多"板块加入朗读稿

**现状**: narration 生成不包含 `links`（更多）section 数据，播放器 playlist 中无此板块条目。

**改动**:

**A. `generate_narration.py`**:
- `build_prompt()` 的数据汇总中加入 `links` section
- `_summarize_items` 对 links 保留 `["title", "url"]`，但 url 发送前去掉（朗读不需要）
- 提示词中增加要求：为"更多"板块生成简短 article 段落，每条只读标题（30-50 字），不展开详细解读

**B. `templates/player-snippet.html`**:
- `SECTION_LABELS` 新增 `'links': '更多'`

涉及文件：`generate_narration.py`、`templates/player-snippet.html`。

---

## 涉及文件汇总

| 文件 | 改动 |
|------|------|
| `templates/player-snippet.html` | sidebar CSS、scrollToCurrent()、SECTION_LABELS |
| `prompts/daily-prompt.txt` | sidebar 布局描述更新、锚点对齐要求 |
| `generate_narration.py` | build_prompt() 加入 links 数据与提示词 |
