"""인스타툰 v2 조판: 한 장에 1~2컷, 컷 위 1인칭 썰 내레이션, 샷 크기, 감정 효과, 손글씨 폰트.

레퍼런스로 삼은 인스타툰들의 공통점을 코드로 옮겼다.
- 썰을 친구에게 듣는 듯한 1인칭 내레이션을 컷 바깥(위)에 적는다.
- 전신만 반복하지 않고 wide / medium(허리 위) / close(얼굴) 샷을 섞는다.
- 감정이 터지는 컷은 배경을 지우고 집중선·먹구름·반짝이 같은 효과로 바꾼다.
- 땀, 화남, 느낌표 같은 기호와 큰 효과음 글자로 리액션을 과장한다.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import drawn
from .config import ROOT

W, H = 1080, 1350
S = drawn.S
INK = (30, 28, 34)
PAGE = (255, 253, 248)
MARGIN = 44
GUTTER = 30

SHOTS = ["wide", "medium", "close"]
FX = ["none", "focus", "gloom", "flash", "sparkle", "tint", "fire", "cider"]
MARKS = ["none", "sweat", "anger", "surprise", "question", "dots", "heart", "sparkle"]

FONT_TEXT = str(ROOT / "fonts" / "Jua-Regular.ttf")
FONT_SFX = str(ROOT / "fonts" / "BlackHanSans-Regular.ttf")


def font(size: int, sfx: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_SFX if sfx else FONT_TEXT, size)


def clean(text: str) -> str:
    """Jua 폰트에 없는 글자를 바꾼다."""
    return text.replace("…", "...").replace("▶", ">").replace("·", ",").replace("~", "~")


def wrap(draw, text: str, f, max_w: int) -> list[str]:
    text = clean(text)
    out: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = (line + " " + word).strip()
            if draw.textlength(trial, font=f) <= max_w:
                line = trial
                continue
            if line:
                out.append(line)
            line = ""
            for ch in word:
                if draw.textlength(line + ch, font=f) > max_w and line:
                    out.append(line)
                    line = ""
                line += ch
        out.append(line)
    return [l for l in out if l]


# ---------------------------------------------------------------- 손그림 느낌
def wobble(img: Image.Image, amp: float = 2.2, seed: int = 0) -> Image.Image:
    """낮은 주파수 노이즈로 선을 살짝 흔들어 손으로 그린 느낌을 낸다."""
    rng = np.random.default_rng(seed)
    w, h = img.size
    gw, gh = max(2, w // 90), max(2, h // 90)
    def field():
        f = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        return (np.asarray(f, dtype=np.float32) / 255.0 - 0.5) * 2 * amp
    dx, dy = field(), field()
    yy, xx = np.mgrid[0:h, 0:w]
    sx = np.clip((xx + dx).round().astype(np.int32), 0, w - 1)
    sy = np.clip((yy + dy).round().astype(np.int32), 0, h - 1)
    arr = np.asarray(img)
    return Image.fromarray(arr[sy, sx])


# ---------------------------------------------------------------- 효과 배경
def fx_background(kind: str, w: int, h: int, cx: float, cy: float, seed: int = 0) -> Image.Image:
    rng = random.Random(seed)
    if kind == "gloom":
        im = Image.new("RGBA", (w, h), (78, 82, 120, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, w, int(26 * S)):
            x = i + rng.randint(0, 8 * S)
            d.line([(x, 0), (x, int(h * rng.uniform(0.35, 0.75)))], fill=(60, 62, 96), width=int(5 * S))
        return im
    if kind == "flash":
        im = Image.new("RGBA", (w, h), (255, 236, 120, 255))
        d = ImageDraw.Draw(im)
        n = 22
        r = math.hypot(w, h)
        for i in range(n):
            a0 = 2 * math.pi * i / n
            a1 = a0 + math.pi / n
            d.polygon([(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                       (cx + r * math.cos(a1), cy + r * math.sin(a1))], fill=(255, 214, 70))
        return im
    if kind == "sparkle":
        im = Image.new("RGBA", (w, h), (255, 222, 232, 255))
        d = ImageDraw.Draw(im)
        for _ in range(14):
            x, y, s = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(10, 26) * S
            _star(d, x, y, s, (255, 255, 255))
        return im
    if kind == "fire":
        im = Image.new("RGBA", (w, h), (240, 92, 70, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, w + 40 * S, int(70 * S)):
            top = h * rng.uniform(0.25, 0.5)
            d.polygon([(i - 50 * S, h), (i, top), (i + 50 * S, h)], fill=(250, 150, 70))
            d.polygon([(i - 26 * S, h), (i, top + h * 0.2), (i + 26 * S, h)], fill=(255, 214, 90))
        return im
    if kind == "cider":  # 사이다 반격 컷 (레퍼런스 피드백 2026-12-24: 삼우실의 사이다 전개)
        im = Image.new("RGBA", (w, h), (150, 230, 214, 255))
        d = ImageDraw.Draw(im)
        for _ in range(40):
            x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(5, 22) * S
            d.ellipse((x - r, y - r, x + r, y + r), fill=(214, 248, 240), outline=(255, 255, 255), width=int(3 * S))
            d.arc((x - r * 0.6, y - r * 0.6, x + r * 0.2, y + r * 0.2), 190, 260, fill=(255, 255, 255), width=int(3 * S))
        return im
    if kind == "tint":
        return Image.new("RGBA", (w, h), (226, 238, 250, 255))
    # focus (집중선): 흰 바탕에 가장자리에서 중심으로 모이는 선
    im = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    r_out = math.hypot(w, h)
    r_in = min(w, h) * 0.42
    for i in range(110):
        a = rng.uniform(0, 2 * math.pi)
        ri = r_in * rng.uniform(0.9, 1.3)
        wd = rng.uniform(2, 6) * S
        p_in = (cx + ri * math.cos(a), cy + ri * math.sin(a))
        p_out = (cx + r_out * math.cos(a), cy + r_out * math.sin(a))
        perp = (-math.sin(a) * wd, math.cos(a) * wd)
        d.polygon([p_in, (p_out[0] + perp[0], p_out[1] + perp[1]), (p_out[0] - perp[0], p_out[1] - perp[1])],
                  fill=(40, 40, 48))
    return im


def _star(d, x, y, s, fill):
    pts = []
    for i in range(8):
        r = s if i % 2 == 0 else s * 0.32
        a = math.pi / 4 * i - math.pi / 2
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    d.polygon(pts, fill=fill, outline=INK, width=int(2 * S))


# ---------------------------------------------------------------- 기호
def draw_mark(d, kind: str, hx: float, hy: float, R: float, dr: int) -> None:
    """hx, hy: 머리 중심(픽셀, S 배율 적용 후), R: 머리 반지름."""
    lw = int(4 * S)
    if kind == "sweat":
        x, y, s = hx + dr * R * 0.95, hy - R * 0.55, R * 0.16
        d.polygon([(x, y - s * 1.6), (x - s, y), (x + s, y)], fill=(130, 200, 250))
        d.ellipse((x - s, y - s, x + s, y + s), fill=(130, 200, 250), outline=INK, width=lw)
        d.line([(x - s * 0.95, y - s * 0.2), (x, y - s * 1.7), (x + s * 0.95, y - s * 0.2)], fill=INK, width=lw)
    elif kind == "anger":
        x, y, s = hx + dr * R * 0.78, hy - R * 0.78, R * 0.2
        for ang in (45, 135, 225, 315):
            a = math.radians(ang)
            px, py = x + s * math.cos(a), y + s * math.sin(a)
            d.arc((px - s * 0.7, py - s * 0.7, px + s * 0.7, py + s * 0.7),
                  ang + 90, ang + 270, fill=(230, 50, 50), width=int(6 * S))
    elif kind in ("surprise", "question"):
        ch = "!" if kind == "surprise" else "?"
        f = font(int(R * 0.7), sfx=True)
        x, y = hx + dr * R * 0.9, hy - R * 1.25
        d.text((x, y), ch * (2 if kind == "surprise" else 1), font=f, fill=(240, 70, 60) if ch == "!" else (70, 110, 220),
               stroke_width=int(4 * S), stroke_fill=WHITE_, anchor="mm")
    elif kind == "dots":
        y = hy - R * 1.25
        for i in range(3):
            x = hx - R * 0.35 + i * R * 0.35
            d.ellipse((x - R * 0.06, y - R * 0.06, x + R * 0.06, y + R * 0.06), fill=INK)
    elif kind == "heart":
        x, y, s = hx + dr * R * 0.95, hy - R * 0.9, R * 0.18
        d.ellipse((x - s, y - s, x, y), fill=(250, 90, 120))
        d.ellipse((x, y - s, x + s, y), fill=(250, 90, 120))
        d.polygon([(x - s, y - s * 0.4), (x + s, y - s * 0.4), (x, y + s * 0.9)], fill=(250, 90, 120))
    elif kind == "sparkle":
        _star(d, hx + dr * R * 1.0, hy - R * 0.8, R * 0.18, (255, 230, 90))
        _star(d, hx + dr * R * 1.25, hy - R * 0.4, R * 0.1, (255, 230, 90))


WHITE_ = (255, 255, 255)


# ---------------------------------------------------------------- 컷
def _shot_params(shot: str, ph: float, n: int, pw: float = 992) -> tuple[float, float]:
    """(scale, cy_target) 반환. 샷 크기에 맞춰 인물 크기와 머리 높이를 정한다.
    큰 컷(한 장 1컷)에서도 인물이 과하게 커지지 않도록 너비 기준 상한을 둔다."""
    if shot == "close":
        return min(ph * 0.62 / 256, pw * 0.5 / 256), ph * 0.55
    if shot == "medium":
        sc = min(ph * 0.74 / 403, pw * 0.6 / 403) * (0.92 if n > 1 else 1.0)
        return sc, ph * 0.43 + max(0.0, (ph - 600) * 0.3)
    return min(ph * 0.74 / 523, pw * 0.34 / 523 * 2), None  # wide: 바닥 기준


def _ground_for(c: dict, pose: str, scale: float, cy: float) -> float:
    k = scale * c.get("height", 1.0)
    R = 128 * k
    seated = pose in ("sit", "desk")
    hip_from_ground = 105 * k if seated else 120 * k
    neck = cy + R * 0.82
    hip = neck + 170 * k
    return hip + hip_from_ground


def _head(c: dict, pose: str, scale: float, ground: float) -> tuple[float, float]:
    k = scale * c.get("height", 1.0)
    R = 128 * k
    seated = pose in ("sit", "desk")
    hip = ground - (105 * k if seated else 120 * k)
    neck = hip - 170 * k
    return neck - R * 0.82, R


def _bg_crop(name: str, pw: int, ph: int, shot: str) -> Image.Image:
    full = drawn.background(name)  # W*S x H*S
    fw, fh = full.size
    tw, th = pw * S, ph * S
    k = tw / fw
    scaled = full.resize((tw, int(fh * k)), Image.LANCZOS)
    if shot == "wide":
        bottom = int(scaled.height * 0.95)
    elif shot == "medium":
        bottom = int(scaled.height * 0.78)
    else:
        bottom = int(scaled.height * 0.66)
    top = max(0, bottom - th)
    crop = scaled.crop((0, top, tw, top + th))
    if crop.height < th:
        canvas = Image.new("RGBA", (tw, th), scaled.getpixel((5, 5)))
        canvas.paste(crop, (0, 0))
        crop = canvas
    return crop


def render_card(card: dict, pw: int, ph: int) -> Image.Image:
    """독자 제보 DM 카드 (레퍼런스 피드백 2026-12-23: 사연 제보형 인스타툰의 도입부)."""
    im = Image.new("RGB", (pw, ph), (236, 230, 250))
    d = ImageDraw.Draw(im)
    for y in range(ph):  # 위에서 아래로 연보라에서 분홍으로
        t = y / ph
        d.line([(0, y), (pw, y)], fill=(int(232 + 18 * t), int(226 - 6 * t), int(250 - 18 * t)))
    hf = font(34)
    d.ellipse((40, 36, 112, 108), fill=(255, 255, 255), outline=INK, width=4)
    d.text((76, 72), "?", font=font(44, sfx=True), fill=(170, 120, 220), anchor="mm")
    d.text((130, 50), clean(card.get("sender", "익명 제보")), font=hf, fill=INK)
    d.text((130, 88), clean(card.get("sub", "DM으로 온 사연")), font=font(26), fill=(120, 110, 140))
    f = font(42 if ph > 500 else 38)
    rows = wrap(d, card["text"], f, int(pw * 0.72))
    lh = int(f.size * 1.4)
    bw = int(max(d.textlength(r, font=f) for r in rows) + 70)
    bh = lh * len(rows) + 50
    x0, y0 = 48, max(140, (ph - bh) // 2 + 30)
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=36, fill=(255, 255, 255), outline=INK, width=4)
    for j, r in enumerate(rows):
        d.text((x0 + 35, y0 + 25 + j * lh), r, font=f, fill=INK)
    d.text((x0 + bw + 14, y0 + bh - 34), card.get("time", "오전 2:14"), font=font(24), fill=(130, 120, 150))
    return im


def render_chat(chat: dict, pw: int, ph: int) -> Image.Image:
    """메신저 대화 화면 컷 (레퍼런스 피드백 2026-12-27: 연애·관계 썰은 실제 대화 화면이 몰입을 만든다).
    chat: {"title": "지은", "messages": [{"from": "them"|"me", "text": "...",
           "name": "보낸 사람(단톡방, 선택)", "time": "월 10:02(선택)", "read": true(선택, "읽음" 표시)}]}"""
    im = Image.new("RGB", (pw, ph), (186, 206, 224))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, pw, 86), fill=(166, 188, 208))
    tf = font(36)
    d.text((pw / 2, 43), clean(chat.get("title", "")), font=tf, fill=INK, anchor="mm")
    d.text((34, 43), "<", font=tf, fill=INK, anchor="mm")
    f = font(38 if ph > 500 else 34)
    lh = int(f.size * 1.3)
    msgs = chat.get("messages", [])
    blocks = []
    for m in msgs:
        rows = wrap(d, m["text"], f, int(pw * 0.58))
        bw = int(max(d.textlength(r, font=f) for r in rows) + 48)
        bh = lh * len(rows) + 30
        blocks.append((m, rows, bw, bh))
    sf = font(24)
    name_h = 32
    total = sum(b[3] + 22 + (name_h if b[0].get("name") else 0) for b in blocks)
    y = max(110, ph - total - 24)
    for m, rows, bw, bh in blocks:
        me = m.get("from") == "me"
        if m.get("name") and not me:
            d.text((110, y), clean(m["name"]), font=sf, fill=(70, 84, 104))
            y += name_h
        if me:
            x0 = pw - bw - 30
            fill = (255, 235, 51)
        else:
            x0 = 110
            fill = (255, 255, 255)
            d.rounded_rectangle((28, y, 92, y + 64), radius=24, fill=(150, 170, 200))
        d.rounded_rectangle((x0, y, x0 + bw, y + bh), radius=22, fill=fill)
        for j, r in enumerate(rows):
            d.text((x0 + 24, y + 15 + j * lh), r, font=f, fill=INK)
        # 말풍선 옆 시간과 읽음 표시 (읽씹 소재용)
        side = [(t, col) for t, col in (("읽음" if m.get("read") else "", (214, 60, 60)),
                                        (clean(m.get("time", "")), (84, 98, 118))) if t]
        ty = y + bh - 30 * len(side)
        for t, col in side:
            d.text((x0 - 12, ty) if me else (x0 + bw + 12, ty), t, font=sf, fill=col, anchor="ra" if me else "la")
            ty += 30
        y += bh + 22
    return im


def render_dex(dex: dict, pw: int, ph: int, seed: int = 0) -> Image.Image:
    """빌런 도감 카드 컷 (레퍼런스 피드백 2026-12-28: 빌런을 뚜렷한 유형으로 캐릭터화).
    dex: {"no": 2, "id": "park_villain", "expression": "smirk", "name": "읽씹 장인", "sub": "옆 팀 박 대리",
          "stats": [["읽는 속도", 100], ...], "weak": "약점 한 줄"}"""
    im = Image.new("RGB", (pw, ph), (255, 244, 214))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, pw, 72), fill=(214, 60, 60))
    d.text((30, 36), f"빌런 도감 No.{dex['no']}", font=font(38), fill=WHITE_, anchor="lm")
    top, pad = 72 + 24, 28
    side = min(ph - top - pad, int(pw * 0.4))
    face = render_panel({"shot": "close", "fx": "tint",
                         "cast": [{"id": dex["id"], "expression": dex.get("expression", "smirk")}]}, side, side, seed)
    im.paste(face, (pad, top))
    d.rectangle((pad, top, pad + side, top + side), outline=INK, width=5)
    x, right = pad + side + 34, pw - 34
    d.text((x, top - 6), clean(dex["name"]), font=font(62, sfx=True), fill=INK)
    d.text((x, top + 70), clean(dex.get("sub", "")), font=font(32), fill=(110, 100, 110))
    f = font(30)
    stats = dex.get("stats", [])[:3]
    weak = dex.get("weak")
    y0, y1 = top + 128, top + side - (50 if weak else 0)
    step = (y1 - y0) / max(1, len(stats))
    label_w = max((d.textlength(clean(n), font=f) for n, _ in stats), default=0) + 20
    for i, (name, v) in enumerate(stats):
        cy = int(y0 + step * (i + 0.5))
        d.text((x, cy), clean(name), font=f, fill=INK, anchor="lm")
        bx, bx1 = x + label_w, right - 70
        d.rounded_rectangle((bx, cy - 13, bx1, cy + 13), radius=13, fill=WHITE_, outline=INK, width=3)
        w = max(26, (bx1 - bx) * v / 100)
        d.rounded_rectangle((bx, cy - 13, bx + w, cy + 13), radius=13,
                            fill=(240, 90, 80) if v >= 50 else (120, 170, 230), outline=INK, width=3)
        d.text((right, cy), str(v), font=f, fill=INK, anchor="rm")
    if weak:
        d.text((x, top + side), clean("약점: " + weak), font=f, fill=(214, 60, 60), anchor="ls")
    return im


def render_panel(p: dict, pw: int, ph: int, seed: int = 0) -> Image.Image:
    """한 컷을 pw x ph 크기로 그린다 (말풍선 포함)."""
    if p.get("chat"):
        return render_chat(p["chat"], pw, ph)
    if p.get("dex"):
        return render_dex(p["dex"], pw, ph, seed)
    if p.get("card"):
        return render_card(p["card"], pw, ph)
    shot = p.get("shot", "wide")
    fx = p.get("fx", "none")
    cast = p.get("cast", [])
    n = len(cast)
    scale, cy_t = _shot_params(shot, ph, n, pw)
    default_x = {1: [0.5], 2: [0.28, 0.72]}.get(n, [])

    placements = []
    for i, m in enumerate(cast):
        c = drawn.CHARACTERS[m["id"]]
        x = m.get("x", default_x[i] if i < len(default_x) else 0.5)
        pose = m.get("pose", "stand")
        sc = scale * m.get("zoom", 1.0)
        if cy_t is None:
            ground = ph * 0.97
        else:
            ground = _ground_for(c, pose, sc, cy_t + (ph * 0.04 if c.get("height", 1) < 0.95 else 0))
        placements.append((m, c, x * pw, ground, sc, pose))

    # 배경
    head_cx = sum(pl[2] for pl in placements) / n if n else pw / 2
    if fx != "none" or p.get("background", "plain") == "plain":
        hy = _head(placements[0][1], placements[0][5], placements[0][4], placements[0][3])[0] if n else ph / 2
        im = fx_background(fx if fx != "none" else "tint", pw * S, ph * S, head_cx * S, hy * S, seed)
    else:
        im = _bg_crop(p["background"], pw, ph, shot)

    d = ImageDraw.Draw(im)
    for m, c, cx, ground, sc, pose in placements:
        flip = m.get("flip", cx > pw / 2)
        drawn.draw_character(im, m["id"], cx, ground, m.get("expression", "neutral"), pose,
                             scale=sc, flip=flip, view=m.get("view", "front"))
        d = ImageDraw.Draw(im)
        mark = m.get("mark", "none")
        if mark != "none":
            hy, R = _head(c, pose, sc, ground)
            draw_mark(d, mark, cx * S, hy * S, R * S, -1 if flip else 1)

    im = wobble(im.convert("RGB"), amp=1.6 * S, seed=seed)
    im = im.resize((pw, ph), Image.LANCZOS)

    # 말풍선
    heads = {}
    for m, c, cx, ground, sc, pose in placements:
        hy, R = _head(c, pose, sc, ground)
        heads[m["id"]] = (cx, hy, R)
    _name_tags(im, placements, pw, ph)
    _bubbles(im, p.get("lines", []), heads, pw, ph)
    if p.get("sfx"):
        _sfx(im, p["sfx"], pw, ph)
    return im


def _name_tags(im: Image.Image, placements: list, pw: int, ph: int) -> None:
    """처음 나오는 인물 옆에 이름표 (레퍼런스 피드백 2026-12-26: 고정 캐릭터를 빨리 각인시키기)."""
    d = ImageDraw.Draw(im)
    f = font(30 if ph > 700 else 26)
    for m, c, cx, ground, sc, pose in placements:
        if not m.get("tag"):
            continue
        hy, R = _head(c, pose, sc, ground)
        text = clean(m["tag"])
        tw = d.textlength(text, font=f)
        flip = m.get("flip", cx > pw / 2)
        x = cx + (-R * 1.05 - tw - 30 if flip else R * 1.05)
        x = min(max(x, 12), pw - tw - 42)
        y = min(max(hy + R * 0.35, 12), ph - 60)
        d.rounded_rectangle((x, y, x + tw + 30, y + f.size + 18), radius=12, fill=(30, 28, 34))
        d.text((x + 15, y + 8), text, font=f, fill=(255, 255, 255))


def _bubbles(im: Image.Image, lines: list[dict], heads: dict, pw: int, ph: int) -> None:
    d = ImageDraw.Draw(im)
    f = font(40 if ph > 700 else 36)
    y = 22
    used_side = {}
    for i, ln in enumerate(lines[:3]):
        text = ln["text"].strip()
        spk = ln.get("speaker")
        thought = text.startswith("(") and text.endswith(")")
        if thought:
            text = text[1:-1]
        shout = text.endswith("!!") or ln.get("style") == "shout"
        hx = heads.get(spk, (None,))[0]
        if hx is None:
            side = "left" if i % 2 == 0 else "right"
        else:
            side = "left" if hx < pw / 2 else "right"
        rows = wrap(d, text, f, int(pw * 0.52))
        lh = int(f.size * 1.28)
        bw = int(max(d.textlength(r, font=f) for r in rows) + 64)
        bh = lh * len(rows) + 40
        if hx is not None:
            x0 = int(min(max(hx - bw / 2 + (-60 if side == "left" else 60), 16), pw - bw - 16))
        else:
            x0 = 22 if side == "left" else pw - bw - 22
        if used_side.get(side) is not None and y < used_side[side]:
            y = used_side[side]
        box = (x0, y, x0 + bw, y + bh)
        if shout:
            _spiky(d, box)
        elif thought:
            d.rounded_rectangle(box, radius=bh // 2, fill=WHITE_, outline=INK, width=4)
            if hx is not None:
                hy = heads[spk][1]
                for j, r in enumerate((14, 10, 6)):
                    tx = x0 + bw / 2 + (hx - (x0 + bw / 2)) * (0.25 + j * 0.2)
                    ty = y + bh + 14 + j * 22
                    d.ellipse((tx - r, ty - r, tx + r, ty + r), fill=WHITE_, outline=INK, width=3)
        else:
            d.rounded_rectangle(box, radius=min(bh // 2, 46), fill=WHITE_, outline=INK, width=4)
            if hx is not None:
                hy, R = heads[spk][1], heads[spk][2]
                bx = min(max(hx, x0 + 40), x0 + bw - 40)
                tip_y = min(y + bh + 46, hy - R * 1.0)
                if tip_y > y + bh + 10:
                    d.polygon([(bx - 18, y + bh - 3), (bx + 18, y + bh - 3), (bx + (hx - bx) * 0.3, tip_y)], fill=WHITE_)
                    d.line([(bx - 18, y + bh - 1), (bx + (hx - bx) * 0.3, tip_y), (bx + 18, y + bh - 1)],
                           fill=INK, width=4, joint="curve")
        for j, r in enumerate(rows):
            tw = d.textlength(r, font=f)
            d.text((x0 + (bw - tw) / 2, y + 20 + j * lh), r, font=f, fill=INK)
        used_side[side] = y + bh + 30
        y += int(bh * 0.55) + 18


def _spiky(d, box):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + 18, (y1 - y0) / 2 + 16
    pts = []
    n = 26
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 if i % 2 == 0 else 0.84
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    d.polygon(pts, fill=WHITE_, outline=INK, width=4)


def _sfx(im, sfx: dict, pw: int, ph: int) -> None:
    text = clean(sfx["text"])
    size = int(sfx.get("size", 110) * (ph / 1100) ** 0.5)
    f = font(size, sfx=True)
    tmp = Image.new("RGBA", (int(size * len(text) * 1.2 + 60), int(size * 1.6)), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    color = tuple(sfx.get("color", (240, 70, 60)))
    td.text((30, 20), text, font=f, fill=color, stroke_width=8, stroke_fill=WHITE_)
    td.text((30, 20), text, font=f, fill=color, stroke_width=3, stroke_fill=INK)
    tmp = tmp.rotate(sfx.get("rot", 8), expand=True, resample=Image.BICUBIC)
    x = int(sfx.get("x", 0.75) * pw - tmp.width / 2)
    y = int(sfx.get("y", 0.5) * ph - tmp.height / 2)
    im.paste(tmp, (x, y), tmp)


# ---------------------------------------------------------------- 페이지
def render_page(page: dict, seed: int = 0) -> Image.Image:
    canvas = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(canvas)
    panels = page["panels"]
    nf = font(40)
    inner_w = W - 2 * MARGIN
    # 내레이션 높이 먼저 계산
    nar_rows = [wrap(d, p.get("narration", ""), nf, inner_w - 10) if p.get("narration") else [] for p in panels]
    nar_h = [len(r) * 54 + (14 if r else 0) for r in nar_rows]
    avail = H - 2 * MARGIN - sum(nar_h) - GUTTER * (len(panels) - 1)
    weights = [p.get("weight", 1.0) for p in panels]
    y = MARGIN
    if page.get("recap"):  # 지난 이야기 띠 (레퍼런스 피드백 2026-12-25: 전후 편이 자연스럽게 이어지게)
        rf = font(30)
        rows = wrap(d, "지난 이야기: " + page["recap"], rf, inner_w - 40)
        rh = len(rows) * 40 + 24
        d.rounded_rectangle((MARGIN, y, MARGIN + inner_w, y + rh), radius=14, fill=(240, 236, 228))
        for j, r in enumerate(rows):
            d.text((MARGIN + 20, y + 12 + j * 40), r, font=rf, fill=(110, 104, 116))
        y += rh + 18
        avail -= rh + 18
    for i, p in enumerate(panels):
        for r in nar_rows[i]:
            d.text((MARGIN + 6, y), r, font=nf, fill=INK)
            y += 54
        if nar_rows[i]:
            y += 14
        ph = int(avail * weights[i] / sum(weights))
        img = render_panel(p, inner_w, ph, seed=seed * 10 + i)
        canvas.paste(img, (MARGIN, y))
        d.rounded_rectangle((MARGIN, y, MARGIN + inner_w, y + ph), radius=6, outline=INK, width=6)
        y += ph + GUTTER
    return canvas


def render_cover(panel: dict, series_title: str, ep_no: int, title: str, hook: str, seed: int = 0) -> Image.Image:
    canvas = Image.new("RGB", (W, H), PAGE)
    art_h = 900
    # 표지는 가장 감정이 센 컷 + 핵심 대사 한 줄 (레퍼런스 피드백 2026-12-22)
    img = render_panel(dict(panel, lines=panel.get("cover_lines", [])), W, art_h, seed=seed)
    canvas.paste(img, (0, 0))
    d = ImageDraw.Draw(canvas)
    d.line([(0, art_h), (W, art_h)], fill=INK, width=6)
    tag = clean(f"{series_title} {ep_no}화")
    tf = font(40)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle((MARGIN, art_h + 40, MARGIN + tw + 50, art_h + 104), radius=32, fill=(255, 214, 0), outline=INK, width=4)
    d.text((MARGIN + 25, art_h + 50), tag, font=tf, fill=INK)
    big = font(80, sfx=True)
    yy = art_h + 128
    for r in wrap(d, title, big, W - 2 * MARGIN)[:2]:
        d.text((MARGIN, yy), r, font=big, fill=INK)
        yy += 96
    hf = font(40)
    d.text((MARGIN, yy + 6), clean(hook), font=hf, fill=(110, 106, 120))
    nf = font(32)
    label = "넘겨서 보기 >"
    d.text((W - MARGIN - d.textlength(label, font=nf), H - 64), label, font=nf, fill=(150, 146, 160))
    return canvas


def render_outro(channel: dict, teaser: str | None = None, ask: str | None = None) -> Image.Image:
    canvas = Image.new("RGB", (W, H), (255, 241, 201))
    d = ImageDraw.Draw(canvas)
    y = 380
    if ask:  # 독자에게 던지는 판결 질문 (레퍼런스 피드백 2026-12-28: 독자가 배심원이 되는 참여형 마무리)
        y = 150
        af = font(50)
        rows = wrap(d, ask, af, W - 260)
        bh = len(rows) * 70 + 60
        d.rounded_rectangle((90, y, W - 90, y + bh), radius=40, fill=(255, 255, 255), outline=INK, width=5)
        for j, r in enumerate(rows):
            d.text((W / 2, y + 30 + j * 70 + 35), r, font=af, fill=INK, anchor="mm")
        y += bh + 110
    if teaser:
        tf = font(46)
        for r in wrap(d, teaser, tf, W - 200):
            d.text(((W - d.textlength(r, font=tf)) / 2, y), r, font=tf, fill=INK)
            y += 64
        y += 80
    big = font(76, sfx=True)
    for text, f, gap in [(channel["name"], big, 120), (channel["tagline"], font(40), 150),
                         (f"팔로우 {channel['handle']}", font(56), 0)]:
        for r in wrap(d, text, f, W - 160):
            d.text(((W - d.textlength(r, font=f)) / 2, y), r, font=f, fill=INK)
            y += f.size + 18
        y += gap - f.size
    return canvas
