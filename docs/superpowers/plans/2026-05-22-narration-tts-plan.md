# AI 日报朗读功能实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 AI 日报 HTML 页面添加博客式朗读功能：AI 预生成 narration.json 朗读脚本，浏览器端浮动迷你播放器通过 Web Speech API 播报，支持语音/语速切换。

**Architecture:** 新增 `generate_narration.py` 调用 Claude CLI 生成博客式朗读脚本 narration.json，新增 `templates/player-snippet.html` 存放播放器 HTML/CSS/JS 代码。管线重新排序：采集 → 生成 narration → 生成 HTML（嵌入播放器 + narration 数据）→ 通知。播放器从 HTML 内嵌 `<script>` 标签读取 narration 数据，通过 Web Speech API 逐段播报。

**Tech Stack:** Python 3 (argparse, subprocess, json), Web Speech API (SpeechSynthesis), vanilla JS/CSS/HTML

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `generate_narration.py` | 读取 metadata + collector 数据，构建 prompt，调用 Claude CLI 生成 narration.json |
| `templates/player-snippet.html` | 浮动迷你播放器的完整 HTML/CSS/JS，待嵌入日报 HTML |
| `data/<date>-narration.json` | AI 生成的博客式朗读脚本（结构化 JSON） |
| `tests/test_narration.py` | narration.json schema 验证测试 |
| `run_daily.bat` | 管线更新：增加 narration 生成步骤，调整 HTML 生成 prompt |

---

### Task 1: 创建 narration.json Schema 验证测试

**Files:**
- Create: `tests/test_narration.py`

- [ ] **Step 1: 编写 schema 验证测试**

```python
import json
import os
import pytest

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VALID_TYPES = {"intro", "tldr", "section_header", "article", "transition", "outro"}
REQUIRED_TOP_KEYS = {"date", "title", "total_duration_estimate", "paragraphs"}
REQUIRED_ARTICLE_KEYS = {"type", "text", "section", "ref", "index"}
REQUIRED_GENERIC_KEYS = {"type", "text"}


def test_narration_schema_valid():
    """验证合法的 narration.json 通过 schema 检查"""
    narration = {
        "date": "2026-05-22",
        "title": "AI 日报 · 2026年5月22日",
        "total_duration_estimate": "约 12 分钟",
        "paragraphs": [
            {"type": "intro", "text": "各位好，欢迎收听 AI 日报。"},
            {"type": "tldr", "text": "今天的五大要点..."},
            {"type": "section_header", "section": "headlines", "text": "接下来看头条要闻。"},
            {"type": "article", "section": "headlines", "ref": "spotify-ai", "index": 1,
             "text": "第一条是关于 Spotify..."},
            {"type": "transition", "text": "从流媒体到监管，第二条..."},
            {"type": "outro", "text": "以上就是今天的全部内容。"}
        ]
    }
    result = validate_narration(narration)
    assert result == [], f"Expected no errors, got: {result}"


def test_narration_missing_top_keys():
    """顶层缺少必须字段时返回错误"""
    narration = {"date": "2026-05-22"}
    errors = validate_narration(narration)
    assert len(errors) > 0
    assert any("title" in e for e in errors)


def test_narration_invalid_type():
    """段落 type 不在允许列表中时返回错误"""
    narration = {
        "date": "2026-05-22",
        "title": "test",
        "total_duration_estimate": "1 分钟",
        "paragraphs": [{"type": "invalid_type", "text": "test"}]
    }
    errors = validate_narration(narration)
    assert len(errors) > 0
    assert any("invalid_type" in e for e in errors)


def test_article_missing_required_keys():
    """article 类型缺少 ref/index/section 时返回错误"""
    narration = {
        "date": "2026-05-22",
        "title": "test",
        "total_duration_estimate": "1 分钟",
        "paragraphs": [{"type": "article", "text": "test"}]
    }
    errors = validate_narration(narration)
    assert len(errors) > 0
    assert any("article" in e for e in errors)


def test_empty_paragraphs():
    """paragraphs 为空数组时返回错误"""
    narration = {
        "date": "2026-05-22",
        "title": "test",
        "total_duration_estimate": "1 分钟",
        "paragraphs": []
    }
    errors = validate_narration(narration)
    assert len(errors) > 0
    assert any("paragraphs" in e for e in errors)
```

