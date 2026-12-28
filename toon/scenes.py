"""코드로 그리는 배경 (2026-12-28 새 그림체). 방을 3차원 상자로 배치하고 원근 투영해 그린다.

단위는 미터. 카메라는 (0, 1.35, 0) 에서 +z 를 본다. render(name, w, h, shot) 이 그 크기에 맞춰 그리고,
인물이 큰 컷일수록 화각을 좁히고 배경을 흐려서 인물이 앞으로 나와 보이게 한다.
"""
from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

EYE = 1.35
NIGHT = {"academy_night", "street_night"}
NIGHT_LIGHT = (214, 214, 244)  # 밤 장면 인물에 곱하는 색


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def dk(c, t=0.15):
    return mix(c, (60, 48, 80), t)


def lt(c, t=0.2):
    return mix(c, (255, 252, 244), t)


class Stage:
    def __init__(self, w: int, h: int, zoom: float, sky=(250, 246, 238)):
        self.w, self.h = w, h
        self.f = max(w, h * 1.25) * 0.62 * zoom
        self.hy = h * 0.46
        self.im = Image.new("RGB", (w, h), sky)
        self.d = ImageDraw.Draw(self.im)
        self.lw = max(1, round(w / 640))

    def pt(self, x, y, z):
        return (self.w / 2 + self.f * x / z, self.hy - self.f * (y - EYE) / z)

    def quad(self, pts, fill, line=True):
        pts = _near(pts)
        if len(pts) < 3:
            return
        q = [self.pt(*p) for p in pts]
        self.d.polygon(q, fill=fill)
        if line:
            self.d.line(q + [q[0]], fill=line if isinstance(line, tuple) else dk(fill, 0.5), width=self.lw, joint="curve")

    # 면: 뒤벽(z 고정), 옆벽(x 고정), 바닥(y 고정)
    def back(self, x0, y0, x1, y1, z, fill, line=True):
        self.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], fill, line)

    def side(self, x, y0, y1, z0, z1, fill, line=True):
        self.quad([(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)], fill, line)

    def flat(self, x0, x1, y, z0, z1, fill, line=True):
        self.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], fill, line)

    def box(self, x0, x1, y0, y1, z0, z1, c):
        """앞면이 z0 인 상자."""
        if y1 < EYE:
            self.flat(x0, x1, y1, z0, z1, lt(c, 0.18))
        if y0 > EYE:
            self.flat(x0, x1, y0, z0, z1, dk(c, 0.3))
        if x0 > 0:
            self.side(x0, y0, y1, z0, z1, dk(c, 0.2))
        if x1 < 0:
            self.side(x1, y0, y1, z0, z1, dk(c, 0.2))
        self.back(x0, y0, x1, y1, z0, c)

    def room(self, hw, height, depth, wall, floor, ceil, side=None):
        side = side or dk(wall, 0.08)
        self.flat(-hw, hw, 0, 0.3, depth, floor, False)
        self.flat(-hw, hw, height, 0.3, depth, ceil, False)
        for x in (-hw, hw):
            self.side(x, 0, height, 0.3, depth, side, False)
        self.back(-hw, 0, hw, height, depth, wall)
        for a, b in (((-hw, 0), (-hw, height)), ((hw, 0), (hw, height))):
            self.d.line([self.pt(*a, 0.3), self.pt(*a, depth)], fill=dk(wall, 0.4), width=self.lw)
            self.d.line([self.pt(*b, 0.3), self.pt(*b, depth)], fill=dk(wall, 0.4), width=self.lw)

    def boards(self, hw, z0, z1, n, color):
        for i in range(1, n):
            x = -hw + 2 * hw * i / n
            self.d.line([self.pt(x, 0, z0), self.pt(x, 0, z1)], fill=color, width=self.lw)

    def tiles(self, hw, z0, z1, step, color, y=0):
        z = z0
        while z < z1:
            self.d.line([self.pt(-hw, y, z), self.pt(hw, y, z)], fill=color, width=self.lw)
            z += step

    def overlay(self, polys, color, alpha, blur=0):
        layer = Image.new("L", self.im.size, 0)
        d = ImageDraw.Draw(layer)
        for q in polys:
            d.polygon(q, fill=alpha)
        if blur:
            layer = layer.filter(ImageFilter.GaussianBlur(blur))
        self.im.paste(Image.new("RGB", self.im.size, color), (0, 0), layer)
        self.d = ImageDraw.Draw(self.im)

    def lamp_glow(self, x, y, z, r, color, alpha=120):
        cx, cy = self.pt(x, y, z)
        R = self.f * r / z
        layer = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(layer).ellipse((cx - R, cy - R, cx + R, cy + R), fill=alpha)
        layer = layer.filter(ImageFilter.GaussianBlur(max(1, R * 0.45)))
        self.im.paste(Image.new("RGB", self.im.size, color), (0, 0), layer)
        self.d = ImageDraw.Draw(self.im)

    def vgrad(self, top, bottom, y0=0.0, y1=1.0):
        a, b = int(self.h * y0), int(self.h * y1)
        for y in range(a, b):
            self.d.line([(0, y), (self.w, y)], fill=mix(top, bottom, (y - a) / max(1, b - a)))


