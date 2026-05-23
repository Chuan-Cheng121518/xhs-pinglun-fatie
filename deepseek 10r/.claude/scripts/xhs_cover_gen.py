"""
XHS cover image generator — multiple style templates.
Usage: python xhs_cover_gen.py "标题" [--style clean|warm|dark|fresh|xhs_red] [--subtitle "..."] [--points "p1|p2"]
"""
from __future__ import annotations
import os, sys, argparse, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1080

FONT_MAP = {
    "sans":      ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"],
    "sans_bold": ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"],
    "serif":     ["C:/Windows/Fonts/simsun.ttc", "C:/Windows/Fonts/STSONG.TTF"],
    "kai":       ["C:/Windows/Fonts/simkai.ttf", "C:/Windows/Fonts/STKAITI.TTF"],
    "fang":      ["C:/Windows/Fonts/simfang.ttf"],
    "hei":       ["C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/msyh.ttc"],
    "xingkai":   ["C:/Windows/Fonts/STXINGKA.TTF"],
    "liti":      ["C:/Windows/Fonts/STLITI.TTF"],
    "hupo":      ["C:/Windows/Fonts/STHUPO.TTF"],
}

_font_cache = {}

def _get_font(key: str, size: int) -> ImageFont.FreeTypeFont:
    ck = (key, size)
    if ck in _font_cache:
        return _font_cache[ck]
    for fp in FONT_MAP.get(key, FONT_MAP["sans"]):
        if os.path.exists(fp):
            try:
                f = ImageFont.truetype(fp, size)
                _font_cache[ck] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _font_cache[ck] = f
    return f


def _center_text(draw, y, text, font, fill, w=W):
    b = draw.textbbox((0, 0), text, font=font)
    tw = b[2] - b[0]
    draw.text(((w - tw) / 2, y), text, fill=fill, font=font)
    return b[3] - b[1]


def _wrap_text(text: str, font, max_width: int):
    """Simple char-by-char wrap for CJK text."""
    lines = []
    cur = ""
    for ch in text:
        trial = cur + ch
        bb = font.getbbox(trial)
        if bb[2] - bb[0] > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


# ═══════════════════════════════════════════════════════════════
# Style: clean — white bg, colored accent bar, bold title
# ═══════════════════════════════════════════════════════════════
def _gen_clean(title, subtitle, points, out):
    ACCENT = "#FF2442"
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1080, 12], fill=ACCENT)
    draw.rectangle([0, 410, 1080, 418], fill=ACCENT)

    font_t = _get_font("sans_bold", 76)
    font_s = _get_font("kai", 36)
    font_p = _get_font("sans", 34)

    _center_text(draw, 80, title, font_t, "#1A1A1A")

    if subtitle:
        _center_text(draw, 200, subtitle, font_s, "#888888")

    if points:
        y = 470
        for i, p in enumerate(points):
            num = f"{i+1:02d}"
            draw.text((120, y), num, fill=ACCENT, font=_get_font("sans_bold", 40))
            draw.text((190, y + 4), p, fill="#333333", font=font_p)
            y += 66

    img.save(out)
    print(out)


# ═══════════════════════════════════════════════════════════════
# Style: warm — cream bg, warm coral, soft typography
# ═══════════════════════════════════════════════════════════════
def _gen_warm(title, subtitle, points, out):
    BG = "#FFF8F0"
    ACCENT = "#E8725A"
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Decorative circle
    draw.ellipse([800, 80, 1020, 300], fill=ACCENT + "20", outline=ACCENT + "40", width=3)
    draw.ellipse([60, 780, 280, 1000], fill=ACCENT + "20", outline=ACCENT + "40", width=3)

    font_t = _get_font("sans_bold", 68)
    font_s = _get_font("fang", 34)
    font_p = _get_font("sans", 34)

    # Title on a translucent card
    draw.rounded_rectangle([80, 160, 1000, 360], radius=24, fill="#FFFFFF", outline=ACCENT + "30", width=2)
    _center_text(draw, 190, title, font_t, "#3D2C2C")

    if subtitle:
        _center_text(draw, 310, subtitle, font_s, ACCENT)

    if points:
        y = 430
        for p in points:
            draw.text((140, y), "✦", fill=ACCENT, font=_get_font("sans", 30))
            draw.text((190, y + 2), p, fill="#5C4A4A", font=font_p)
            y += 62

    img.save(out)
    print(out)


# ═══════════════════════════════════════════════════════════════
# Style: dark — deep navy bg, gold accents, premium feel
# ═══════════════════════════════════════════════════════════════
def _gen_dark(title, subtitle, points, out):
    BG = "#1A1D2E"
    ACCENT = "#D4AF37"
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Gold border frame
    draw.rectangle([30, 30, 1050, 1050], outline=ACCENT + "60", width=2)
    draw.rectangle([40, 40, 1040, 1040], outline=ACCENT + "30", width=1)

    font_t = _get_font("sans_bold", 72)
    font_s = _get_font("kai", 34)
    font_p = _get_font("sans", 33)

    # Decorative line
    draw.rectangle([400, 260, 680, 263], fill=ACCENT)

    _center_text(draw, 100, title, font_t, "#F0E6C8")

    if subtitle:
        _center_text(draw, 210, subtitle, font_s, ACCENT)

    if points:
        y = 340
        for i, p in enumerate(points):
            draw.text((160, y), f"0{i+1}", fill=ACCENT, font=_get_font("sans_bold", 36))
            draw.text((240, y + 4), p, fill="#C8C8D0", font=font_p)
            y += 68

    img.save(out)
    print(out)