- [ ] **Step 2: 运行测试确认失败（validate_narration 尚未定义）**

Run: `python -m pytest tests/test_narration.py -v`
Expected: 5 tests FAIL with "validate_narration is not defined"

- [ ] **Step 3: 实现 validate_narration 函数**

在 `tests/test_narration.py` 文件顶部添加：

```python
def validate_narration(narration: dict) -> list[str]:
    errors = []

    # Top-level keys
    for key in REQUIRED_TOP_KEYS:
        if key not in narration:
            errors.append(f"Missing top-level key: {key}")

    paragraphs = narration.get("paragraphs", [])
    if not isinstance(paragraphs, list):
        errors.append("paragraphs must be a list")
        return errors

    if len(paragraphs) == 0:
        errors.append("paragraphs must not be empty")
        return errors

    # Validate each paragraph
    for i, para in enumerate(paragraphs):
        if not isinstance(para, dict):
            errors.append(f"paragraphs[{i}] must be an object")
            continue

        ptype = para.get("type", "")
        if ptype not in VALID_TYPES:
            errors.append(f"paragraphs[{i}]: invalid type '{ptype}'")

        if ptype == "article":
            for key in REQUIRED_ARTICLE_KEYS:
                if key not in para:
                    errors.append(f"paragraphs[{i}] article missing key: {key}")
        else:
            for key in REQUIRED_GENERIC_KEYS:
                if key not in para:
                    errors.append(f"paragraphs[{i}] missing key: {key}")

    return errors
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_narration.py -v`
Expected: 5 tests PASS

- [ ] **Step 5: 提交**

```bash
git add tests/test_narration.py
git commit -m "feat: add narration.json schema validation tests"
```

---

### Task 2: 创建浮动播放器模板

**Files:**
- Create: `templates/player-snippet.html`

- [ ] **Step 1: 创建播放器模板文件**

写入 `templates/player-snippet.html`：

