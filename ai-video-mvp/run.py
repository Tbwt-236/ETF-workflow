#!/usr/bin/env python3
"""Main entry: TTS generation then video assembly."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
DEFAULT_SPEC = ROOT / "specs" / "episode_01.md"

sys.path.insert(0, str(SCRIPTS))

from tts_generator import main as run_tts  # noqa: E402
from video_builder import main as run_video  # noqa: E402


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    spec_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SPEC
    log = logging.getLogger("run")

    if not spec_path.exists():
        log.error("Spec not found: %s", spec_path)
        return 1

    log.info("Starting TTS...")
    tts_code = run_tts(spec_path)
    if tts_code != 0:
        log.error("TTS failed; aborting.")
        return tts_code

    log.info("Building Video...")
    video_code = run_video(spec_path)
    if video_code != 0:
        log.error("Video build failed.")
        return video_code

    out = ROOT / "output" / "final_video.mp4"
    log.info("Done: %s", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
