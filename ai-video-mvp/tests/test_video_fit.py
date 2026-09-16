"""Tests for image fit and Ken Burns frame sizing."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from video_builder import (  # noqa: E402
    TARGET_H,
    TARGET_W,
    _ken_burns_frame,
    fit_cover_crop,
)


def test_fit_cover_crop_landscape(tmp_path: Path):
    path = tmp_path / "wide.png"
    Image.new("RGB", (1920, 1080), (10, 20, 30)).save(path)
    arr = fit_cover_crop(path)
    assert arr.shape == (TARGET_H, TARGET_W, 3)


def test_fit_cover_crop_portrait(tmp_path: Path):
    path = tmp_path / "tall.png"
    Image.new("RGB", (720, 1280), (40, 50, 60)).save(path)
    arr = fit_cover_crop(path)
    assert arr.shape == (TARGET_H, TARGET_W, 3)


def test_ken_burns_keeps_target_size():
    base = np.zeros((TARGET_H, TARGET_W, 3), dtype=np.uint8)
    base[:, :] = (12, 34, 56)
    for mode in ("zoom", "pan"):
        for t in (0.0, 0.5, 1.0):
            frame = _ken_burns_frame(base, t, 1.0, mode)
            assert frame.shape == (TARGET_H, TARGET_W, 3)