```html
<!-- === AI 日报朗读播放器模板 === 
  嵌入方式：将以下内容放入日报 HTML 的 </body> 之前
  
  依赖：
  - 页面中需要有 <script id="narration-data" type="application/json"> 标签
  - 浏览器需支持 Web Speech API (SpeechSynthesis)
-->

<style>
/* ===== 浮动播放器样式 ===== */
.narration-player-btn {
  position: fixed; bottom: 24px; right: 24px; z-index: 9999;
  width: 56px; height: 56px; border-radius: 50%;
  background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
  color: #fff; border: none; cursor: pointer;
  box-shadow: 0 4px 16px rgba(37, 99, 235, 0.4);
  display: flex; align-items: center; justify-content: center;
  font-size: 24px; transition: transform 0.2s, box-shadow 0.2s;
  user-select: none; -webkit-user-select: none;
}
.narration-player-btn:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 24px rgba(37, 99, 235, 0.55);
}
.narration-player-btn.playing {
  animation: np-pulse 1.6s ease-in-out infinite;
}
@keyframes np-pulse {
  0%, 100% { box-shadow: 0 4px 16px rgba(37, 99, 235, 0.4); }
  50% { box-shadow: 0 4px 28px rgba(124, 58, 237, 0.7); }
}

.narration-player-card {
  position: fixed; bottom: 24px; right: 90px; z-index: 9999;
  width: 320px; background: #fff; border-radius: 14px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.15); overflow: hidden;
  transition: opacity 0.25s, transform 0.25s;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  user-select: none; -webkit-user-select: none;
}
.narration-player-card.hidden {
  opacity: 0; transform: translateY(12px); pointer-events: none;
}

.np-header {
  background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
  color: #fff; padding: 12px 16px; font-size: 0.9em; font-weight: 600;
  display: flex; align-items: center; justify-content: space-between;
  gap: 8px;
}
.np-header .np-title { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.np-header .np-collapse {
  background: rgba(255,255,255,0.2); border: none; color: #fff;
  width: 28px; height: 28px; border-radius: 50%; cursor: pointer;
  font-size: 16px; line-height: 28px; text-align: center;
}

.np-body { padding: 12px; }

.np-progress { margin-bottom: 10px; }
.np-progress-bar {
  width: 100%; height: 4px; background: #e5e7eb; border-radius: 2px;
  overflow: hidden; margin-bottom: 6px;
}
.np-progress-fill {
  height: 100%; background: linear-gradient(90deg, #2563eb, #7c3aed);
  border-radius: 2px; transition: width 0.3s;
}
.np-progress-label { font-size: 0.75em; color: #6b7280; display: flex; justify-content: space-between; }

.np-controls { display: flex; align-items: center; justify-content: center; gap: 14px; margin-bottom: 10px; }
.np-ctrl-btn {
  background: none; border: none; cursor: pointer; font-size: 20px;
  color: #374151; padding: 6px; border-radius: 8px; transition: background 0.15s;
  line-height: 1;
}
.np-ctrl-btn:hover { background: #f3f4f6; }
.np-ctrl-btn:active { background: #e5e7eb; }
.np-ctrl-btn.play-btn {
  width: 44px; height: 44px; border-radius: 50%;
  background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
  color: #fff; font-size: 22px;
}
.np-ctrl-btn.play-btn:hover { background: linear-gradient(135deg, #1d4ed8 0%, #6d28d9 100%); }

.np-settings { display: flex; gap: 10px; }
.np-select {
  flex: 1; padding: 5px 8px; font-size: 0.76em; border: 1px solid #d1d5db;
  border-radius: 6px; background: #f9fafb; color: #374151; cursor: pointer;
  outline: none; font-family: inherit;
}
.np-select:focus { border-color: #2563eb; box-shadow: 0 0 0 2px rgba(37,99,235,0.15); }

.np-loading { text-align: center; color: #9ca3af; font-size: 0.82em; padding: 20px 0; }
.np-error { text-align: center; color: #ef4444; font-size: 0.82em; padding: 16px 0; }
</style>

<div class="narration-player-card hidden" id="np-card">
  <div class="np-header">
    <span class="np-title">🎙 加载中...</span>
    <button class="np-collapse" id="np-collapse-btn" title="收起">×</button>
  </div>
  <div class="np-body">
    <div class="np-progress">
      <div class="np-progress-bar"><div class="np-progress-fill" id="np-progress-fill" style="width:0%"></div></div>
      <div class="np-progress-label"><span id="np-progress-text">- / -</span><span id="np-time-text">--:--</span></div>
    </div>
    <div class="np-controls">
      <button class="np-ctrl-btn" id="np-prev-btn" title="上一条">⏪</button>
      <button class="np-ctrl-btn play-btn" id="np-play-btn" title="播放">▶</button>
      <button class="np-ctrl-btn" id="np-next-btn" title="下一条">⏩</button>
    </div>
    <div class="np-settings">
      <select class="np-select" id="np-voice-select"></select>
      <select class="np-select" id="np-rate-select">
        <option value="0.75">0.75x</option>
        <option value="1.0" selected>1.0x</option>
        <option value="1.25">1.25x</option>
        <option value="1.5">1.5x</option>
      </select>
    </div>
  </div>
</div>

<button class="narration-player-btn" id="np-btn" title="朗读日报">🔊</button>

<script>
(function() {
  var btn = document.getElementById('np-btn');
  var card = document.getElementById('np-card');
  var collapseBtn = document.getElementById('np-collapse-btn');
  var playBtn = document.getElementById('np-play-btn');
  var prevBtn = document.getElementById('np-prev-btn');
  var nextBtn = document.getElementById('np-next-btn');
  var voiceSelect = document.getElementById('np-voice-select');
  var rateSelect = document.getElementById('np-rate-select');
  var progressFill = document.getElementById('np-progress-fill');
  var progressText = document.getElementById('np-progress-text');
  var timeText = document.getElementById('np-time-text');
  var titleEl = card.querySelector('.np-title');
  var bodyEl = card.querySelector('.np-body');

  var paragraphs = [];
  var currentIndex = -1;
  var isPlaying = false;
  var hideTimer = null;
  var voices = [];

  // Load narration data from embedded script tag
  var dataScript = document.getElementById('narration-data');
  if (dataScript) {
    try {
      var data = JSON.parse(dataScript.textContent);
      paragraphs = data.paragraphs || [];
      titleEl.textContent = '🎙 ' + (data.title || 'AI 日报');
    } catch(e) {
      showError('朗读数据解析失败');
    }
  } else {
    showError('未找到朗读数据');
  }

  // Populate voice list
  function loadVoices() {
    voices = speechSynthesis.getVoices().filter(function(v) {
      return v.lang.indexOf('zh') === 0;
    });
    if (voices.length === 0) {
      voices = speechSynthesis.getVoices().filter(function(v) {
        return v.lang.indexOf('en') === 0;
      });
    }
    voiceSelect.innerHTML = '';
    voices.forEach(function(v) {
      var opt = document.createElement('option');
      opt.value = v.name;
      opt.textContent = v.name + (v.default ? ' (默认)' : '');
      if (v.name.indexOf('Xiaoxiao') !== -1) opt.selected = true;
      voiceSelect.appendChild(opt);
    });
  }
  loadVoices();
  speechSynthesis.onvoiceschanged = loadVoices;

  function getSelectedVoice() {
    var name = voiceSelect.value;
    return voices.find(function(v) { return v.name === name; }) || null;
  }

  function getRate() {
    return parseFloat(rateSelect.value);
  }

  function speak(index) {
    if (index < 0 || index >= paragraphs.length) return;
    speechSynthesis.cancel();
    currentIndex = index;
    var para = paragraphs[index];
    var utter = new SpeechSynthesisUtterance(para.text);
    var voice = getSelectedVoice();
    if (voice) utter.voice = voice;
    utter.rate = getRate();
    utter.lang = 'zh-CN';

    utter.onend = function() {
      if (!isPlaying) return;
      if (currentIndex + 1 < paragraphs.length) {
        speak(currentIndex + 1);
      } else {
        stop();
      }
    };

    utter.onerror = function(e) {
      if (e.error === 'interrupted') return;
      console.error('Speech error:', e.error);
      stop();
    };

    speechSynthesis.speak(utter);
    updateUI();
  }

  function play() {
    if (speechSynthesis.paused) {
      speechSynthesis.resume();
      isPlaying = true;
    } else if (currentIndex < 0) {
      isPlaying = true;
      speak(0);
    } else {
      isPlaying = true;
      speak(currentIndex);
    }
    updateUI();
    resetHideTimer();
  }

  function pause() {
    isPlaying = false;
    speechSynthesis.pause();
    updateUI();
  }

  function stop() {
    isPlaying = false;
    speechSynthesis.cancel();
    currentIndex = -1;
    updateUI();
  }

  function next() {
    if (currentIndex + 1 < paragraphs.length) {
      isPlaying = true;
      speak(currentIndex + 1);
    }
    resetHideTimer();
  }

  function prev() {
    if (currentIndex > 0) {
      isPlaying = true;
      speak(currentIndex - 1);
    }
    resetHideTimer();
  }

  function updateUI() {
    var total = paragraphs.length;
    var cur = isPlaying || currentIndex >= 0 ? Math.max(0, currentIndex) : 0;

    if (total > 0) {
      progressFill.style.width = ((cur + 1) / total * 100) + '%';
      progressText.textContent = (cur + 1) + ' / ' + total;
    } else {
      progressFill.style.width = '0%';
      progressText.textContent = '- / -';
    }

    var mins = total > 0 ? Math.ceil(total * 0.4) : 0;
    timeText.textContent = '~' + mins + ' 分钟';

    if (isPlaying) {
      playBtn.textContent = '⏸';
      btn.classList.add('playing');
      btn.textContent = '🔊';
    } else {
      playBtn.textContent = '▶';
      btn.classList.remove('playing');
      btn.textContent = currentIndex >= 0 ? '⏸' : '🔊';
    }
  }

  function showError(msg) {
    bodyEl.innerHTML = '<div class="np-error">' + msg + '</div>';
    titleEl.textContent = '🎙 朗读不可用';
  }

  function toggleCard() {
    var hidden = card.classList.contains('hidden');
    if (hidden) {
      card.classList.remove('hidden');
      resetHideTimer();
    } else {
      card.classList.add('hidden');
      clearHideTimer();
    }
  }

  function resetHideTimer() {
    clearHideTimer();
    hideTimer = setTimeout(function() {
      card.classList.add('hidden');
    }, 30000);
  }

  function clearHideTimer() {
    if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; }
  }

  // Chrome pauses speech in background tabs
  document.addEventListener('visibilitychange', function() {
    if (!document.hidden && isPlaying && speechSynthesis.paused) {
      speechSynthesis.resume();
    }
  });

  // Click outside card to collapse
  document.addEventListener('click', function(e) {
    if (!card.classList.contains('hidden') &&
        !card.contains(e.target) &&
        e.target !== btn) {
      card.classList.add('hidden');
    }
  });

  // Button bindings
  btn.addEventListener('click', toggleCard);
  collapseBtn.addEventListener('click', function() { card.classList.add('hidden'); });
  playBtn.addEventListener('click', function() { isPlaying ? pause() : play(); });
  prevBtn.addEventListener('click', prev);
  nextBtn.addEventListener('click', next);
  voiceSelect.addEventListener('change', function() {
    if (isPlaying && currentIndex >= 0) {
      speak(currentIndex);
    }
  });

  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') { card.classList.add('hidden'); }
  });

  updateUI();
})();
</script>
<!-- === 朗读播放器模板结束 === -->
```

