# AI Video MVP — Formal Specification

> Status: **Draft for review** — do not implement until this document is accepted.  
> Scope freeze date: decisions locked in §1.3  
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

> Note: “skip with warning” from the original draft is **rejected** for MVP acceptance. Missing assets ⇒ fail the run. Warnings may still be logged before exit.

### 1.7 Non-goals for v1 UX

No GUI. Operator workflow:

1. Edit `specs/episode_01.md`
2. Drop `S01.png` / `S02.png` into `assets/images/`
3. `python run.py`
4. Open `output/final_video.mp4`

---

## 2. Data Spec (Pure Markdown)

### 2.1 File location

- Path: `ai-video-mvp/specs/episode_01.md` (MVP may support a single path argument later; default this file)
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

Unrecognized keys: ignore with a log warning (forward compatible).

### 2.4 Scene fields

| Key | Required | Type | Rules |
|-----|----------|------|-------|
| `SceneID` | Yes | string | Pattern `S\d{2,}` recommended (`S01`, `S02`). Unique within file. Used as asset basename. |
| `Visual Prompt` | No | string | **Not consumed** by MVP code. Kept for human / external image tools. |
| `Voiceover` | Yes for success | string | If empty/missing ⇒ that scene cannot succeed ⇒ **run fails**. |

Scene count for reference episode: **exactly 2**. Parser should still read N scenes in order; acceptance test uses 2. If N ≠ 2 in the reference fixture, treat as fixture error.

### 2.5 List item parsing rules

- Lines under Global Settings / Scene are Markdown list items: `- **Key**: value`
- Key match: trim; case-sensitive on the bold key text as written above
- Value: trim; may contain commas, CJK, punctuation
- Blank Voiceover (value empty after trim) ⇒ invalid for MVP success

### 2.6 Reference fixture content

Populate `specs/episode_01.md` exactly as:

```text
# Episode 01: MVP Test

## Global Settings
- **AspectRatio**: 9:16
- **Voice**: zh-CN-YunxiNeural
- **Rate**: +0%

---

### Scene 01
- **SceneID**: S01
- **Visual Prompt**: cinematic lighting, a mysterious cybernetic girl standing in rainy neon street, 8k, photorealistic --ar 9:16 --v 6.0
- **Voiceover**: 当所有人都在逃离这座城市的时候，她却做出了相反的决定。

### Scene 02
- **SceneID**: S02
- **Visual Prompt**: close up shot of a glowing blue data chip in hand, intense atmosphere --ar 9:16 --v 6.0
- **Voiceover**: 因为她手里握着的，是唯一能重启世界的密钥。
```

### 2.7 Asset naming contract

| Asset | Path | Notes |
|-------|------|-------|
| Image | `assets/images/{SceneID}.png` **or** `{SceneID}.jpg` | Prefer `.png` if both exist. Operator supplies files. |
| Audio | `assets/audio/{SceneID}.mp3` | Written by TTS step. |
| Output | `output/final_video.mp4` | Overwrite on each successful build. |

Images are **inputs**, not generated. Sample repo may ship placeholder images or document that CI needs fixtures; production demo requires real stills matching Visual Prompt intent.

---

## 3. Pipeline Spec

### 3.1 Target layout

```text
ai-video-mvp/
├── specs/
│   └── episode_01.md
├── assets/
│   ├── images/          # operator-supplied S01.png, S02.png
│   └── audio/           # generated S01.mp3, S02.mp3
├── scripts/
│   ├── tts_generator.py
│   └── video_builder.py
├── output/
├── requirements.txt
└── run.py
```

### 3.2 Stage A — TTS (`scripts/tts_generator.py`)

**Input:** episode Markdown  
**Output:** `assets/audio/{SceneID}.mp3` per scene  

Behavior:

1. Parse Global `Voice`, `Rate`, and ordered scenes.
2. For each scene with non-empty Voiceover, call `edge-tts` asynchronously; write MP3.
3. Empty Voiceover ⇒ log error and **fail stage** (do not silently skip).
4. Optional: if MP3 already exists and content hash/policy says keep, may skip regenerate — **default MVP: always regenerate** for simplicity (document in README).
5. Network/TTS API failure ⇒ fail stage, non-zero exit.

