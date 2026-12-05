"""Party guests (front view, chibi) + the braai dog."""
import math
import numpy as np
from PIL import Image, ImageDraw
from artlib import *  # noqa

OL = (52, 32, 24, 255)   # outline colour


class Toon:
    """Draw outlined cartoon shapes at 4x with 1x coordinates."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def P(self, x, y):
        return (x * S, y * S)

    def ellipse(self, x0, y0, x1, y1, fill, ol=OL, w=1.0):
        self.d.ellipse([self.P(x0, y0), self.P(x1, y1)], fill=fill, outline=ol, width=int(w * S) if ol else 0)

    def circle(self, cx, cy, r, fill, ol=OL, w=1.0):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, fill, ol, w)

    def rrect(self, x0, y0, x1, y1, r, fill, ol=OL, w=1.0):
        self.d.rounded_rectangle([self.P(x0, y0), self.P(x1, y1)], radius=r * S, fill=fill, outline=ol, width=int(w * S) if ol else 0)

    def poly(self, pts, fill, ol=OL, w=1.0):
        pp = [self.P(x, y) for x, y in pts]
        self.d.polygon(pp, fill=fill)
        if ol:
            self.d.line(pp + [pp[0]], fill=ol, width=int(w * S), joint='curve')

    def limb(self, pts, width, fill, ol=OL):
        pp = [self.P(x, y) for x, y in pts]
        if ol:
            self.d.line(pp, fill=ol, width=int((width + 2) * S), joint='curve')
            for (x, y) in (pp[0], pp[-1]):
                r = (width + 2) * S / 2
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=ol)
        self.d.line(pp, fill=fill, width=int(width * S), joint='curve')
        for (x, y) in (pp[0], pp[-1]):
            r = width * S / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def line(self, pts, width, fill):
        pp = [self.P(x, y) for x, y in pts]
        self.d.line(pp, fill=fill, width=max(1, int(width * S)), joint='curve')

    def arc(self, x0, y0, x1, y1, a0, a1, width, fill):
        self.d.arc([self.P(x0, y0), self.P(x1, y1)], a0, a1, fill=fill, width=max(1, int(width * S)))

    def chord(self, x0, y0, x1, y1, a0, a1, fill, ol=OL, w=1.0):
        self.d.chord([self.P(x0, y0), self.P(x1, y1)], a0, a1, fill=fill, outline=ol, width=int(w * S) if ol else 0)

    def text(self, x, y, s, size, fill, weight='Black', anchor='mm'):
        f = lk.font(weight, int(size * S))
        self.d.text(self.P(x, y), s, font=f, fill=fill, anchor=anchor)

    def arr(self):
        return from_img(self.im)


def toon_finish(a, amt=0.28):
    """soft form shading: darker toward bottom-right edges, plus a top-left rim light."""
    al = a[..., 3] / 255.0
    inner = boxblur(al, 7)
    sh = shift(inner, -5, -5)
    f = 1 - amt * np.clip(1 - sh * 1.15, 0, 1)
    hl = np.clip(shift(inner, 4, 4) - 0.85, 0, 1) * 0
    a = a.copy()
    a[..., :3] = a[..., :3] * f[..., None] + hl[..., None] * 60
    return a


def face(t, cx, cy, expr, skin, eyecol=(40, 26, 20), glasses=False, lashes=False):
    """eyes + mouth around head centre"""
    ex = 3.4
    ey = cy + 0.5
    dark = (40, 26, 20, 255)
    if expr == 'happy':
        for sx in (-1, 1):
            t.arc(cx + sx * ex - 1.8, ey - 1.6, cx + sx * ex + 1.8, ey + 1.6, 200, 340, 1.1, dark)
        t.ellipse(cx - 7.5, cy + 2.2, cx - 4.5, cy + 4.2, (240, 130, 130, 255), ol=None)
        t.ellipse(cx + 4.5, cy + 2.2, cx + 7.5, cy + 4.2, (240, 130, 130, 255), ol=None)
        t.chord(cx - 3.4, cy + 1.2, cx + 3.4, cy + 7.6, 0, 180, (150, 40, 40, 255), ol=dark, w=0.8)
        t.chord(cx - 2.0, cy + 4.6, cx + 2.0, cy + 7.2, 180, 360, (230, 100, 100, 255), ol=None)
    elif expr == 'angry':
        for sx in (-1, 1):
            t.ellipse(cx + sx * ex - 1.2, ey - 1.0, cx + sx * ex + 1.2, ey + 1.9, (*eyecol, 255), ol=None)
            t.line([(cx + sx * (ex + 2.4), ey - 3.2), (cx + sx * (ex - 1.6), ey - 1.4)], 1.1, dark)
        t.arc(cx - 3, cy + 4.4, cx + 3, cy + 8.6, 200, 340, 1.1, dark)
    else:
        for sx in (-1, 1):
            t.ellipse(cx + sx * ex - 1.25, ey - 1.7, cx + sx * ex + 1.25, ey + 1.7, (*eyecol, 255), ol=None)
            t.circle(cx + sx * ex - 0.4, ey - 0.8, 0.45, (255, 255, 255, 255), ol=None)
            if lashes:
                t.line([(cx + sx * (ex + 1.0), ey - 1.4), (cx + sx * (ex + 2.0), ey - 2.2)], 0.6, dark)
        t.arc(cx - 2.6, cy + 1.8, cx + 2.6, cy + 5.8, 25, 155, 1.0, dark)
    if glasses:
        for sx in (-1, 1):
            t.ellipse(cx + sx * ex - 2.6, ey - 2.4, cx + sx * ex + 2.6, ey + 2.4, None, ol=(60, 40, 30, 255), w=0.7)
        t.line([(cx - 0.9, ey - 0.6), (cx + 0.9, ey - 0.6)], 0.6, (60, 40, 30, 255))


def darker(c, k=0.75):
    return tuple(int(v * k) for v in c[:3]) + (255,)


# ----------------------------------------------------------------- guests
GUESTS = ['oom', 'tannie', 'boy', 'girl', 'fan1', 'fan2']


def guest(kind, expr='neutral', walk=False, w=36, h=62):
    t = Toon(w, h)
    cx = 18
    adult = kind in ('oom', 'tannie', 'fan1', 'fan2')
    skin = {'oom': (240, 196, 166), 'tannie': (204, 152, 112), 'boy': (122, 82, 56),
            'girl': (236, 192, 160), 'fan1': (98, 64, 46), 'fan2': (156, 104, 72)}[kind]
    if expr == 'angry':
        skin = tuple(int(skin[i] * 0.8 + (226, 92, 80)[i] * 0.2) for i in range(3))
    SK = skin + (255,)
    if adult:
        hy, hr = 12.5, 9.2
        top, hip, knee, foot = 22, 41, 50, 58
    else:
        hy, hr = 25.5, 8.6
        top, hip, knee, foot = 34, 47, 52, 58.5
    lw = 3.6 if adult else 3.2
    ll = (-1.2, 1.2) if walk else (0, 0)
    lift = (-2.0, 0) if walk else (0, 0)

    # ---- back hair (long)
    if kind == 'fan2':
        for sx in (-1, 1):
            t.limb([(cx + sx * 7.5, hy - 2), (cx + sx * 9.6, hy + 8), (cx + sx * 9.2, hy + 15)], 3.4, (34, 26, 24, 255))
    if kind == 'girl':
        for sx in (-1, 1):
            t.circle(cx + sx * 9.6, hy + 1, 4.1, (112, 70, 40, 255))
            t.limb([(cx + sx * 10.5, hy + 4), (cx + sx * 11.2, hy + 10)], 2.4, (112, 70, 40, 255))

    # ---- legs + shoes
    shoe = {'oom': (120, 76, 40), 'tannie': (150, 50, 60), 'boy': (245, 245, 245), 'girl': (200, 60, 90),
            'fan1': (245, 245, 245), 'fan2': (245, 245, 245)}[kind]
    legc = SK
    if kind == 'fan1':
        legc = (58, 88, 150, 255)   # jeans
    for i, sx in enumerate((-1, 1)):
        x = cx + sx * 3.4 + ll[i]
        y1 = foot + lift[i]
        t.limb([(x, hip), (x, y1 - 1.5)], lw, legc)
        if kind == 'oom':   # long white socks
            t.limb([(x, knee + 1.5), (x, y1 - 1.5)], lw + 0.2, (250, 250, 246, 255))
        t.ellipse(x - 2.8 + sx * 0.8, y1 - 2.8, x + 2.8 + sx * 0.8, y1 + 1.6, shoe + (255,))
        if shoe[0] > 240:
            t.line([(x - 2 + sx * 0.8, y1 - 0.2), (x + 2 + sx * 0.8, y1 - 0.2)], 0.7, (220, 60, 50, 255))

    # ---- lower clothes
    if kind == 'oom':
        t.rrect(cx - 8.5, hip - 6, cx + 8.5, knee, 2, (196, 170, 112, 255))
        t.line([(cx, hip - 2), (cx, knee - 0.5)], 0.6, (140, 118, 70, 255))
    elif kind == 'boy':
        t.rrect(cx - 7, hip - 4, cx + 7, hip + 4.5, 1.5, (52, 92, 190, 255))
    elif kind == 'fan1':
        t.rrect(cx - 7.5, hip - 4, cx + 7.5, hip + 3, 1.5, (58, 88, 150, 255))
    elif kind == 'fan2':
        t.rrect(cx - 7.5, hip - 4, cx + 7.5, hip + 5, 1.5, (0, 112, 68, 255))

    # ---- arms (behind torso for some)
    arm_c = SK
    sleeve = None
    if kind in ('fan1', 'fan2'):
        sleeve = (0, 122, 74, 255) if kind == 'fan1' else (255, 186, 32, 255)
    if kind == 'boy':
        sleeve = (250, 200, 40, 255)
    sh_y = top + 2.5
    aw = 3.2 if adult else 2.8
    armw = 7.5 if kind != 'oom' else 10
    if expr == 'happy':
        arms = [[(cx - armw, sh_y), (cx - armw - 4, sh_y - 5), (cx - armw - 3, sh_y - 11)],
                [(cx + armw, sh_y), (cx + armw + 4, sh_y - 5), (cx + armw + 3, sh_y - 11)]]
    elif expr == 'angry':
        arms = [[(cx - armw, sh_y), (cx - armw - 3, sh_y + 6), (cx - armw + 2, sh_y + 10)],
                [(cx + armw, sh_y), (cx + armw + 3, sh_y + 6), (cx + armw - 2, sh_y + 10)]]
    else:
        arms = [[(cx - armw, sh_y), (cx - armw - 2, sh_y + 8), (cx - armw - 1.5, sh_y + 14)],
                [(cx + armw, sh_y), (cx + armw + 2, sh_y + 8), (cx + armw + 1.5, sh_y + 14)]]
    for a in arms:
        t.limb(a, aw, arm_c)
        if sleeve:
            t.limb(a[:2] if kind != 'boy' else [a[0], ((a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2)], aw + 0.6, sleeve)
        t.circle(a[-1][0], a[-1][1], aw * 0.62, SK)

    # ---- torso
    if kind == 'oom':
        t.ellipse(cx - 10.5, top - 1, cx + 10.5, hip + 1, (248, 248, 244, 255))   # vest over belly
        t.arc(cx - 6, top - 3, cx + 6, top + 4, 20, 160, 1.0, OL)
        t.chord(cx - 4, top - 2.5, cx + 4, top + 3, 0, 180, SK, ol=None)
        t.circle(cx, hip - 7, 0.7, (200, 160, 130, 255), ol=None)   # belly button hint
    elif kind == 'tannie':
        dress = (226, 104, 136, 255)
        t.poly([(cx - 7, top - 1), (cx + 7, top - 1), (cx + 11, knee + 1), (cx - 11, knee + 1)], dress)
        g = np.random.default_rng(3)
        for _ in range(16):
            x = cx + g.uniform(-8, 8)
            y = g.uniform(top + 2, knee - 1)
            c = [(255, 240, 120, 255), (255, 255, 255, 255), (120, 200, 120, 255)][g.integers(3)]
            t.circle(x, y, 0.9, c, ol=None)
        t.chord(cx - 4, top - 3, cx + 4, top + 3, 0, 180, SK, ol=None)
        t.line([(cx - 9, hip - 3), (cx + 9, hip - 3)], 1.0, (250, 230, 120, 255))   # belt
    elif kind == 'girl':
        dress = (252, 206, 60, 255)
        t.poly([(cx - 6, top - 1), (cx + 6, top - 1), (cx + 10, knee + 1), (cx - 10, knee + 1)], dress)
        t.line([(cx - 7, top + 5), (cx + 7, top + 5)], 1.0, (0, 140, 80, 255))
        for k in range(4):
            t.circle(cx - 6 + k * 4, knee - 1.5, 0.8, (255, 255, 255, 255), ol=None)
    elif kind == 'boy':
        t.rrect(cx - 7, top - 1, cx + 7, hip, 2.5, (250, 200, 40, 255))
        for k in range(3):
            y = top + 3 + k * 4
            t.line([(cx - 6.5, y), (cx + 6.5, y)], 1.3, (40, 96, 200, 255))
    else:
        jc = (0, 122, 74, 255) if kind == 'fan1' else (255, 186, 32, 255)
        tc = (255, 186, 32, 255) if kind == 'fan1' else (0, 122, 74, 255)
        t.rrect(cx - 8.5, top - 1, cx + 8.5, hip, 3, jc)
        t.poly([(cx - 3.5, top - 1), (cx + 3.5, top - 1), (cx, top + 4)], tc, ol=None)   # V collar
        t.line([(cx - 8, hip - 5), (cx + 8, hip - 5)], 1.0, tc)
        t.text(cx, top + 10, '10' if kind == 'fan1' else '7', 6.5, tc)

    # ---- neck + head
    t.rrect(cx - 2.5, hy + hr - 3, cx + 2.5, top + 1, 1, SK, ol=None)
    # ears
    t.circle(cx - hr + 0.4, hy + 1, 2.2, SK)
    t.circle(cx + hr - 0.4, hy + 1, 2.2, SK)
    t.circle(cx, hy, hr, SK)

    # ---- hair / hats (front)
    if kind == 'oom':
        for sx in (-1, 1):
            t.ellipse(cx + sx * 7.6 - 1.6, hy - 3.5, cx + sx * 7.6 + 1.6, hy + 1.5, (200, 196, 190, 255), ol=None)
        t.ellipse(cx - 13, hy - 6, cx + 13, hy - 2, (176, 150, 96, 255))   # bush hat brim
        t.rrect(cx - 7.5, hy - 13, cx + 7.5, hy - 3.5, 4, (196, 170, 112, 255))
        t.line([(cx - 7, hy - 5.5), (cx + 7, hy - 5.5)], 1.4, (110, 80, 50, 255))
    elif kind == 'tannie':
        t.circle(cx, hy - hr - 1.5, 4.8, (150, 92, 72, 255))   # bun
        t.chord(cx - hr - 0.8, hy - hr - 0.8, cx + hr + 0.8, hy + hr * 0.7, 180, 360, (150, 92, 72, 255))
        for k in range(5):
            t.circle(cx - 7 + k * 3.5, hy - 5.5 + (1 if k in (0, 4) else 0), 1.8, (166, 104, 82, 255), ol=None)
        t.circle(cx - hr + 0.2, hy + 3.5, 0.9, (255, 200, 40, 255), ol=None)
        t.circle(cx + hr - 0.2, hy + 3.5, 0.9, (255, 200, 40, 255), ol=None)
    elif kind == 'boy':
        t.chord(cx - hr - 0.5, hy - hr - 0.5, cx + hr + 0.5, hy + hr * 0.4, 180, 360, (210, 50, 40, 255))
        t.ellipse(cx - 2, hy - 4.5, cx + 13, hy - 1.5, (190, 40, 32, 255))   # brim to the side
        t.circle(cx, hy - hr, 1.2, (255, 255, 255, 255), ol=None)
    elif kind == 'girl':
        t.chord(cx - hr - 0.6, hy - hr - 0.6, cx + hr + 0.6, hy + hr * 0.5, 180, 360, (112, 70, 40, 255))
        t.arc(cx - hr, hy - hr, cx + hr, hy + hr, 200, 340, 1.4, (0, 150, 80, 255))
        t.poly([(cx - 3, hy - 5), (cx + 1, hy - 7.5), (cx + 4, hy - 5)], (112, 70, 40, 255), ol=None)
    elif kind == 'fan1':
        t.chord(cx - hr - 0.3, hy - hr - 0.5, cx + hr + 0.3, hy + hr * 0.3, 180, 360, (28, 22, 20, 255))
    elif kind == 'fan2':
        t.chord(cx - hr - 0.8, hy - hr - 0.8, cx + hr + 0.8, hy + hr * 0.45, 180, 360, (34, 26, 24, 255))
        for k in range(6):
            x = cx - 7.5 + k * 3
            t.line([(x, hy - 8), (x - 0.5, hy - 3)], 0.6, (70, 56, 50, 255))
        t.line([(cx - hr + 1, hy - 4), (cx + hr - 1, hy - 4)], 1.3, (255, 186, 32, 255))   # headband

    face(t, cx, hy + 1.5, expr, skin, glasses=(kind == 'tannie'), lashes=kind in ('tannie', 'girl', 'fan2'))
    if kind == 'oom':
        t.ellipse(cx - 4.2, hy + 3.3, cx + 4.2, hy + 5.6, (176, 170, 164, 255), ol=(110, 100, 96, 255), w=0.5)
    if kind == 'fan2':   # face paint stripe
        t.line([(cx + 5, hy + 4.5), (cx + 7, hy + 3.5)], 0.8, (0, 140, 80, 255))
        t.line([(cx + 5, hy + 5.5), (cx + 7, hy + 4.5)], 0.8, (255, 186, 32, 255))
    if kind == 'oom' and expr != 'happy':   # braai tongs in hand
        hx, hyy = arms[1][-1]
        t.line([(hx, hyy), (hx + 3, hyy - 9)], 0.9, (170, 172, 178, 255))
        t.line([(hx + 1, hyy), (hx + 5, hyy - 8)], 0.9, (140, 142, 150, 255))
    if kind == 'fan1' and expr == 'happy':   # little green & gold flag
        hx, hyy = arms[0][-1]
        t.line([(hx, hyy + 2), (hx, hyy - 10)], 0.7, (90, 60, 40, 255))
        t.poly([(hx, hyy - 10), (hx - 7, hyy - 8), (hx, hyy - 6)], (0, 122, 74, 255), w=0.5)
        t.line([(hx - 1, hyy - 8), (hx - 5, hyy - 8)], 0.8, (255, 186, 32, 255))
    a = t.arr()
    a = toon_finish(a, 0.22)
    return a


# ----------------------------------------------------------------- dog (side view, facing left)
DOG = (204, 148, 88, 255)
DOGD = (156, 100, 56, 255)
DOGW = (246, 232, 210, 255)


def dog(pose, w=48, h=34):
    t = Toon(w, h)
    if pose == 'lie':
        t.limb([(40, 25), (46, 21), (46, 16)], 2.6, DOG)   # tail
        t.ellipse(14, 17, 44, 31, DOG)
        t.ellipse(22, 17, 40, 23, DOGD, ol=None)
        t.ellipse(30, 22, 42, 31, DOG)     # hip
        t.limb([(18, 29), (5, 30)], 3.2, DOG)     # front paws
        t.limb([(20, 30), (7, 31.5)], 3.2, DOG)
        t.circle(5, 30.5, 2, DOGW)
        hx, hy = 10, 21
        t.ellipse(hx - 7, hy - 7, hx + 8, hy + 6, DOG)
        t.ellipse(hx - 11, hy - 1, hx - 1, hy + 6, DOG)    # snout
        t.ellipse(hx - 9.5, hy + 1, hx - 2.5, hy + 6.2, DOGW, ol=None)
        t.circle(hx - 10.5, hy + 1, 1.6, (40, 30, 28, 255), ol=None)
        t.circle(hx - 2.5, hy - 2, 1.6, (40, 30, 28, 255), ol=None)
        t.circle(hx - 3, hy - 2.6, 0.5, (255, 255, 255, 255), ol=None)
        t.poly([(hx + 2, hy - 6), (hx + 9, hy - 3), (hx + 7, hy + 5), (hx + 3, hy + 1)], DOGD)   # ear
    elif pose in ('sit1', 'sit2'):
        wag = -5 if pose == 'sit1' else 3
        t.limb([(36, 28), (43, 26 + wag), (46, 19 + wag)], 2.6, DOG)
        t.ellipse(24, 16, 42, 33, DOG)   # haunch
        t.ellipse(14, 9, 32, 32, DOG)    # chest/body upright
        t.ellipse(15, 14, 24, 30, DOGW, ol=None)
        t.limb([(18, 20), (17, 31)], 3.2, DOG)
        t.limb([(24, 21), (23, 31.5)], 3.2, DOG)
        t.ellipse(28, 28, 40, 33, DOG)
        hx, hy = 18, 9
        t.ellipse(hx - 7, hy - 7, hx + 8, hy + 6, DOG)
        t.ellipse(hx - 12, hy - 1, hx - 1, hy + 5.5, DOG)
        t.ellipse(hx - 10.5, hy + 1, hx - 3, hy + 5.8, DOGW, ol=None)
        t.circle(hx - 11.5, hy + 0.5, 1.6, (40, 30, 28, 255), ol=None)
        t.ellipse(hx - 8, hy + 4, hx - 5, hy + 9, (236, 100, 120, 255))     # tongue
        t.circle(hx - 2.5, hy - 2.5, 1.7, (40, 30, 28, 255), ol=None)
        t.circle(hx - 3.1, hy - 3.1, 0.6, (255, 255, 255, 255), ol=None)
        t.poly([(hx + 1, hy - 6), (hx + 8, hy - 4), (hx + 7, hy + 5), (hx + 2, hy + 1)], DOGD)
        t.line([(hx + 4, hy + 6), (hx - 4, hy + 7)], 1.2, (200, 40, 40, 255))   # red collar
    else:  # run1 / run2
        r = pose == 'run2'
        t.limb([(40, 15), (46, 11 + (3 if r else -2)), (47, 7 + (4 if r else -3))], 2.6, DOG)
        if r:
            legs = [[(16, 20), (8, 28)], [(20, 21), (13, 30)], [(34, 21), (42, 29)], [(37, 20), (46, 26)]]
        else:
            legs = [[(16, 20), (14, 31)], [(20, 21), (20, 31)], [(34, 21), (30, 31)], [(37, 20), (36, 31)]]
        for lg in legs:
            t.limb(lg, 3.0, DOG)
        t.ellipse(12, 10, 42, 25, DOG)
        t.ellipse(20, 10, 38, 15, DOGD, ol=None)
        hx, hy = 10, 11
        t.ellipse(hx - 7, hy - 7, hx + 8, hy + 6, DOG)
        t.ellipse(hx - 11, hy - 1, hx - 1, hy + 5.5, DOG)
        t.ellipse(hx - 9.5, hy + 1, hx - 2.5, hy + 5.8, DOGW, ol=None)
        t.circle(hx - 10.5, hy + 0.5, 1.6, (40, 30, 28, 255), ol=None)
        t.circle(hx - 2.5, hy - 2.5, 1.7, (40, 30, 28, 255), ol=None)
        t.circle(hx - 3.1, hy - 3.1, 0.6, (255, 255, 255, 255), ol=None)
        t.poly([(hx + 1, hy - 6), (hx + 9, hy - 6 + (2 if r else -2)), (hx + 7, hy + 2), (hx + 2, hy + 1)], DOGD)
        t.line([(hx + 4, hy + 6), (hx - 3, hy + 7)], 1.2, (200, 40, 40, 255))
    a = t.arr()
    return toon_finish(a, 0.2)


def dog_peek(with_wors=False, w=48, h=40):
    """Dog's head peeking up over the bottom edge of the touch screen (front view)."""
    t = Toon(w, h)
    cx, cy = 24, 18
    t.poly([(cx - 13, cy - 8), (cx - 20, cy + 4), (cx - 12, cy + 8)], DOGD)   # ears
    t.poly([(cx + 13, cy - 8), (cx + 20, cy + 4), (cx + 12, cy + 8)], DOGD)
    t.ellipse(cx - 18, cy + 12, cx + 18, cy + 30, DOG)    # chest
    t.ellipse(cx - 14, cy - 13, cx + 14, cy + 13, DOG)
    t.ellipse(cx - 8, cy - 2, cx + 8, cy + 12, DOGW)       # muzzle
    t.ellipse(cx - 3.5, cy - 1, cx + 3.5, cy + 3.5, (40, 30, 28, 255))   # nose
    t.circle(cx - 1.2, cy, 0.8, (120, 110, 110, 255), ol=None)
    for sx in (-1, 1):
        t.circle(cx + sx * 6, cy - 5, 2.6, (40, 30, 28, 255), ol=None)
        t.circle(cx + sx * 6 - 0.8, cy - 5.8, 0.9, (255, 255, 255, 255), ol=None)
        t.line([(cx + sx * 9, cy - 10), (cx + sx * 3.5, cy - 8.5)], 1.0, (120, 70, 40, 255))  # puppy brows
    if with_wors:
        pts = [(cx - 16, cy + 9), (cx - 6, cy + 8), (cx + 4, cy + 9), (cx + 14, cy + 7), (cx + 20, cy + 10)]
        t.limb(pts, 4.2, (172, 88, 44, 255))
        t.line([(p[0], p[1] - 1) for p in pts[1:4]], 0.8, (220, 150, 100, 255))
    else:
        t.ellipse(cx - 3, cy + 6, cx + 3, cy + 13, (236, 100, 120, 255))   # tongue
        t.arc(cx - 6, cy + 2, cx, cy + 8, 20, 160, 0.9, (60, 40, 30, 255))
        t.arc(cx, cy + 2, cx + 6, cy + 8, 20, 160, 0.9, (60, 40, 30, 255))
    for sx in (-1, 1):   # paws on the edge
        t.ellipse(cx + sx * 12 - 6, h - 9, cx + sx * 12 + 6, h + 2, DOG)
        for k in (-2.5, 0, 2.5):
            t.line([(cx + sx * 12 + k, h - 7), (cx + sx * 12 + k, h - 4)], 0.6, (110, 70, 40, 255))
    t.line([(cx - 11, cy + 13), (cx + 11, cy + 13)], 1.6, (200, 40, 40, 255))   # collar
    t.circle(cx, cy + 15, 1.6, (255, 200, 40, 255))
    return toon_finish(t.arr(), 0.18)
