"""외부 API 없이 코드로 그리는 캐릭터·배경.

캐릭터는 도형으로 그려서 매 컷 완전히 같은 모습이 나온다.
대본 모델은 컷마다 expression(표정), pose(포즈), background(배경)만 고른다.
"""
from __future__ import annotations

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2                      # 2배로 그린 뒤 줄여서 외곽선을 부드럽게
W, H = 1080, 1350
INK = (34, 30, 38)
WHITE = (255, 255, 255)
LW = 7 * S                 # 기본 외곽선 두께

EXPRESSIONS = ["neutral", "smile", "smirk", "angry", "sad", "shocked", "tired", "cry"]
POSES = ["stand", "point", "shrug", "arms_crossed", "sit", "desk", "phone"]
VIEWS = ["front", "side"]
BACKGROUNDS = ["classroom", "hallway", "office", "academy_room", "academy_night", "store", "home", "cafe", "street_night", "plain"]

# ---------------------------------------------------------------- 캐릭터 정의
CHARACTERS: dict[str, dict] = {
    "doyun_teen": {
        "skin": (255, 222, 196), "hair": (40, 36, 44), "hair_style": "two_block",
        "eyes": "narrow", "height": 1.0,
        "outfit": "uniform", "top": (52, 64, 104), "inner": (245, 245, 245), "tie": (204, 52, 60),
        "pants": (60, 66, 84), "shoes": (250, 250, 250), "earring": True,
    },
    "doyun_adult": {
        "skin": (255, 222, 196), "hair": (40, 36, 44), "hair_style": "short",
        "eyes": "narrow", "height": 1.05,
        "outfit": "cardigan", "top": (46, 62, 110), "inner": (248, 248, 248),
        "pants": (90, 90, 100), "shoes": (60, 50, 50), "earring": True, "lanyard": True,
    },
    "seoa": {
        "skin": (255, 228, 206), "hair": (30, 28, 34), "hair_style": "bob",
        "eyes": "round", "height": 0.86, "glasses": True, "eye_bags": True,
        "outfit": "hoodie", "top": (164, 226, 206), "pants": (70, 80, 110), "shoes": (240, 120, 120),
        "backpack": (40, 56, 110),
    },
    "seoa_mom": {
        "hair_len": 70,
        "skin": (255, 224, 200), "hair": (120, 78, 52), "hair_style": "wavy",
        "eyes": "round", "height": 1.02, "lashes": True,
        "outfit": "trench", "top": (222, 196, 150), "inner": (250, 250, 250),
        "pants": (60, 60, 70), "shoes": (40, 36, 40), "phone": True,
    },
    # ---- 엑스트라·조연 (시리즈 공용)
    "minjun_teen": {  # 도윤의 빵셔틀이던 반 친구
        "skin": (250, 226, 204), "hair": (60, 50, 46), "hair_style": "bob_boy",
        "eyes": "round", "height": 0.95, "glasses": True,
        "outfit": "uniform", "top": (52, 64, 104), "inner": (245, 245, 245), "tie": (204, 52, 60),
        "pants": (60, 66, 84), "shoes": (40, 40, 48),
    },
    "minjun_adult": {  # 13년 뒤 팀장
        "skin": (250, 226, 204), "hair": (60, 50, 46), "hair_style": "short",
        "eyes": "round", "height": 1.08, "glasses": True,
        "outfit": "suit", "top": (54, 54, 60), "inner": (240, 244, 250),
        "pants": (54, 54, 60), "shoes": (30, 28, 30),
    },
    "classmate_boy": {
        "skin": (246, 214, 186), "hair": (30, 28, 34), "hair_style": "buzz",
        "eyes": "round", "height": 0.98,
        "outfit": "uniform", "top": (52, 64, 104), "inner": (245, 245, 245), "tie": (204, 52, 60),
        "pants": (60, 66, 84), "shoes": (250, 250, 250),
    },
    "classmate_girl": {
        "skin": (255, 228, 210), "hair": (50, 36, 30), "hair_style": "ponytail",
        "eyes": "round", "height": 0.95, "lashes": True,
        "outfit": "uniform", "top": (52, 64, 104), "inner": (245, 245, 245), "tie": (204, 52, 60),
        "pants": (60, 66, 84), "shoes": (250, 250, 250),
    },
    "teacher": {
        "age": "old",
        "skin": (246, 214, 186), "hair": (90, 86, 90), "hair_style": "short",
        "eyes": "narrow", "height": 1.06, "glasses": True,
        "outfit": "cardigan", "top": (120, 100, 70), "inner": (240, 240, 230),
        "pants": (80, 76, 70), "shoes": (40, 36, 34),
    },
    "coworker": {  # 도윤 회사 동료
        "skin": (255, 228, 210), "hair": (90, 60, 40), "hair_style": "ponytail",
        "eyes": "round", "height": 1.0, "lashes": True,
        "outfit": "cardigan", "top": (230, 200, 120), "inner": (250, 250, 250),
        "pants": (70, 70, 90), "shoes": (60, 50, 50), "lanyard": True,
    },
    "academy_kid": {  # 서아 친구
        "skin": (255, 226, 204), "hair": (40, 32, 30), "hair_style": "ponytail",
        "eyes": "round", "height": 0.85,
        "outfit": "hoodie", "top": (250, 190, 200), "pants": (80, 80, 100), "shoes": (250, 250, 250),
        "backpack": (240, 170, 60),
    },
    "taeho_adult": {  # 고2 때 일진 무리의 우두머리, 13년 뒤 본부장
        "skin": (246, 214, 186), "hair": (30, 28, 34), "hair_style": "buzz",
        "eyes": "narrow", "height": 1.12, "earring": True,
        "outfit": "suit", "top": (40, 46, 70), "inner": (250, 250, 250),
        "pants": (40, 46, 70), "shoes": (20, 20, 24),
    },
    # ---- 막장 연애 시리즈
    "jiwoo": {  # 28살 주인공
        "skin": (255, 228, 210), "hair": (58, 40, 36), "hair_style": "wavy",
        "eyes": "round", "height": 1.0, "lashes": True,
        "outfit": "cardigan", "top": (246, 176, 186), "inner": (255, 255, 255),
        "pants": (80, 90, 130), "shoes": (250, 250, 250),
    },
    "hyunwoo": {  # 지우의 남자친구
        "skin": (250, 220, 196), "hair": (36, 32, 40), "hair_style": "two_block",
        "eyes": "narrow", "height": 1.1,
        "outfit": "hoodie", "top": (120, 130, 150), "pants": (50, 54, 70), "shoes": (250, 250, 250),
        "phone": True,
    },
    "yuna": {  # 지우의 절친
        "bangs": "part",
        "skin": (255, 226, 204), "hair": (200, 150, 90), "hair_style": "bob",
        "eyes": "round", "height": 0.98, "lashes": True,
        "outfit": "trench", "top": (110, 130, 110), "inner": (250, 246, 236),
        "pants": (60, 60, 70), "shoes": (40, 36, 40),
    },
    "jieun": {  # 현우의 전처 (3화부터)
        "hair_len": 60, "bangs": "part",
        "skin": (255, 224, 204), "hair": (34, 28, 36), "hair_style": "wavy",
        "eyes": "narrow", "height": 1.02, "lashes": True,
        "outfit": "trench", "top": (142, 62, 78), "inner": (250, 246, 240),
        "pants": (50, 46, 56), "shoes": (30, 28, 32),
    },
    # ---- 회사 빌런 시리즈
    "sujin": {  # 3년차 사원, 화자
        "skin": (255, 226, 206), "hair": (44, 36, 40), "hair_style": "ponytail",
        "eyes": "round", "height": 0.98, "lashes": True, "eye_bags": True,
        "outfit": "cardigan", "top": (150, 186, 220), "inner": (255, 255, 255),
        "pants": (70, 70, 90), "shoes": (60, 50, 50), "lanyard": True,
    },
    "boss_villain": {  # 빌런 부장
        "build": "heavy", "age": "old",
        "skin": (240, 206, 176), "hair": (70, 66, 70), "hair_style": "buzz",
        "eyes": "narrow", "height": 1.08,
        "outfit": "suit", "top": (90, 70, 60), "inner": (240, 236, 220),
        "pants": (80, 64, 56), "shoes": (30, 28, 30),
    },
    "park_villain": {  # 빌런 2호, 옆 팀 박 대리 (읽씹 장인)
        "skin": (252, 224, 200), "hair": (96, 66, 46), "hair_style": "two_block",
        "eyes": "round", "height": 1.05,
        "outfit": "cardigan", "top": (126, 164, 120), "inner": (250, 248, 238),
        "pants": (88, 84, 80), "shoes": (60, 50, 50), "lanyard": True,
    },
    "oh_villain": {  # 빌런 3호, 우리 팀 오 과장 (공 가로채기)
        "bangs": "part",
        "skin": (252, 222, 200), "hair": (112, 62, 48), "hair_style": "bob",
        "eyes": "narrow", "height": 1.03, "lashes": True,
        "outfit": "suit", "top": (196, 150, 60), "inner": (252, 250, 244),
        "pants": (70, 62, 60), "shoes": (40, 34, 34),
    },
}

