"""코드로 그리는 웹툰풍 인물 (2026-12-28 새 그림체, 외부 API 없음).

머리 높이를 200 단위로 두고 턱 끝을 원점(0, 0)으로 잡는다. 어른은 약 5등신이다.
얼굴과 머리카락은 SVG 경로로 정의하고, turn 값으로 살짝 돌려 반측면을 만든다.
캐릭터 목록과 색은 drawn.CHARACTERS 를 그대로 쓴다. 추가로 쓸 수 있는 항목:
  hair_len(긴 머리 길이), bangs("part" 가르마), build("heavy"), age("old"), female(True/False)
"""
from __future__ import annotations

import math
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

INK = (56, 42, 44)
WHITE = (255, 255, 255)
ADULT_GROUND = 800  # 턱 끝에서 바닥까지
TURN = {"front": 0.42, "side": 0.95}


def mix(a, b, t: float):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def shade(c, t: float = 0.16):
    """그림자는 검정이 아니라 어두운 보라 쪽으로 섞는다."""
    return mix(c, (70, 52, 84), t)


def path(d: str, step: int = 12) -> list[tuple[float, float]]:
    """M L Q C Z 만 지원하는 SVG 경로를 점 목록으로 바꾼다."""
    tok = re.findall(r"[MLQCZ]|-?\d+\.?\d*", d)
    pts: list[tuple[float, float]] = []
    i, cmd = 0, "M"

    def take(n):
        nonlocal i
        v = [float(x) for x in tok[i:i + 2 * n]]
        i += 2 * n
        return list(zip(v[::2], v[1::2]))

    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
            if cmd == "Z":
                continue
        if cmd in "ML":
            pts += take(1)
        else:
            ctrl = [pts[-1]] + take(2 if cmd == "Q" else 3)
            for s in range(1, step + 1):
                t, u = s / step, 1 - s / step
                w = (u * u, 2 * u * t, t * t) if cmd == "Q" else (u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3)
                pts.append((sum(a * p[0] for a, p in zip(w, ctrl)), sum(a * p[1] for a, p in zip(w, ctrl))))
    return pts


def smooth(pts, closed: bool = False, n: int = 8):
    """점들을 지나는 부드러운 곡선 (Catmull-Rom)."""
    m = len(pts)
    get = (lambda i: pts[i % m]) if closed else (lambda i: pts[min(max(i, 0), m - 1)])
    out = []
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        for s in range(n):
            t = s / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t
                                    + (3 * b - a - 3 * c + e) * t ** 3) for a, b, c, e in zip(p0, p1, p2, p3)))
    if not closed:
        out.append(pts[-1])
    return out


def mirror(pts):
    return [(-x, y) for x, y in pts]


