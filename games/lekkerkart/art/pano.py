"""Lekker Kart horizon panoramas (1024 px = 360 degrees), one per track theme. Transparent sky."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw  # noqa: E402

from sheet8 import save_pano, PREV  # noqa: E402

W, H, S = 1024, 60, 2


def new():
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def finish(im):
    sm = im.resize((W, H), Image.LANCZOS)
    px = sm.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 120 else 0)
    return sm


def ridge(d, base, amp, col, seed, freq=(3, 7, 13), y0=None):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in freq]
    pts = []
    for x in range(0, W * S + 1, 4):
        t = x / (W * S) * 2 * math.pi
        y = base - sum(amp / (k + 1) * (0.5 + 0.5 * math.sin(f * t + ph[k])) for k, f in enumerate(freq))
        pts.append((x, y * S))
    pts += [(W * S, H * S), (0, H * S)]
    d.polygon(pts, fill=col)


def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=c)


def poly(d, pts, c):
    d.polygon([(x * S, y * S) for x, y in pts], fill=c)


def ell(d, cx, cy, rx, ry, c):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=c)


def trees(d, y, col, n, seed, h=(4, 8), wrap=True):
    r = random.Random(seed)
    for _ in range(n):
        x = r.uniform(0, W)
        s = r.uniform(*h)
        ell(d, x, y - s * 0.6, s, s * 0.7, col)


def wrapcopy(fn):
    """draw a feature at x and x-1024 so it wraps cleanly."""
    def g(d, x, *a, **k):
        fn(d, x, *a, **k)
        fn(d, x - W, *a, **k)
        fn(d, x + W, *a, **k)
    return g


@wrapcopy
def union_buildings(d, x, y):
    sand = (214, 186, 140)
    sh = (186, 156, 112)
    rect(d, x - 60, y - 14, x + 60, y, sand)
    for k in range(-56, 57, 6):
        rect(d, x + k, y - 12, x + k + 2, y - 2, sh)
    for s in (-1, 1):
        rect(d, x + s * 48 - 7, y - 30, x + s * 48 + 7, y - 12, sand)
        ell(d, x + s * 48, y - 30, 7, 6, (190, 150, 90))
        rect(d, x + s * 48 - 1, y - 40, x + s * 48 + 1, y - 34, (120, 100, 70))
    rect(d, x - 36, y - 20, x + 36, y - 14, sand)


@wrapcopy
def tv_tower(d, x, y):
    c = (150, 150, 156)
    rect(d, x - 3, y - 52, x + 3, y, c)
    rect(d, x - 7, y - 46, x + 7, y - 38, (130, 130, 136))
    rect(d, x - 1, y - 59, x + 1, y - 52, (110, 110, 116))


@wrapcopy
def mine_dump(d, x, y, w, h):
    poly(d, [(x - w, y), (x - w * 0.6, y - h), (x + w * 0.6, y - h), (x + w, y)], (226, 200, 120))
    poly(d, [(x - w * 0.6, y - h), (x - w * 0.2, y - h), (x - w * 0.5, y)], (240, 216, 140))


@wrapcopy
def stadium_arch(d, x, y):
    pts = []
    for k in range(0, 41):
        t = k / 40
        pts.append((x - 70 + 140 * t, y - 4 - 44 * math.sin(math.pi * t)))
    for k in range(len(pts) - 1):
        d.line([(pts[k][0] * S, pts[k][1] * S), (pts[k + 1][0] * S, pts[k + 1][1] * S)], fill=(250, 250, 250), width=3 * S)
    ell(d, x, y - 4, 60, 9, (230, 230, 236))
    ell(d, x, y - 6, 52, 6, (200, 200, 210))


@wrapcopy
def cooling_towers(d, x, y):
    for k, (ox, cols) in enumerate(((-16, [(230, 60, 60), (250, 200, 40), (40, 140, 220), (60, 180, 90)]),
                                     (16, [(250, 140, 30), (180, 60, 160), (60, 180, 200), (240, 220, 60)]))):
        cx = x + ox
        h = 44
        for i in range(h):
            t = i / h
            w = 12 - 5 * math.sin(math.pi * t * 0.9)
            c = cols[int(t * 4) % 4]
            rect(d, cx - w, y - i - 1, cx + w, y - i, c)


@wrapcopy
def table_mountain(d, x, y):
    poly(d, [(x - 170, y), (x - 120, y - 30), (x - 96, y - 48), (x + 70, y - 50), (x + 96, y - 34), (x + 150, y)],
         (96, 106, 120))
    poly(d, [(x - 96, y - 48), (x + 70, y - 50), (x + 72, y - 46), (x - 94, y - 44)], (120, 130, 146))
    poly(d, [(x + 96, y - 34), (x + 120, y - 44), (x + 140, y - 30), (x + 190, y)], (86, 96, 110))   # Devil's Peak side
    poly(d, [(x - 260, y), (x - 220, y - 30), (x - 206, y - 40), (x - 196, y - 32), (x - 150, y)], (90, 100, 112))  # Lion's Head
    for k in range(8):
        ell(d, x - 60 + k * 18, y - 49, 14, 3, (246, 246, 250))   # the tablecloth


@wrapcopy
def flat_acacia(d, x, y, s=1.0):
    rect(d, x - 0.6 * s, y - 10 * s, x + 0.6 * s, y, (70, 56, 40))
    ell(d, x, y - 11 * s, 9 * s, 2.4 * s, (86, 100, 50))


@wrapcopy
def giraffe(d, x, y):
    c = (200, 150, 70)
    rect(d, x - 5, y - 14, x + 5, y - 8, c)
    for k in (-4, -1, 2, 4):
        rect(d, x + k, y - 8, x + k + 1, y, c)
    poly(d, [(x + 3, y - 13), (x + 8, y - 28), (x + 10, y - 28), (x + 6, y - 12)], c)
    ell(d, x + 10, y - 28, 3, 1.6, c)


@wrapcopy
def koppie(d, x, y, w, h, col):
    poly(d, [(x - w, y), (x - w * 0.55, y - h), (x + w * 0.55, y - h), (x + w, y)], col)
    poly(d, [(x - w * 0.55, y - h), (x + w * 0.55, y - h), (x + w * 0.5, y - h + 3), (x - w * 0.5, y - h + 3)],
         tuple(min(255, int(c * 1.15)) for c in col[:3]))


@wrapcopy
def windpump(d, x, y):
    c = (70, 70, 76)
    d.line([(x - 4) * S, y * S, x * S, (y - 30) * S], fill=c, width=S)
    d.line([(x + 4) * S, y * S, x * S, (y - 30) * S], fill=c, width=S)
    for a in range(0, 360, 30):
        r = math.radians(a)
        d.line([x * S, (y - 31) * S, (x + math.cos(r) * 7) * S, (y - 31 + math.sin(r) * 7) * S], fill=c, width=S)


def make(theme):
    im, d = new()
    y = H
    if theme == 0:   # Pretoria
        ridge(d, 46, 14, (120, 150, 110), 1)
        union_buildings(d, 300, 46)
        ridge(d, 56, 6, (96, 140, 70), 2)
        trees(d, 58, (150, 110, 200), 90, 3, (4, 8))
        trees(d, 60, (80, 130, 60), 60, 4, (3, 6))
    elif theme == 1:   # Joburg
        ridge(d, 50, 8, (170, 160, 150), 5)
        mine_dump(d, 120, 58, 60, 18)
        mine_dump(d, 700, 58, 80, 14)
        r = random.Random(9)
        for k in range(60):
            x = r.uniform(240, 640)
            w = r.uniform(6, 16)
            h = r.uniform(14, 44)
            col = r.choice([(120, 126, 136), (140, 146, 156), (100, 106, 118), (160, 150, 140)])
            rect(d, x - w, 60 - h, x + w, 60, col)
            for yy in range(int(60 - h + 3), 58, 4):
                rect(d, x - w + 2, yy, x + w - 2, yy + 1, (190, 200, 210))
        tv_tower(d, 430, 60)
        tv_tower(d, 900, 60)
    elif theme == 2:   # Durban
        rect(d, 0, 50, W, 60, (60, 160, 220))
        r = random.Random(11)
        for k in range(40):
            x = r.uniform(380, 760)
            w = r.uniform(6, 12)
            h = r.uniform(12, 36)
            rect(d, x - w, 56 - h, x + w, 56, r.choice([(236, 236, 230), (220, 214, 200), (200, 210, 220)]))
        stadium_arch(d, 860, 56)
        trees(d, 58, (40, 140, 60), 40, 12, (3, 6))
    elif theme == 3:   # Soweto at night
        r = random.Random(13)
        for k in range(120):
            ell(d, r.uniform(0, W), r.uniform(2, 34), 0.5, 0.5, (250, 250, 220))
        ridge(d, 52, 6, (40, 36, 52), 14)
        cooling_towers(d, 520, 58)
        for k in range(160):
            x = r.uniform(0, W)
            w = r.uniform(4, 9)
            rect(d, x - w, 54, x + w, 60, (34, 30, 40))
            poly(d, [(x - w - 1, 54), (x, 50), (x + w + 1, 54)], (50, 46, 58))
            if r.random() < 0.4:
                rect(d, x - 1, 56, x + 1, 57.5, (255, 210, 120))
    elif theme == 4:   # Cape Town
        rect(d, 0, 52, W, 60, (60, 120, 170))
        table_mountain(d, 520, 58)
        ridge(d, 58, 6, (90, 110, 80), 15)
    elif theme == 5:   # Kruger
        ridge(d, 50, 10, (150, 140, 120), 16)
        ridge(d, 57, 3, (170, 150, 90), 17)
        r = random.Random(17)
        for k in range(30):
            flat_acacia(d, r.uniform(0, W), 58, r.uniform(0.7, 1.4))
        giraffe(d, 210, 58)
        giraffe(d, 236, 58)
        giraffe(d, 760, 58)
    elif theme == 6:   # Karoo
        ridge(d, 46, 14, (150, 150, 180), 18)
        koppie(d, 160, 58, 70, 22, (176, 120, 84))
        koppie(d, 480, 58, 40, 30, (160, 106, 74))
        koppie(d, 820, 58, 90, 18, (186, 132, 92))
        windpump(d, 300, 58)
        windpump(d, 650, 58)
    elif theme == 7:   # Drakensberg
        ridge(d, 30, 26, (110, 120, 136), 19, freq=(5, 11, 23))
        # the amphitheatre wall
        pts = [(380, 60), (390, 18), (420, 12), (520, 10), (600, 14), (640, 22), (660, 60)]
        poly(d, pts, (120, 112, 104))
        poly(d, [(400, 26), (620, 24), (640, 34), (380, 36)], (100, 94, 88))
        ridge(d, 52, 10, (80, 130, 70), 20)
        d.line([500 * S, 14 * S, 502 * S, 40 * S], fill=(220, 236, 250), width=S)
    return finish(im)


def main():
    sheet = Image.new('RGBA', (W, H * 8), (0, 0, 0, 255))
    skies = [(120, 190, 250), (170, 190, 210), (120, 200, 250), (20, 24, 60), (250, 190, 130), (180, 200, 220),
             (170, 210, 240), (150, 200, 240)]
    for t in range(8):
        im = make(t)
        save_pano(im, f'pano{t}')
        bg = Image.new('RGBA', (W, H), skies[t] + (255,))
        bg.alpha_composite(im)
        sheet.paste(bg, (0, t * H))
    sheet.save(os.path.join(PREV, 'panos.png'))


if __name__ == '__main__':
    main()
