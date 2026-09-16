"""Build final vertical MP4 from spec, images, and TTS audio."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
from moviepy import AudioFileClip, VideoClip, concatenate_videoclips
from PIL import Image

from spec_parser import EpisodeSpec, SpecParseError, parse_episode_spec

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SPEC = ROOT / "specs" / "episode_01.md"
IMAGES_DIR = ROOT / "assets" / "images"
AUDIO_DIR = ROOT / "assets" / "audio"
OUTPUT_DIR = ROOT / "output"
OUTPUT_FILE = OUTPUT_DIR / "final_video.mp4"

TARGET_W = 1080
TARGET_H = 1920
KEN_BURNS_END_SCALE = 1.08
FPS = 24


def resolve_image(scene_id: str) -> Path:
    png = IMAGES_DIR / f"{scene_id}.png"
    jpg = IMAGES_DIR / f"{scene_id}.jpg"
    if png.exists():
        return png
    if jpg.exists():
        return jpg
    raise FileNotFoundError(
        f"Missing image for {scene_id} (expected .png or .jpg under {IMAGES_DIR})"
    )


def fit_cover_crop(image_path: Path) -> np.ndarray:
    """Center-crop cover fit to 1080x1920 RGB array."""
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        target_ratio = TARGET_W / TARGET_H
        src_ratio = src_w / src_h

        if src_ratio > target_ratio:
            new_h = src_h
            new_w = int(round(src_h * target_ratio))
        else:
            new_w = src_w
            new_h = int(round(src_w / target_ratio))

        left = (src_w - new_w) // 2
        top = (src_h - new_h) // 2
        cropped = img.crop((left, top, left + new_w, top + new_h))
        resized = cropped.resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)
        return np.asarray(resized)


def _ken_burns_frame(
    base: np.ndarray,
    t: float,
    duration: float,
    mode: str,
) -> np.ndarray:
    """Zoom (and optional pan) then crop back to TARGET_W x TARGET_H."""
    progress = 0.0 if duration <= 0 else min(max(t / duration, 0.0), 1.0)
    scale = 1.0 + (KEN_BURNS_END_SCALE - 1.0) * progress
    new_w = max(TARGET_W, int(round(TARGET_W * scale)))
    new_h = max(TARGET_H, int(round(TARGET_H * scale)))

    scaled = Image.fromarray(base).resize((new_w, new_h), Image.Resampling.LANCZOS)
    arr = np.asarray(scaled)

    max_x = new_w - TARGET_W
    max_y = new_h - TARGET_H
    if mode == "pan":
        left = int(round(max_x * progress))
        top = max_y // 2
    else:
        left = max_x // 2
        top = max_y // 2

    return arr[top : top + TARGET_H, left : left + TARGET_W]


def make_scene_clip(image_path: Path, audio_path: Path, scene_index: int):
    audio = AudioFileClip(str(audio_path))
    duration = float(audio.duration)
    if duration <= 0:
        audio.close()
        raise RuntimeError(f"Audio duration is zero: {audio_path}")

    frame = fit_cover_crop(image_path)
    mode = "zoom" if scene_index % 2 == 0 else "pan"

    def make_frame(t: float) -> np.ndarray:
        return _ken_burns_frame(frame, t, duration, mode)

    clip = VideoClip(make_frame, duration=duration).with_fps(FPS)
    clip = clip.with_audio(audio)
    return clip


def build_video(spec_path: Path) -> Path:
    spec: EpisodeSpec = parse_episode_spec(spec_path)
    clips = []

    try:
        for index, scene in enumerate(spec.scenes):
            scene_id = scene.scene_id
            logger.info("Building scene %s...", scene_id)

            image_path = resolve_image(scene_id)
            audio_path = AUDIO_DIR / f"{scene_id}.mp3"
            if not audio_path.exists():
                raise FileNotFoundError(
                    f"Missing audio for {scene_id}: {audio_path}"
                )

            clips.append(make_scene_clip(image_path, audio_path, index))

        if not clips:
            raise RuntimeError("No clips to assemble")

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        final = concatenate_videoclips(clips, method="compose")
        final.write_videofile(
            str(OUTPUT_FILE),
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
        final.close()
    finally:
        for clip in clips:
            try:
                clip.close()
            except Exception:
                pass

    if not OUTPUT_FILE.exists() or OUTPUT_FILE.stat().st_size == 0:
        raise RuntimeError(f"Output missing or empty: {OUTPUT_FILE}")

    return OUTPUT_FILE


def main(spec_path: Path | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    path = spec_path or DEFAULT_SPEC

    try:
        output = build_video(path)
    except SpecParseError as exc:
        logger.error("Spec parse error: %s", exc)
        return 1
    except FileNotFoundError as exc:
        logger.error("Missing asset: %s", exc)
        return 3
    except Exception as exc:
        logger.error("Video build failed: %s", exc)
        return 3

    logger.info("Video written: %s", output)
    return 0


if __name__ == "__main__":
    spec_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    raise SystemExit(main(spec_arg))