def _near(pts, z0=0.55):
    """카메라 뒤로 넘어가는 부분을 잘라낸다."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if a[2] >= z0:
            out.append(a)
        if (a[2] >= z0) != (b[2] >= z0):
            t = (z0 - a[2]) / (b[2] - a[2])
            out.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
    return out


# ---------------------------------------------------------------- 소품
def _desk(s: Stage, x, z, w=1.2, c=(214, 186, 150), leg=(130, 130, 144), d=0.6):
    for lx in (x - w / 2 + 0.04, x + w / 2 - 0.08):
        s.box(lx, lx + 0.04, 0, 0.7, z, z + 0.04, leg)
    s.box(x - w / 2, x + w / 2, 0.7, 0.75, z, z + d, c)


def _monitor(s: Stage, x, z, on=(196, 220, 238)):
    s.box(x - 0.04, x + 0.04, 0.75, 0.9, z + 0.3, z + 0.34, (110, 112, 124))
    s.box(x - 0.3, x + 0.3, 0.88, 1.24, z + 0.28, z + 0.32, (70, 72, 84))
    s.back(x - 0.27, 0.91, x + 0.27, 1.21, z + 0.275, on, False)


def _chair(s: Stage, x, z, c=(104, 116, 142)):
    s.box(x - 0.03, x + 0.03, 0.05, 0.42, z + 0.2, z + 0.24, (90, 92, 104))
    s.box(x - 0.24, x + 0.24, 0.42, 0.5, z, z + 0.45, c)
    s.box(x - 0.23, x + 0.23, 0.56, 1.02, z - 0.03, z + 0.02, c)


def _city(s: Stage, x0, y0, x1, y1, z, sky=(196, 224, 244), bld=(168, 190, 212), seed=1, lit=None):
    s.back(x0, y0, x1, y1, z, sky, False)
    r = random.Random(seed)
    x = x0
    while x < x1 - 0.05:
        w = min(r.uniform(0.25, 0.6), x1 - x)
        t = y0 + (y1 - y0) * r.uniform(0.25, 0.7)
        c = mix(bld, sky, r.uniform(0, 0.4))
        s.back(x, y0, x + w, t, z, c, False)
        yy = y0 + 0.08
        while yy < t - 0.08:
            for i in range(int(w / 0.1)):
                if lit is None or r.random() < 0.5:
                    s.back(x + 0.03 + i * 0.1, yy, x + 0.08 + i * 0.1, yy + 0.05, z, lt(c, 0.3) if lit is None else lit, False)
            yy += 0.12
        x += w


def _window(s: Stage, x0, y0, x1, y1, z, frame=(236, 238, 242), panes=2, **kw):
    s.back(x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05, z, frame)
    _city(s, x0, y0, x1, y1, z, **kw)
    for i in range(1, panes):
        x = x0 + (x1 - x0) * i / panes
        s.back(x - 0.025, y0, x + 0.025, y1, z, frame)


def _side_windows(s: Stage, x, zs, y0=0.95, y1=2.15, w=1.1, frame=(240, 240, 242), sky=(204, 230, 246)):
    for z in zs:
        s.side(x, y0 - 0.06, y1 + 0.06, z - 0.06, z + w + 0.06, frame)
        s.side(x, y0, y1, z, z + w, sky, False)
        s.side(x, y0, y0 + 0.4, z, z + w, mix(sky, (150, 190, 160), 0.5), False)
        s.side(x, y0, y1, z + w / 2 - 0.02, z + w / 2 + 0.02, frame)


def _sunbeam(s: Stage, x, side, z0, z1, blur):
    a = [s.pt(x, 2.1, max(z0, .6)), s.pt(x, 2.1, z1), s.pt(x - side * 2.6, 0, z1), s.pt(x - side * 2.6, 0, max(z0, .6))]
    s.overlay([a], (255, 246, 214), 60, blur)


def _plant(s: Stage, x, z, h=1.2):
    s.box(x - 0.14, x + 0.14, 0, 0.32, z, z + 0.28, (226, 214, 200))
    r = random.Random(int(x * 10 + z * 7))
    for i in range(15):
        a = r.uniform(-1, 1)
        x1, y1 = x + a * 0.42, 0.34 + (h - 0.34) * r.uniform(0.35, 1) * (1 - abs(a) * 0.35)
        p, q = s.pt(x, 0.32, z + .1), s.pt(x1, y1, z + .1)
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = ((q[1] - p[1]) * 0.12, -(q[0] - p[0]) * 0.12)
        c = mix((92, 142, 104), (140, 180, 120), r.random())
        s.d.polygon([p, (m[0] + n[0], m[1] + n[1]), q, (m[0] - n[0], m[1] - n[1])], fill=c, outline=dk(c, 0.4))


# ---------------------------------------------------------------- 장면
def office(s: Stage):
    s.room(4.2, 2.8, 7.5, (232, 232, 230), (190, 192, 200), (246, 246, 246))
    s.tiles(4.2, 1.0, 7.5, 0.7, (178, 180, 190))
    for x in (-2.4, 0, 2.4):
        for z in (2.2, 4.4, 6.4):
            s.flat(x - 0.6, x + 0.6, 2.79, z, z + 0.3, (255, 255, 250), (214, 216, 220))
    for x in (-3.9, -1.3, 1.3):
        _window(s, x, 0.85, x + 2.4, 2.35, 7.49, seed=int(x * 10) + 60)
    s.box(3.5, 4.2, 0, 1.9, 4.4, 6.6, (206, 208, 214))
    for y in (0.6, 1.2):
        s.side(3.5, y, y + 0.02, 4.4, 6.6, (150, 152, 164), False)
    for row, z in enumerate((5.6, 4.0)):
        for x in (-2.9, -1.35, 1.35, 2.7):
            _desk(s, x, z, 1.35, (226, 214, 198))
            _monitor(s, x - 0.1, z)
            s.box(x + 0.35, x + 0.55, 0.75, 0.75 + 0.08 * (2 + row), z + 0.2, z + 0.42, (232, 196, 150))
            _chair(s, x, z - 0.5)
    _plant(s, -3.75, 3.4, 1.7)
    _sunbeam(s, 0, 0.0001, 6.0, 7.4, s.w // 30)


def classroom(s: Stage):
    s.room(3.9, 2.8, 7.0, (238, 232, 216), (206, 172, 132), (248, 246, 240))
    s.boards(3.9, 0.6, 7.0, 16, (188, 152, 114))
    s.back(-2.5, 0.95, 2.5, 2.15, 6.98, (176, 134, 94))
    s.back(-2.42, 1.02, 2.42, 2.08, 6.97, (74, 112, 92))
    for x0, x1, y in ((-2.1, -1.2, 1.8), (-2.1, -1.5, 1.64), (1.2, 1.9, 1.76)):
        s.d.line([s.pt(x0, y, 6.96), s.pt(x1, y, 6.96)], fill=(214, 228, 216), width=s.lw * 2)
    s.back(-0.16, 2.26, 0.16, 2.6, 6.98, (252, 252, 250))
    s.box(-0.5, 0.5, 0, 1.0, 5.9, 6.3, (188, 146, 104))
    _side_windows(s, -3.89, (5.4, 3.6, 1.8))
    s.side(3.89, 0.9, 2.0, 3.4, 5.6, (196, 164, 122))
    for z, y, c in ((3.6, 1.5, (250, 236, 190)), (4.2, 1.2, (214, 232, 240)), (4.8, 1.55, (246, 214, 208))):
        s.side(3.88, y, y + 0.35, z, z + 0.4, c)
    for z in (4.9, 3.7):
        for x in (-2.6, -1.1, 1.1, 2.6):
            _desk(s, x, z, 0.75, (224, 190, 146), d=0.45)
            _chair(s, x, z - 0.45, (196, 154, 112))
    _sunbeam(s, -3.8, -1, 2.0, 5.6, s.w // 30)


def hallway(s: Stage):
    s.room(1.7, 2.7, 17, (236, 230, 214), (196, 190, 180), (248, 246, 240))
    s.tiles(1.7, 0.8, 17, 0.6, (182, 176, 168))
    s.back(-0.7, 0.9, 0.7, 2.1, 16.9, (222, 240, 250))
    for z in range(14, 0, -3):
        s.flat(-0.25, 0.25, 2.69, z, z + 1.2, (255, 255, 248), (222, 222, 214))
        _side_windows(s, -1.69, (z,), 0.9, 2.2, 1.9)
        s.side(1.69, 0, 2.1, z, z + 1.0, (178, 146, 110))
        s.side(1.68, 1.3, 1.85, z + 0.3, z + 0.7, (214, 232, 238))
        s.side(1.68, 0.9, 2.0, z + 1.3, z + 2.6, (214, 226, 232))
    s.side(-1.69, 0, 0.75, 0.6, 17, (206, 216, 206), False)
    _sunbeam(s, -1.6, -1, 1.5, 9, s.w // 30)


def academy_room(s: Stage):
    s.room(3.0, 2.5, 6.0, (242, 242, 238), (198, 196, 200), (250, 250, 250))
    s.tiles(3.0, 0.8, 6.0, 0.6, (184, 182, 188))
    for z in (2.0, 4.0):
        for x in (-1.3, 1.3):
            s.flat(x - 0.7, x + 0.7, 2.49, z, z + 0.25, (255, 255, 252), (206, 212, 220))
    s.back(-2.2, 0.95, 2.2, 2.1, 5.98, (150, 154, 164))
    s.back(-2.14, 1.0, 2.14, 2.05, 5.97, (252, 253, 254))
    r = random.Random(4)
    for i in range(5):  # 읽히지 않는 필기 자국
        y = 1.9 - i * 0.17
        x = -1.9
        while x < 0.6:
            w = r.uniform(0.1, 0.32)
            s.d.line([s.pt(x, y, 5.96), s.pt(x + w, y + r.uniform(-.02, .02), 5.96)], fill=(70, 100, 170) if i % 3 else (206, 80, 76), width=s.lw * 2)
            x += w + 0.08
    q = [s.pt(1.0, 1.25, 5.96), s.pt(1.9, 1.25, 5.96), s.pt(1.35, 1.85, 5.96)]
    s.d.line(q + [q[0]], fill=(70, 100, 170), width=s.lw * 2)
    for z, c in ((2.6, (246, 214, 150)), (3.4, (190, 216, 240)), (4.2, (240, 190, 186))):
        s.side(2.99, 1.2, 1.9, z, z + 0.55, c)
    s.side(-2.99, 0, 2.05, 4.2, 5.1, (176, 184, 200))
    for z in (4.3, 3.3):
        for x in (-2.2, -1.1, 1.1, 2.2):
            _desk(s, x, z, 0.85, (236, 232, 222), d=0.42)
            s.flat(x - 0.18, x + 0.18, 0.755, z + 0.08, z + 0.32, (250, 250, 246))
            _chair(s, x, z - 0.42, (92, 128, 176))


def _street(s: Stage, top, bottom, seed, signs: bool, lit_ratio: float):
    s.vgrad(top, bottom, 0, 0.5)
    r = random.Random(seed)
    s.flat(-9, 9, 0, 0.6, 60, (74, 74, 96), False)
    neon = [(240, 118, 130), (250, 196, 96), (108, 206, 214), (156, 220, 140), (190, 150, 236)]
    for z in (30, 24, 19, 14.5, 10.5, 7, 4):
        for sd in (-1, 1):
            h = r.uniform(5, 9) if signs else r.uniform(2.8, 4.6)
            d = 3.6
            c = mix((70, 72, 104), (104, 92, 120), r.random())
            c = mix(c, bottom, min(0.55, z / 55))
            x0, x1 = (3.3, 8) if sd > 0 else (-8, -3.3)
            s.box(x0, x1, 0, h, z, z + d, c)
            x = 3.29 * sd
            y = 2.9 if signs else 1.2
            while y < h - 0.8:
                for i in range(3):
                    on = r.random() < lit_ratio
                    s.side(x, y, y + 0.7, z + 0.3 + i * 1.1, z + 1.0 + i * 1.1, (255, 226, 158) if on else dk(c, 0.3), False)
                y += 1.25
            if signs:
                k = neon[r.randrange(5)]
                s.side(x, 0.1, 2.2, z + 0.3, z + d - 0.4, (255, 236, 196), False)
                s.side(x, 2.3, 2.75, z + 0.1, z + d - 0.3, k)
                kx = x - 0.55 * sd
                s.box(min(x, kx), max(x, kx), 3.0, 4.6, z + 0.2, z + 0.35, neon[r.randrange(5)])
    for sd in (-1, 1):
        s.quad([(3.3 * sd, 0.02, 0.6), (3.3 * sd, 0.02, 60), (2.2 * sd, 0.02, 60), (2.2 * sd, 0.02, 0.6)], (112, 110, 132), False)


def academy_night(s: Stage):
    _street(s, (38, 40, 82), (112, 96, 142), 7, True, 0.7)
    s.box(0.5, 2.0, 0.3, 2.3, 9, 13, (246, 200, 84))  # 셔틀버스
    s.back(0.62, 1.25, 1.88, 2.0, 8.98, (96, 116, 150))
    for x in (0.75, 1.75):
        s.lamp_glow(x, 0.65, 8.9, 0.32, (255, 246, 206), 230)
    for x, y, z, c in ((-3, 2.5, 7, (240, 118, 130)), (3, 2.5, 9, (250, 196, 96)), (-3, 3.8, 11, (108, 206, 214)), (3, 1.2, 5, (255, 226, 170))):
        s.lamp_glow(x, y, z, 1.4, c, 90)


def street_night(s: Stage):
    _street(s, (30, 36, 74), (84, 86, 134), 12, False, 0.35)
    cx, cy, R = s.w * 0.8, s.h * 0.12, s.w * 0.03
    s.d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(252, 244, 212))
    for z in (16, 10, 6):
        for sd in (-1, 1):
            x = 2.5 * sd
            s.box(x - 0.05, x + 0.05, 0, 3.6, z, z + 0.1, (60, 62, 84))
            s.box(min(x, x - 0.7 * sd), max(x, x - 0.7 * sd), 3.55, 3.65, z, z + 0.1, (60, 62, 84))
            s.lamp_glow(x - 0.65 * sd, 3.45, z, 0.55, (255, 226, 160), 150)
            s.lamp_glow(x - 0.65 * sd, 0.0, z, 0.8, (255, 214, 150), 40)


def store(s: Stage):
    s.room(3.4, 2.6, 7.0, (240, 244, 244), (216, 220, 222), (252, 252, 252))
    s.tiles(3.4, 0.8, 7.0, 0.6, (200, 205, 208))
    for z in (1.6, 3.4, 5.2):
        for x in (-1.6, 0, 1.6):
            s.flat(x - 0.5, x + 0.5, 2.59, z, z + 0.2, (255, 255, 255), (210, 222, 226))
    s.back(-3.4, 2.15, 3.4, 2.6, 6.98, (92, 172, 150))
    r = random.Random(3)
    pal = [(236, 110, 104), (246, 186, 88), (110, 176, 214), (130, 190, 130), (240, 160, 180), (250, 236, 200), (150, 130, 200)]
    for i in range(6):  # 냉장고
        x = -3.3 + i * 1.1
        s.back(x, 0.15, x + 1.05, 2.05, 6.97, (206, 230, 240))
        for y in (0.3, 0.75, 1.2, 1.65):
            for j in range(7):
                s.back(x + 0.08 + j * 0.13, y, x + 0.18 + j * 0.13, y + 0.26, 6.96, pal[r.randrange(7)], False)
    for sd in (-1, 1):  # 양쪽 진열대
        x = 2.5 * sd
        s.side(3.39 * sd, 0, 2.1, 1.0, 6.4, (214, 218, 220))
        for y in (0.15, 0.62, 1.09, 1.56):
            s.quad([(x, y, 1.0), (x, y, 6.4), (3.39 * sd, y, 6.4), (3.39 * sd, y, 1.0)], (236, 238, 240))
            z = 6.2
            while z > 1.0:
                c = pal[r.randrange(7)]
                s.side(x + 0.06 * sd, y + 0.02, y + r.uniform(0.24, 0.38), z - 0.24, z, c)
                z -= 0.27


def home(s: Stage):
    s.room(3.7, 2.6, 6.0, (240, 230, 214), (206, 170, 130), (250, 247, 240))
    s.boards(3.7, 0.6, 6.0, 18, (188, 150, 112))
    s.back(-3.7, 0, 3.7, 0.12, 5.98, (250, 246, 238))
    _window(s, 0.7, 0.5, 3.0, 2.2, 5.98, sky=(206, 230, 244), seed=9)
    for x0, x1 in ((0.35, 0.85), (2.85, 3.35)):  # 커튼
        s.back(x0, 0.15, x1, 2.4, 5.9, (232, 214, 190))
        for i in range(1, 4):
            x = x0 + (x1 - x0) * i / 4
            s.d.line([s.pt(x, 0.15, 5.89), s.pt(x, 2.4, 5.89)], fill=(206, 184, 158), width=s.lw)
    s.back(-2.5, 1.55, -1.7, 2.15, 5.98, (170, 128, 92))
    s.back(-2.42, 1.62, -1.78, 2.08, 5.97, (198, 218, 214))
    s.back(-1.5, 1.75, -1.0, 2.15, 5.98, (170, 128, 92))
    s.back(-1.44, 1.8, -1.06, 2.1, 5.97, (238, 196, 170))
    s.quad([(-2.6, 0.01, 2.6), (1.6, 0.01, 2.6), (1.6, 0.01, 4.4), (-2.6, 0.01, 4.4)], (232, 220, 206))
    so = (142, 164, 158)  # 소파
    s.box(-2.8, 0.1, 0.3, 1.05, 5.2, 5.5, so)
    s.box(-2.8, 0.1, 0.1, 0.52, 4.6, 5.2, lt(so, 0.1))
    s.box(-3.0, -2.75, 0.1, 0.75, 4.55, 5.5, so)
    s.box(0.05, 0.3, 0.1, 0.75, 4.55, 5.5, so)
    s.box(-2.5, -2.05, 0.52, 0.92, 4.95, 5.1, (236, 190, 130))
    s.box(-0.5, -0.05, 0.52, 0.92, 4.95, 5.1, (244, 236, 222))
    s.box(-1.9, -0.6, 0.32, 0.4, 3.5, 4.1, (186, 142, 100))
    s.box(-1.4, -1.28, 0.4, 0.54, 3.7, 3.8, (250, 250, 248))
    s.box(-3.35, -3.3, 0, 1.5, 5.3, 5.35, (120, 104, 96))
    s.box(-3.55, -3.1, 1.4, 1.75, 5.2, 5.5, (252, 236, 196))
    s.lamp_glow(-3.32, 1.55, 5.2, 0.9, (255, 232, 176), 130)
    _plant(s, 3.3, 4.6, 1.5)


def cafe(s: Stage):
    s.room(3.9, 2.9, 7.0, (206, 178, 150), (174, 138, 108), (92, 82, 84))
    s.boards(3.9, 0.6, 7.0, 16, (156, 120, 92))
    s.back(-3.9, 0.0, 3.9, 1.0, 6.98, (126, 96, 78))
    s.back(-2.9, 1.5, 0.2, 2.45, 6.97, (62, 62, 70))
    r = random.Random(5)
    for i in range(4):
        for x in (-2.7, -1.15):
            s.d.line([s.pt(x, 2.28 - i * 0.2, 6.96), s.pt(x + r.uniform(0.6, 1.1), 2.28 - i * 0.2, 6.96)], fill=(214, 206, 192), width=s.lw * 2)
    for y in (1.55, 2.05):
        s.box(0.7, 3.2, y, y + 0.05, 6.8, 6.95, (150, 110, 82))
        for j in range(9):
            c = [(244, 238, 228), (206, 140, 110), (126, 160, 150)][r.randrange(3)]
            s.back(0.85 + j * 0.26, y + 0.05, 1.0 + j * 0.26, y + r.uniform(0.18, 0.3), 6.79, c)
    s.box(-3.2, 0.9, 0, 1.05, 5.6, 6.2, (152, 112, 84))
    s.box(-3.25, 0.95, 1.05, 1.12, 5.55, 6.25, (232, 214, 190))
    s.box(-2.7, -1.9, 1.12, 1.55, 5.7, 6.1, (186, 190, 198))
    _side_windows(s, 3.89, (4.6, 2.9), 0.7, 2.2, 1.3, (104, 80, 70), (232, 236, 226))
    for x, z in ((2.5, 4.6), (-2.7, 3.9), (2.3, 3.0)):
        s.box(x - 0.04, x + 0.04, 0, 0.72, z + 0.3, z + 0.36, (80, 70, 72))
        s.box(x - 0.45, x + 0.45, 0.72, 0.77, z, z + 0.7, (206, 164, 122))
        s.box(x - 0.05, x + 0.05, 0.77, 0.88, z + 0.3, z + 0.38, (250, 248, 242))
        for sd in (-1, 1):
            _chair(s, x + 0.75 * sd, z + 0.1, (170, 122, 92))
    for x, z in ((-2.4, 5.0), (-0.8, 5.0), (0.8, 5.0), (2.5, 4.2)):
        s.d.line([s.pt(x, 2.9, z), s.pt(x, 2.35, z)], fill=(50, 44, 48), width=s.lw)
        s.d.polygon([s.pt(x - 0.07, 2.38, z), s.pt(x + 0.07, 2.38, z), s.pt(x + 0.2, 2.16, z), s.pt(x - 0.2, 2.16, z)], fill=(64, 58, 62))
        s.lamp_glow(x, 2.1, z, 0.55, (255, 224, 160), 190)
    _plant(s, -3.4, 4.7, 1.6)


SCENES = {f.__name__: f for f in (office, classroom, hallway, academy_room, academy_night, street_night, store, home, cafe)}


def render(name: str, w: int, h: int, shot: str = "wide") -> Image.Image:
    zoom, blur, veil = {"wide": (1.0, 0.0012, 0.0), "medium": (1.15, 0.0026, 0.1), "close": (1.5, 0.006, 0.16)}[shot]
    s = Stage(w, h, zoom)
    SCENES[name](s)
    im = s.im.filter(ImageFilter.GaussianBlur(w * blur))
    if veil:  # 배경을 살짝 옅게 해 인물이 먼저 보이게 한다
        im = Image.blend(im, Image.new("RGB", im.size, (70, 66, 108) if name in NIGHT else (255, 252, 246)), veil)
    return im