EXTRA_IDS = ["minjun_teen", "minjun_adult", "coworker", "classmate_boy", "classmate_girl", "teacher", "academy_kid"]


def darker(c, k=0.8):
    return tuple(int(v * k) for v in c)


# ---------------------------------------------------------------- 그리기 도우미
def _ellipse(d, cx, cy, rx, ry, fill, outline=INK, width=LW):
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=fill, outline=outline, width=width)


def _limb(d, p0, p1, color, w):
    d.line([p0, p1], fill=INK, width=w + 2 * LW)
    for p in (p0, p1):
        r = (w + 2 * LW) / 2
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=INK)
    d.line([p0, p1], fill=color, width=w)
    for p in (p0, p1):
        r = w / 2
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=color)


def _arc(d, box, start, end, width=LW, fill=INK):
    d.arc(box, start, end, fill=fill, width=width)


# ---------------------------------------------------------------- 얼굴
def _face(d, c, cx, cy, R, expr, flip):
    ex = R * 0.36
    ey = cy + R * 0.12
    narrow = c["eyes"] == "narrow"
    erx, ery = R * 0.085, R * (0.09 if narrow else 0.13)
    eyes = [(cx - ex, ey), (cx + ex, ey)]

    # 볼터치
    for x, _ in eyes:
        d.ellipse((x - R * 0.16, ey + R * 0.2, x + R * 0.1, ey + R * 0.3), fill=(255, 176, 170))

    if c.get("eye_bags") or expr == "tired":
        for x, y in eyes:
            _arc(d, (x - erx * 1.6, y - ery * 0.2, x + erx * 1.6, y + ery * 2.2), 20, 160,
                 width=3 * S, fill=(150, 120, 150))

    if expr in ("neutral", "angry", "sad", "smirk"):
        for x, y in eyes:
            if expr == "smirk":
                d.ellipse((x - erx, y - ery * 0.5, x + erx, y + ery), fill=INK)
                d.line([(x - erx * 1.6, y - ery * 0.55), (x + erx * 1.6, y - ery * 0.55)], fill=INK, width=6 * S)
            else:
                d.ellipse((x - erx, y - ery, x + erx, y + ery), fill=INK)
                d.ellipse((x - erx * 0.2, y - ery * 0.75, x + erx * 0.45, y - ery * 0.15), fill=WHITE)
    elif expr == "smile":
        for x, y in eyes:
            _arc(d, (x - erx * 1.5, y - ery, x + erx * 1.5, y + ery * 1.4), 200, 340, width=6 * S)
    elif expr == "shocked":
        for x, y in eyes:
            _ellipse(d, x, y, erx * 1.9, ery * 1.7, WHITE, width=5 * S)
            d.ellipse((x - erx * 0.45, y - erx * 0.45, x + erx * 0.45, y + erx * 0.45), fill=INK)
    elif expr == "tired":
        for x, y in eyes:
            d.line([(x - erx * 1.5, y), (x + erx * 1.5, y)], fill=INK, width=6 * S)
            _arc(d, (x - erx * 1.4, y - ery * 0.2, x + erx * 1.4, y + ery * 1.4), 0, 180, width=5 * S)
    elif expr == "cry":
        for x, y in eyes:
            _arc(d, (x - erx * 1.5, y - ery * 1.2, x + erx * 1.5, y + ery), 20, 160, width=6 * S)
            d.rounded_rectangle((x - erx * 0.7, y + ery * 0.4, x + erx * 0.7, y + R * 0.75),
                                radius=int(erx), fill=(140, 200, 250))

    if c.get("lashes") and expr in ("neutral", "sad", "angry", "smirk"):
        for i, (x, y) in enumerate(eyes):
            sgn = -1 if i == 0 else 1
            d.line([(x + sgn * erx * 0.9, y - ery * 0.8), (x + sgn * erx * 1.8, y - ery * 1.3)], fill=INK, width=4 * S)

    # 눈썹
    by = ey - ery - R * 0.16
    for i, (x, _) in enumerate(eyes):
        inner = 1 if i == 0 else -1  # 얼굴 안쪽 방향
        x_in, x_out = x + inner * R * 0.13, x - inner * R * 0.13
        if expr == "angry":
            d.line([(x_out, by - R * 0.05), (x_in, by + R * 0.05)], fill=INK, width=7 * S)
        elif expr in ("sad", "cry", "tired"):
            d.line([(x_out, by + R * 0.04), (x_in, by - R * 0.05)], fill=INK, width=6 * S)
        elif expr == "shocked":
            d.line([(x_out, by - R * 0.1), (x_in, by - R * 0.12)], fill=INK, width=6 * S)
        elif expr == "smirk" and i == (1 if flip else 0):
            d.line([(x_out, by - R * 0.06), (x_in, by - R * 0.01)], fill=INK, width=6 * S)
        else:
            d.line([(x_out, by), (x_in, by)], fill=INK, width=6 * S)

    # 안경
    if c.get("glasses"):
        for x, y in eyes:
            d.ellipse((x - R * 0.2, y - R * 0.18, x + R * 0.2, y + R * 0.2), outline=INK, width=5 * S)
        d.line([(eyes[0][0] + R * 0.2, ey), (eyes[1][0] - R * 0.2, ey)], fill=INK, width=5 * S)

    # 입
    my = cy + R * 0.48
    if expr == "smile":
        d.chord((cx - R * 0.17, my - R * 0.12, cx + R * 0.17, my + R * 0.16), 0, 180, fill=(200, 70, 80), outline=INK, width=5 * S)
    elif expr == "smirk":
        s = -1 if flip else 1
        d.line([(cx - s * R * 0.13, my + R * 0.03), (cx + s * R * 0.14, my - R * 0.05)], fill=INK, width=6 * S)
    elif expr == "angry":
        d.rounded_rectangle((cx - R * 0.15, my - R * 0.04, cx + R * 0.15, my + R * 0.1), radius=6 * S,
                            fill=WHITE, outline=INK, width=5 * S)
        d.line([(cx - R * 0.15, my + R * 0.03), (cx + R * 0.15, my + R * 0.03)], fill=INK, width=3 * S)
    elif expr in ("sad", "cry"):
        _arc(d, (cx - R * 0.13, my, cx + R * 0.13, my + R * 0.18), 200, 340, width=6 * S)
    elif expr == "shocked":
        _ellipse(d, cx, my + R * 0.04, R * 0.08, R * 0.11, (200, 70, 80), width=5 * S)
    elif expr == "tired":
        d.line([(cx - R * 0.1, my + R * 0.03), (cx + R * 0.1, my + R * 0.03)], fill=INK, width=6 * S)
    else:
        _arc(d, (cx - R * 0.1, my - R * 0.08, cx + R * 0.1, my + R * 0.06), 20, 160, width=6 * S)

    if expr == "shocked":  # 식은땀
        sx, sy = cx + R * 0.85, cy - R * 0.3
        d.polygon([(sx, sy - R * 0.14), (sx - R * 0.07, sy + R * 0.02), (sx + R * 0.07, sy + R * 0.02)], fill=(140, 200, 250))
        d.ellipse((sx - R * 0.07, sy - R * 0.04, sx + R * 0.07, sy + R * 0.1), fill=(140, 200, 250))



