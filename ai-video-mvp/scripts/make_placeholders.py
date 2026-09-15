#!/usr/bin/env python3
"""Regenerate atmospheric placeholder stills for S01/S02 (demo only)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images"
W, H = 1080, 1920


def _vertical_gradient(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (W, H))
    pixels = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        for x in range(W):
            pixels[x, y] = (r, g, b)
    return img


def make_s01() -> None:
    # Rainy neon street atmosphere (cool teal → deep navy)
    img = _vertical_gradient((8, 18, 42), (2, 6, 18))
    draw = ImageDraw.Draw(img, "RGBA")
    # Neon streaks
    for x, color in ((180, (0, 220, 255, 90)), (720, (255, 40, 120, 80)), (900, (80, 255, 180, 70))):
        draw.rectangle([x, 0, x + 18, H], fill=color)
    # Soft glow blobs
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([200, 900, 880, 1600], fill=(20, 120, 255, 50))
    od.ellipse([100, 200, 500, 700], fill=(255, 0, 120, 40))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=1.2))
    draw = ImageDraw.Draw(img)
    draw.text((W // 2 - 40, H // 2 - 20), "S01", fill=(230, 240, 255))
    img.save(OUT / "S01.png")


def make_s02() -> None:
    # Data chip close-up (deep blue → cyan core)
    img = _vertical_gradient((4, 12, 28), (0, 40, 70))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([240, 640, 840, 1240], fill=(40, 180, 255, 110))
    od.ellipse([360, 760, 720, 1120], fill=(180, 240, 255, 140))
    # Circuit-like lines
    for i in range(8):
        y = 400 + i * 140
        od.line([(80, y), (W - 80, y)], fill=(60, 200, 255, 50), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.text((W // 2 - 40, H // 2 - 20), "S02", fill=(220, 245, 255))
    img.save(OUT / "S02.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_s01()
    make_s02()
    print(f"Wrote {OUT / 'S01.png'} and {OUT / 'S02.png'}")


if __name__ == "__main__":
    main()
