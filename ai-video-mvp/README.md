# AI Video MVP

Spec-driven pipeline: Markdown episode → TTS → Ken Burns stills → vertical MP4.

See [SPEC.md](./SPEC.md) for the full specification.

## Prerequisites

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) on `PATH`

## Setup

```bash
cd ai-video-mvp
pip install -r requirements.txt
```

## Usage

1. Edit `specs/episode_01.md`
2. Place scene images as `assets/images/S01.png`, `S02.png` (or `.jpg`)
3. Run:

```bash
python run.py
```

4. Output: `output/final_video.mp4` (1080×1920)

## Project layout

```text
specs/          Episode Markdown
assets/images/  Manual scene stills (operator-supplied)
assets/audio/   Generated TTS (auto)
scripts/        Parser, TTS, video builder
output/         Final MP4
```