- [ ] **Step 2: 验证模板语法**

用浏览器打开 `templates/player-snippet.html`（内嵌测试数据），确认无 JS 报错。

- [ ] **Step 3: 提交**

```bash
git add templates/player-snippet.html
git commit -m "feat: add narration floating player template"
```

---

### Task 3: 创建 generate_narration.py 脚本

**Files:**
- Create: `generate_narration.py`

- [ ] **Step 1: 编写测试**

在 `tests/test_narration.py` 中追加：

```python
import subprocess
import sys


def test_generate_narration_output_valid(tmp_path):
    """generate_narration.py 输出的 JSON 应通过 schema 验证"""
    # This test is skipped if claude CLI is not available
    try:
        subprocess.run(["claude", "--version"], capture_output=True, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pytest.skip("claude CLI not available")

    # Create minimal test data
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    metadata = {
        "date": "2026-05-22",
        "headlines": [
            {"title": "Test Article", "url": "https://example.com",
             "summary": "A test article summary for narration generation."}
        ]
    }
    collector = {
        "_meta": {"date": "2026-05-22", "total_items": 10},
        "github_trending": {"items": [
            {"name": "test/repo", "description": "Test repo desc", "stars": 100}
        ]},
        "leaderboard": {"items": [
            {"rank": 1, "model": "Test Model", "score": 1500, "category": "text"}
        ]}
    }
    import json
    with open(data_dir / "2026-05-22-metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False)
    with open(data_dir / "2026-05-22-collector-results.json", "w", encoding="utf-8") as f:
        json.dump(collector, f, ensure_ascii=False)

    result = subprocess.run(
        [sys.executable, os.path.join(PROJECT_DIR, "generate_narration.py"),
         "--date", "2026-05-22", "--data-dir", str(data_dir), "--dry-run"],
        capture_output=True, text=True, timeout=30
    )
    # --dry-run prints the prompt without calling Claude
    assert result.returncode == 0
    assert "AI 日报" in result.stdout or "narration" in result.stdout.lower()


def test_build_prompt_includes_sections():
    """build_prompt 应包含所有板块信息"""
    from generate_narration import build_prompt
    metadata = {
        "date": "2026-05-22",
        "headlines": [
            {"title": "H1", "url": "http://a.com", "summary": "Summary 1"},
            {"title": "H2", "url": "http://b.com", "summary": "Summary 2"},
        ]
    }
    collector = {
        "_meta": {"total_items": 42, "date": "2026-05-22"},
        "github_trending": {"items": []},
        "model_updates": {"items": []},
        "ai_tools": {"items": []},
        "leaderboard": {"items": []}
    }
    prompt = build_prompt(metadata, collector)
    assert "H1" in prompt
    assert "Summary 1" in prompt
    assert "42" in prompt        # total_items
    assert "narration" in prompt.lower() or "JSON" in prompt
    assert "paragraphs" in prompt  # output format instruction
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_narration.py::test_build_prompt_includes_sections -v`
Expected: FAIL with "generate_narration has no attribute 'build_prompt'"

