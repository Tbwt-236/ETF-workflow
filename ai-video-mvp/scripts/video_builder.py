"""Build final vertical MP4 from spec, images, and TTS audio."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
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


def resolve_image(scene_id: str) -> Path:
    png = IMAGES_DIR / f"{scene_id}.png"
    jpg = IMAGES_DIR / f"{scene_id}.jpg"
    if png.exists():
        return png
    if jpg.exists():
        return jpg
    raise FileNotFoundError(f"Missing image for {scene_id} (expected .png or .jpg)")


def fit_cover_crop(image_path: Path) -> np.ndarray:
    """Center-crop cover fit to 1080x1920."""
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size
        target_ratio = TARGET_W / TARGET_H
        src_ratio = src_w / src_h

        if src_ratio > target_ratio:
            new_h = src_h
            new_w = int(src_h * target_ratio)
        else:
            new_w = src_w
            new_h = int(src_w / target_ratio)

        left = (src_w - new_w) // 2
        top = (src_h - new_h) // 2
        cropped = img.crop((left, top, left + new_w, top + new_h))
        resized = cropped.resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)
        return np.array(resized)


def make_scene_clip(image_path: Path, audio_path: Path, scene_index: int):
    audio = AudioFileClip(str(audio_path))
    duration = audio.duration
    frame = fit_cover_crop(image_path)

    clip = ImageClip(frame).with_duration(duration)

    if scene_index % 2 == 0:
        clip = clip.resized(
            lambda t: 1 + (KEN_BURNS_END_SCALE - 1) * (t / duration)
        )
    else:
        clip = clip.resized(
            lambda t: 1 + (KEN_BURNS_END_SCALE - 1) * (t / duration)
        ).with_position(
            lambda t: (
                -int((KEN_BURNS_END_SCALE - 1) * TARGET_W * 0.5 * (t / duration)),
                0,
            )
        )

    clip = clip.with_audio(audio)
    return clip


def build_video(spec_path: Path) -> Path:
    spec: EpisodeSpec = parse_episode_spec(spec_path)
    clips = []

    for index, scene in enumerate(spec.scenes):
        scene_id = scene.scene_id
        logger.info("Building scene %s...", scene_id)

        image_path = resolve_image(scene_id)
        audio_path = AUDIO_DIR / f"{scene_id}.mp3"
        if not audio_path.exists():
            raise FileNotFoundError(f"Missing audio for {scene_id}: {audio_path}")

        clip = make_scene_clip(image_path, audio_path, index)
        clips.append(clip)

    if not clips:
        raise RuntimeError("No clips to assemble")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(
        str(OUTPUT_FILE),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        logger=None,
    )

    for clip in clips:
        clip.close()
    final.close()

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