# ---------------------------------------------------------------- 머리카락 (마스크 방식)
def _hair_shapes(st: str, cx: float, cy: float, R: float, fx: float):
    """(머리카락 전체 영역 그리기 함수, 얼굴이 드러나는 영역 그리기 함수)를 돌려준다.
    fx: 얼굴 중심 x (옆모습이면 바라보는 쪽으로 이동)."""
    def base(d):
        d.ellipse((cx - R * 1.07, cy - R * 1.09, cx + R * 1.07, cy + R * 0.98), fill=255)
        if st in ("bob", "bob_boy", "wavy"):
            bottom = {"bob": 0.92, "bob_boy": 0.38, "wavy": 1.0}[st]
            w = 1.1 if st != "bob_boy" else 1.06
            d.rounded_rectangle((cx - R * w, cy - R * 0.2, cx + R * w, cy + R * bottom),
                                radius=int(R * 0.35), fill=255)
            if st == "wavy":
                for i in range(-3, 4):
                    d.ellipse((cx + i * R * 0.33 - R * 0.22, cy + R * 0.82, cx + i * R * 0.33 + R * 0.22, cy + R * 1.16), fill=255)

    def face(d):
        if st == "two_block":
            pts = [(fx - R * 0.98, cy - R * 0.05), (fx - R * 0.8, cy - R * 0.32), (fx - R * 0.62, cy - R * 0.2),
                   (fx - R * 0.42, cy - R * 0.5), (fx - R * 0.2, cy - R * 0.24), (fx + R * 0.02, cy - R * 0.52),
                   (fx + R * 0.24, cy - R * 0.22), (fx + R * 0.48, cy - R * 0.46), (fx + R * 0.66, cy - R * 0.18),
                   (fx + R * 0.84, cy - R * 0.34), (fx + R * 0.98, cy - R * 0.05),
                   (fx + R * 1.2, cy + R * 2), (fx - R * 1.2, cy + R * 2)]
            d.polygon(pts, fill=0)
            d.rectangle((cx - R * 2, cy - R * 0.02, cx + R * 2, cy + R * 2), fill=0)
        elif st == "short":
            # 오른쪽으로 넘긴 앞머리: 이마선이 왼쪽 위에서 오른쪽 아래로
            d.polygon([(fx - R * 0.92, cy - R * 0.28), (fx - R * 0.55, cy - R * 0.5), (fx - R * 0.1, cy - R * 0.56),
                       (fx + R * 0.35, cy - R * 0.44), (fx + R * 0.7, cy - R * 0.22), (fx + R * 0.95, cy + R * 0.02),
                       (fx + R * 1.3, cy + R * 2), (fx - R * 1.3, cy + R * 2)], fill=0)
            d.rectangle((cx - R * 2, cy + R * 0.02, cx + R * 2, cy + R * 2), fill=0)
        elif st == "buzz":
            d.ellipse((fx - R * 0.98, cy - R * 0.72, fx + R * 0.98, cy + R * 1.6), fill=0)
            d.rectangle((cx - R * 2, cy - R * 0.1, cx + R * 2, cy + R * 2), fill=0)
        elif st == "ponytail":
            d.ellipse((fx - R * 0.94, cy - R * 0.58, fx + R * 0.94, cy + R * 1.5), fill=0)
            d.rectangle((cx - R * 2, cy + R * 0.05, cx + R * 2, cy + R * 2), fill=0)
        elif st in ("bob", "bob_boy"):
            d.rounded_rectangle((fx - R * 0.84, cy - R * 0.3, fx + R * 0.84, cy + R * 1.4), radius=int(R * 0.25), fill=0)
            d.rectangle((fx - R * 0.66, cy + R * 0.55, fx + R * 0.66, cy + R * 2), fill=0)
        elif st == "wavy":
            # 한쪽으로 쓸어 넘긴 앞머리
            d.polygon([(fx - R * 0.86, cy - R * 0.05), (fx - R * 0.5, cy - R * 0.5), (fx + R * 0.1, cy - R * 0.62),
                       (fx + R * 0.86, cy - R * 0.2), (fx + R * 0.86, cy + R * 2), (fx - R * 0.86, cy + R * 2)], fill=0)
            d.rectangle((fx - R * 0.66, cy + R * 0.55, fx + R * 0.66, cy + R * 2), fill=0)
    return base, face


