# AI Video MVP

Spec-driven pipeline: Markdown episode → TTS → Ken Burns stills → vertical MP4 (1080×1920).

Full product/data/pipeline rules: [SPEC.md](./SPEC.md).  
Content summary & relocate guide: [MIGRATION.md](./MIGRATION.md).

## Prerequisites

- Python 3.10+
- `ffmpeg` on `PATH`

## Setup

```bash
cd ai-video-mvp
pip install -r requirements.txt
pip install pytest   # optional, for tests
```

## Usage

1. Edit `specs/episode_01.md` (Voice / Rate / Voiceover)
2. Drop scene stills as `assets/images/S01.png`, `S02.png` (or `.jpg`)
3. Run:

```bash
python run.py
# or: python run.py specs/episode_01.md
```

4. Output: `output/final_video.mp4`

Demo placeholders (replace with real art for production):

```bash
python scripts/make_placeholders.py
```

## Tests

```bash
python3 -m pytest -q
```

## Layout

```text
SPEC.md
specs/episode_01.md
assets/images/     # operator-supplied stills
assets/audio/      # generated TTS (.gitignore)
scripts/           # parser, TTS, video builder
tests/
output/            # final MP4 (.gitignore)
run.py
```

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success (all scenes TTS + assembled) |
| 1 | Spec parse / validation error |
| 2 | TTS failure |
| 3 | Missing assets or video build failure |