class Pen:
    """단위 좌표로 그리는 붓. dir=-1 이면 좌우를 뒤집는다."""

    def __init__(self, size, ox: float, oy: float, k: float, dir_: int, turn: float, min_lw: float):
        self.im = Image.new("RGBA", size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy, self.k, self.dir, self.turn = ox, oy, k, dir_, turn
        self.lw = max(min_lw, 3.6 * k)

    def px(self, pts, head: bool = False):
        out = []
        for x, y in pts:
            if head:  # 가운데가 더 많이 움직여 고개를 돌린 것처럼 보인다
                x += 21 * self.turn * max(0.0, 1 - (x / 92) ** 2)
            out.append((self.ox + self.dir * x * self.k, self.oy + y * self.k))
        return out

    def _ribbon(self, q, w: float, color, taper: float):
        n = len(q)
        if n < 2:
            return
        left, right = [], []
        for i, (x, y) in enumerate(q):
            x0, y0 = q[max(i - 1, 0)]
            x1, y1 = q[min(i + 1, n - 1)]
            L = math.hypot(x1 - x0, y1 - y0) or 1
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            t = i / (n - 1)
            hw = w / 2 * ((1 - taper) + taper * math.sin(math.pi * min(max(t, 0.02), 0.98)) ** 0.7)
            left.append((x + nx * hw, y + ny * hw))
            right.append((x - nx * hw, y - ny * hw))
        self.d.polygon(left + right[::-1], fill=color)

    def line(self, pts, w: float = 1.0, color=INK, taper: float = 0.75, head: bool = False):
        """w 는 기본 선 두께의 배수. taper 가 클수록 양 끝이 가늘어진다."""
        self._ribbon(self.px(pts, head), max(self.lw * w, 1.5), color, taper)

    def outline(self, q, w: float = 1.0, color=INK):
        q = q + [q[0], q[1]]
        lw = max(1, round(self.lw * w))
        self.d.line(q, fill=color, width=lw, joint="curve")

    def shape(self, pts, fill, w: float = 1.0, shadows=(), head: bool = False, color=INK):
        """채운 뒤 안쪽에만 그림자를 넣고 외곽선을 두른다. shadows: [(점들, 색), ...]"""
        q = self.px(pts, head)
        self.d.polygon(q, fill=fill)
        for sp, sc in shadows:
            self.clip(q, self.px(sp, head), sc)
        if w:
            self.outline(q, w, color)

    def clip(self, q, r, color):
        W, H = self.im.size
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        x0, y0 = max(0, int(min(xs))), max(0, int(min(ys)))
        x1, y1 = min(W, int(max(xs)) + 2), min(H, int(max(ys)) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        masks = []
        for poly in (q, r):
            m = Image.new("L", (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
            masks.append(m)
        self.im.paste(tuple(color[:3]) + (255,), (x0, y0), ImageChops.multiply(*masks))

    def ellipse(self, x, y, rx, ry, fill, w: float = 0, head: bool = False, color=INK):
        pts = [(x + rx * math.cos(a * math.pi / 14), y + ry * math.sin(a * math.pi / 14)) for a in range(28)]
        self.shape(pts, fill, w, head=head, color=color)

    def capsules(self, segs, fill):
        """선분들을 하나의 덩어리로 (손가락용). segs: [(p0, p1, 두께)]"""
        for extra, col in ((2 * self.lw * 0.8, INK), (0, fill)):
            for p0, p1, w in segs:
                a, b = self.px([p0, p1])
                ww = w * self.k + extra
                self.d.line([a, b], fill=col, width=max(1, round(ww)))
                for p in (a, b):
                    self.d.ellipse((p[0] - ww / 2, p[1] - ww / 2, p[0] + ww / 2, p[1] + ww / 2), fill=col)

    def glow(self, x, y, rx, ry, color, alpha: int, head: bool = True):
        """볼터치처럼 가장자리가 흐린 색. 이미 그린 곳에만 얹는다."""
        (cx, cy), = self.px([(x, y)], head)
        rx, ry = rx * self.k, ry * self.k
        w, h = int(rx * 4) + 2, int(ry * 4) + 2
        x0, y0 = int(cx - w / 2), int(cy - h / 2)
        W, H = self.im.size
        if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H:
            return
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).ellipse((w / 2 - rx, h / 2 - ry, w / 2 + rx, h / 2 + ry), fill=alpha)
        m = m.filter(ImageFilter.GaussianBlur(ry * 0.45))
        part = self.im.crop((x0, y0, x0 + w, y0 + h))
        tinted = Image.composite(Image.new("RGBA", (w, h), color + (255,)), part, m)
        tinted.putalpha(part.getchannel("A"))
        self.im.paste(tinted, (x0, y0))


# ---------------------------------------------------------------- 특성
def is_female(c: dict) -> bool:
    return c.get("female", bool(c.get("lashes")) or c["hair_style"] in ("bob", "wavy", "ponytail"))


def is_child(c: dict) -> bool:
    return c.get("height", 1.0) < 0.9


def body_scale(c: dict) -> float:
    return 0.66 if is_child(c) else 1.0


def ground_units(c: dict) -> float:
    """턱 끝에서 발바닥까지 거리."""
    return ADULT_GROUND * body_scale(c)


# ---------------------------------------------------------------- 머리카락 (정면 기준 경로)
CAP = "M -80 -84 C -98 -158 -64 -215 0 -215 C 64 -215 98 -158 80 -84 Z"
LONG_PART_IN = "Q 76 -58 63 -108 Q 34 -132 -16 -184 Q -36 -140 -63 -104 Q -76 -58 "

HAIR_FRONT = {
    "two_block": "M -76 -84 Q -92 -116 -86 -150 Q -90 -180 -66 -196 Q -56 -220 -26 -216 Q -6 -234 20 -222 Q 50 -226 64 -202 Q 90 -188 88 -154 Q 94 -118 76 -84 L 71 -92 Q 75 -122 64 -140 Q 60 -112 40 -101 "
                 "Q 47 -122 36 -142 Q 24 -110 0 -99 Q 8 -122 -2 -144 Q -14 -110 -40 -102 Q -30 -122 -38 -140 Q -46 -114 -63 -106 "
                 "Q -72 -116 -71 -92 Z",
    "short": "M -75 -84 Q -90 -112 -85 -148 Q -90 -176 -68 -192 Q -62 -212 -36 -212 Q -22 -234 8 -228 Q 44 -238 62 -212 Q 88 -200 88 -164 "
             "Q 94 -122 75 -84 L 70 -94 Q 74 -118 64 -132 Q 50 -128 36 -138 Q 30 -130 12 -138 Q -8 -142 -28 -168 "
             "Q -40 -142 -58 -130 Q -70 -116 -70 -94 Z",
    "buzz": "M -75 -92 C -86 -150 -62 -201 0 -201 C 62 -201 86 -150 75 -92 L 69 -104 Q 70 -134 54 -148 Q 0 -160 -54 -148 "
            "Q -70 -134 -69 -104 Z",
    "bob_boy": "M -81 -74 C -97 -150 -70 -216 0 -216 C 70 -216 97 -150 81 -74 Q 71 -82 69 -112 Q 56 -100 42 -101 L 37 -110 "
               "Q 20 -98 4 -100 L -2 -110 Q -18 -98 -34 -101 L -40 -110 Q -54 -100 -69 -112 Q -71 -82 -81 -74 Z",
    "bob": "M -86 12 C -108 -40 -104 -217 0 -218 C 104 -217 108 -40 86 12 Q 66 14 60 4 Q 74 -50 67 -114 Q 54 -104 42 -106 "
           "L 36 -116 Q 20 -102 6 -105 L 0 -115 Q -16 -102 -32 -105 L -38 -116 Q -52 -104 -67 -114 Q -74 -50 -60 4 Q -66 14 -86 12 Z",
    "bob_part": "M -86 10 C -108 -40 -104 -217 -4 -219 C 104 -219 108 -40 86 10 Q 68 14 60 2 " + LONG_PART_IN + "-60 2 Q -68 14 -86 10 Z",
    "wavy": "M -80 -56 C -100 -120 -92 -217 -6 -219 C 92 -221 100 -120 80 -56 Q 72 -50 66 -56 " + LONG_PART_IN + "-66 -56 Q -72 -50 -80 -56 Z",
    "ponytail": "M -78 -84 C -95 -158 -62 -216 0 -217 C 62 -216 95 -158 78 -84 Q 72 -98 68 -122 Q 48 -150 18 -178 "
                "Q -10 -138 -62 -114 Q -72 -98 -78 -84 Z",
}
HAIR_STRANDS = {
    "two_block": ["M -4 -214 Q -22 -190 -38 -142", "M 10 -214 Q 12 -182 -2 -146", "M 24 -212 Q 44 -184 38 -146", "M -44 -196 Q -66 -168 -66 -126"],
    "short": ["M -26 -166 Q 6 -196 44 -196", "M -24 -166 Q 20 -178 62 -166", "M -28 -168 Q -58 -168 -70 -128"],
    "buzz": [],
    "bob_boy": ["M 0 -212 Q -30 -180 -38 -112", "M 4 -212 Q 28 -170 37 -112", "M 2 -212 Q 4 -160 -2 -112"],
    "bob": ["M 0 -214 Q -30 -180 -38 -118", "M 2 -214 Q 30 -170 36 -118", "M -78 -130 Q -92 -60 -78 0", "M 78 -130 Q 92 -60 78 0"],
    "bob_part": ["M -14 -186 Q 40 -176 72 -112", "M -16 -186 Q -56 -168 -74 -108", "M 80 -110 Q 90 -50 76 0", "M -80 -110 Q -90 -50 -76 0"],
    "wavy": ["M -14 -186 Q 40 -180 74 -110", "M -16 -186 Q -58 -172 -76 -104", "M 0 -200 Q 52 -200 78 -140"],
    "ponytail": ["M 18 -178 Q -24 -176 -72 -128", "M 18 -178 Q 54 -172 74 -124", "M 10 -190 Q -40 -196 -76 -148"],
}
SHINE = "M -60 -166 Q -30 -190 4 -188 Q 40 -188 62 -164 Q 40 -176 4 -176 Q -30 -178 -60 -166 Z"


def _hair_key(c: dict) -> str:
    s = c["hair_style"]
    return "bob_part" if s == "bob" and c.get("bangs") == "part" else s


def _hair_back(p: Pen, c: dict):
    hair, dark = c["hair"], mix(c["hair"], (20, 14, 26), 0.35)
    style = c["hair_style"]
    if style == "ponytail":
        tail = path("M -52 -178 C -118 -186 -134 -110 -120 -46 C -114 -6 -98 14 -108 52 Q -72 26 -74 -26 C -76 -80 -62 -120 -52 -150 Z")
        p.shape(tail, hair, shadows=[(path("M -52 -178 C -90 -140 -100 -60 -96 40 L -60 40 L -40 -160 Z"), dark)])
        p.line(path("M -70 -160 C -108 -130 -106 -60 -98 0"), 0.5)
        p.ellipse(-60, -164, 13, 17, mix(c["top"], WHITE, 0.2), 0.8)
        p.shape(path("M -80 -74 C -98 -158 -64 -215 0 -215 C 64 -215 98 -158 80 -74 Q 0 -40 -80 -74 Z"), dark, 0, head=True)
    elif style == "bob":
        p.shape(path("M -84 -120 C -104 -20 -102 10 -84 24 Q 0 36 84 24 C 102 10 104 -20 84 -120 Z"), dark)
    elif style == "wavy":
        n = c.get("hair_len", 150)
        half = [(76, -120), (88, -60), (90, -10), (112, 40), (100, n * 0.62), (112, n * 0.86), (84, n), (40, n * 0.94), (0, n * 0.8)]
        pts = smooth(half + mirror(half[:-1])[::-1], closed=True)
        p.shape(pts, dark)
    else:
        f = 0.9 if style == "buzz" else 1.0  # 짧은 머리는 뒤통수가 앞머리 밖으로 나오지 않게
        p.shape([(x * f, -84 + (y + 84) * f) for x, y in path(CAP)], dark, head=True)


def _hair_front(p: Pen, c: dict):
    hair, hi = c["hair"], mix(c["hair"], (255, 236, 226), 0.2)
    dark = mix(c["hair"], (20, 14, 26), 0.35)
    key = _hair_key(c)
    pts = path(HAIR_FRONT[key])
    if c.get("age") == "old" and key == "buzz":  # 넓은 이마
        pts = [(x, y - (16 if -160 < y < -130 and abs(x) < 60 else 0)) for x, y in pts]
    under = path("M -90 -60 L -90 -150 Q -78 -118 -60 -120 Q 0 -150 60 -120 Q 78 -118 90 -150 L 90 40 L -90 40 Z")
    shadows = [] if key == "buzz" else [(under, mix(hair, dark, 0.55)), (path(SHINE), hi)]
    if key == "buzz":
        shadows = [(path("M -90 -90 L -90 -150 L -64 -140 L -66 -90 Z M 90 -90 L 90 -150 L 64 -140 L 66 -90 Z"), hi)] \
            if c.get("age") != "old" else []
    if key == "wavy":  # 어깨 앞으로 내려오는 옆머리
        n = c.get("hair_len", 150)
        for s in (-1, 1):
            lock = smooth([(62 * s, -104), (82 * s, -70), (76 * s, -30), (94 * s, 14), (86 * s, n * 0.45), (96 * s, n * 0.74),
                           (70 * s, n * 0.9), (66 * s, n * 0.5), (58 * s, 14), (68 * s, -30), (64 * s, -70)], closed=True)
            p.shape(lock, hair, head=True)
            p.line([(78 * s, -60), (74 * s, -20), (82 * s, 30), (78 * s, n * 0.7)], 0.5, head=True)
    if key == "ponytail":
        for s in (-1, 1):
            p.shape(path(f"M {66 * s} -120 Q {82 * s} -80 {70 * s} -30 Q {64 * s} -70 {58 * s} -112 Z"), hair, 0.8, head=True)
    p.shape(pts, hair, shadows=shadows, head=True)
    for s in HAIR_STRANDS[key]:
        p.line(path(s), 0.55, head=True)


# ---------------------------------------------------------------- 얼굴
def _head_shape(c: dict) -> list:
    if is_child(c):
        half = "C 78 -80 76 -44 48 -16 Q 26 1 0 1"
    elif is_female(c):
        half = "C 74 -78 72 -48 42 -18 Q 18 3 0 3"
    elif c.get("build") == "heavy":
        half = "C 80 -76 82 -40 62 -12 Q 34 12 0 12"
    else:
        half = "C 74 -76 73 -44 52 -18 Q 24 5 0 5"
    right = path("M 0 -190 C 50 -190 74 -160 73 -112 " + half)
    return right + mirror(right)[::-1][1:-1]


BROWS = {  # (안쪽 y, 바깥 y, 가운데 들림)
    "neutral": (0, 0, 4), "smile": (-5, -1, 8), "smirk": (3, -4, 3), "angry": (13, -9, 0), "sad": (-13, 6, 3),
    "shocked": (-15, -11, 9), "tired": (-3, 5, 2), "cry": (-13, 8, 4),
}


def _eye(p: Pen, c: dict, s: int, expr: str):
    """s=-1 왼쪽, 1 오른쪽 (정면 좌표)."""
    x, y = 33 * s, -86
    lash, child, narrow = is_female(c), is_child(c), c["eyes"] == "narrow"
    rx, ry = (18, 16) if (lash or child) else (16.5, 13)
    if narrow:
        ry -= 2.5
    iris = mix(c.get("eye_color", (58, 42, 44)), (0, 0, 0), 0.1)

    def lid(yy, sag=0.0, w=1.7):
        """윗눈꺼풀. 바깥쪽 끝이 굵다."""
        out = x + (rx + 3) * s
        inn = x - (rx - 1) * s
        p.line(path(f"M {inn} {y + 4 + sag * .4} Q {x} {yy} {out} {y + 1 + sag}"), w, taper=0.55, head=True)
        if lash:
            p.line([(out - 1 * s, y + 1 + sag), (out + 6 * s, y - 6 + sag)], 1.0, head=True)

    if expr == "smile":
        p.line(path(f"M {x - 16} {y + 6} Q {x} {y - 14} {x + 16} {y + 6}"), 1.7, taper=0.5, head=True)
        if lash:
            p.line([(x + 15 * s, y + 4), (x + 22 * s, y)], 1.0, head=True)
        return
    if expr == "cry":
        p.line(path(f"M {x - 16} {y - 2} Q {x} {y + 11} {x + 16} {y - 2}"), 1.7, taper=0.5, head=True)
        return
    if expr == "shocked":
        p.ellipse(x, y - 2, rx + 2, rx + 4, WHITE, 1.0, head=True)
        p.ellipse(x + 2, y - 2, 3.6, 4.2, iris, 0, head=True)
        for a in (-1, 0, 1):
            p.line([(x + a * 7 - 3, y + 21), (x + a * 7 - 6, y + 28)], 0.5, head=True)
        return
    if expr == "angry":
        ry = 11
    half = {"tired": 0.52, "smirk": 0.3, "sad": 0.2, "angry": 0.1, "neutral": 0.12}.get(expr, 0.0)
    almond = path(f"M {x - rx} {y + 3} C {x - rx * .6} {y - ry * 1.25} {x + rx * .6} {y - ry * 1.25} {x + rx} {y + 3} "
                  f"C {x + rx * .6} {y + ry * .95} {x - rx * .6} {y + ry * .95} {x - rx} {y + 3} Z")
    p.shape(almond, WHITE, 0, head=True)
    q = p.px(almond, True)
    look = {"smirk": (6, 0), "sad": (0, 4), "tired": (1, 3), "angry": (2, 0)}.get(expr, (2.5, 0))
    ir = 6 if expr == "angry" else (10 if (lash or child) else 9.5)
    ix, iy = x + look[0], y + look[1]
    circ = lambda r, k=1.0, dx=0.0, dy=0.0: [(ix + dx + r * math.cos(a * math.pi / 10), iy + dy + r * k * math.sin(a * math.pi / 10)) for a in range(20)]
    p.clip(q, p.px(circ(ir, 1.18), True), iris)
    if ir > 7:
        p.clip(q, p.px(circ(ir * 0.62, 0.9, 0, ir * 0.55), True), mix(iris, (190, 140, 110), 0.45))
    lid_y = y - ry * 1.25 + half * ry * 2.3
    if half > 0.15:  # 반쯤 감은 눈꺼풀
        p.clip(q, p.px(path(f"M {x - rx - 4} {y - 40} L {x + rx + 4} {y - 40} L {x + rx + 4} {y + 1} "
                            f"Q {x} {lid_y + 2} {x - rx - 4} {y + 2} Z"), True), shade(c["skin"], 0.08))
    p.ellipse(ix - 3, iy - 3 + half * 8, 2.6, 3.0, WHITE, 0, head=True)
    lid(lid_y - 3, sag={"tired": 3, "sad": 4, "angry": -5}.get(expr, 0))
    if not child and expr != "angry":
        p.line(path(f"M {x - rx * .7} {y - ry - 6} Q {x} {y - ry * 1.6 - 6} {x + rx * .8} {y - ry - 5}"), 0.45, head=True)
    p.line(path(f"M {x - rx * .2} {y + ry * .85} Q {x + rx * .4 * s} {y + ry * .95} {x + rx * .75 * s} {y + ry * .5}"), 0.5, head=True)


def _mouth(p: Pen, c: dict, expr: str):
    x, y = 0, -35
    lip = (196, 84, 84) if is_female(c) and not is_child(c) else (150, 82, 78)
    dark, tongue = (112, 40, 46), (228, 116, 112)
    if expr == "smile":
        m = path(f"M {x - 19} {y - 5} Q {x} {y} {x + 19} {y - 5} Q {x + 15} {y + 17} {x} {y + 17} Q {x - 15} {y + 17} {x - 19} {y - 5} Z")
        p.shape(m, dark, 0.9, shadows=[(path(f"M {x - 14} {y + 20} Q {x} {y + 4} {x + 14} {y + 20} Z"), tongue),
                                       (path(f"M {x - 19} {y - 6} L {x + 19} {y - 6} L {x + 16} {y + 2} Q {x} {y + 5} {x - 16} {y + 2} Z"), WHITE)], head=True)
    elif expr == "angry":  # 이를 악문 입
        m = path(f"M {x - 23} {y + 4} Q {x} {y - 13} {x + 23} {y + 2} L {x + 20} {y + 14} Q {x} {y + 4} {x - 19} {y + 16} Z")
        p.shape(m, WHITE, 1.1, head=True)
        for i in (-12, -4, 4, 12):
            p.line([(x + i, y - 5), (x + i, y + 9)], 0.5, taper=0.2, head=True)
        p.line(path(f"M {x - 20} {y + 9} Q {x} {y - 4} {x + 21} {y + 8}"), 0.5, taper=0.2, head=True)
    elif expr == "shocked":
        m = path(f"M {x} {y - 12} C {x + 17} {y - 12} {x + 17} {y + 22} {x} {y + 22} C {x - 17} {y + 22} {x - 17} {y - 12} {x} {y - 12} Z")
        p.shape(m, dark, 1.1, shadows=[(path(f"M {x - 14} {y + 26} Q {x} {y + 4} {x + 14} {y + 26} Z"), tongue)], head=True)
    elif expr == "cry":
        m = path(f"M {x - 22} {y + 14} Q {x - 16} {y - 14} {x} {y - 9} Q {x + 16} {y - 14} {x + 22} {y + 14} Q {x + 8} {y + 8} {x} {y + 13} Q {x - 8} {y + 8} {x - 22} {y + 14} Z")
        p.shape(m, dark, 1.0, head=True)
    elif expr == "smirk":
        p.line(path(f"M {x - 13} {y + 3} Q {x + 4} {y + 7} {x + 20} {y - 7}"), 1.2, lip, head=True)
        p.line(path(f"M {x + 19} {y - 12} Q {x + 25} {y - 7} {x + 21} {y - 1}"), 0.6, head=True)
    elif expr == "sad":
        p.line(path(f"M {x - 14} {y + 5} Q {x} {y - 7} {x + 14} {y + 5}"), 1.2, lip, head=True)
        p.line([(x - 5, y + 12), (x + 5, y + 12)], 0.5, head=True)
    elif expr == "tired":
        p.line(path(f"M {x - 13} {y + 1} Q {x - 6} {y - 5} {x} {y + 1} Q {x + 7} {y + 5} {x + 13} {y}"), 1.1, lip, head=True)
    else:
        p.line(path(f"M {x - 13} {y} Q {x} {y + 3} {x + 13} {y}"), 1.2, lip, head=True)
        p.line([(x - 5, y + 9), (x + 5, y + 9)], 0.45, head=True)


def _face(p: Pen, c: dict, expr: str):
    skin, sh = c["skin"], shade(c["skin"], 0.17)
    ear_x = -72 + 6 * p.turn
    for x in ([ear_x] if p.turn > 0.3 else [ear_x, 72]):
        p.ellipse(x, -82, 12, 19, skin, 0.9)
        p.line(path(f"M {x - 4} -92 Q {x + 5} -84 {x - 1} -74"), 0.5)
    hs = _head_shape(c)
    fringe = [(x * 0.99 - 2, y + 13) for x, y in path(HAIR_FRONT[_hair_key(c)])]  # 머리카락 모양 그대로 진 그림자
    side = path("M -90 -120 L -58 -110 Q -62 -50 -30 -8 L -90 10 Z")
    p.shape(hs, skin, shadows=[(side, shade(skin, 0.09)), (fringe, sh)] if c["hair_style"] != "buzz" else [(side, shade(skin, 0.09))], head=True)
    if expr == "shocked" or expr == "tired":  # 핏기 없는 이마 그늘
        p.clip(p.px(hs, True), p.px(path("M -90 -200 L 90 -200 L 90 -108 Q 0 -96 -90 -108 Z"), True), mix(skin, (120, 130, 180), 0.35))
    warm = (244, 132, 120)
    if expr not in ("shocked", "tired"):
        a = 150 if (is_female(c) or is_child(c) or expr in ("cry", "angry")) else 40
        for s in (-1, 1):
            p.glow(44 * s, -60, 15, 8, warm, a)
            if a > 100:
                for i in (-6, 1, 8):
                    p.line([(44 * s + i + 2, -63), (44 * s + i - 2, -56)], 0.4, (226, 110, 104), head=True)
    if c.get("eye_bags") or expr == "tired":
        for s in (-1, 1):
            p.line(path(f"M {33 * s - 13} -68 Q {33 * s} -61 {33 * s + 13} -68"), 0.8, mix(skin, (110, 80, 120), 0.45), head=True)
    for s in (-1, 1):
        _eye(p, c, s, expr)
    # 눈썹
    inn, out, arch = BROWS[expr]
    bcol = mix(c["hair"], INK, 0.35)
    for s in (-1, 1):
        up = -9 if expr == "smirk" and s == 1 else 0
        y = -113 - (3 if is_child(c) else 0) + up
        w = 1.7 if is_female(c) or is_child(c) else 2.3
        p.line(path(f"M {15 * s} {y + inn} Q {32 * s} {y - arch + (inn + out) / 2} {52 * s} {y + out}"), w, bcol, taper=0.5, head=True)
    if expr == "angry":
        p.line([(-4, -106), (-6, -96)], 0.7, head=True)
        p.line([(5, -106), (6, -96)], 0.7, head=True)
    # 코
    p.line(path("M 5 -66 Q 11 -56 7 -54 Q 3 -52 -1 -54"), 0.65, mix(INK, skin, 0.15), head=True)
    _mouth(p, c, expr)
    if c.get("age") == "old":
        for s in (-1, 1):
            p.line(path(f"M {17 * s} -54 Q {29 * s} -44 {28 * s} -26"), 0.6, head=True)
        p.line(path("M -26 -140 Q 0 -146 26 -140"), 0.5, head=True)
        p.line(path("M -20 -150 Q 0 -155 20 -150"), 0.5, head=True)
    if expr == "shocked":  # 그늘 세로줄
        for i, x in enumerate(range(10, 66, 9)):
            p.line([(x, -128), (x, -100 + (i % 2) * 9)], 0.5, (90, 92, 140), taper=0.3, head=True)
    if expr == "cry":
        for s in (-1, 1):
            t = path(f"M {33 * s - 10} -80 Q {33 * s} -76 {33 * s + 10} -80 Q {33 * s + 13} -40 {33 * s + 9 * s + 6} -12 L {33 * s + 9 * s - 8} -10 Q {33 * s - 12} -44 {33 * s - 10} -80 Z")
            p.shape(t, (170, 214, 246), 0.6, head=True, color=(96, 140, 190))
            p.line([(33 * s, -72), (33 * s + 3 * s, -28)], 0.6, WHITE, head=True)
    if c.get("glasses"):
        for s in (-1, 1):
            r = path(f"M {33 * s - 23} -88 C {33 * s - 23} -110 {33 * s + 23} -110 {33 * s + 23} -88 C {33 * s + 23} -62 {33 * s - 23} -62 {33 * s - 23} -88 Z")
            p.outline(p.px(r, True), 0.8, (52, 48, 60))
            p.line([(33 * s - 13, -76), (33 * s - 5, -96)], 0.7, WHITE, head=True)
        p.line(path("M -10 -90 Q 0 -96 10 -90"), 0.9, (52, 48, 60), taper=0.1, head=True)
        p.line([(-56, -90), (-74, -94)], 0.9, (52, 48, 60), taper=0.1, head=True)


# ---------------------------------------------------------------- 몸
def _limb(p: Pen, joints, widths, fill, shadow=True, open_top=False):
    c = smooth(joints, n=10)
    n = len(c)
    left, right = [], []
    for i, (x, y) in enumerate(c):
        x0, y0 = c[max(i - 1, 0)]
        x1, y1 = c[min(i + 1, n - 1)]
        L = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        t = i / (n - 1) * (len(widths) - 1)
        j = min(int(t), len(widths) - 2)
        w = widths[j] + (widths[j + 1] - widths[j]) * (t - j)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    sh = [([(x * 0.55 + a * 0.45, y * 0.55 + b * 0.45) for (x, y), (a, b) in zip(left, right)] + left[::-1], shade(fill))] if shadow else []
    if not open_top:
        p.shape(left + right[::-1], fill, shadows=sh)
        return
    a, b = c[0], widths[0]
    p.ellipse(a[0], a[1], b, b, fill)
    for i in range(n - 1):  # 팔꿈치 안쪽이 뚫리지 않게 조각마다 채운다
        p.d.polygon(p.px([left[i], left[i + 1], right[i + 1], right[i]]), fill=fill)
    p.shape(left + right[::-1], fill, 0, shadows=sh)
    p.ellipse(*c[n // 2], min(widths) * 0.9, min(widths) * 0.9, fill)
    outer, inner = (left, right) if abs(left[0][0]) > abs(right[0][0]) else (right, left)
    p.line(outer[2:], 1.0, taper=0.15)
    p.line(inner[max(4, n // 4):], 1.0, taper=0.3)
    p.line([left[-1], right[-1]], 1.0, taper=0)


def _hand(p: Pen, x, y, ang: float, kind: str, skin, flip: int = 1):
    """ang: 손끝 방향(도, 0=앞, 90=아래). kind: rest, open, fist, point"""
    a = math.radians(ang)

    def L(u, v):
        v *= flip
        return (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))

    if kind == "open":
        segs = [(L(4, 0), L(18, 0), 25)]
        for i, (v, ln, sp) in enumerate([(-9, 42, -9), (-3, 47, -2), (4, 45, 4), (10, 38, 11)]):
            segs.append((L(20, v), L(ln, v + sp), 8.5))
        segs.append((L(8, -11), L(22, -26), 8.5))
    elif kind == "rest":
        segs = [(L(3, 0), L(16, 0), 23)] + [(L(18, v), L(ln, v * 0.8), 8.5) for v, ln in ((-8, 36), (-2.5, 40), (3, 38), (8, 33))]
        segs.append((L(6, -9), L(24, -16), 8))
    else:
        segs = [(L(6, -3), L(18, -3), 26), (L(6, 4), L(18, 4), 26)]
        if kind == "point":
            segs.append((L(22, -9), L(50, -10), 9))
    p.capsules(segs, skin)
    if kind == "fist" or kind == "point":
        for v in (-4, 3, 10):
            p.line([L(20, v), L(29, v)], 0.5)
        p.line([L(8, -8), L(22, -2)], 0.6)
    elif kind == "rest":
        for v in (-5, 0.5, 6):
            p.line([L(20, v), L(33, v)], 0.45)


def _phone(p: Pen, x, y, ang=0.0):
    a = math.radians(ang)
    q = [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
         for u, v in ((-17, -34), (17, -34), (17, 34), (-17, 34))]
    p.shape(q, (52, 54, 66), 0.9)
    p.ellipse(q[0][0] * .75 + q[2][0] * .25, q[0][1] * .82 + q[2][1] * .18, 4.5, 4.5, (120, 126, 146), 0.4)


def _torso(p: Pen, c: dict, sw: float, waist: float, hip: float, end: float):
    top, inner, sh = c["top"], c.get("inner", (245, 245, 245)), shade(c["top"])
    outfit = c["outfit"]
    half = [(22, 24), (60, 38), (sw - 8, 52), (sw + 4, 84), (sw - 10, 150), (waist, 225), (hip, end - 20), (hip + 2, end)]
    body = smooth(half, n=6) + smooth(mirror(half)[::-1], n=6)
    folds = [(path(f"M {-sw - 20} 60 L {-sw + 26} 90 Q {-waist + 16} 190 {-waist + 30} {end + 10} L {-sw - 30} {end + 10} Z"), sh),
             (path("M -34 20 Q 0 62 34 20 L 40 44 Q 0 84 -40 44 Z"), sh)]
    p.shape(body, top, shadows=folds)
    if outfit in ("uniform", "cardigan", "suit", "trench"):
        depth = {"uniform": 190, "suit": 200, "cardigan": 330, "trench": 170}[outfit]
        v = path(f"M -30 26 Q -34 90 -4 {depth} L 6 {depth} Q 40 90 34 26 Z") if outfit != "cardigan" else \
            path(f"M -30 26 Q -46 160 -36 {end - 3} L 34 {end - 3} Q 46 160 34 26 Z")
        p.shape(v, inner, 0.8, shadows=[(path("M -40 10 Q 0 80 44 10 L 44 56 Q 0 100 -40 56 Z"), shade(inner, 0.14)),
                                        (path(f"M -50 40 L -18 40 L -12 {end} L -60 {end} Z"), shade(inner, 0.09))])
        neck_v = path("M -22 24 L 2 66 L 26 24 Z")
        p.shape(neck_v, c["skin"], 0.7, shadows=[(path("M -40 0 L 40 0 L 40 44 Q 4 60 -40 40 Z"), shade(c["skin"], 0.22))])
        if c.get("tie"):
            p.shape([(-7, 60), (10, 60), (7, 76), (14, 165), (3, 184), (-9, 165), (-3, 76)], c["tie"], 0.8,
                    shadows=[([(-12, 60), (1, 60), (2, 190), (-16, 190)], shade(c["tie"]))])
        for s in (-1, 1):  # 셔츠 깃
            p.shape([(24 * s + 2, 20), (34 * s + 2, 40), (16 * s + 2, 80), (2, 62)], inner, 0.8)
        if outfit in ("suit", "uniform", "trench"):
            lp = top if outfit != "trench" else mix(top, WHITE, 0.12)
            for s in (-1, 1):
                p.shape([(32 * s + 2, 26), (64 * s, 74), (46 * s, 92), (52 * s, 104), (4, depth + 2), (18 * s + 2, 110)], lp, 0.9)
            p.line([(4, depth), (6, end)], 0.9, taper=0.2)
            for y in (depth + 18, depth + 62):
                if y < end - 14:
                    p.ellipse(-8, y, 4.5, 4.5, mix(top, (20, 16, 20), 0.4), 0.4)
            if outfit == "uniform":
                p.shape(path("M 44 128 L 74 124 L 72 150 Q 60 164 48 152 Z"), mix(top, WHITE, 0.1), 0.6)
        else:
            for s in (-1, 1):
                p.line(path(f"M {33 * s} 30 Q {47 * s} 160 {37 * s} {end}"), 1.0, taper=0.2)
            for y in (170, 215, 260, 305):
                if y < end - 8:
                    p.ellipse(-42, y, 4.2, 4.2, WHITE, 0.45)
    elif outfit == "hoodie":
        p.shape(path("M -24 14 L 0 40 L 26 14 L 30 34 Q 0 60 -28 34 Z"), shade(c["skin"], 0.18), 0.7)
        p.shape(path("M -58 38 Q -46 6 -22 14 Q -8 46 0 48 Q 10 46 26 14 Q 48 6 60 38 Q 34 78 0 76 Q -34 78 -58 38 Z"), mix(top, WHITE, 0.14), 0.9,
                shadows=[(path("M -30 40 Q 0 72 34 40 L 40 80 L -40 80 Z"), sh)])
        for s in (-1, 1):
            p.line([(13 * s, 72), (15 * s, 126)], 1.3, mix(top, WHITE, 0.6), taper=0.1)
        p.shape(path(f"M -46 {end - 6} L -38 {end - 92} Q 0 {end - 100} 38 {end - 92} L 46 {end - 6} Z"), mix(top, WHITE, 0.06), 0.8)
    if c.get("lanyard"):
        blue = (84, 128, 190)
        p.line([(-27, 32), (4, 178)], 1.0, blue, taper=0.05)
        p.line([(31, 32), (6, 178)], 1.0, blue, taper=0.05)
        p.shape([(-13, 178), (23, 178), (23, 228), (-13, 228)], (250, 250, 252), 0.8)
        p.ellipse(5, 196, 8, 9, (196, 206, 222), 0)
        p.line([(-6, 215), (16, 215)], 0.8, (150, 160, 180), taper=0)
    p.line(path(f"M {sw - 24} 140 Q {sw - 40} 160 {sw - 44} 186"), 0.6)
    p.line(path(f"M {-waist + 4} 232 Q {-waist + 22} 240 {-waist + 34} 236"), 0.55)


def _legs(p: Pen, c: dict, hip: float, end: float, seated: bool):
    pants, g = c["pants"], ADULT_GROUND
    for s in (1, -1):
        x = s * hip * 0.5
        if seated:  # 정면으로 앉아 무릎 아래만 보이는 다리
            _limb(p, [(x, end + 40), (x + 3 * s, end + 200), (x + 2 * s, g - 24)], [36, 31, 25], pants)
            fx = x + 2 * s
        else:
            _limb(p, [(x, end - 16), (x + 3 * s, end + 200), (x + 1 * s, g - 22)], [hip * 0.52, 33, 25], pants)
            fx = x + 1 * s
        if seated and s == -1:  # 앞으로 나온 허벅지
            w = hip + 20
            p.shape(path(f"M {-w + 14} {end - 26} L {w - 14} {end - 26} Q {w} {end + 20} {w - 2} {end + 62} Q {w * .5} {end + 84} 6 {end + 66} "
                         f"L 0 {end + 40} L -6 {end + 66} Q {-w * .5} {end + 84} {-w + 2} {end + 62} Q {-w} {end + 20} {-w + 14} {end - 26} Z"), pants)
        p.shape(path(f"M {fx - 26} {g} L {fx - 24} {g - 26} Q {fx} {g - 38} {fx + 22} {g - 24} Q {fx + 48} {g - 14} {fx + 46} {g} Z"), c["shoes"])


def _arm(p: Pen, c: dict, s: int, pose: str, sw: float):
    """s=1 앞(바라보는 쪽) 팔, -1 뒤 팔."""
    S0 = (s * (sw - 19), 76)
    phone = None
    if pose == "point" and s == 1:
        J, hand = [S0, (sw + 46, 138), (sw + 104, 78)], (sw + 106, 72, -28, "point", 1)
    elif pose == "shrug":
        J, hand = [S0, (s * (sw + 30), 196), (s * (sw + 92), 142)], (s * (sw + 96), 138, -52 if s == 1 else 232, "open", -s)
    elif pose == "arms_crossed":
        yy = 176 if s == 1 else 196
        J, hand = [S0, (s * (sw + 12), 200), (-s * 34, yy)], (-s * 38, yy - 2, 196 if s == 1 else -14, "rest", 1)
    elif pose == "phone" and s == 1:
        J, hand, phone = [S0, (sw + 14, 208), (46, 146)], (48, 146, 236, "fist", -1), (34, 104, -8)
    elif pose in ("desk",):
        J, hand = [S0, (s * (sw + 26), 206), (s * 46, 262)], (s * 44, 262, 140 if s == 1 else 40, "rest", s)
    elif pose == "sit":
        J, hand = [S0, (s * (sw + 16), 200), (s * 52, 318)], (s * 50, 320, 110 if s == 1 else 70, "rest", s)
    else:
        J, hand = [S0, (s * (sw + 12), 196), (s * (sw + 6), 308)], (s * (sw + 6), 308, 90, "rest", -s)
        if c.get("phone") and s == -1 and pose in ("stand", "point"):
            phone = (s * (sw + 6), 338, 6)
            hand = (s * (sw + 6), 308, 90, "fist", 1)
    if phone:
        _phone(p, *phone)
    w = [28, 23, 18] if not is_female(c) else [23, 19, 15]
    if c["outfit"] in ("hoodie", "trench"):
        w = [x + 4 for x in w]
    x, y, ang, kind, fl = hand
    _hand(p, x, y, ang, kind, c["skin"], fl)
    _limb(p, J, w, c["top"], open_top=True)
    ex, ey = J[1]
    p.line(path(f"M {ex - 10} {ey - 6} Q {ex} {ey + 2} {ex + 8} {ey - 8}"), 0.55)


def _desk(p: Pen, prop: str):
    wood, dark = (206, 170, 130), (168, 130, 96)
    p.shape([(-330, 270), (330, 270), (356, 300), (-356, 300)], wood, 0.9)
    p.shape([(-356, 300), (356, 300), (356, 318), (-356, 318)], dark, 0.9)
    p.shape([(-340, 318), (340, 318), (336, 800), (-336, 800)], mix(dark, (60, 44, 50), 0.25), 0.9)
    if prop == "laptop":
        p.shape([(80, 178), (222, 186), (212, 284), (70, 280)], (176, 182, 194), 0.9, shadows=[([(80, 178), (120, 178), (100, 290), (60, 290)], (198, 204, 214))])
        p.ellipse(146, 232, 8, 8, (214, 218, 226), 0)
        p.shape([(-190, 262), (-120, 262), (-108, 284), (-196, 284)], (248, 246, 240), 0.7)
        p.line([(-178, 269), (-126, 269)], 0.5, (150, 150, 160), taper=0)
        p.line([(-180, 276), (-122, 276)], 0.5, (150, 150, 160), taper=0)
    elif prop == "cup":
        p.shape(path("M 96 222 L 148 222 L 142 278 Q 122 286 102 278 Z"), (250, 246, 238), 0.9, shadows=[(path("M 90 220 L 112 220 L 114 286 L 90 286 Z"), (226, 216, 208))])
        p.line(path("M 147 234 Q 172 236 164 258 Q 158 270 143 266"), 1.2, taper=0.1)
        p.line(path("M 112 212 Q 104 198 114 186 Q 122 174 114 162"), 0.8, (236, 232, 230))
    else:
        p.shape([(-96, 276), (-6, 270), (-2, 290), (-104, 294)], (252, 250, 244), 0.8)
        p.shape([(-6, 270), (86, 276), (98, 294), (-2, 290)], (252, 250, 244), 0.8)
        for i in range(3):
            p.line([(-84 + i, 280 + 4 * i), (-18, 276 + 4 * i)], 0.45, (150, 150, 170), taper=0)
            p.line([(10, 276 + 4 * i), (76, 280 + 4 * i)], 0.45, (150, 150, 170), taper=0)


def _chair(p: Pen):
    p.shape(path("M -104 90 Q 0 66 104 90 L 98 330 L -98 330 Z"), (112, 118, 136))
    p.shape([(-112, 330), (112, 330), (120, 362), (-120, 362)], (92, 98, 116))
    for s in (-1, 1):
        p.shape([(s * 104, 362), (s * 116, 362), (s * 122, 796), (s * 110, 796)], (70, 74, 90), 0.8)


def draw(base: Image.Image, c: dict, x: float, chin_y: float, k: float, expression: str, pose: str,
         flip: bool, view: str = "front", prop: str = "book", min_lw: float = 4.0, light=None) -> None:
    """base(RGBA)에 인물을 얹는다. x, chin_y 는 픽셀, k 는 단위당 픽셀. light: 밤 장면에서 곱할 색."""
    p = Pen(base.size, x, chin_y, k, -1 if flip else 1, TURN[view], min_lw)
    female, child = is_female(c), is_child(c)
    sw, waist, hip = (92, 72, 80) if female else (116, 94, 90)
    if child:
        sw, waist, hip = 88, 78, 78
    if c.get("build") == "heavy":
        sw, waist, hip = 126, 128, 116
    end = 520 if c["outfit"] == "trench" and pose not in ("sit", "desk") else 344
    bs = body_scale(c)

    _hair_back(p, c)
    p.k = k * bs                       # 어린이는 몸만 작게
    p.oy = chin_y - 9 * k
    seated = pose in ("sit", "desk")
    if seated:
        _chair(p)
    if c.get("backpack"):
        bx = -26
        p.shape(smooth([(bx - sw - 20, 90), (bx - 40, 40), (bx + sw, 60), (bx + sw + 10, 300), (bx, 330), (bx - sw - 26, 300)], closed=True), c["backpack"])
    if pose != "desk":
        _legs(p, c, hip, 344, seated)
    if pose in ("stand", "sit"):
        _arm(p, c, 1, pose, sw)
    # 목
    nw = 20 if female or child else 28
    p.shape([(-nw, -30), (-nw - 2, 44), (nw + 6, 44), (nw + 4, -30)], c["skin"], 0.9,
            shadows=[(path("M -50 -40 L 50 -40 L 50 6 Q 6 34 -50 10 Z"), shade(c["skin"], 0.24))])
    _torso(p, c, sw, waist, hip, end)
    if c.get("backpack"):
        for s in (-1, 1):
            p.shape([(s * (sw - 46), 42), (s * (sw - 28), 48), (s * (sw - 26), 250), (s * (sw - 44), 250)], mix(c["backpack"], WHITE, 0.12), 0.8)
    if pose == "desk":
        _desk(p, prop)
    for s in ((-1,) if pose in ("stand", "sit") else (-1, 1)):
        _arm(p, c, s, pose, sw)
    p.k, p.oy = k, chin_y
    _face(p, c, expression)
    if c.get("earring"):
        p.ellipse(-72 + 6 * p.turn, -62, 4, 4, (226, 230, 240), 0.6)
    _hair_front(p, c)
    if light:
        im = ImageChops.multiply(p.im.convert("RGB"), Image.new("RGB", p.im.size, light)).convert("RGBA")
        im.putalpha(p.im.getchannel("A"))
        p.im = im
    base.alpha_composite(p.im)
