"""Shared canvas and font helpers for AnimeTop release PNG charts."""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "docs" / "release_v140"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _base_canvas(tag: str, title: str, subtitle: str, accent: tuple[int, int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (1200, 675), (9, 13, 22))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([28, 28, 1172, 647], radius=24, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    draw.rounded_rectangle([60, 28, 1140, 36], radius=4, fill=accent)
    draw.text((64, 62), tag, font=_font(20, True), fill=accent)
    t_size = 40
    t_font = _font(t_size, True)
    while t_size > 26 and draw.textlength(title, font=t_font) > 1072:
        t_size -= 2
        t_font = _font(t_size, True)
    draw.text((64, 98), title, font=t_font, fill=(248, 250, 252))
    draw.text((64, 152), subtitle, font=_font(22), fill=(148, 163, 184))
    draw.text((64, 608), "AnimeTop Honest CQI v1.70  •  artemchik103.github.io/animetop", font=_font(16), fill=(100, 116, 139))
    return img, draw
