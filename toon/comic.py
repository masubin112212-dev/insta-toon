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
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from . import drawn, figure, scenes
from .config import ROOT

W, H = 1080, 1350
S = drawn.S
INK = (30, 28, 34)
PAGE = (255, 253, 248)
MARGIN = 44
GUTTER = 30

SHOTS = ["wide", "medium", "close"]
FX = ["none", "focus", "gloom", "flash", "sparkle", "tint", "fire", "cider", "snow"]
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
    if kind == "snow":  # 눈 오는 낮 (2026-12-29)
        im = Image.new("RGBA", (w, h), (186, 214, 240, 255))
        d = ImageDraw.Draw(im)
        d.ellipse((-w * 0.3, h * 0.72, w * 0.75, h * 1.5), fill=(238, 245, 252))
        d.ellipse((w * 0.35, h * 0.66, w * 1.4, h * 1.5), fill=(250, 252, 255))
        for _ in range(70):
            x, y, r = rng.uniform(0, w), rng.uniform(0, h * 0.85), rng.uniform(3, 9) * S
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255))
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
        x, y = hx + dr * R * 1.12, hy - R * 0.55  # 말풍선에 가리지 않게 머리 옆에 둔다
        d.text((x, y), ch * (2 if kind == "surprise" else 1), font=f, fill=(240, 70, 60) if ch == "!" else (70, 110, 220),
               stroke_width=int(4 * S), stroke_fill=WHITE_, anchor="mm")
    elif kind == "dots":
        y = hy - R * 0.45
        for i in range(3):
            x = hx + dr * R * (1.02 + i * 0.22)
            d.ellipse((x - R * 0.06, y - R * 0.06, x + R * 0.06, y + R * 0.06), fill=INK, outline=WHITE_, width=int(2 * S))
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
PROPS = {"office": "laptop", "cafe": "cup", "home": "cup"}  # 책상 자세에서 책상 위에 놓을 물건 (나머지는 책)


def _place(c: dict, shot: str, n: int, pw: int, ph: int, zoom: float = 1.0, talk: int = 0) -> tuple[float, float]:
    """(단위당 픽셀, 턱 끝의 y). 머리 높이가 200 단위다. 말풍선이 놓일 위쪽을 비워 둔다."""
    if shot == "close":
        k, chin = min(ph * 0.52, pw * 0.42) / 200, 0.80
    elif shot == "medium":
        k, chin = min(ph * 0.36, pw * (0.30 if n > 1 else 0.34)) / 200, 0.62
    else:
        k, chin = min(ph * 0.25, pw * 0.24) / 200, 0.50
    if ph > 1000:  # 꽉 찬 한 컷 페이지는 얼굴을 더 크게
        if shot == "close":
            k, chin = pw * 0.60 / 200, 0.84
        elif shot == "medium":
            k = pw * (0.33 if n > 1 else 0.46) / 200
    k *= zoom
    chin = (chin + (0.05 if talk > 1 and shot != "close" else 0)) * ph  # 대사가 많으면 조금 내려 자리를 만든다
    if ph > 700 and shot != "close":  # 세로로 긴 컷은 인물을 아래로 내려 빈 바닥을 줄인다
        chin = max(chin, ph - (430 if shot == "medium" else figure.ground_units({}) + 40) * k)
    return k, chin + (1.0 - c.get("height", 1.0)) * 330 * k * (0.35 if shot == "close" else 1)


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


