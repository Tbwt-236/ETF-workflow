"""Parse pure-Markdown episode specs into structured settings and scenes."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


LIST_ITEM_RE = re.compile(r"^\s*-\s*\*\*(?P<key>[^*]+)\*\*:\s*(?P<value>.*)$")


@dataclass
class GlobalSettings:
    aspect_ratio: str = ""
    voice: str = ""
    rate: str = "+0%"


@dataclass
class Scene:
    scene_id: str = ""
    visual_prompt: str = ""
    voiceover: str = ""


@dataclass
class EpisodeSpec:
    title: str = ""
    global_settings: GlobalSettings = field(default_factory=GlobalSettings)
    scenes: list[Scene] = field(default_factory=list)


class SpecParseError(Exception):
    """Raised when the Markdown spec is invalid."""


def _parse_list_items(lines: list[str]) -> dict[str, str]:
    items: dict[str, str] = {}
    for line in lines:
        match = LIST_ITEM_RE.match(line)
        if match:
            items[match.group("key").strip()] = match.group("value").strip()
    return items


def parse_episode_spec(path: Path) -> EpisodeSpec:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    spec = EpisodeSpec()
    section: str | None = None
    section_lines: list[str] = []
    scene_buffer: list[str] = []

    def flush_global() -> None:
        nonlocal section_lines
        if section != "global":
            return
        items = _parse_list_items(section_lines)
        gs = spec.global_settings
        gs.aspect_ratio = items.get("AspectRatio", "")
        gs.voice = items.get("Voice", "")
        gs.rate = items.get("Rate", "+0%")
        section_lines = []

    def flush_scene() -> None:
        nonlocal scene_buffer
        if not scene_buffer:
            return
        items = _parse_list_items(scene_buffer)
        scene = Scene(
            scene_id=items.get("SceneID", ""),
            visual_prompt=items.get("Visual Prompt", ""),
            voiceover=items.get("Voiceover", ""),
        )
        if scene.scene_id:
            spec.scenes.append(scene)
        scene_buffer = []

    for line in lines:
        if line.startswith("# ") and not line.startswith("##"):
            spec.title = line[2:].strip()
            continue

        if line.strip() == "## Global Settings":
            flush_scene()
            flush_global()
            section = "global"
            section_lines = []
            continue

        if line.startswith("### Scene"):
            flush_global()
            flush_scene()
            section = "scene"
            scene_buffer = []
            continue

        if section == "global":
            section_lines.append(line)
        elif section == "scene":
            scene_buffer.append(line)

    flush_global()
    flush_scene()
    _validate(spec)
    return spec


def _validate(spec: EpisodeSpec) -> None:
    gs = spec.global_settings
    if gs.aspect_ratio != "9:16":
        raise SpecParseError(
            f"AspectRatio must be '9:16', got {gs.aspect_ratio!r}"
        )
    if not gs.voice:
        raise SpecParseError("Global Settings missing required Voice")

    if not spec.scenes:
        raise SpecParseError("No scenes found in spec")

    seen: set[str] = set()
    for scene in spec.scenes:
        if not scene.scene_id:
            raise SpecParseError("Scene missing required SceneID")
        if scene.scene_id in seen:
            raise SpecParseError(f"Duplicate SceneID: {scene.scene_id}")
        seen.add(scene.scene_id)
        if not scene.voiceover.strip():
            raise SpecParseError(
                f"Scene {scene.scene_id} has empty Voiceover"
            )