def _hair(base_img: Image.Image, c: dict, cx: float, cy: float, R: float, side: bool, dr: int) -> None:
    st = c["hair_style"]
    col = c["hair"]
    fx = cx + (dr * R * 0.38 if side else 0)
    pad = int(R * 1.6)
    x0, y0 = int(cx - pad), int(cy - pad)
    size = (pad * 2, pad * 2)
    mask = Image.new("L", size, 0)
    md = ImageDraw.Draw(mask)
    base_fn, face_fn = _hair_shapes(st, cx - x0, cy - y0, R, fx - x0)
    base_fn(md)
    face_fn(md)
    outline = mask.filter(ImageFilter.MaxFilter(LW // 2 * 2 + 1))
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    layer.paste(INK + (255,), (0, 0), outline)
    layer.paste(tuple(col) + (255,), (0, 0), mask)
    hd = ImageDraw.Draw(layer)
    hx, hy = cx - x0, cy - y0
    hd.arc((hx - R * 0.62, hy - R * 0.95, hx + R * 0.05, hy - R * 0.45), 200, 255, fill=WHITE, width=5 * S)
    if st == "short":  # 가르마 결
        hd.line([(hx - R * 0.38 + (dr * R * 0.3 if side else 0), hy - R * 0.86), (hx - R * 0.14 + (dr * R * 0.3 if side else 0), hy - R * 0.6)],
                fill=tuple(int(v * 0.6) for v in col) + (255,) if sum(col) > 150 else (95, 90, 100, 255), width=4 * S)
    base_img.alpha_composite(layer, (x0, y0))

def _hair_back(d, c, cx, cy, R):
    if c["hair_style"] == "ponytail":
        _ellipse(d, cx - R * 0.98, cy - R * 0.4, R * 0.3, R * 0.46, c["hair"])


# ---------------------------------------------------------------- 몸
def _face_side(d, c, cx, cy, R, expr, dr):
    """옆모습 얼굴. dr=1 오른쪽, -1 왼쪽을 바라봄."""
    ex, ey = cx + dr * R * 0.52, cy + R * 0.12
    narrow = c["eyes"] == "narrow"
    erx, ery = R * 0.08, R * (0.09 if narrow else 0.12)
    # 코와 볼
    _arc(d, (cx + dr * R * 0.86 - R * 0.07, cy + R * 0.2, cx + dr * R * 0.86 + R * 0.07, cy + R * 0.34),
         (-90 if dr > 0 else 90), (90 if dr > 0 else 270), width=4 * S)  # 코
    d.ellipse((ex - R * 0.2, ey + R * 0.2, ex + R * 0.02, ey + R * 0.3), fill=(255, 176, 170))
    if expr == "smile":
        _arc(d, (ex - erx * 1.5, ey - ery, ex + erx * 1.5, ey + ery * 1.4), 200, 340, width=6 * S)
    elif expr == "shocked":
        _ellipse(d, ex, ey, erx * 1.7, ery * 1.6, WHITE, width=5 * S)
        d.ellipse((ex + dr * erx * 0.3 - erx * 0.45, ey - erx * 0.45, ex + dr * erx * 0.3 + erx * 0.45, ey + erx * 0.45), fill=INK)
    elif expr in ("tired",):
        d.line([(ex - erx * 1.4, ey), (ex + erx * 1.4, ey)], fill=INK, width=6 * S)
    elif expr == "cry":
        _arc(d, (ex - erx * 1.5, ey - ery * 1.2, ex + erx * 1.5, ey + ery), 20, 160, width=6 * S)
        d.rounded_rectangle((ex - erx * 0.7, ey + ery * 0.4, ex + erx * 0.7, ey + R * 0.75), radius=int(erx), fill=(140, 200, 250))
    else:
        d.ellipse((ex - erx, ey - ery * (0.5 if expr == "smirk" else 1), ex + erx, ey + ery), fill=INK)
        if expr == "smirk":
            d.line([(ex - erx * 1.5, ey - ery * 0.55), (ex + erx * 1.5, ey - ery * 0.55)], fill=INK, width=6 * S)
        else:
            d.ellipse((ex + dr * erx * 0.1 - erx * 0.3, ey - ery * 0.75, ex + dr * erx * 0.1 + erx * 0.3, ey - ery * 0.2), fill=WHITE)
    if c.get("lashes") and expr not in ("smile", "cry", "tired", "shocked"):
        d.line([(ex + dr * erx * 0.9, ey - ery * 0.7), (ex + dr * erx * 1.9, ey - ery * 1.2)], fill=INK, width=4 * S)
    by = ey - ery - R * 0.16
    tilt = {"angry": (-0.06, 0.05), "sad": (0.05, -0.05), "cry": (0.05, -0.05), "tired": (0.04, -0.03),
            "shocked": (-0.1, -0.11)}.get(expr, (0, 0))
    d.line([(ex - dr * R * 0.13, by + R * tilt[0]), (ex + dr * R * 0.13, by + R * tilt[1])], fill=INK, width=6 * S)
    if c.get("glasses"):
        d.ellipse((ex - R * 0.18, ey - R * 0.18, ex + R * 0.18, ey + R * 0.2), outline=INK, width=5 * S)
        d.line([(ex - dr * R * 0.18, ey - R * 0.02), (cx - dr * R * 0.22, ey - R * 0.02)], fill=INK, width=5 * S)
    mx, my = cx + dr * R * 0.66, cy + R * 0.5
    if expr == "smile":
        d.chord((mx - R * 0.12, my - R * 0.1, mx + R * 0.12, my + R * 0.14), 0, 180, fill=(200, 70, 80), outline=INK, width=5 * S)
    elif expr == "shocked":
        _ellipse(d, mx, my + R * 0.03, R * 0.06, R * 0.09, (200, 70, 80), width=5 * S)
    elif expr in ("sad", "cry"):
        _arc(d, (mx - R * 0.1, my, mx + R * 0.1, my + R * 0.15), 200, 340, width=6 * S)
    elif expr == "angry":
        d.line([(mx - R * 0.1, my + R * 0.04), (mx + R * 0.1, my)], fill=INK, width=7 * S)
    elif expr == "smirk":
        d.line([(mx - dr * R * 0.1, my + R * 0.04), (mx + dr * R * 0.08, my - R * 0.04)], fill=INK, width=6 * S)
    else:
        d.line([(mx - R * 0.08, my + R * 0.02), (mx + R * 0.08, my + R * 0.02)], fill=INK, width=6 * S)
    if expr == "shocked":
        sx, sy = cx - dr * R * 0.6, cy - R * 0.45
        d.ellipse((sx - R * 0.07, sy - R * 0.04, sx + R * 0.07, sy + R * 0.1), fill=(140, 200, 250))


def _chair(d, cx, ground, seat_y, k, back_side):
    col = (150, 110, 80)
    d.rectangle((cx - 80 * k, seat_y, cx + 80 * k, seat_y + 22 * k), fill=col, outline=INK, width=LW)
    for x in (cx - 66 * k, cx + 66 * k):
        d.rectangle((x - 8 * k, seat_y + 22 * k, x + 8 * k, ground), fill=darker(col), outline=INK, width=LW // 2)
    bx = cx + back_side * 72 * k
    d.rectangle((bx - 12 * k, seat_y - 170 * k, bx + 12 * k, seat_y), fill=col, outline=INK, width=LW)


def _desk(d, cx, ground, top_y, k, w=360):
    col = (196, 150, 104)
    d.rectangle((cx - w / 2 * k, top_y, cx + w / 2 * k, top_y + 26 * k), fill=col, outline=INK, width=LW)
    d.rectangle((cx - w / 2 * k + 14 * k, top_y + 26 * k, cx + w / 2 * k - 14 * k, ground), fill=darker(col, 0.85), outline=INK, width=LW)


def draw_character(base: Image.Image, cid: str, cx: float, ground: float, expr: str = "neutral",
                   pose: str = "stand", scale: float = 1.0, flip: bool = False, view: str = "front",
                   desk: bool = True) -> None:
    """cx, ground 는 1080x1350 기준.
    view: front(정면) | side(옆모습). flip=True 면 왼쪽을 바라봄.
    pose: stand | point | shrug | arms_crossed | sit(의자) | desk(책상 앞에 앉음) | phone(휴대폰 보기)"""
    c = CHARACTERS[cid]
    d = ImageDraw.Draw(base)
    k = scale * c.get("height", 1.0) * S
    cx, ground = cx * S, ground * S
    R = 128 * k
    leg_h, body_h, body_w = 120 * k, 170 * k, 190 * k
    side = view == "side"
    dr = -1 if flip else 1
    if side:
        body_w *= 0.72
    seated = pose in ("sit", "desk")
    seat_y = ground - 105 * k
    hip = seat_y if seated else ground - leg_h
    neck = hip - body_h
    cy = neck - R * 0.82

    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((cx - 140 * k, ground - 14 * k, cx + 140 * k, ground + 14 * k), fill=(0, 0, 0, 45))
    base.alpha_composite(shadow)

    if seated and pose == "sit":
        _chair(d, cx, ground, seat_y + 4 * k, k, -dr if side else 0)
    elif seated:
        d.rectangle((cx - 70 * k, seat_y + 4 * k, cx + 70 * k, seat_y + 24 * k), fill=(150, 110, 80), outline=INK, width=LW)

    if c.get("backpack"):
        bx = cx - dr * body_w * 0.55 if side else cx
        bw = body_w * (0.45 if side else 0.62)
        d.rounded_rectangle((bx - bw, neck + 10 * k, bx + bw, hip + 10 * k), radius=int(40 * k),
                            fill=c["backpack"], outline=INK, width=LW)

    _hair_back(d, c, cx - (dr * R * 0.3 if side else 0), cy, R)

    # 다리
    if seated and side:
        for off in (-10 * k, 10 * k):
            knee = (cx + dr * 95 * k + off, hip + 6 * k)
            _limb(d, (cx + off, hip), knee, c["pants"], int(46 * k))
            _limb(d, knee, (knee[0], ground - 18 * k), c["pants"], int(44 * k))
            _ellipse(d, knee[0] + dr * 16 * k, ground - 14 * k, 34 * k, 18 * k, c["shoes"])
    elif seated:
        for sd in (-1, 1):
            x = cx + sd * body_w * 0.22
            _ellipse(d, x, hip + 20 * k, 34 * k, 30 * k, c["pants"])  # 무릎
            _limb(d, (x, hip + 24 * k), (x, ground - 18 * k), c["pants"], int(44 * k))
            _ellipse(d, x, ground - 14 * k, 34 * k, 18 * k, c["shoes"])
    else:
        offs = (-12 * k, 12 * k) if side else (-body_w * 0.22, body_w * 0.22)
        for off in offs:
            x = cx + off
            _limb(d, (x, hip), (x, ground - 18 * k), c["pants"], int(48 * k))
            _ellipse(d, x + (dr * 14 * k if side else (6 * k if off > 0 else -6 * k)), ground - 14 * k, 36 * k, 20 * k, c["shoes"])

    sh_y = neck + 34 * k
    arm_w = int(40 * k)
    top = c["top"]

    def arm(sd, back=False):
        sh = (cx + (sd * body_w * 0.15 if side else sd * body_w * 0.47), sh_y)
        sleeve = darker(top, 0.85) if back else top
        a_dir = dr if side else sd
        if pose == "point" and (sd == dr or side):
            end = (sh[0] + a_dir * 95 * k, sh_y - 95 * k)
        elif pose == "shrug":
            end = (sh[0] + a_dir * 100 * k, sh_y + 20 * k)
        elif pose == "arms_crossed":
            end = (cx + (dr * 50 * k if side else -sd * 30 * k), sh_y + 70 * k)
        elif pose == "desk":
            end = (sh[0] + (dr * 90 * k if side else sd * 10 * k), hip - 10 * k)
        elif pose == "phone":
            end = (cx + (dr * 70 * k if side else 0), sh_y + 30 * k)
        else:
            end = (sh[0] + (dr * 18 * k if side else sd * 22 * k), sh_y + 125 * k)
        _limb(d, sh, end, sleeve, arm_w)
        _ellipse(d, end[0], end[1], 24 * k, 24 * k, c["skin"])
        if pose == "point" and not back and (sd == dr or side):
            _limb(d, end, (end[0] + a_dir * 28 * k, end[1] - 30 * k), c["skin"], int(12 * k))
        if pose == "phone" and not back:
            d.rounded_rectangle((end[0] - 18 * k, end[1] - 50 * k, end[0] + 18 * k, end[1] + 4 * k),
                                radius=6 * S, fill=(50, 50, 60), outline=INK, width=4 * S)
        elif c.get("phone") and not back and sd == -dr and pose in ("stand", "shrug"):
            d.rounded_rectangle((end[0] - 16 * k, end[1] - 44 * k, end[0] + 16 * k, end[1] + 8 * k),
                                radius=6 * S, fill=(50, 50, 60), outline=INK, width=4 * S)

    if side:
        arm(-dr, back=True)

    # 몸통
    outfit = c["outfit"]
    long = outfit == "trench" and not seated
    body_box = (cx - body_w / 2, neck, cx + body_w / 2, hip + (60 if long else 16) * k)
    d.rounded_rectangle(body_box, radius=int(48 * k), fill=top, outline=INK, width=LW)
    fx = cx + (dr * body_w * 0.22 if side else 0)  # 옷 앞섶 위치
    if outfit in ("uniform", "cardigan", "trench"):
        ww = 22 if side else 40
        d.polygon([(fx - ww * k, neck + 2 * k), (fx + ww * k, neck + 2 * k), (fx + ww * 0.65 * k, hip),
                   (fx - ww * 0.65 * k, hip)], fill=c["inner"], outline=INK)
    if outfit == "uniform":
        d.polygon([(fx - 8 * k, neck + 28 * k), (fx + 10 * k, neck + 26 * k), (fx + 14 * k, neck + 110 * k),
                   (fx + 2 * k, neck + 124 * k), (fx - 8 * k, neck + 108 * k)], fill=c["tie"], outline=INK)
    if outfit == "hoodie":
        d.chord((cx - 70 * k, neck - 26 * k, cx + 70 * k, neck + 40 * k), 0, 180, fill=darker(top, 0.9), outline=INK, width=LW)
        if not side:
            d.rounded_rectangle((cx - 55 * k, hip - 60 * k, cx + 55 * k, hip - 8 * k), radius=int(18 * k),
                                fill=darker(top, 0.92), outline=INK, width=LW // 2)
    if outfit == "trench":
        d.line([(cx - body_w / 2 + 6 * k, hip - 20 * k), (cx + body_w / 2 - 6 * k, hip - 20 * k)],
               fill=darker(top, 0.75), width=int(16 * k))
    if outfit == "suit":
        d.polygon([(fx - 30 * k, neck + 2 * k), (fx + 30 * k, neck + 2 * k), (fx, neck + 90 * k)], fill=c["inner"], outline=INK)
    if c.get("lanyard"):
        d.line([(fx - 30 * k, neck + 6 * k), (fx, neck + 90 * k), (fx + 30 * k, neck + 6 * k)], fill=(70, 140, 220), width=5 * S)
        d.rounded_rectangle((fx - 22 * k, neck + 86 * k, fx + 22 * k, neck + 140 * k), radius=6 * S,
                            fill=WHITE, outline=INK, width=4 * S)
    if c.get("backpack") and not side:
        for sd in (-1, 1):
            d.line([(cx + sd * 60 * k, neck + 4 * k), (cx + sd * 66 * k, hip - 30 * k)], fill=c["backpack"], width=int(18 * k))
    if c.get("backpack") and side:
        d.line([(cx - dr * 10 * k, neck + 4 * k), (cx + dr * 20 * k, hip - 30 * k)], fill=c["backpack"], width=int(18 * k))

    if pose == "desk" and desk:
        _desk(d, cx + (dr * 120 * k if side else 0), ground, hip - 10 * k, k, 300 if side else 380)
        if not side:  # 책 한 권
            d.rectangle((cx + 60 * k, hip - 34 * k, cx + 150 * k, hip - 10 * k), fill=(230, 90, 90), outline=INK, width=LW // 2)

    # 앞팔
    if side:
        arm(dr)
    else:
        for sd in (-1, 1):
            arm(sd)

    # 머리
    if not side:
        for sd in (-1, 1):
            _ellipse(d, cx + sd * R * 0.98, cy + R * 0.1, R * 0.16, R * 0.2, c["skin"])
    _ellipse(d, cx, cy, R, R * 0.95, c["skin"])
    if side:  # 옆모습 귀: 뒤쪽에 작게, 안쪽 선을 넣어 눈과 구분
        ex_, ey_ = cx - dr * R * 0.5, cy + R * 0.16
        _ellipse(d, ex_, ey_, R * 0.1, R * 0.14, c["skin"], width=4 * S)
        _arc(d, (ex_ - R * 0.06, ey_ - R * 0.08, ex_ + R * 0.06, ey_ + R * 0.08),
             (100 if dr > 0 else -80), (260 if dr > 0 else 80), width=3 * S)
    if c.get("earring"):
        ex_ = cx - dr * R * 0.5 if side else cx - R * 1.0
        d.ellipse((ex_ - 6 * S, cy + R * 0.3, ex_ + 6 * S, cy + R * 0.3 + 12 * S), fill=(220, 220, 230), outline=INK, width=2 * S)
    _hair(base, c, cx, cy, R, side, dr)
    d = ImageDraw.Draw(base)
    if side:
        _face_side(d, c, cx, cy, R, expr, dr)
    else:
        _face(d, c, cx, cy, R, expr, flip)


# ---------------------------------------------------------------- 배경
def background(name: str) -> Image.Image:
    im = Image.new("RGBA", (W * S, H * S), (250, 246, 238, 255))
    d = ImageDraw.Draw(im)
    w, h = W * S, H * S
    floor = int(h * 0.78)
    lw = 5 * S
    if name == "classroom":
        d.rectangle((0, 0, w, floor), fill=(236, 232, 214))
        d.rectangle((0, floor, w, h), fill=(205, 170, 128))
        d.rectangle((int(w * 0.12), int(h * 0.3), int(w * 0.88), int(h * 0.55)), fill=(60, 104, 84), outline=INK, width=lw)
        d.rectangle((int(w * 0.12), int(h * 0.55), int(w * 0.88), int(h * 0.57)), fill=(170, 130, 90), outline=INK, width=lw)
        for i, x in enumerate((0.25, 0.5, 0.75)):  # 분필 낙서
            d.line([(int(w * (x - 0.07)), int(h * (0.38 + i * 0.04))), (int(w * (x + 0.05)), int(h * (0.38 + i * 0.04)))],
                   fill=(230, 240, 230), width=3 * S)
        d.ellipse((int(w * 0.46), int(h * 0.27), int(w * 0.54), int(h * 0.27) + int(w * 0.08)), fill=WHITE, outline=INK, width=lw)
    elif name == "office":
        d.rectangle((0, 0, w, floor), fill=(226, 234, 242))
        d.rectangle((0, floor, w, h), fill=(150, 156, 170))
        for i in range(3):  # 창문
            x0 = int(w * (0.08 + i * 0.3))
            d.rectangle((x0, int(h * 0.3), x0 + int(w * 0.24), int(h * 0.62)), fill=(190, 222, 245), outline=INK, width=lw)
            d.line([(x0 + int(w * 0.12), int(h * 0.3)), (x0 + int(w * 0.12), int(h * 0.62))], fill=INK, width=lw)
        d.rectangle((0, int(h * 0.66), w, int(h * 0.7)), fill=(240, 240, 240), outline=INK, width=lw)
    elif name == "academy_night":
        d.rectangle((0, 0, w, floor), fill=(40, 44, 84))
        d.rectangle((0, floor, w, h), fill=(70, 70, 86))
        for i in range(5):  # 학원 건물과 간판
            x0 = int(w * (-0.02 + i * 0.21))
            top = int(h * (0.3 + (i % 2) * 0.06))
            d.rectangle((x0, top, x0 + int(w * 0.19), floor), fill=(64, 68, 110), outline=INK, width=lw)
            d.rectangle((x0 + int(w * 0.02), top + int(h * 0.03), x0 + int(w * 0.17), top + int(h * 0.08)),
                        fill=[(255, 214, 90), (255, 140, 160), (140, 220, 255)][i % 3], outline=INK, width=lw)
            for r in range(3):
                for col in range(2):
                    wx = x0 + int(w * (0.03 + col * 0.08))
                    wy = top + int(h * (0.12 + r * 0.08))
                    d.rectangle((wx, wy, wx + int(w * 0.05), wy + int(h * 0.05)), fill=(255, 240, 170))
        d.ellipse((int(w * 0.82), int(h * 0.27), int(w * 0.9), int(h * 0.27) + int(w * 0.08)), fill=(255, 250, 210))
    elif name == "home":
        d.rectangle((0, 0, w, floor), fill=(250, 232, 214))
        d.rectangle((0, floor, w, h), fill=(214, 182, 150))
        d.rounded_rectangle((int(w * 0.6), int(h * 0.55), int(w * 0.98), floor + 20), radius=30 * S,
                            fill=(160, 190, 150), outline=INK, width=lw)
        d.rectangle((int(w * 0.1), int(h * 0.3), int(w * 0.35), int(h * 0.48)), fill=(255, 255, 255), outline=INK, width=lw)
    elif name == "store":  # 편의점
        d.rectangle((0, 0, w, floor), fill=(240, 248, 246))
        d.rectangle((0, floor, w, h), fill=(210, 214, 220))
        d.rectangle((0, int(h * 0.27), w, int(h * 0.31)), fill=(60, 160, 120), outline=INK, width=lw)
        for i in range(3):
            x0 = int(w * (0.05 + i * 0.32))
            d.rectangle((x0, int(h * 0.36), x0 + int(w * 0.26), floor), fill=(250, 250, 250), outline=INK, width=lw)
            for r in range(4):
                y = int(h * (0.42 + r * 0.09))
                d.line([(x0, y), (x0 + int(w * 0.26), y)], fill=INK, width=lw)
                for j in range(5):
                    px = x0 + int(w * (0.015 + j * 0.05))
                    col = [(240, 90, 90), (250, 200, 70), (90, 160, 230), (120, 200, 120), (240, 150, 60)][(i + r + j) % 5]
                    d.rectangle((px, y - int(h * 0.05), px + int(w * 0.035), y), fill=col, outline=INK, width=2 * S)
    elif name == "hallway":  # 학교 복도
        d.rectangle((0, 0, w, floor), fill=(236, 236, 222))
        d.rectangle((0, floor, w, h), fill=(186, 196, 176))
        for i in range(4):
            x0 = int(w * (0.02 + i * 0.26))
            d.rectangle((x0, int(h * 0.3), x0 + int(w * 0.2), int(h * 0.5)), fill=(200, 230, 246), outline=INK, width=lw)
        d.rectangle((0, int(h * 0.6), w, int(h * 0.63)), fill=(170, 150, 120), outline=INK, width=lw)
    elif name == "academy_room":  # 학원 강의실
        d.rectangle((0, 0, w, floor), fill=(244, 244, 250))
        d.rectangle((0, floor, w, h), fill=(176, 180, 196))
        d.rectangle((int(w * 0.1), int(h * 0.28), int(w * 0.9), int(h * 0.52)), fill=WHITE, outline=INK, width=lw)
        for i in range(3):
            d.line([(int(w * 0.16), int(h * (0.33 + i * 0.05))), (int(w * (0.5 + i * 0.1)), int(h * (0.33 + i * 0.05)))],
                   fill=(60, 90, 200), width=4 * S)
        cx0, cy0, r0 = int(w * 0.86), int(h * 0.2), int(w * 0.05)  # 밤 10시 시계
        d.ellipse((cx0 - r0, cy0 - r0, cx0 + r0, cy0 + r0), fill=WHITE, outline=INK, width=lw)
        d.line([(cx0, cy0), (cx0 - int(r0 * 0.5), cy0 - int(r0 * 0.3))], fill=INK, width=lw)
        d.line([(cx0, cy0), (cx0, cy0 - int(r0 * 0.8))], fill=INK, width=lw)
    elif name == "cafe":
        d.rectangle((0, 0, w, floor), fill=(240, 226, 206))
        d.rectangle((0, floor, w, h), fill=(170, 124, 92))
        d.rectangle((int(w * 0.06), int(h * 0.26), int(w * 0.5), int(h * 0.56)), fill=(206, 232, 236), outline=INK, width=lw)
        d.line([(int(w * 0.28), int(h * 0.26)), (int(w * 0.28), int(h * 0.56))], fill=INK, width=lw)
        for i in range(3):  # 펜던트 조명
            x = int(w * (0.6 + i * 0.14))
            d.line([(x, 0), (x, int(h * 0.3))], fill=INK, width=3 * S)
            d.chord((x - int(w * 0.04), int(h * 0.27), x + int(w * 0.04), int(h * 0.35)), 180, 360,
                    fill=(250, 214, 120), outline=INK, width=lw)
        d.rounded_rectangle((int(w * 0.58), int(h * 0.48), int(w * 0.96), int(h * 0.56)), radius=10 * S,
                            fill=(120, 84, 60), outline=INK, width=lw)
        for i in range(3):  # 선반 위 컵
            x = int(w * (0.62 + i * 0.11))
            d.rounded_rectangle((x, int(h * 0.42), x + int(w * 0.05), int(h * 0.48)), radius=4 * S,
                                fill=WHITE, outline=INK, width=3 * S)
    elif name == "street_night":
        d.rectangle((0, 0, w, floor), fill=(36, 40, 70))
        d.rectangle((0, floor, w, h), fill=(84, 84, 96))
        for i in range(4):
            x0 = int(w * (0.02 + i * 0.25))
            top = int(h * (0.22 + (i % 2) * 0.08))
            d.rectangle((x0, top, x0 + int(w * 0.21), floor), fill=(56, 60, 96), outline=INK, width=lw)
            for r in range(4):
                wy = top + int(h * (0.04 + r * 0.09))
                d.rectangle((x0 + int(w * 0.04), wy, x0 + int(w * 0.17), wy + int(h * 0.04)),
                            fill=(255, 230, 160) if (i + r) % 3 else (90, 96, 140))
        lx = int(w * 0.88)  # 가로등
        d.line([(lx, int(h * 0.3)), (lx, floor)], fill=INK, width=6 * S)
        d.ellipse((lx - int(w * 0.04), int(h * 0.27), lx + int(w * 0.04), int(h * 0.33)), fill=(255, 240, 170), outline=INK, width=lw)
    else:
        d.rectangle((0, 0, w, h), fill=(255, 241, 201))
    return im


def render_scene(bg: str, cast: list[dict]) -> Image.Image:
    """cast: [{"id":..., "expression":..., "pose":..., "x": 0~1}] 최대 2명. 1080x1350 이미지 반환."""
    im = background(bg)
    n = len(cast)
    default_x = {1: [0.5], 2: [0.3, 0.7]}.get(n, [])
    for i, m in enumerate(cast):
        x = m.get("x", default_x[i] if i < len(default_x) else 0.5)
        flip = m.get("flip", x > 0.5)
        draw_character(im, m["id"], W * x, H * 0.93, m.get("expression", "neutral"),
                       m.get("pose", "stand"), scale=m.get("scale", 1.25), flip=flip,
                       view=m.get("view", "front"))
    return im.convert("RGB").resize((W, H), Image.LANCZOS)
