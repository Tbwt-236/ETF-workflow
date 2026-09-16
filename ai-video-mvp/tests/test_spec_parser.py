"""Unit tests for Markdown episode spec parsing."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from spec_parser import SpecParseError, parse_episode_spec  # noqa: E402


FIXTURE = ROOT / "specs" / "episode_01.md"


def test_parse_reference_episode():
    spec = parse_episode_spec(FIXTURE)
    assert spec.title == "Episode 01: MVP Test"
    assert spec.global_settings.aspect_ratio == "9:16"
    assert spec.global_settings.voice == "zh-CN-YunxiNeural"
    assert spec.global_settings.rate == "+0%"
    assert len(spec.scenes) == 2
    assert [s.scene_id for s in spec.scenes] == ["S01", "S02"]
    assert "逃离" in spec.scenes[0].voiceover
    assert "密钥" in spec.scenes[1].voiceover
    assert "cybernetic" in spec.scenes[0].visual_prompt


def test_empty_voiceover_fails(tmp_path: Path):
    path = tmp_path / "bad.md"
    path.write_text(
        """# Bad

## Global Settings
- **AspectRatio**: 9:16
- **Voice**: zh-CN-YunxiNeural
- **Rate**: +0%

### Scene 01
- **SceneID**: S01
- **Voiceover**:
""",
        encoding="utf-8",
    )
    with pytest.raises(SpecParseError, match="empty Voiceover"):
        parse_episode_spec(path)


def test_wrong_aspect_ratio_fails(tmp_path: Path):
    path = tmp_path / "bad.md"
    path.write_text(
        """# Bad

## Global Settings
- **AspectRatio**: 16:9
- **Voice**: zh-CN-YunxiNeural

### Scene 01
- **SceneID**: S01
- **Voiceover**: hello
""",
        encoding="utf-8",
    )
    with pytest.raises(SpecParseError, match="AspectRatio"):
        parse_episode_spec(path)


def test_duplicate_scene_id_fails(tmp_path: Path):
    path = tmp_path / "bad.md"
    path.write_text(
        """# Bad

## Global Settings
- **AspectRatio**: 9:16
- **Voice**: zh-CN-YunxiNeural

### Scene 01
- **SceneID**: S01
- **Voiceover**: one

### Scene 02
- **SceneID**: S01
- **Voiceover**: two
""",
        encoding="utf-8",
    )
    with pytest.raises(SpecParseError, match="Duplicate"):
        parse_episode_spec(path)


def test_missing_voice_fails(tmp_path: Path):
    path = tmp_path / "bad.md"
    path.write_text(
        """# Bad

## Global Settings
- **AspectRatio**: 9:16

### Scene 01
- **SceneID**: S01
- **Voiceover**: hello
""",
        encoding="utf-8",
    )
    with pytest.raises(SpecParseError, match="Voice"):
        parse_episode_spec(path)