def render_call(call: dict, pw: int, ph: int) -> Image.Image:
    """전화 화면 컷 (레퍼런스 피드백 2026-12-31: 벨이 울리는 순간에 끊는 감각 중단형 클리프행어).
    call: {"name": "지은", "time": "오후 11:59"} 은 걸려 온 전화,
          {"name": "지은", "timer": "00:03", "say": "상대의 말"} 은 통화 중 화면"""
    im = Image.new("RGB", (pw, ph))
    d = ImageDraw.Draw(im)
    for y in range(ph):
        t = y / ph
        d.line([(0, y), (pw, y)], fill=(int(44 + 26 * t), int(48 + 14 * t), int(82 + 30 * t)))
    cx = pw / 2
    say = call.get("say")
    live = bool(call.get("timer"))
    R = int(ph * 0.12)
    cy = int(ph * 0.21)
    if not live:  # 벨이 울리는 물결
        for i, col in ((3, (62, 66, 108)), (2, (76, 80, 126)), (1, (94, 98, 148))):
            rr = R + i * R * 0.36
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(206, 212, 232))
    d.ellipse((cx - R * .36, cy - R * .56, cx + R * .36, cy + R * .16), fill=(140, 148, 184))
    d.pieslice((cx - R * .66, cy + R * .22, cx + R * .66, cy + R * 1.42), 180, 360, fill=(140, 148, 184))
    d.text((cx, ph * 0.46), clean(call.get("name", "")), font=font(int(ph * 0.125), sfx=True), fill=WHITE_, anchor="mm")
    sub = call["timer"] if live else "전화가 왔습니다  " + call.get("time", "")
    d.text((cx, ph * 0.575), clean(sub), font=font(32), fill=(196, 202, 226), anchor="mm")

    def button(x, y, r, col, down):
        d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=WHITE_, width=4)
        t = Image.new("RGBA", (int(r * 2), int(r * 2)), (0, 0, 0, 0))
        q = ImageDraw.Draw(t)
        q.arc((r * .5, r * .72, r * 1.5, r * 1.72), 200, 340, fill=WHITE_, width=int(r * .2))
        for ex in (.56, 1.44):
            q.rounded_rectangle((r * (ex - .17), r * .92, r * (ex + .17), r * 1.24), radius=int(r * .08), fill=WHITE_)
        t = t.rotate(0 if down else 225, resample=Image.BICUBIC)
        im.paste(t, (int(x - r), int(y - r)), t)

    if say:
        f = font(46)
        rows = wrap(d, say, f, int(pw * 0.78))
        lh, bw = int(f.size * 1.3), int(max(d.textlength(q, font=f) for q in rows) + 80)
        bh = lh * len(rows) + 44
        y0 = int(ph * 0.67)
        d.polygon([(cx - 22, y0 + 4), (cx + 22, y0 + 4), (cx, y0 - 26)], fill=WHITE_)
        d.rounded_rectangle((cx - bw / 2, y0, cx + bw / 2, y0 + bh), radius=36, fill=WHITE_)
        for j, q in enumerate(rows):
            d.text((cx, y0 + 22 + (j + 0.5) * lh), q, font=f, fill=INK, anchor="mm")
    else:
        br = int(ph * 0.1)
        button(pw * 0.3, ph * 0.8, br, (226, 66, 62), True)
        button(pw * 0.7, ph * 0.8, br, (66, 180, 104), False)
    if call.get("sfx"):
        _sfx(im, call["sfx"], pw, ph)
    return im


def render_screen(sc: dict, pw: int, ph: int) -> Image.Image:
    """회의실 화면 컷 (레퍼런스 피드백 2027-01-01: 말싸움 대신 화면에 뜬 증거로 판을 뒤집는다).
    발표 자료: {"title": "하반기 매출 분석", "by": "발표: 오 과장"}
    파일 정보: {"title": "파일 정보", "rows": [["만든 사람", "수진"], ...], "mark": 0}  mark 는 빨간 동그라미를 칠 줄"""
    im = Image.new("RGB", (pw, ph), (74, 78, 98))
    d = ImageDraw.Draw(im)
    d.rectangle((0, ph * 0.9, pw, ph), fill=(54, 56, 72))
    x0, y0, x1, y1 = int(pw * 0.09), int(ph * 0.06), int(pw * 0.91), int(ph * 0.86)
    d.rectangle((x0 - 12, y0 - 12, x1 + 12, y1 + 12), fill=(38, 38, 50))
    d.rectangle((x0, y0, x1, y1), fill=(253, 253, 250))
    sw, sh = x1 - x0, y1 - y0
    rows = sc.get("rows")
    if rows:
        bar = int(sh * 0.17)
        d.rectangle((x0, y0, x1, y0 + bar), fill=(222, 228, 240))
        d.text((x0 + 28, y0 + bar / 2), clean(sc.get("title", "")), font=font(34), fill=INK, anchor="lm")
        cx, cy = x1 - 38, y0 + bar / 2
        for a in (-1, 1):
            d.line([(cx - 11, cy - 11 * a), (cx + 11, cy + 11 * a)], fill=INK, width=4)
        f = font(36)
        lw = max(d.textlength(clean(a), font=f) for a, _ in rows) + 40
        step = (sh - bar - 20) / len(rows)
        for i, (a, b) in enumerate(rows):
            cy = y0 + bar + 10 + step * (i + 0.5)
            if i:
                d.line([(x0 + 28, cy - step / 2), (x1 - 28, cy - step / 2)], fill=(226, 226, 230), width=2)
            d.text((x0 + 36, cy), clean(a), font=f, fill=(120, 118, 132), anchor="lm")
            hot = sc.get("mark") == i
            d.text((x0 + 36 + lw, cy), clean(b), font=font(44) if hot else f, fill=(214, 50, 44) if hot else INK, anchor="lm")
            if hot:
                tw = d.textlength(clean(b), font=font(44))
                for k in (0, 5):  # 손으로 두 번 돌려 그린 동그라미
                    d.arc((x0 + 8 + lw - k, cy - step * 0.46 + k, x0 + 64 + lw + tw + k, cy + step * 0.44), 200 + k * 6, 540 + k * 6,
                          fill=(214, 50, 44), width=5)
    else:
        d.rectangle((x0, y0, x0 + 18, y1), fill=(70, 120, 200))
        d.text((x0 + 56, y0 + sh * 0.2), clean(sc.get("title", "")), font=font(int(sh * 0.17), sfx=True), fill=INK, anchor="lm")
        d.text((x0 + 58, y0 + sh * 0.42), clean(sc.get("by", "")), font=font(42), fill=(214, 50, 44), anchor="lm")
        for i, v in enumerate((0.28, 0.4, 0.34, 0.52, 0.66)):  # 막대그래프
            bx = x1 - 330 + i * 60
            d.rectangle((bx, y1 - 36 - sh * v * 0.62, bx + 40, y1 - 36), fill=(250, 170, 80) if i == 4 else (150, 184, 226))
        d.line([(x1 - 350, y1 - 34), (x1 - 24, y1 - 34)], fill=INK, width=4)
        for i, w in enumerate((0.36, 0.3, 0.33)):
            y = y0 + sh * (0.62 + i * 0.1)
            d.rounded_rectangle((x0 + 58, y, x0 + 58 + sw * w, y + 12), radius=6, fill=(214, 216, 224))
    if sc.get("sfx"):
        _sfx(im, sc["sfx"], pw, ph)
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
                         "cast": [{"id": dex["id"], "expression": dex.get("expression", "smirk"), "zoom": 1.3}]}, side, side, seed)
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


