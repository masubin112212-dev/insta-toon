"""Pillow 로 말풍선·표지·마무리 장을 조판한다. 결과는 1080x1350 JPEG."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
INK = (25, 25, 25)
PAPER = (255, 255, 255)


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    """한글은 글자 단위, 공백 우선으로 줄바꿈."""
    lines: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = (line + " " + word).strip()
            if draw.textlength(trial, font=font) <= max_w:
                line = trial
                continue
            if line:
                lines.append(line)
            line = ""
            for ch in word:  # 한 단어가 너무 길면 글자 단위로 자름
                if draw.textlength(line + ch, font=font) > max_w and line:
                    lines.append(line)
                    line = ""
                line += ch
        lines.append(line)
    return [l for l in lines if l]


def fit_canvas(img: Image.Image) -> Image.Image:
    """어떤 크기든 1080x1350 으로 중앙 크롭."""
    ratio = max(W / img.width, H / img.height)
    im = img.resize((round(img.width * ratio), round(img.height * ratio)), Image.LANCZOS)
    left, top = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((left, top, left + W, top + H))


def _bubble(draw, box, tail_x, tail_dir_down=True):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=48, fill=PAPER, outline=INK, width=5)
    if tail_x is not None:
        by = y1 if tail_dir_down else y0
        tip = (tail_x + 10, by + 46)
        draw.polygon([(tail_x - 22, by - 4), (tail_x + 22, by - 4), tip], fill=PAPER)
        draw.line([(tail_x - 22, by - 2), tip, (tail_x + 22, by - 2)], fill=INK, width=5, joint="curve")


def render_panel(img: Image.Image, lines: list[dict], cast_ids: list[str], font_file: str,
                 names: dict[str, str] | None = None) -> Image.Image:
    canvas = fit_canvas(img)
    draw = ImageDraw.Draw(canvas)
    font = _font(font_file, 42)
    small = _font(font_file, 30)
    y = 36
    side_cycle = 0
    for ln in lines[:3]:
        speaker, text = ln["speaker"], ln["text"].strip()
        if not text:
            continue
        if speaker == "narration":
            max_w = W - 160
            rows = wrap(draw, text, small, max_w)
            lh = 42
            bw = max(draw.textlength(r, font=small) for r in rows) + 56
            bh = lh * len(rows) + 36
            x0 = 40
            draw.rectangle((x0, y, x0 + bw, y + bh), fill=(255, 250, 225), outline=INK, width=4)
            for i, r in enumerate(rows):
                draw.text((x0 + 28, y + 18 + i * lh), r, font=small, fill=INK)
            y += bh + 26
            continue
        if speaker in cast_ids:
            side = "left" if cast_ids.index(speaker) == 0 else "right"
        else:
            side = "left" if side_cycle % 2 == 0 else "right"
        side_cycle += 1
        max_w = int(W * 0.62)
        rows = wrap(draw, text, font, max_w)
        lh = 56
        bw = max(draw.textlength(r, font=font) for r in rows) + 90
        bh = lh * len(rows) + 56
        x0 = 48 if side == "left" else W - 48 - bw
        box = (x0, y, x0 + bw, y + bh)
        tail_x = x0 + bw * (0.3 if side == "left" else 0.7)
        _bubble(draw, box, int(tail_x))
        for i, r in enumerate(rows):
            tw = draw.textlength(r, font=font)
            draw.text((x0 + (bw - tw) / 2, y + 28 + i * lh), r, font=font, fill=INK)
        y += bh + 60
    return canvas


def render_cover(img: Image.Image, series_title: str, ep_no: int, title: str, hook: str,
                 font_file: str, original: bool, ai_art: bool = True) -> Image.Image:
    canvas = fit_canvas(img).filter(ImageFilter.GaussianBlur(2))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(H // 2):  # 아래쪽으로 갈수록 어두워지는 그라데이션
        a = int(220 * i / (H // 2))
        sd.line([(0, H // 2 + i), (W, H // 2 + i)], fill=(0, 0, 0, a))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), shade).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    tag_font = _font(font_file, 36)
    title_font = _font(font_file, 84)
    hook_font = _font(font_file, 40)
    tag = f"{series_title} · {ep_no}화"
    tw = draw.textlength(tag, font=tag_font)
    draw.rounded_rectangle((60, H - 520, 60 + tw + 56, H - 452), radius=34, fill=(255, 214, 0))
    draw.text((88, H - 509), tag, font=tag_font, fill=INK)
    rows = wrap(draw, title, title_font, W - 120)
    yy = H - 420
    for r in rows[:2]:
        draw.text((60, yy), r, font=title_font, fill=PAPER, stroke_width=4, stroke_fill=INK)
        yy += 104
    for r in wrap(draw, hook, hook_font, W - 120)[:2]:
        draw.text((62, yy + 10), r, font=hook_font, fill=(235, 235, 235))
        yy += 54
    label = "창작 썰" if original else "제보 각색"
    if ai_art:
        label += " · AI로 그린 툰"
    draw.text((62, H - 70), label + "  ▶ 옆으로 넘기기", font=_font(font_file, 28), fill=(200, 200, 200))
    return canvas


def render_outro(channel: dict, font_file: str) -> Image.Image:
    canvas = Image.new("RGB", (W, H), (255, 241, 201))
    draw = ImageDraw.Draw(canvas)
    big = _font(font_file, 64)
    mid = _font(font_file, 42)
    texts = [
        (channel["name"], big, 420),
        (channel["tagline"], mid, 540),
        (channel["submit_cta"], mid, 700),
        (f"팔로우 {channel['handle']}", big, 900),
    ]
    for text, font, y in texts:
        for i, r in enumerate(wrap(draw, text, font, W - 160)):
            tw = draw.textlength(r, font=font)
            draw.text(((W - tw) / 2, y + i * (font.size + 16)), r, font=font, fill=INK)
    return canvas


def save_jpeg(img: Image.Image, path) -> None:
    img.convert("RGB").save(path, "JPEG", quality=92, optimize=True)
