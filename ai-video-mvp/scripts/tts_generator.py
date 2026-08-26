"""Generate TTS audio files from episode Markdown specs."""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

import edge_tts

from spec_parser import EpisodeSpec, SpecParseError, parse_episode_spec

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SPEC = ROOT / "specs" / "episode_01.md"
AUDIO_DIR = ROOT / "assets" / "audio"


async def _generate_scene_audio(
    scene_id: str,
    voiceover: str,
    voice: str,
    rate: str,
    output_path: Path,
) -> None:
    communicate = edge_tts.Communicate(voiceover, voice, rate=rate)
    await communicate.save(str(output_path))
    logger.info("Generated TTS: %s", output_path.name)


async def generate_tts_async(spec_path: Path) -> None:
    spec: EpisodeSpec = parse_episode_spec(spec_path)
    gs = spec.global_settings
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    for scene in spec.scenes:
        output_path = AUDIO_DIR / f"{scene.scene_id}.mp3"
        logger.info("TTS for scene %s...", scene.scene_id)
        await _generate_scene_audio(
            scene.scene_id,
            scene.voiceover,
            gs.voice,
            gs.rate,
            output_path,
        )
        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError(f"TTS output empty or missing: {output_path}")


def main(spec_path: Path | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    path = spec_path or DEFAULT_SPEC

    try:
        asyncio.run(generate_tts_async(path))
    except SpecParseError as exc:
        logger.error("Spec parse error: %s", exc)
        return 1
    except Exception as exc:
        logger.error("TTS failed: %s", exc)
        return 2

    logger.info("TTS complete (%d scenes)", len(parse_episode_spec(path).scenes))
    return 0


if __name__ == "__main__":
    spec_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    raise SystemExit(main(spec_arg))
