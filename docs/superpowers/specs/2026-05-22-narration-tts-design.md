# AI 日报朗读功能设计文档

## 概述

为 AI 日报 HTML 页面添加朗读功能。由 AI 预生成博客式朗读脚本（narration.json），日报页面内嵌浮动迷你播放器，通过浏览器 Web Speech API 进行语音合成播报。女声优先，支持用户切换语音和语速。

## 技术选型

### TTS 引擎：Web Speech API (SpeechSynthesis)

- 零成本、零部署，浏览器内置
- Windows 10/11 Chrome/Edge 内置 Microsoft 神经语音
- 推荐默认语音：Microsoft Xiaoxiao（晓晓·女声），Edge "大声朗读"同款
- 支持离线使用（语音包本地安装）
- 备选：Microsoft Yaoyao（瑶瑶·女声）、Microsoft Yunxi（云溪·男声）

### 朗读脚本：AI 预生成 Narration JSON

- 由 AI 根据 metadata.json + collector-results.json 生成
- 博客叙述风格，含开场白、过渡语、结束语
- 结构化段落数组，每条带类型和元数据

## 架构

```
main.py 采集数据
    ↓
collector-results.json (原始数据)
    ↓
metadata.json (精选 + 摘要) [现有]
    ↓
ai-daily-report.html (日报页面) [现有]
    ↓
narration.json (朗读脚本) [新增]
    ← 日报 HTML 浮动播放器读取
```

## Narration JSON 数据结构

文件路径：`data/<date>-narration.json`

```json
{
  "date": "2026-05-22",
  "title": "AI 日报 · 2026年5月22日",
  "total_duration_estimate": "约 12 分钟",
  "paragraphs": [
    {
      "type": "intro",
      "text": "各位好，欢迎收听 AI 日报。今天是..."
    },
    {
      "type": "tldr",
      "text": "今天的五大要点：第一..."
    },
    {
      "type": "section_header",
      "section": "headlines",
      "text": "接下来，让我们深入看看今天的头条要闻。"
    },
    {
      "type": "article",
      "section": "headlines",
      "ref": "spotify-ai",
      "index": 1,
      "text": "第一篇头条是关于 Spotify..."
    },
    {
      "type": "transition",
      "text": "从流媒体音乐转向 AI 监管，第二条值得关注的是..."
    },
    {
      "type": "outro",
      "text": "以上就是今天的 AI 日报全部内容..."
    }
  ]
}
```

### 段落类型

| type | 用途 | 必须字段 |
|------|------|----------|
| `intro` | 开场白，日期、概览、欢迎语 | text |
| `tldr` | 今日速览博客化叙述 | text |
| `section_header` | 板块过渡语 | text, section |
| `article` | 单条新闻朗读文本，约 150-250 字 | text, section, ref, index |
| `transition` | 新闻间自然桥接 | text |
| `outro` | 结束语 | text |

## AI 脚本生成管线

### 输入

- `data/<date>-metadata.json`：精选标题 + 摘要
- `data/<date>-collector-results.json`：完整采集数据

### AI 职责

1. **博主风格**：口语化、自然、有温度，如朋友聊天
2. **过渡语生成**：板块间用"接下来我们看看"等自然过渡，新闻间用"第二条值得关注"等
3. **内容压缩**：每条新闻约 150-250 字朗读文本，保留核心信息和"为什么重要"
4. **数据板块简化**：GitHub 趋势念 Top 3（含仓库名和简短描述），Leaderboard 念每类 Top 3（含名次和模型名）
5. **时长估计**：按中文约 250 字/分钟估算 total_duration_estimate

### 触发方式

- 手动：`python generate_narration.py --date 2026-05-22`
- 自动：整合进 `run_daily.bat`，在 HTML 生成之后执行

### 脚本文件

- 新建 `generate_narration.py`：调用 AI（Claude API）生成 narration.json

## 浮动迷你播放器

### 位置

日报 HTML 页面右下角浮动组件。

### 收起状态

圆形按钮 56×56，显示 🔊 图标。

### 展开状态

点击展开为 320×200 卡片，包含：

- 标题行：🎙 AI 日报 · 2026年5月22日
- 进度条：当前段落 / 总段落数 + 时间进度
- 控制按钮：⏪ 上一条 / ▶⏸ 播放暂停 / ⏩ 下一条
- 语速选择：0.75x / 1.0x / 1.25x / 1.5x
- 语音选择：列出系统所有 `lang=zh-CN` 的语音

### 交互

- 30 秒无操作自动收起为圆形按钮
- 点击页面其他区域收起
- 状态图标：⏳ 加载中 / ▶ 就绪 / ⏸ 暂停中 / 🔊 播放中（脉动动画）

## 播放引擎

### 核心类：NarrationPlayer

```
NarrationPlayer
├── load(url)           ← fetch narration.json
├── play() / pause()   
├── next() / prev()     ← 按 paragraph 跳转
├── setVoice(voice)     ← 切换语音
├── setRate(rate)       ← 调速
└── onUpdate(cb)        ← 状态回调 → 更新 UI
```

### 播放逻辑

- 逐段播放，每段的 SpeechSynthesisUtterance.onend 触发下一段
- 暂停用 speechSynthesis.pause() / resume()
- 每段播放前应用当前 voice 和 rate 设置
- 处理 Chrome 后台页面自动暂停：监听 visibilitychange 事件恢复

## 涉及文件

| 操作 | 文件 | 说明 |
|------|------|------|
| 新建 | `generate_narration.py` | AI 生成朗读脚本 |
| 修改 | `run_daily.bat` | 增加 narration 生成步骤 |
| 修改 | 日报 HTML 模板（AI Prompt） | 嵌入播放器 HTML + CSS + JS |
| 新建 | `data/<date>-narration.json` | 每期朗读脚本 |

## 不涉及

- 不需要后端服务器
- 不需要第三方 API key
- 不需要修改通知弹窗
- 不需要修改 main.py 采集管线