DOODLES = ["academy", "snow_outside", "snowman"]


def _doodle(kind: str, w: int, h: int, seed: int = 0) -> Image.Image:
    """그림일기 안에 들어가는 크레파스 그림. 아이가 그린 것처럼 일부러 서툴게 그린다."""
    q = 2
    im = Image.new("RGB", (w * q, h * q), (255, 255, 252))
    d = ImageDraw.Draw(im)
    u = min(w, h) * q / 100
    cx = w * q / 2
    lw = max(3, int(1.7 * u))
    line = (62, 54, 60)
    rng = random.Random(seed)

    def scribble(x0, y0, x1, y1, col):  # 지그재그로 칠한 면
        pts, y, left = [], y0, True
        while y < y1:
            pts.append(((x0 if left else x1) + rng.uniform(-2, 2) * u, y))
            y, left = y + 2.6 * u, not left
        d.line(pts, fill=col, width=int(2.2 * u), joint="curve")

    def kid(x, y, k, top, smile, hair=(40, 36, 44), glasses=True, long=False):
        """x: 가운데, y: 발끝, k: 크기"""
        for sx in (-1, 1):
            d.line([(x + sx * 4 * k, y - 16 * k), (x + sx * 5 * k, y)], fill=line, width=lw)
            d.line([(x + sx * 5 * k, y - 28 * k), (x + sx * 15 * k, y - (34 if smile else 20) * k)], fill=line, width=lw)
        d.polygon([(x - 6 * k, y - 32 * k), (x + 6 * k, y - 32 * k), (x + 10 * k, y - 14 * k), (x - 10 * k, y - 14 * k)],
                  fill=top, outline=line, width=lw)
        hy, hr = y - 44 * k, 13 * k
        d.rounded_rectangle((x - hr * 1.2, hy - hr * 1.2, x + hr * 1.2, hy + hr * (1.7 if long else 0.9)), radius=hr, fill=hair)
        d.ellipse((x - hr * .95, hy - hr * .7, x + hr * .95, hy + hr), fill=(255, 226, 206), outline=line, width=lw)
        for sx in (-1, 1):
            ex = x + sx * 5 * k
            d.ellipse((ex - 1.4 * k, hy - 1.4 * k, ex + 1.4 * k, hy + 1.4 * k), fill=line)
            if glasses:
                d.ellipse((ex - 4 * k, hy - 4 * k, ex + 4 * k, hy + 4 * k), outline=line, width=max(2, lw // 2))
        if smile:
            d.arc((x - 5 * k, hy + 1 * k, x + 5 * k, hy + 9 * k), 20, 160, fill=(214, 60, 60), width=lw)
        else:
            d.line([(x - 4 * k, hy + 7 * k), (x + 4 * k, hy + 7 * k)], fill=line, width=lw)

    def flakes(x0, y0, x1, y1, n):
        for _ in range(n):
            x, y, a = rng.uniform(x0, x1), rng.uniform(y0, y1), 1.8 * u
            for ang in (0, 60, 120):
                t = math.radians(ang)
                d.line([(x - a * math.cos(t), y - a * math.sin(t)), (x + a * math.cos(t), y + a * math.sin(t))],
                       fill=(110, 170, 230), width=max(2, int(0.7 * u)))

    hh = h * q
    if kind == "snowman":
        flakes(0, 4 * u, w * q, hh * 0.6, 22)
        scribble(0, hh - 12 * u, w * q, hh, (190, 216, 240))
        for yy, rr in ((hh - 20 * u, 13 * u), (hh - 41 * u, 10 * u)):
            d.ellipse((cx - rr, yy - rr, cx + rr, yy + rr), fill=(255, 255, 255), outline=line, width=lw)
        hy = hh - 42 * u
        for sx in (-1, 1):
            d.ellipse((cx + sx * 4 * u - u, hy - 2 * u, cx + sx * 4 * u + u, hy), fill=line)
            d.line([(cx + sx * 12 * u, hh - 23 * u), (cx + sx * 18 * u, hh - 31 * u)], fill=(130, 90, 60), width=lw)
        d.polygon([(cx, hy + u), (cx + 9 * u, hy + 3 * u), (cx, hy + 5 * u)], fill=(245, 140, 50))
        kid(cx - 32 * u, hh - 6 * u, u * 0.85, (164, 226, 206), True)
        kid(cx + 32 * u, hh - 6 * u, u * 1.05, (222, 196, 150), True, (120, 78, 52), False, True)
    else:
        scribble(0, hh - 10 * u, w * q, hh, (226, 206, 176))
        d.rectangle((cx - 46 * u, 8 * u, cx - 2 * u, 32 * u), fill=(120, 170, 140), outline=line, width=lw)  # 칠판
        for i in range(3):
            d.line([(cx - 41 * u, (14 + i * 6) * u), (cx - (12 + i * 6) * u, (14 + i * 6) * u)], fill=(255, 255, 255), width=lw // 2)
        kid(cx + 6 * u, hh - 14 * u, u * 1.15, (164, 226, 206), False)
        d.rectangle((cx - 16 * u, hh - 31 * u, cx + 28 * u, hh - 25 * u), fill=(226, 176, 110), outline=line, width=lw)
        for sx in (-12, 24):
            d.line([(cx + sx * u, hh - 25 * u), (cx + sx * u, hh - 6 * u)], fill=line, width=lw)
        if kind == "snow_outside":  # 상상한 눈: 구름 모양 생각 풍선 안에만 내린다
            bx, by = cx + 24 * u, 20 * u
            for ox, oy, rr in ((-12, 0, 13), (4, -5, 15), (17, 2, 12), (3, 6, 13)):
                d.ellipse((bx + (ox - rr) * u, by + (oy - rr) * u, bx + (ox + rr) * u, by + (oy + rr) * u), fill=(224, 238, 252))
            flakes(bx - 16 * u, by - 10 * u, bx + 20 * u, by + 10 * u, 9)
        else:
            tx, ty, rr = cx + 34 * u, 20 * u, 10 * u  # 시계
            d.ellipse((tx - rr, ty - rr, tx + rr, ty + rr), fill=(255, 250, 220), outline=line, width=lw)
            d.line([(tx, ty - 7 * u), (tx, ty), (tx + 5 * u, ty + 2 * u)], fill=(214, 60, 60), width=lw)
    return wobble(im, amp=1.1 * u, seed=seed).resize((w, h), Image.LANCZOS)


def render_diary(di: dict, pw: int, ph: int, seed: int = 0) -> Image.Image:
    """그림일기 컷 (레퍼런스 피드백 2026-12-29: 아이의 하루를 꾸미지 않고 기록하듯 보여준다).
    di: {"day": "방학 1일째", "weather": "맑음", "doodle": "academy", "text": "일기 글", "note": "빨간 펜 한 줄(선택)"}"""
    im = Image.new("RGB", (pw, ph), (255, 251, 236))
    d = ImageDraw.Draw(im)
    grid = (206, 190, 160)
    hf = font(34)
    d.rectangle((0, 0, pw, 74), fill=(255, 238, 190))
    d.line([(0, 74), (pw, 74)], fill=grid, width=4)
    d.text((34, 37), clean(di.get("day", "")), font=hf, fill=INK, anchor="lm")
    d.text((pw - 34, 37), clean("날씨: " + di.get("weather", "맑음")), font=hf, fill=INK, anchor="rm")
    pad = 28
    dw, dh = int(pw * 0.44), ph - 74 - pad * 2
    im.paste(_doodle(di.get("doodle", "academy"), dw, dh, seed), (pad, 74 + pad))
    d.rectangle((pad, 74 + pad, pad + dw, 74 + pad + dh), outline=INK, width=4)
    x0, x1 = pad * 2 + dw, pw - pad
    f = font(38)
    rows = wrap(d, di["text"], f, x1 - x0 - 12)
    notes = wrap(d, di["note"], f, x1 - x0 - 50) if di.get("note") else []
    lh = min(64, dh // max(1, len(rows) + len(notes) + (1 if notes else 0)))
    y = 74 + pad
    while y + lh <= 74 + pad + dh + 2:  # 줄 노트
        y += lh
        d.line([(x0, y), (x1, y)], fill=grid, width=2)
    for j, r in enumerate(rows):
        d.text((x0 + 6, 74 + pad + (j + 1) * lh - 8), r, font=f, fill=INK, anchor="ls")
    if notes:
        by1 = 74 + pad + dh
        by0 = by1 - lh * len(notes) - 24
        d.rounded_rectangle((x0, by0, x1, by1), radius=22, fill=(255, 251, 236), outline=(222, 54, 44), width=5)
        for j, r in enumerate(notes):
            d.text(((x0 + x1) / 2, by0 + 12 + (j + 0.5) * lh), r, font=f, fill=(222, 54, 44), anchor="mm")
    return im


STILLS = ["bread_desk"]


def _still(im: Image.Image, kind: str) -> None:
    """인물 없이 남은 흔적만 보여주는 컷 (레퍼런스 피드백 2026-12-30: 가해 장면 대신 상처의 흔적).
    bread_desk: 낙서된 책상 위에 놓인 빈 빵 봉지"""
    w, h = im.size
    d = ImageDraw.Draw(im)
    lw = int(5 * S)
    top, bot = h * 0.50, h * 0.86
    desk = [(w * 0.20, top), (w * 0.80, top), (w * 0.92, bot), (w * 0.08, bot)]
    d.polygon([(w * 0.08, bot), (w * 0.92, bot), (w * 0.92, bot + h * 0.07), (w * 0.08, bot + h * 0.07)],
              fill=(176, 128, 84), outline=INK, width=lw)
    d.rectangle((w * 0.12, bot + h * 0.07, w * 0.88, h), fill=(120, 96, 84))
    d.polygon(desk, fill=(222, 178, 124), outline=INK, width=lw)
    for t in (0.3, 0.62):  # 나뭇결
        y = top + (bot - top) * t
        d.line([(w * (0.20 - 0.12 * t) + 10 * S, y), (w * (0.80 + 0.12 * t) - 10 * S, y)], fill=(204, 158, 106), width=2 * S)
    rng = random.Random(7)
    for x, y, size, rot, text in ((0.28, 0.76, 0.085, 8, "안경"), (0.74, 0.60, 0.07, -10, "빵 사와"), (0.74, 0.79, 0.06, 5, "ㅋㅋㅋ")):
        f = font(int(h * size))
        t = Image.new("RGBA", (int(d.textlength(text, font=f)) + 20, int(f.size * 1.5)), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((10, 4), text, font=f, fill=(92, 66, 60, 230))
        t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
        im.paste(t, (int(w * x - t.width / 2), int(h * y - t.height / 2)), t)
    for cx, cy, k, col in ((0.42, 0.62, 1.0, (250, 214, 120)), (0.57, 0.69, 0.85, (244, 176, 160))):  # 구겨진 빈 봉지
        bw, bh = w * 0.075 * k, h * 0.10 * k
        x0, y0 = w * cx, h * cy
        pts = []
        for i in range(16):
            a = 2 * math.pi * i / 16
            q = rng.uniform(0.82, 1.12)
            pts.append((x0 + bw * q * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)),
                        y0 + bh * q * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a))))
        d.polygon(pts, fill=col, outline=INK, width=int(4 * S))
        d.ellipse((x0 - bw * 0.42, y0 - bh * 0.46, x0 + bw * 0.42, y0 + bh * 0.46), fill=(255, 250, 236))
        d.text((x0, y0), "빵", font=font(int(bh * 0.72)), fill=(150, 96, 60), anchor="mm")
        for _ in range(3):
            a = rng.uniform(0, 6.28)
            d.line([(x0 + bw * 0.55 * math.cos(a), y0 + bh * 0.55 * math.sin(a)), (x0 + bw * 0.85 * math.cos(a + .2), y0 + bh * 0.85 * math.sin(a + .2))],
                   fill=INK, width=2 * S)
        for _ in range(6):  # 부스러기
            ax, ay = x0 + rng.uniform(-1.6, 1.6) * bw, y0 + bh * rng.uniform(1.1, 1.5)
            d.ellipse((ax - 3 * S, ay - 2 * S, ax + 3 * S, ay + 2 * S), fill=(168, 112, 66))


def _memory(im: Image.Image) -> Image.Image:
    """회상 컷: 색을 빼고 가장자리를 하얗게 흐려서 현재 장면과 구분한다 (2026-12-30)."""
    w, h = im.size
    tint = ImageOps.colorize(im.convert("L"), (52, 54, 78), (250, 247, 240))
    im = Image.blend(im, tint, 0.78)
    sw, sh = w // 4, h // 4
    m = Image.new("L", (sw, sh), 0)
    e = int(min(sw, sh) * 0.07)
    ImageDraw.Draw(m).rounded_rectangle((e, e, sw - e, sh - e), radius=e * 3, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(e * 0.8)).resize((w, h), Image.BICUBIC)
    return Image.composite(im, Image.new("RGB", (w, h), (255, 253, 248)), m)


PLAN_COLORS = {"잠": (190, 200, 236), "밥": (255, 226, 160), "이동": (222, 222, 226), "특강": (246, 150, 140),
               "학원": (250, 186, 130), "숙제": (252, 210, 120), "집안일": (200, 222, 190), "빨래": (200, 222, 190), "기다리기": (246, 176, 186),
               "태우기": (222, 222, 226), "단톡방": (186, 214, 236), "숙제 검사": (252, 210, 120)}


def render_plan(pl: dict, pw: int, ph: int, seed: int = 0) -> Image.Image:
    """동그란 생활계획표 컷 (레퍼런스 피드백 2027-01-02: 아이와 어른의 사정을 같은 형식으로 나란히 보여준다).
    pl: {"title": "서아의 하루", "hours": [["잠", 7], ["밥", 1], ...], "note": "오른쪽 아래 한 줄", "hot": "떡볶이", "hand": true}
    hours 는 0시부터 차례대로, 합이 24. hot 은 빨갛게 강조할 칸, hand 는 손으로 그린 느낌."""
    im = Image.new("RGB", (pw * S, ph * S), (255, 251, 236) if pl.get("hand") else (255, 255, 255))
    d = ImageDraw.Draw(im)
    R = (ph / 2 - 50) * S
    cx, cy = (ph / 2 + 26) * S, ph / 2 * S
    t0, flip = 0, False
    for name, n in pl["hours"]:  # 강조할 작은 칸이 왼쪽이면 원을 오른쪽에 둬서 이름줄이 원을 가로지르지 않게 한다
        flip = flip or (name == pl.get("hot") and n < 1 and t0 >= 12)
        t0 += n
    if flip:
        cx = pw * S - cx
    lw = 4 * S
    lf = font(29 * S)
    h = 0
    hot_at = None
    for name, n in pl["hours"]:
        a0, a1 = h * 15 - 90, (h + n) * 15 - 90
        hot = name == pl.get("hot")
        col = (236, 72, 64) if hot else PLAN_COLORS.get(name, (232, 226, 240))
        d.pieslice((cx - R, cy - R, cx + R, cy + R), a0, a1, fill=col, outline=INK, width=lw)
        am = math.radians((a0 + a1) / 2)
        if hot and n < 1:
            hot_at = (cx + R * math.cos(am), cy + R * math.sin(am))
        else:
            k = 0.66 if n > 1.5 else 0.77
            f = lf if n > 1.5 else font(23 * S)
            d.text((cx + R * k * math.cos(am), cy + R * k * math.sin(am)), name, font=f, fill=WHITE_ if hot else INK, anchor="mm")
        h += n
    assert abs(h - 24) < 0.01, f"계획표 시간 합이 24가 아님: {h}"
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=INK, width=int(lw * 1.5))
    for t in (0, 6, 12, 18):
        a = math.radians(t * 15 - 90)
        d.text((cx + (R + 23 * S) * math.cos(a), cy + (R + 23 * S) * math.sin(a)), str(t or 24), font=font(25 * S), fill=(120, 112, 124), anchor="mm")
    x = 44 * S if flip else cx + R + 74 * S
    wmax = (cx - R - 74 * S if flip else pw * S - 30 * S) - x
    tf = font(50 * S, sfx=True)
    y = 62 * S
    for q in wrap(d, pl.get("title", ""), tf, wmax):
        d.text((x, y), q, font=tf, fill=INK)
        y += 62 * S
    if hot_at:  # 작은 칸은 바깥으로 줄을 그어 이름을 적는다
        ty = ph * 0.53 * S
        end = x + d.textlength(pl["hot"], font=font(44 * S)) + 14 * S if flip else x - 14 * S
        d.line([hot_at, (end, ty)], fill=(222, 54, 44), width=5 * S)
        d.text((x, ty), pl["hot"], font=font(44 * S), fill=(222, 54, 44), anchor="lm")
    nf = font(40 * S)
    rows = wrap(d, pl.get("note", ""), nf, wmax)
    y = (ph - 50) * S - 54 * S * len(rows)
    for q in rows:
        d.text((x, y), q, font=nf, fill=(222, 54, 44))
        y += 54 * S
    if pl.get("hand"):
        im = wobble(im, amp=3.2 * S, seed=seed)
    return im.resize((pw, ph), Image.LANCZOS)