# ═══════════════════════════════════════════════════════════════
# Style: fresh — light green/teal, natural feel
# ═══════════════════════════════════════════════════════════════
def _gen_fresh(title, subtitle, points, out):
    BG = "#F5FAF7"
    ACCENT = "#2E8B6F"
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top green gradient bar (simulated with rectangles)
    for i in range(300):
        shade = (46 + i // 30, 139 + i // 30, 111 + i // 30)
        draw.rectangle([0, i * 2, 1080, i * 2 + 2], fill=ACCENT + ("1A" if i < 200 else "0D"))

    draw.rectangle([0, 600, 1080, 602], fill=ACCENT + "30")

    # White card
    draw.rounded_rectangle([100, 400, 980, 1000], radius=28, fill="#FFFFFF", outline=ACCENT + "25", width=2)

    font_t = _get_font("sans_bold", 68)
    font_s = _get_font("fang", 34)
    font_p = _get_font("sans", 34)

    _center_text(draw, 60, title, font_t, "#2C4A3E")

    if subtitle:
        _center_text(draw, 170, subtitle, font_s, ACCENT)

    if points:
        y = 480
        for p in points:
            draw.text((180, y), "▸", fill=ACCENT, font=_get_font("sans_bold", 28))
            draw.text((230, y + 1), p, fill="#3A5A4A", font=font_p)
            y += 64

    img.save(out)
    print(out)


# ═══════════════════════════════════════════════════════════════
# Style: xhs_red — classic Xiaohongshu red + white
# ═══════════════════════════════════════════════════════════════
def _gen_xhs_red(title, subtitle, points, out):
    BG = "#FF2442"
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    font_t = _get_font("sans_bold", 74)
    font_s = _get_font("kai", 34)
    font_p = _get_font("sans", 35)

    # White panel
    draw.rounded_rectangle([50, 200, 1030, 930], radius=32, fill="#FFFFFF")

    # Decorative elements
    draw.ellipse([850, 50, 1000, 200], fill="#FFFFFF" + "15")
    draw.ellipse([80, 850, 200, 970], fill="#FFFFFF" + "15")

    _center_text(draw, 260, title, font_t, BG)

    if subtitle:
        _center_text(draw, 390, subtitle, font_s, "#888888")

    if points:
        y = 500
        for p in points:
            draw.rounded_rectangle([120, y, 140, y + 12], radius=6, fill=BG + "30")
            draw.text((155, y - 8), p, fill="#444444", font=font_p)
            y += 62

    img.save(out)
    print(out)


# ═══════════════════════════════════════════════════════════════
# Style: multi_card — multiple text cards (simulates 图文)
# ═══════════════════════════════════════════════════════════════
def generate_multi_cards(cards: list[dict], out_dir: str = ""):
    """
    Generate multiple card images for a 图文 note.
    Each card: {"title": "...", "body": "...", "style": "clean"|"warm"|...}
    Returns list of file paths.
    """
    if not out_dir:
        out_dir = tempfile.gettempdir()
    paths = []
    for i, card in enumerate(cards):
        title = card.get("title", "")
        body = card.get("body", "")
        style = card.get("style", "clean")
        subtitle = card.get("subtitle", "")
        points = card.get("points", [])
        out = os.path.join(out_dir, f"xhs_card_{i+1:02d}.png")
        STYLES[style](title, subtitle, points, out)
        paths.append(out)
    return paths


STYLES = {
    "clean":   _gen_clean,
    "warm":    _gen_warm,
    "dark":    _gen_dark,
    "fresh":   _gen_fresh,
    "xhs_red": _gen_xhs_red,
}


def generate(title: str, subtitle: str = "", points: list[str] | None = None,
             style: str = "xhs_red", out: str = ""):
    if style not in STYLES:
        print(f"Unknown style '{style}', using 'xhs_red'")
        style = "xhs_red"
    if not out:
        out = os.path.join(tempfile.gettempdir(), f"xhs_cover_{hash(title) & 0x7FFFFFFF}.png")
    STYLES[style](title, subtitle, points or [], out)
    return out


def main():
    parser = argparse.ArgumentParser(description="XHS Cover Generator")
    parser.add_argument("title", help="Cover title")
    parser.add_argument("--style", "-s", default="xhs_red",
                        choices=list(STYLES.keys()), help="Style template")
    parser.add_argument("--subtitle", default="", help="Subtitle text")
    parser.add_argument("--points", default="", help="Bullet points (| separated)")
    parser.add_argument("--out", "-o", default="", help="Output path")
    parser.add_argument("--list-styles", action="store_true", help="List available styles")
    args = parser.parse_args()

    if args.list_styles:
        print("Available styles:", ", ".join(STYLES.keys()))
        return

    points = [p.strip() for p in args.points.split("|") if p.strip()] if args.points else []
    generate(args.title, args.subtitle, points, args.style, args.out)


if __name__ == "__main__":
    main()
