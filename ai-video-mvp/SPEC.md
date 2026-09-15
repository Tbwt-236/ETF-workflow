# AI Video MVP — Formal Specification

> Status: **Implemented** under this directory (`ai-video-mvp/`)  
> Scope freeze: decisions locked in §1.3  
> Related idea: Spec-driven vertical short-drama assembly (still images + TTS + Ken Burns)

---

## 1. Product Spec

### 1.1 One-liner

A lightweight **later-stage assembler**: parse a pure Markdown episode spec, generate TTS per scene, pair each scene with a **manually supplied** still image, apply Ken Burns motion, and output one vertical MP4.

### 1.2 Goals

| ID | Goal |
|----|------|
| G1 | From one Markdown file + two scene images, produce a playable 9:16 MP4 |
| G2 | Voiceover length drives each scene’s on-screen duration |
| G3 | Static images feel slightly dynamic via Ken Burns (zoom/pan) |
| G4 | Failures are observable (logs); MVP success requires **both scenes** to assemble |

### 1.3 Locked decisions (MVP)

| Topic | Decision |
|-------|----------|
| Image source | **Manual / external tool** places `assets/images/{SceneID}.png` (or `.jpg`). Pipeline does **not** call image generators. `Visual Prompt` is documentation-only for humans/external tools. |
| Subtitles | **Out of scope** — no burn-in, no SRT. |
| Spec format | **Pure Markdown only** — no YAML/JSON sidecar as source of truth. |
| Success bar | Episode with **exactly 2 scenes** in the reference sample; **both scenes must succeed** (image + audio present and assembled). If either scene fails, the run is a **failure** (non-zero exit). |
| Voice | **Configurable** via Global Settings `Voice` (edge-tts voice id). Optional `Rate`. No hard-coded single voice in code beyond the sample file default. |

### 1.4 In scope

- Parse `specs/*.md` Global Settings + ordered scenes
- Async TTS → `assets/audio/{SceneID}.mp3`
- Load still + audio per scene; duration = audio length
- Fit to **1080×1920**; crop or pad as needed
- Ken Burns on each still
- Concatenate scenes → `output/final_video.mp4`
- CLI entry `run.py`: TTS then video build, with clear progress logs

### 1.5 Out of scope (explicit)

- Auto image generation / Midjourney / SD / API outpainting
- Subtitles, captions, karaoke timing
- BGM, SFX, multi-track mix
- Character consistency, lip-sync, face animate
- Multi-episode batch UI, web app, cloud queue
- Transitions beyond simple hard cut / concat
- YAML/JSON schema files as authoritative input

### 1.6 Success criteria (acceptance)

A run is **successful** only if all of the following hold:

1. TTS produced non-empty `assets/audio/S01.mp3` and `assets/audio/S02.mp3` for the reference episode.
2. Both `S01` and `S02` images exist under `assets/images/` (`.png` or `.jpg`).
3. `output/final_video.mp4` exists, is playable, resolution **1080×1920**, and contains **both** scenes in order.
4. Process exit code is `0`.

A run is **failed** (exit ≠ 0) if any scene is skipped due to missing image/audio, TTS fails for a non-empty Voiceover, or final write fails.

### 1.7 Non-goals for v1 UX

No GUI. Operator workflow:

1. Edit `specs/episode_01.md`
2. Drop `S01.png` / `S02.png` into `assets/images/`
3. `python run.py`
4. Open `output/final_video.mp4`

---

## 2. Data Spec (Pure Markdown)

### 2.1 File location

- Path: `specs/episode_01.md` (default; run from project root)
- Encoding: UTF-8
- Authority: this Markdown file is the **only** structured input

### 2.2 Document shape

```text
# <Episode title>          # H1 required; free text

## Global Settings         # H2 exact title (case-sensitive)
- **AspectRatio**: 9:16
- **Voice**: <edge-tts voice id>
- **Rate**: <+N% or -N% or +0%>

---                        # optional horizontal rule

### Scene NN               # H3; order in file = timeline order
- **SceneID**: S01
- **Visual Prompt**: <free text; unused by pipeline>
- **Voiceover**: <spoken text>
```

### 2.3 Global Settings fields

| Key | Required | Type | Rules |
|-----|----------|------|-------|
| `AspectRatio` | Yes | string | MVP must be `9:16`. Other values ⇒ parse error / fail. |
| `Voice` | Yes | string | edge-tts voice name, e.g. `zh-CN-YunxiNeural`. Passed through to TTS. |
| `Rate` | No | string | Default `+0%` if omitted. Format: `[+-]\d+%`. |

### 2.4 Scene fields

| Key | Required | Type | Rules |
|-----|----------|------|-------|
| `SceneID` | Yes | string | Pattern `S\d{2,}` recommended (`S01`, `S02`). Unique within file. Used as asset basename. |
| `Visual Prompt` | No | string | **Not consumed** by MVP code. Kept for human / external image tools. |
| `Voiceover` | Yes for success | string | If empty/missing ⇒ that scene cannot succeed ⇒ **run fails**. |

### 2.5 Reference fixture

See `specs/episode_01.md`.

### 2.6 Asset naming contract

| Asset | Path | Notes |
|-------|------|-------|
| Image | `assets/images/{SceneID}.png` **or** `{SceneID}.jpg` | Prefer `.png` if both exist. Operator supplies files. |
| Audio | `assets/audio/{SceneID}.mp3` | Written by TTS step. |
| Output | `output/final_video.mp4` | Overwrite on each successful build. |

---

## 3. Pipeline Spec

### 3.1 Layout

```text
ai-video-mvp/
├── SPEC.md
├── README.md
├── specs/
│   └── episode_01.md
├── assets/
│   ├── images/
│   └── audio/
├── scripts/
│   ├── spec_parser.py
│   ├── tts_generator.py
│   ├── video_builder.py
│   └── make_placeholders.py
├── tests/
├── output/
├── requirements.txt
└── run.py
```

### 3.2 Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Parse / validation error |
| 2 | TTS failure |
| 3 | Missing assets or video build failure |

---

## Changelog

| Date | Change |
|------|--------|
| 2026-08-26 | Initial formal Spec |
| 2026-08-26 | Moved under `ai-video-mvp/`; implementation approved |
| 2026-09-15 | Pipeline hardened (fixed-canvas Ken Burns, tests, placeholders) |