def render_panel(p: dict, pw: int, ph: int, seed: int = 0) -> Image.Image:
    """한 컷을 pw x ph 크기로 그린다 (말풍선 포함)."""
    if p.get("chat"):
        return render_chat(p["chat"], pw, ph)
    if p.get("plan"):
        return render_plan(p["plan"], pw, ph, seed)
    if p.get("screen"):
        return render_screen(p["screen"], pw, ph)
    if p.get("call"):
        return render_call(p["call"], pw, ph)
    if p.get("dex"):
        return render_dex(p["dex"], pw, ph, seed)
    if p.get("diary"):
        return render_diary(p["diary"], pw, ph, seed)
    if p.get("card"):
        return render_card(p["card"], pw, ph)
    shot = p.get("shot", "wide")
    fx = p.get("fx", "none")
    cast = p.get("cast", [])
    n = len(cast)
    default_x = {1: [0.5], 2: [0.27, 0.73]}.get(n, [])
    placements = []  # (대본 항목, 캐릭터, 얼굴 중심 x, 얼굴 중심 y, 머리 반지름, 단위당 픽셀, 턱 y)
    for i, m in enumerate(cast):
        c = drawn.CHARACTERS[m["id"]]
        x = m.get("x", default_x[i] if i < len(default_x) else 0.5) * pw
        k, chin = _place(c, shot, n, pw, ph, m.get("zoom", 1.0), len(p.get("lines", [])))
        placements.append((m, c, x, chin - 105 * k, 105 * k, k, chin))

    # 배경
    name = p.get("background", "plain")
    room = fx == "none" and name != "plain"
    if room:
        im = scenes.render(name, pw, ph, shot).resize((pw * S, ph * S), Image.BICUBIC).convert("RGBA")
    else:
        hx = sum(pl[2] for pl in placements) / n if n else pw / 2
        hy = placements[0][3] if n else ph / 2
        im = fx_background(fx if fx != "none" else "tint", pw * S, ph * S, hx * S, hy * S, seed)

    light = scenes.NIGHT_LIGHT if room and name in scenes.NIGHT else None
    for m, c, x, hy, R, k, chin in placements:
        flip = m.get("flip", x > pw / 2)
        figure.draw(im, c, x * S, chin * S, k * S, m.get("expression", "neutral"), m.get("pose", "stand"),
                    flip, m.get("view", "front"), PROPS.get(name, "book"), min_lw=2.6 * S, light=light)
        if m.get("mark", "none") != "none":
            draw_mark(ImageDraw.Draw(im), m["mark"], x * S, hy * S, R * S, -1 if flip else 1)

    if p.get("still"):
        _still(im, p["still"])
    im = wobble(im.convert("RGB"), amp=0.8 * S, seed=seed)
    im = im.resize((pw, ph), Image.LANCZOS)

    if p.get("tone") == "memory":
        im = _memory(im)

    heads = {m["id"]: (x, hy, R) for m, c, x, hy, R, k, chin in placements}
    _name_tags(im, placements, pw, ph)
    _bubbles(im, p.get("lines", []), heads, pw, ph, p.get("_top", 22))
    if p.get("sfx"):
        _sfx(im, p["sfx"], pw, ph)
    return im