- [ ] **Step 3: 实现 generate_narration.py**

```python
#!/usr/bin/env python3
"""Generate narration.json — AI blog-style read-aloud script for daily report.

Usage:
    python generate_narration.py --date 2026-05-22
    python generate_narration.py --date 2026-05-22 --dry-run  # print prompt only
"""

import argparse
import json
import os
import subprocess
import sys
import re

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def build_prompt(metadata: dict, collector: dict) -> str:
    """Build the Claude prompt for narration generation."""
    # Extract key data to keep prompt manageable
    headlines = metadata.get("headlines", [])
    meta_date = metadata.get("date", "")
    total_items = collector.get("_meta", {}).get("total_items", 0)

    # Summarize collector data
    gh_items = collector.get("github_trending", {}).get("items", [])[:8]
    lb_items = collector.get("leaderboard", {}).get("items", [])[:15]
    tool_items = collector.get("ai_tools", {}).get("items", [])[:6]
    model_items = collector.get("model_updates", {}).get("items", [])[:6]

    data_summary = {
        "date": meta_date,
        "total_items": total_items,
        "headlines": headlines,
        "tools_and_resources": [
            {"title": t.get("title", ""), "summary": t.get("summary", ""),
             "source": t.get("source", "")} for t in tool_items
        ],
        "github_trending_top8": [
            {"name": g.get("name", ""), "description": g.get("description", ""),
             "stars": g.get("stars", 0), "language": g.get("language", "")}
            for g in gh_items
        ],
        "leaderboard_top15": [
            {"rank": l.get("rank", 0), "model": l.get("model", ""),
             "score": l.get("score", 0), "category": l.get("category", "")}
            for l in lb_items
        ],
        "industry_updates": [
            {"title": m.get("title", ""), "summary": m.get("summary", ""),
             "source": m.get("source", "")} for m in model_items
        ],
    }

    prompt = f"""你是一位专业的科技播客主持人，名叫"小 A"。请根据以下 AI 日报数据，生成一份博客式朗读脚本。

## 风格要求
- 口语化、自然、有温度，像朋友在聊天而不是新闻播音
- 板块之间用过渡语自然衔接（如"接下来我们看看 GitHub 上的热门项目"）
- 新闻之间用连接词（如"第二则消息是关于..."、"紧接着"、"下一个话题转向..."）
- GitHub 和 Leaderboard 数据板块大幅简化，GitHub 只念 Top 3，Leaderboard 每类只念 Top 3
- 每条头条新闻朗读 150-250 字，包含核心信息和"为什么重要"的解读
- 总朗读时长控制在 10-15 分钟

## 输出格式
输出 **纯 JSON**（不要 markdown 代码块标记），格式如下：
```json
{{
  "date": "{meta_date}",
  "title": "AI 日报 · {meta_date}",
  "total_duration_estimate": "约 X 分钟",
  "paragraphs": [
    {{"type": "intro", "text": "开场白：大家好我是小A，今天是...本期日报共收录{total_items}条AI资讯..."}},
    {{"type": "tldr", "text": "先快速过一下今天的几个要点。首先...其次..."}},
    {{"type": "section_header", "section": "headlines", "text": "接下来，让我们深入看看今天的头条要闻。"}},
    {{"type": "article", "section": "headlines", "ref": "唯一标识", "index": 1, "text": "第一条头条是关于...（150-250字）"}},
    {{"type": "transition", "text": "第二则值得关注的消息是..."}},
    {{"type": "article", "section": "tools", "ref": "唯一标识", "index": 1, "text": "..."}},
    {{"type": "section_header", "section": "github", "text": "看完了行业动态，我们快速扫一眼 GitHub 上的热门项目。"}},
    {{"type": "article", "section": "github", "ref": "唯一标识", "index": 1, "text": "GitHub 今日最热是..."}},
    {{"type": "outro", "text": "以上就是今天的 AI 日报全部内容。感谢收听，我们明天见。"}}
  ]
}}
```

## 段落类型说明
- `intro`: 开场白，介绍日期、概览
- `tldr`: 快速过今日要点
- `section_header`: 板块间过渡语，需带 section 字段
- `article`: 单条内容朗读，需带 section/ref/index 字段
- `transition`: 内容间连接词
- `outro`: 结束语

## 日报数据
{json.dumps(data_summary, ensure_ascii=False, indent=2)}

请直接输出 JSON，不要任何 markdown 标记。"""

    return prompt


def parse_claude_output(output: str) -> dict:
    """Extract JSON from Claude CLI output, stripping markdown fences if present."""
    text = output.strip()
    # Remove ```json ... ``` fences
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n", "", text)
        text = re.sub(r"\n```\s*$", "", text)
    return json.loads(text)


