# AI Video MVP — 现有内容总结与迁移说明

> 本文档汇总本对话产生的全部结论、路径迁移记录与当前可交付物，便于独立迁出或接手。  
> 权威工程规范见同目录 [SPEC.md](./SPEC.md)；日常用法见 [README.md](./README.md)。

---

## 1. 一句话结论

本项目是 **后期组装型** AI 短剧/漫剧 MVP：纯 Markdown 分集脚本 → `edge-tts` 配音 → 人工静帧 + Ken Burns → 竖屏 **1080×1920** MP4。  
**不做出图、不做字幕**；图片由人工/外部工具放入 `assets/images/`。

---

## 2. 对话决策冻结（必须遵守）

| 议题 | 锁定结论 |
|------|----------|
| 出图 | 人工/外部提供 `S0x.png` 或 `.jpg`；流水线不调用任何生图 API |
| Visual Prompt | 仅给人/外部工具参考，代码不消费 |
| 字幕 | 不做（无烧录、无 SRT） |
| 数据源 | **纯 Markdown**，无 YAML/JSON 权威旁路 |
| 成功标准 | 参考集两镜 **全部成功**；缺图/缺音 → 非 0 退出（不允许静默跳过） |
| Voice | Global Settings 可配 `Voice` / 可选 `Rate` |

相对最初 Cursor 提示词的关键变更：原稿「缺资产跳过并 warning」→ **已否决**，MVP 要求两镜都成功。

---

## 3. 路径迁移记录（本对话清理结果）

| 旧路径（已清除） | 新路径 / 状态 |
|------------------|---------------|
| 仓库根 `docs/ai-video-mvp-spec.md` | → `ai-video-mvp/SPEC.md` |
| 仓库根 `docs/` | **已删除**（目录不存在） |
| 对话产生的其它根级临时文件 | **无残留** |

**迁移原则**：与 AI Video MVP 相关的一切，只允许出现在 `ai-video-mvp/` 下；不要再写回仓库根 `docs/`。

### 整目录迁出（推荐）

将本目录整体复制到目标仓库或机器即可：

```bash
# 源：当前仓库
cp -a ai-video-mvp /path/to/destination/

cd /path/to/destination/ai-video-mvp
pip install -r requirements.txt
# 系统需有 ffmpeg
python3 run.py
```

迁出后可不依赖本仓库其它 ETF 相关代码；`ai-video-mvp/` 为自包含子工程。

---

## 4. 当前目录清单

```text
ai-video-mvp/
├── MIGRATION.md              ← 本文（总结与迁移）
├── SPEC.md                   ← 正式产品/数据/流水线规范
├── README.md                 ← 快速上手
├── requirements.txt          ← edge-tts, moviepy, Pillow, numpy, pytest
├── run.py                    ← 入口：先 TTS，再成片
├── .gitignore                ← 忽略 *.mp3 / final_video.mp4 / __pycache__
├── specs/
│   └── episode_01.md         ← 参考分集（2 镜中文旁白）
├── assets/
│   ├── images/               ← 人工静帧（含演示用 S01.png / S02.png）
│   └── audio/                ← TTS 输出（生成物，gitignore）
├── scripts/
│   ├── spec_parser.py        ← Markdown 解析与校验
│   ├── tts_generator.py      ← edge-tts 异步配音
│   ├── video_builder.py      ← Ken Burns + 1080x1920 拼接
│   └── make_placeholders.py  ← 演示占位图生成
├── tests/
│   ├── test_spec_parser.py
│   └── test_video_fit.py
└── output/                   ← final_video.mp4（生成物，gitignore）
```

---

## 5. 流水线摘要

```text
specs/episode_01.md
        │
        ▼
  spec_parser 解析 Global Settings + 有序 Scene
        │
        ▼
  tts_generator → assets/audio/{SceneID}.mp3
        │
        ▼
  video_builder
    · 读 assets/images/{SceneID}.png|.jpg
    · 时长 = 音频真实时长
    · 居中 cover 裁到 1080×1920
    · Ken Burns（zoom / pan，结束后裁回固定画幅）
    · 硬切拼接
        │
        ▼
  output/final_video.mp4
```

### 退出码

| Code | 含义 |
|------|------|
| 0 | 成功 |
| 1 | Spec 解析/校验失败 |
| 2 | TTS 失败 |
| 3 | 缺资产或成片失败 |

---

## 6. Markdown 数据契约（迁出时勿改字段名）

Global Settings（`## Global Settings`）：

- `AspectRatio`：必须 `9:16`
- `Voice`：必填，如 `zh-CN-YunxiNeural`
- `Rate`：可选，默认 `+0%`

每个 Scene（`### Scene NN`）：

- `SceneID`：必填，资产基名（如 `S01`）
- `Visual Prompt`：可选，不参与渲染
- `Voiceover`：必填且非空，否则整次运行失败

资产命名：

- 图：`assets/images/{SceneID}.png`（优先）或 `.jpg`
- 音：`assets/audio/{SceneID}.mp3`
- 片：`output/final_video.mp4`

---

## 7. 技术栈与系统依赖

| 项 | 说明 |
|----|------|
| Python | 3.10+ 推荐 |
| PyPI | `edge-tts`, `moviepy` 2.x, `Pillow`, `numpy` |
| 系统 | **ffmpeg** 必须在 `PATH` |
| 网络 | TTS 需可访问 edge-tts 服务 |

---

## 8. 验收与已验证结果

本地曾验证：

- `python3 -m pytest -q` → **8 passed**
- `python3 run.py` → 成功写出 MP4
- `ffprobe`：`H.264`，**1080×1920**，时长约 **10.5s**（随旁白长度变化）

迁入新环境后建议复跑：

```bash
cd ai-video-mvp
pip install -r requirements.txt
python3 -m pytest -q
python3 scripts/make_placeholders.py   # 若尚无真实分镜图
python3 run.py
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,codec_name \
  -of default=nw=1 output/final_video.mp4
```

负向用例（应非 0 退出）：

1. 删除 `assets/images/S02.png` 再跑  
2. 将某镜 `Voiceover` 置空再跑  

---

## 9. 明确不在 MVP 内（避免迁出后误扩范围）

- 自动出图 / Midjourney / SD  
- 字幕、BGM、转场特效  
- 角色一致性、口型、Web UI、批量队列  
- YAML/JSON 作为权威输入  

---

## 10. Git / PR 定位（便于对照）

| 项 | 值 |
|----|-----|
| 功能分支 | `cursor/ai-video-mvp-spec-2931` |
| 相对基线 | `master`（原 ETF 仓库；MVP 为新增子目录） |
| PR | https://github.com/Tbwt-236/ETF-workflow/pull/1 |

若只需漫剧管线、不需要 ETF API：迁出 `ai-video-mvp/` 到独立仓库即可，不必携带 `main.py` / `text2dsl` 等根目录代码。

---

## 11. 操作者最小路径（迁出后）

1. 编辑 `specs/episode_01.md`  
2. 放入真实 `S01.png` / `S02.png`  
3. `python3 run.py`  
4. 打开 `output/final_video.mp4`  

---

## Changelog（本文）

| 日期 | 说明 |
|------|------|
| 2026-09-16 | 根据对话全量内容整理迁移总结 MD，路径统一到 `ai-video-mvp/` |