### 3.3 Stage B — Video (`scripts/video_builder.py`)

**Input:** same Markdown + images + audio  
**Output:** `output/final_video.mp4`  

Behavior:

1. Parse scene order from Markdown.
2. For each scene:
   - Resolve image (`.png` then `.jpg`); missing ⇒ **fail**
   - Resolve audio MP3; missing ⇒ **fail**
   - Duration = actual audio duration (seconds)
   - Fit frame to 1080×1920 (cover-crop preferred; letterbox/pillarbox acceptable if documented consistently — **prefer center-crop cover**)
   - Apply Ken Burns: subtle zoom-in **or** slow pan; magnitude small (e.g. end scale ≈ 1.05–1.10); must not reveal empty canvas
3. Concatenate clips in scene order (hard cut).
4. Write H.264 MP4 (ffmpeg via moviepy), audio AAC or mp3-compatible as moviepy default allows; target 1080×1920.
5. No subtitles layer.

### 3.4 Stage C — Orchestration (`run.py`)

```text
log "Starting TTS..."
run tts_generator → must exit 0
log "Building Video..."
run video_builder → must exit 0
log "Done: output/final_video.mp4"
```

If TTS fails, do **not** run video builder.

### 3.5 Dependencies (`requirements.txt`)

Pin practical versions at implement time. Include:

- `edge-tts`
- `moviepy`
- `Pillow`
- `numpy`

Do **not** list `asyncio` (stdlib). Document system dependency: **ffmpeg** on PATH.

### 3.6 Ken Burns parameters (normative defaults)

| Param | Default | Notes |
|-------|---------|-------|
| Mode | zoom-in | Alternate pan optional per scene index |
| End scale | 1.08 | Relative to fitted frame |
| Easing | linear | Sufficient for MVP |
| Direction | center-weighted | Avoid edge clipping surprises |

Exact implementation may vary; visual result must be “subtle motion,” not aggressive whip-zoom.

### 3.7 Logging

- Progress: stage start/end, per-scene TTS/build
- Errors: missing file paths, parse errors, TTS exceptions
- Final line on success: absolute or repo-relative path to `final_video.mp4`

### 3.8 Exit codes

| Code | Meaning |
|------|---------|
| 0 | Both scenes TTS + both scenes in final video |
| 1 | Parse error / validation error |
| 2 | TTS failure |
| 3 | Missing assets or video build failure |

(Implementers may collapse to single non-zero; prefer distinct codes above.)

---

## 4. Tech stack

| Layer | Choice |
|-------|--------|
| Language | Python 3.10+ recommended |
| TTS | `edge-tts` |
| Edit | `moviepy` + system `ffmpeg` |
| Imaging | Pillow / numpy as needed by moviepy |

---

## 5. Verification plan (when implementation is approved)

1. Place two valid 9:16 (or any) stills as `S01.png`, `S02.png`.
2. Run `python run.py` from `ai-video-mvp/`.
3. Confirm logs show TTS then Build.
4. Confirm `ffprobe` (or player) shows 1080×1920 and duration ≈ sum of both MP3 lengths.
5. Negative test: remove `S02.png` → expect non-zero exit and no “successful” claim.
6. Negative test: empty Voiceover on S01 → expect fail at TTS/validation.

---

## 6. Open items (non-blocking for MVP code later)

| ID | Item | Default if unspecified |
|----|------|------------------------|
| O1 | moviepy 1.x vs 2.x | Prefer whichever is stable at install time; pin in requirements |
| O2 | Regenerate TTS always vs cache | Always regenerate |
| O3 | Image `.webp` support | Not in MVP |
| O4 | CLI `--spec path` | Nice-to-have; default `specs/episode_01.md` |

---

## 7. Approval gate

Implementation (creating `ai-video-mvp/` code tree from this Spec) starts only after explicit approval of this document.

**Locked inputs from product owner:**

- Images: manual / external  
- No subtitles  
- Pure Markdown  
- Both scenes must succeed  
- Voice configurable via Global Settings  

---

## Changelog

| Date | Change |
|------|--------|
| 2026-08-26 | Initial formal Spec from idea draft + decision lock |