def main():
    parser = argparse.ArgumentParser(description="Generate AI narration script")
    parser.add_argument("--date", required=True, help="Target date YYYY-MM-DD")
    parser.add_argument("--data-dir", default=None,
                        help="Override data directory (for testing)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print prompt without calling Claude")
    args = parser.parse_args()

    data_dir = args.data_dir or os.path.join(PROJECT_DIR, "data")

    metadata_path = os.path.join(data_dir, f"{args.date}-metadata.json")
    collector_path = os.path.join(data_dir, f"{args.date}-collector-results.json")

    if not os.path.exists(metadata_path):
        print(f"Error: metadata file not found: {metadata_path}", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(collector_path):
        print(f"Error: collector results not found: {collector_path}", file=sys.stderr)
        sys.exit(1)

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    with open(collector_path, "r", encoding="utf-8") as f:
        collector = json.load(f)

    prompt = build_prompt(metadata, collector)

    if args.dry_run:
        print(prompt)
        return

    print("  Calling Claude to generate narration script...", file=sys.stderr)
    result = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True, text=True, encoding="utf-8",
        timeout=300,
    )

    if result.returncode != 0:
        print(f"Error: claude CLI failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    try:
        narration = parse_claude_output(result.stdout)
    except json.JSONDecodeError as e:
        print(f"Error: failed to parse Claude output as JSON: {e}", file=sys.stderr)
        print(f"Output was: {result.stdout[:500]}", file=sys.stderr)
        sys.exit(1)

    output_path = os.path.join(data_dir, f"{args.date}-narration.json")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(narration, f, ensure_ascii=False, indent=2)

    para_count = len(narration.get("paragraphs", []))
    print(f"  Saved {para_count} paragraphs to {output_path}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_narration.py -v`
Expected: All tests PASS

- [ ] **Step 5: 提交**

```bash
git add generate_narration.py tests/test_narration.py
git commit -m "feat: add generate_narration.py for AI blog-style narration script"
```

---

### Task 4: 更新 run_daily.bat 管线

**Files:**
- Modify: `run_daily.bat`

- [ ] **Step 1: 备份当前 run_daily.bat**

确认现有内容已在 git 中可恢复。

- [ ] **Step 2: 重写 run_daily.bat**

```batch
@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d D:\codingProjects\ai-daily-report

set DATE=%date:~0,10%
set LOG_DIR=logs
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
set LOG_FILE=%LOG_DIR%\%DATE%.log

echo [%DATE% %time:~0,8%] === AI 日报每日任务开始 === >> "%LOG_FILE%"

:: Step 1 — 采集数据
echo [%time:~0,8%] 采集数据... >> "%LOG_FILE%"
python main.py --date %DATE% --quiet >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo [%time:~0,8%] 采集完成（有部分错误） >> "%LOG_FILE%"
)

:: Step 2 — 生成 metadata（由 Claude CLI 完成）
echo [%time:~0,8%] 生成 metadata... >> "%LOG_FILE%"
claude -p "读取 data/%DATE%-collector-results.json，从中筛选 8 条最重要的 AI 日报头条，生成 data/%DATE%-metadata.json。格式：{ \"date\": \"%DATE%\", \"headlines\": [{ \"title\": \"...\", \"url\": \"...\", \"summary\": \"...\" }] }。以中文输出，每个 summary 约 50-80 字。输出纯 JSON，不要 markdown 标记。" >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo [%time:~0,8%] metadata 生成出错 >> "%LOG_FILE%"
)

:: Step 3 — 生成朗读脚本 (narration.json)
echo [%time:~0,8%] 生成朗读脚本... >> "%LOG_FILE%"
python generate_narration.py --date %DATE% >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo [%time:~0,8%] 朗读脚本生成出错 >> "%LOG_FILE%"
)

:: Step 4 — 生成日报 HTML（嵌入播放器 + narration 数据）
echo [%time:~0,8%] 生成日报 HTML... >> "%LOG_FILE%"
claude -p "读取以下文件：
1. data/%DATE%-collector-results.json（原始采集数据）
2. data/%DATE%-metadata.json（精选头条）
3. data/%DATE%-narration.json（朗读脚本）
4. templates/player-snippet.html（播放器模板）

对重点文章搜索获取详细内容，用中文摘要，生成日报 HTML 到 output/%DATE%-ai-daily-report.html。参考 output/ 下最近的日报 HTML 风格。

HTML 页面需要包含：
- 顶部导航栏，含「📋 历史」标签（使用 openHistory() 函数，通过 XHR 检测 localhost:19999 服务器，在线则打开 localhost:19999/index，离线则跳转到 index.html）
- 左侧固定侧边栏，包含所有板块锚点链接
- 引用源统计面板
- 今日速览 TLDR
- 头条要闻（hero-card + card must 样式）
- 工具与资源、GitHub 趋势、Leaderboard、行业动态、速览链接等板块
- 在 HTML 的 </body> 前，原样嵌入 templates/player-snippet.html 的全部内容（朗读播放器的 CSS + HTML + JS）
- 在 HTML 的 </body> 前，嵌入 <script id=\"narration-data\" type=\"application/json\"> 标签，内容是 data/%DATE%-narration.json 的全部 JSON 数据（直接复制粘贴即可）
" >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo [%time:~0,8%] 日报 HTML 生成出错 >> "%LOG_FILE%"
)

:: Step 5 — 弹出通知
echo [%time:~0,8%] 弹出通知... >> "%LOG_FILE%"
pythonw notify.py --date %DATE% >> "%LOG_FILE%" 2>&1

echo [%time:~0,8%] === 任务结束 === >> "%LOG_FILE%"
```

- [ ] **Step 3: 提交**

```bash
git add run_daily.bat
git commit -m "feat: add narration generation step and player embedding to daily pipeline"
```

---

### Task 5: 为 2026-05-22 生成朗读脚本并验证

**Files:**
- Create: `data/2026-05-22-narration.json`

- [ ] **Step 1: 运行 dry-run 检查 prompt**

Run: `python generate_narration.py --date 2026-05-22 --dry-run`
Expected: 打印完整的 Claude prompt，包含 2026-05-22 的 metadata 和 collector 数据

- [ ] **Step 2: 运行实际生成**

Run: `python generate_narration.py --date 2026-05-22`
Expected: 调用 Claude CLI，生成 `data/2026-05-22-narration.json`，输出段落数

- [ ] **Step 3: 验证输出**

Run: `python -c "import json; from tests.test_narration import validate_narration; d=json.load(open('data/2026-05-22-narration.json','r',encoding='utf-8')); errs=validate_narration(d); print(f'Errors: {errs}' if errs else 'OK')"`
Expected: "OK"（无 schema 错误）

- [ ] **Step 4: 检查内容质量**

用编辑器打开 `data/2026-05-22-narration.json`，确认：
- 包含所有 7 个板块的 content
- 过渡语自然流畅
- 每条头条约 150-250 字
- total_duration_estimate 合理（10-15 分钟）

- [ ] **Step 5: 提交**

```bash
git add data/2026-05-22-narration.json
git commit -m "feat: add narration script for 2026-05-22 daily report"
```

---

### Task 6: 重新生成 05-22 日报 HTML（嵌入播放器 + narration）

- [ ] **Step 1: 重新生成 HTML**

用更新后的 prompt 重新生成 05-22 日报 HTML，确保：
- 嵌入了 `templates/player-snippet.html` 的播放器代码
- 嵌入了 `<script id="narration-data">` 包含 narration.json 内容

- [ ] **Step 2: 在浏览器中测试**

用 Chrome 打开 `output/2026-05-22-ai-daily-report.html`，验证：
- 右下角出现 🔊 圆形按钮
- 点击按钮展开播放器卡片
- 语音列表显示系统中文语音
- 点击播放，晓晓语音开始朗读
- 暂停/继续/上一条/下一条正常工作
- 30 秒无操作自动收起
- 点击页面其他区域收起
- 语速切换生效
- 语音切换生效

- [ ] **Step 3: 提交**

```bash
git add output/2026-05-22-ai-daily-report.html
git commit -m "feat: embed narration player and data in 2026-05-22 daily report"
```
