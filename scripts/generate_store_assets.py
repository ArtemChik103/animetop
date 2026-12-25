"""
Generate Chrome Web Store / Firefox AMO branding assets into docs/store/:
- icon_128x128.png (extension store icon)
- promo_tile_440x280.png (small promo tile)
- marquee_1400x560.png (marquee promo banner)
Uses Pillow with clean font fallback for Windows and Linux CI.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "docs" / "store"
POSTERS_DIR = BASE_DIR / "public" / "posters"


def _ext_version() -> str:
    manifest = BASE_DIR / "extension" / "manifest.json"
    try:
        v = json.loads(manifest.read_text(encoding="utf-8")).get("version", "2.3.0")
        return ".".join(str(v).split(".")[:2])
    except Exception:
        return "2.3"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _bg(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h), (9, 13, 22))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(12 + 10 * t)
        g = int(18 + 10 * (1 - t))
        b = int(38 + 20 * (1 - t))
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    draw.rectangle([0, 0, w, 4], fill=(16, 185, 129))
    return img


def _paste_poster(base: Image.Image, mal_id: str, xy: tuple[int, int], size: tuple[int, int]) -> None:
    cand = next((p for p in (POSTERS_DIR / f"{mal_id}.webp", POSTERS_DIR / f"{mal_id}.jpg") if p.exists()), None)
    if not cand:
        return
    try:
        im = Image.open(cand).convert("RGB").resize(size, Image.Resampling.LANCZOS)
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0], size[1]], radius=12, fill=255)
        base.paste(im, xy, mask)
        ImageDraw.Draw(base).rounded_rectangle([xy[0], xy[1], xy[0] + size[0], xy[1] + size[1]], radius=12, outline=(71, 85, 105), width=2)
    except Exception:
        pass


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1) 128x128 icon
    ic = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(ic)
    idraw.rounded_rectangle([8, 8, 120, 120], radius=28, fill=(79, 70, 229, 255))
    idraw.rounded_rectangle([8, 8, 120, 120], radius=28, outline=(16, 185, 129, 255), width=4)
    f_big = _font(68, bold=True)
    bbox = idraw.textbbox((0, 0), "A", font=f_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    idraw.text(((128 - tw) // 2, (128 - th) // 2 - 8), "A", font=f_big, fill=(255, 255, 255, 255))
    ic.save(OUT_DIR / "icon_128x128.png")

    # 2) 440x280 small promo tile
    pt = _bg(440, 280)
    pd = ImageDraw.Draw(pt)
    badge_txt = f"HONEST CQI • EXT v{_ext_version()}"
    f_badge = _font(11, bold=True)
    bb = pd.textbbox((0, 0), badge_txt, font=f_badge)
    bw = bb[2] - bb[0]
    pd.rounded_rectangle([24, 24, 24 + bw + 24, 48], radius=12, fill=(6, 78, 59))
    pd.text((36, 30), badge_txt, font=f_badge, fill=(110, 231, 183))
    pd.text((24, 68), "AnimeTop", font=_font(38, bold=True), fill=(255, 255, 255))
    pd.text((24, 118), "5-platform calibrated ratings", font=_font(16), fill=(203, 213, 225))
    pd.text((24, 142), "on MAL • AniList • Shikimori", font=_font(14), fill=(148, 163, 184))
    pd.text((24, 164), "Bangumi • AniDB • Filmarks", font=_font(14), fill=(148, 163, 184))
    pd.rounded_rectangle([24, 208, 198, 246], radius=10, fill=(79, 70, 229))
    pd.text((40, 218), "CQI 9.31  (+0.29)", font=_font(15, bold=True), fill=(255, 255, 255))
    _paste_poster(pt, "820", (312, 46), (104, 148))
    _paste_poster(pt, "9253", (286, 102), (96, 138))
    pt.save(OUT_DIR / "promo_tile_440x280.png")

    # 3) 1400x560 marquee banner
    mq = _bg(1400, 560)
    md = ImageDraw.Draw(mq)
    md.rounded_rectangle([72, 92, 300, 130], radius=19, fill=(6, 78, 59))
    md.text((92, 101), "ANIMETOP • HONEST CQI", font=_font(16, bold=True), fill=(110, 231, 183))
    md.text((72, 158), "Honest Anime Ratings", font=_font(62, bold=True), fill=(255, 255, 255))
    md.text((72, 234), "Right Inside Your Browser", font=_font(44, bold=True), fill=(129, 140, 248))
    md.text((72, 310), "MAL • AniList • Shikimori • Bangumi • AniDB • Filmarks", font=_font(24), fill=(203, 213, 225))
    md.text((72, 352), "Author-centered reviews • Blind 5D ABSA • Zero tracking • Open source", font=_font(20), fill=(148, 163, 184))
    btn_txt = "Chrome & Firefox MV3 Extension"
    f_btn = _font(19, bold=True)
    btb = md.textbbox((0, 0), btn_txt, font=f_btn)
    btn_w = max(360, (btb[2] - btb[0]) + 56)
    md.rounded_rectangle([72, 416, 72 + btn_w, 474], radius=14, fill=(16, 185, 129))
    md.text((72 + (btn_w - (btb[2] - btb[0])) // 2, 433), btn_txt, font=f_btn, fill=(6, 40, 30))
    for i, mid in enumerate(("820", "9253", "5114", "19")):
        _paste_poster(mq, mid, (890 + i * 110, 120 + (i % 2) * 34), (165, 236))
    mq.save(OUT_DIR / "marquee_1400x560.png")

    print("Generated store assets: icon_128x128.png, promo_tile_440x280.png, marquee_1400x560.png")


if __name__ == "__main__":
    main()