def _name_tags(im: Image.Image, placements: list, pw: int, ph: int) -> None:
    """처음 나오는 인물 옆에 이름표 (레퍼런스 피드백 2026-12-26: 고정 캐릭터를 빨리 각인시키기)."""
    d = ImageDraw.Draw(im)
    f = font(30 if ph > 700 else 26)
    for m, c, cx, hy, R, k, chin in placements:
        if not m.get("tag"):
            continue
        text = clean(m["tag"])
        tw = d.textlength(text, font=f)
        flip = m.get("flip", cx > pw / 2)
        x = cx + (-R * 1.05 - tw - 30 if flip else R * 1.05)
        x = min(max(x, 12), pw - tw - 42)
        y = min(max(hy + R * 0.35, 12), ph - 60)
        if sum(1 for pl in placements if pl[0].get("tag")) > 1:  # 둘 다 이름표면 각자 가슴 아래에 놓아 겹치지 않게
            x, y = min(max(cx - tw / 2 - 15, 12), pw - tw - 42), ph - f.size - 34
        d.rounded_rectangle((x, y, x + tw + 30, y + f.size + 18), radius=12, fill=(30, 28, 34))
        d.text((x + 15, y + 8), text, font=f, fill=(255, 255, 255))


def _bubbles(im: Image.Image, lines: list[dict], heads: dict, pw: int, ph: int, top: int = 22) -> None:
    d = ImageDraw.Draw(im)
    f = font(50 if ph > 1000 else 40 if ph > 700 else 36)
    boxes = []
    pair = len({ln.get("speaker") for ln in lines[:3]} & set(heads)) > 1  # 두 사람이 말하면 좌우 반씩 쓴다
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
        rows = wrap(d, text, f, int(pw * (0.38 if pair else 0.52)))
        lh = int(f.size * 1.28)
        bw = int(max(d.textlength(r, font=f) for r in rows) + 64)
        bh = lh * len(rows) + 40
        if hx is not None and pair:
            lo, hi = (16, pw / 2 - bw - 8) if side == "left" else (pw / 2 + 8, pw - bw - 16)
            x0 = int(min(max(hx - bw / 2, lo), hi))
        elif hx is not None:
            x0 = int(min(max(hx - bw / 2 + (-60 if side == "left" else 60), 16), pw - bw - 16))
        else:
            x0 = 22 if side == "left" else pw - bw - 22
        y = top  # 앞 말풍선과 가로로 겹칠 때만 그 아래로 내린다
        for bx0, bx1, by1 in boxes:
            if x0 < bx1 + 12 and x0 + bw > bx0 - 12:
                y = max(y, by1 + 14)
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
        boxes.append((x0, x0 + bw, y + bh))


def _spiky(d, box):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 * 1.12 + 14, (y1 - y0) / 2 + 18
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
def _full_page(p: dict, seed: int = 0) -> Image.Image:
    """한 장을 한 컷으로 꽉 채우고 내레이션은 그림 위 상자에 적는다.
    (벤치마킹 2027-01-02: 반응이 큰 인스타툰은 한 장에 한 컷, 큰 글씨, 화면을 채운 얼굴이었다)"""
    nf = font(48)
    rows = wrap(ImageDraw.Draw(Image.new("RGB", (8, 8))), p.get("narration", ""), nf, W - 190) if p.get("narration") else []
    top = 48 + (len(rows) * 62 + 40 + 34 if rows else 0)
    im = render_panel(dict(p, _top=top), W, H, seed=seed * 10)
    if rows:
        d = ImageDraw.Draw(im)
        bw = max(d.textlength(r, font=nf) for r in rows) + 72
        d.rectangle(((W - bw) / 2, 48, (W + bw) / 2, 48 + len(rows) * 62 + 36), fill=(255, 253, 248), outline=INK, width=5)
        for j, r in enumerate(rows):
            d.text((W / 2, 48 + 18 + 31 + j * 62), r, font=nf, fill=INK, anchor="mm")
    return im


def render_page(page: dict, seed: int = 0) -> Image.Image:
    canvas = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(canvas)
    panels = page["panels"]
    if page.get("full"):
        return _full_page(panels[0], seed)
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
    """제목을 맨 위에 크게 놓고 마지막 줄만 색을 바꾼다. 그 아래를 감정이 가장 센 컷으로 채운다.
    (벤치마킹 2026-12-28: 썰툰 계정 네 곳의 표지가 모두 제목은 위, 인물은 아래였다)"""
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    tag, tf = clean(f"{series_title} {ep_no}화"), font(38)
    tw = d.textlength(tag, font=tf)
    y = 48
    d.rounded_rectangle(((W - tw) / 2 - 28, y, (W + tw) / 2 + 28, y + 62), radius=31, fill=(255, 214, 0), outline=INK, width=4)
    d.text((W / 2, y + 31), tag, font=tf, fill=INK, anchor="mm")
    y += 88
    rows, size = _title_rows(d, title)
    for i, r in enumerate(rows):
        d.text((W / 2, y), r, font=font(size, sfx=True), fill=(222, 54, 44) if i == len(rows) - 1 else INK, anchor="ma")
        y += int(size * 1.16)
    d.text((W / 2, y + 8), clean(hook), font=font(40), fill=(104, 98, 112), anchor="ma")
    y += 78
    img = render_panel(dict(panel, lines=panel.get("cover_lines", [])), W, H - y, seed=seed)
    canvas.paste(img, (0, y))
    d.line([(0, y), (W, y)], fill=INK, width=6)
    nf, label = font(32), "넘겨서 보기 >"
    lw = d.textlength(label, font=nf)
    d.rounded_rectangle((W - lw - 76, H - 84, W - 28, H - 28), radius=28, fill=(30, 28, 34))
    d.text((W - 52 - lw, H - 56), label, font=nf, fill=WHITE_, anchor="lm")
    return canvas


def _title_rows(d, title: str) -> tuple[list[str], int]:
    """제목을 길이가 비슷한 두 줄로 나누고, 폭에 맞는 가장 큰 글자 크기를 고른다."""
    words = clean(title).split(" ")
    f = font(100, sfx=True)
    options = [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))] or [[clean(title)]]
    rows = min(options, key=lambda o: max(d.textlength(r, font=f) for r in o))
    widest = max(d.textlength(r, font=f) for r in rows)
    return rows, int(min(124, 100 * (W - 2 * MARGIN) / widest))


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
