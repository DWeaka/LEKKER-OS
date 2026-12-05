"""Lekker Kart props: item box, thrown items, effects, crossing animals, roadside scenery, HUD item icons."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'tools'))
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

import lkassets as A  # noqa: E402
from r3d import Mesh, render, OUTLINE  # noqa: E402
from sheet8 import save_sheet, DATA, PREV  # noqa: E402

S = 4
OL = OUTLINE + (255,)
rnd = random.Random(7)


def big(w, h):
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def down(im, outline=True):
    w, h = im.size
    sm = im.resize((w // S, h // S), Image.LANCZOS)
    px = sm.load()
    W, H = sm.size
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 110 else 0)
    if outline:
        src = sm.copy().load()
        for y in range(H):
            for x in range(W):
                if src[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < W and 0 <= yy < H and src[xx, yy][3]:
                        px[x, y] = OL
                        break
    return sm


def E(d, cx, cy, rx, ry, fill):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill)


def R(d, x0, y0, x1, y1, fill, r=0):
    if r:
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=fill)
    else:
        d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill)


def P(d, pts, fill):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill)


def L(d, pts, fill, w):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(w * S), joint='curve')


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + ((c[3],) if len(c) > 3 else ())


def blobs(d, cx, cy, rx, ry, base, n=14, size=(0.35, 0.55), seed=1):
    """leafy canopy made of overlapping circles with light from the top-left."""
    r = random.Random(seed)
    for k in range(n):
        a = r.uniform(0, 2 * math.pi)
        dist = r.uniform(0, 0.75)
        x = cx + math.cos(a) * rx * dist
        y = cy + math.sin(a) * ry * dist
        s = r.uniform(*size) * min(rx, ry)
        lk = 0.8 + 0.35 * (1 - (y - (cy - ry)) / (2 * ry))
        E(d, x, y, s * 1.1, s, shade(base, lk))
    for k in range(n // 2):
        a = r.uniform(math.pi, 2 * math.pi)
        x = cx + math.cos(a) * rx * 0.45 - rx * 0.15
        y = cy + math.sin(a) * ry * 0.5
        s = r.uniform(0.18, 0.3) * min(rx, ry)
        E(d, x, y, s, s * 0.8, shade(base, 1.25))


# ================================================================== scenery (2D billboards)
def sc_jacaranda():
    im, d = big(92, 110)
    L(d, [(46, 110), (46, 70), (40, 56)], (92, 66, 50), 6)
    L(d, [(46, 74), (58, 58)], (92, 66, 50), 4)
    blobs(d, 46, 44, 42, 34, (150, 100, 200), n=26, seed=3)
    for k in range(40):
        E(d, rnd.uniform(10, 82), rnd.uniform(14, 74), 1.6, 1.6, (205, 170, 240))
    return down(im)


def sc_palm():
    im, d = big(76, 132)
    pts = [(38 + math.sin(t / 22) * 6, 132 - t) for t in range(0, 96, 4)]
    for k in range(len(pts) - 1):
        L(d, [pts[k], pts[k + 1]], (150, 112, 70) if k % 2 else (128, 94, 58), 6 - k * 0.12)
    tx, ty = pts[-1]
    for a in range(0, 360, 40):
        ang = math.radians(a)
        ex, ey = tx + math.cos(ang) * 34, ty + math.sin(ang) * 16 + 10
        mx, my = tx + math.cos(ang) * 18, ty + math.sin(ang) * 8 - 8
        L(d, [(tx, ty), (mx, my), (ex, ey)], (40, 140, 60), 5)
        L(d, [(tx, ty), (mx, my - 1), (ex, ey - 1)], (80, 180, 80), 2)
    E(d, tx, ty + 2, 5, 4, (110, 80, 40))
    return down(im)


def sc_acacia():
    im, d = big(112, 84)
    L(d, [(56, 84), (56, 50), (36, 30)], (98, 76, 54), 5)
    L(d, [(56, 56), (78, 32)], (98, 76, 54), 4)
    L(d, [(56, 62), (52, 34)], (98, 76, 54), 3)
    for k in range(18):
        x = rnd.uniform(14, 98)
        E(d, x, rnd.uniform(22, 30), rnd.uniform(8, 14), rnd.uniform(5, 7), shade((110, 130, 50), rnd.uniform(0.85, 1.15)))
    E(d, 56, 22, 44, 7, (124, 146, 58))
    return down(im)


def sc_building():
    im, d = big(96, 140)
    R(d, 6, 10, 90, 140, (176, 172, 166))
    R(d, 6, 10, 20, 140, (150, 146, 140))
    for row in range(12):
        for col in range(5):
            x = 24 + col * 13
            y = 16 + row * 10
            lit = rnd.random() < 0.25
            R(d, x, y, x + 9, y + 6, (250, 220, 140) if lit else (70, 96, 126))
    R(d, 2, 4, 94, 12, (120, 116, 110))
    R(d, 36, 120, 60, 140, (60, 60, 64))
    return down(im)


def sc_building2():
    im, d = big(92, 96)
    R(d, 4, 24, 88, 96, (226, 196, 150))
    R(d, 4, 16, 88, 30, (214, 60, 50))
    for x in range(4, 88, 12):
        P(d, [(x, 30), (x + 12, 30), (x + 6, 38)], (240, 240, 236) if (x // 12) % 2 else (214, 60, 50))
    R(d, 12, 48, 40, 78, (70, 96, 126))
    R(d, 52, 48, 80, 96, (90, 64, 44))
    R(d, 4, 4, 88, 16, (40, 120, 70))
    fnt = A.font('Bold', 9 * S)
    d.text((46 * S, 10 * S), 'SHOP', font=fnt, fill=(255, 220, 80), anchor='mm')
    return down(im)


def sc_lamp():
    im, d = big(26, 92)
    L(d, [(10, 92), (10, 10), (20, 6)], (80, 84, 90), 3)
    R(d, 14, 3, 25, 9, (60, 60, 66), 2)
    E(d, 20, 9, 4, 2, (255, 240, 170))
    R(d, 6, 86, 14, 92, (60, 60, 66))
    return down(im)


def sc_windmill():
    im, d = big(76, 132)
    for s in (-1, 1):
        L(d, [(38 + s * 14, 132), (38 + s * 3, 40)], (120, 120, 126), 2.5)
    for y in range(60, 132, 16):
        w = 3 + (y - 40) * 11 / 92
        L(d, [(38 - w, y), (38 + w, y + 14)], (120, 120, 126), 1.4)
        L(d, [(38 + w, y), (38 - w, y + 14)], (120, 120, 126), 1.4)
    cx, cy = 38, 36
    for a in range(0, 360, 20):
        ang = math.radians(a)
        L(d, [(cx, cy), (cx + math.cos(ang) * 26, cy + math.sin(ang) * 26)], (200, 200, 206), 3)
    E(d, cx, cy, 26, 26, (0, 0, 0, 0))
    for a in range(0, 360, 20):
        ang = math.radians(a)
        P(d, [(cx + math.cos(ang) * 10, cy + math.sin(ang) * 10), (cx + math.cos(ang) * 27, cy + math.sin(ang) * 27),
              (cx + math.cos(ang + 0.2) * 27, cy + math.sin(ang + 0.2) * 27)], (214, 214, 220))
    E(d, cx, cy, 5, 5, (90, 90, 96))
    P(d, [(cx + 4, cy - 2), (cx + 30, cy - 8), (cx + 30, cy + 4)], (200, 60, 50))
    return down(im)


def sc_rock():
    im, d = big(52, 36)
    P(d, [(4, 36), (8, 16), (20, 6), (36, 8), (48, 20), (50, 36)], (140, 132, 122))
    P(d, [(8, 16), (20, 6), (30, 8), (24, 20), (12, 24)], (176, 168, 156))
    P(d, [(30, 22), (48, 20), (50, 36), (34, 36)], (112, 104, 96))
    return down(im)


def sc_spaza():
    im, d = big(76, 60)
    R(d, 4, 18, 72, 60, (60, 170, 210))
    P(d, [(0, 20), (38, 6), (76, 20)], (170, 176, 180))
    R(d, 6, 22, 70, 32, (250, 210, 40))
    fnt = A.font('ExtraBold', 9 * S)
    d.text((38 * S, 27 * S), 'SPAZA', font=fnt, fill=(200, 40, 40), anchor='mm')
    R(d, 12, 38, 34, 54, (40, 60, 80))
    R(d, 44, 38, 62, 60, (150, 90, 50))
    R(d, 14, 40, 32, 46, (230, 90, 60))
    return down(im)


def sc_house():
    im, d = big(80, 62)
    walls = rnd.choice([(240, 140, 120), (130, 200, 150), (240, 220, 120), (150, 180, 230)])
    R(d, 6, 22, 74, 62, walls)
    P(d, [(2, 24), (40, 8), (78, 24)], (150, 156, 162))
    for x in range(6, 78, 6):
        L(d, [(x - 2, 23), (40 + (x - 40) * 0.1, 10)], (120, 126, 132), 0.7)
    R(d, 14, 34, 30, 46, (70, 96, 126))
    R(d, 46, 36, 60, 62, (110, 70, 44))
    R(d, 50, 30, 74, 34, (220, 220, 220))
    return down(im)


def sc_billboard():
    im, d = big(100, 82)
    for x in (22, 78):
        R(d, x - 2, 40, x + 2, 82, (90, 90, 96))
    R(d, 2, 4, 98, 46, (0, 110, 70))
    R(d, 5, 7, 95, 43, (255, 190, 36))
    R(d, 8, 10, 92, 40, (0, 110, 70))
    fnt = A.font('Black', 13 * S)
    d.text((50 * S, 19 * S), 'LEKKER', font=fnt, fill=(255, 210, 60), anchor='mm')
    fnt = A.font('ExtraBold', 9 * S)
    d.text((50 * S, 33 * S), 'KART', font=fnt, fill=(255, 255, 255), anchor='mm')
    return down(im)


def sc_cone():
    im, d = big(16, 20)
    P(d, [(4, 18), (8, 2), (12, 18)], (250, 110, 30))
    R(d, 5.5, 8, 10.5, 11, (250, 250, 250))
    R(d, 1, 17, 15, 20, (240, 100, 30))
    return down(im)


def sc_aloe():
    im, d = big(42, 52)
    for a in range(-70, 75, 18):
        ang = math.radians(a - 90)
        ex, ey = 21 + math.cos(ang) * 18, 44 + math.sin(ang) * 22
        P(d, [(19, 46), (ex, ey), (23, 46)], shade((84, 150, 110), 0.9 + (a % 36) / 100))
    for k in (-1, 1):
        L(d, [(21 + k * 3, 30), (21 + k * 6, 8)], (90, 120, 70), 1.5)
        E(d, 21 + k * 6, 8, 2.5, 6, (240, 90, 40))
    return down(im)


def sc_protea():
    im, d = big(42, 38)
    blobs(d, 21, 26, 18, 11, (70, 110, 60), n=12, seed=11)
    for (x, y) in ((12, 18), (28, 14), (21, 24)):
        E(d, x, y, 6, 6, (240, 140, 170))
        E(d, x, y + 1, 3.5, 3.5, (250, 220, 230))
    return down(im)


def sc_pine():
    im, d = big(62, 112)
    R(d, 28, 90, 34, 112, (100, 72, 50))
    for k, (y, w) in enumerate(((10, 10), (28, 18), (46, 24), (64, 28), (82, 30))):
        P(d, [(31 - w, y + 22), (31, y - 8), (31 + w, y + 22)], shade((40, 100, 60), 0.9 + k * 0.05))
        P(d, [(31 - w * 0.4, y + 10), (31, y - 6), (31 - w * 0.1, y + 14)], (70, 140, 84))
    return down(im)


def sc_hut():
    im, d = big(72, 62)
    R(d, 10, 30, 62, 62, (230, 214, 186))
    R(d, 10, 50, 62, 62, (170, 110, 80))
    P(d, [(2, 34), (36, 2), (70, 34)], (196, 160, 90))
    for x in range(4, 70, 5):
        L(d, [(x, 33), (36, 4)], (170, 136, 70), 0.6)
    R(d, 30, 40, 42, 62, (90, 60, 40))
    return down(im)


def sc_tyre():
    im, d = big(28, 28)
    for k, y in enumerate((22, 15, 8)):
        E(d, 14, y, 12, 5, (40, 40, 44))
        E(d, 14, y - 1, 7, 2.4, (16, 16, 18))
        if k == 1:
            E(d, 14, y, 12, 5, (230, 230, 230))
            E(d, 14, y - 1, 7, 2.4, (16, 16, 18))
    return down(im)


def sc_flag():
    im, d = big(54, 104)
    R(d, 4, 4, 7, 104, (190, 190, 196))
    x0, y0, w, h = 7, 6, 44, 30
    R(d, x0, y0, x0 + w, y0 + h / 2, (224, 60, 49))
    R(d, x0, y0 + h / 2, x0 + w, y0 + h, (0, 20, 137))
    P(d, [(x0, y0), (x0 + 18, y0 + h / 2), (x0, y0 + h)], (0, 0, 0))
    W = (250, 250, 247)
    P(d, [(x0, y0 - 0.1), (x0 + 6, y0), (x0 + 22, y0 + h * 0.36), (x0 + w, y0 + h * 0.36), (x0 + w, y0 + h * 0.64),
          (x0 + 22, y0 + h * 0.64), (x0 + 6, y0 + h), (x0, y0 + h)], W)
    P(d, [(x0, y0 + 3), (x0 + 20, y0 + h * 0.42), (x0 + w, y0 + h * 0.42), (x0 + w, y0 + h * 0.58),
          (x0 + 20, y0 + h * 0.58), (x0, y0 + h - 3)], (0, 119, 73))
    P(d, [(x0, y0 + 6), (x0 + 15, y0 + h / 2), (x0, y0 + h - 6)], (255, 184, 28))
    P(d, [(x0, y0 + 8), (x0 + 12, y0 + h / 2), (x0, y0 + h - 8)], (0, 0, 0))
    return down(im)


def sc_bush():
    im, d = big(48, 34)
    blobs(d, 24, 22, 21, 12, (96, 128, 60), n=14, seed=21)
    return down(im)


def sc_baobab():
    im, d = big(112, 120)
    P(d, [(36, 120), (42, 60), (40, 40), (72, 40), (70, 60), (78, 120)], (150, 120, 100))
    P(d, [(36, 120), (42, 60), (40, 40), (52, 40), (50, 120)], (170, 140, 116))
    for (x1, y1) in ((18, 18), (36, 12), (56, 8), (76, 12), (94, 20)):
        L(d, [(56, 44), (x1, y1)], (150, 120, 100), 5)
        blobs(d, x1, y1, 12, 8, (110, 140, 60), n=6, seed=int(x1))
    return down(im)


SCENERY = [sc_jacaranda, sc_palm, sc_acacia, sc_building, sc_building2, sc_lamp, sc_windmill, sc_rock, sc_spaza,
           sc_house, sc_billboard, sc_cone, sc_aloe, sc_protea, sc_pine, sc_hut, sc_tyre, sc_flag, sc_bush, sc_baobab]


def canvas_bottom(frames, cw, ch):
    out = []
    for f in frames:
        c = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        c.paste(f, ((cw - f.width) // 2, ch - f.height), f)
        out.append(c)
    return out


# ================================================================== 3D props
def itembox_frames():
    frames = []
    for k in range(8):
        m = Mesh()
        gold = (255, 196, 40)
        m.box((0, 0, 8), (15, 15, 15), gold, part=1)
        m.box((0, 0, 8), (15.6, 4, 15.6), (0, 140, 80), part=2)
        m.box((0, 0, 8), (4, 15.6, 15.6), (0, 140, 80), part=2)
        m.sphere((-2.6, 0, 17), 2.8, (0, 160, 90), part=3, scale=(1, 0.6, 0.8))
        m.sphere((2.6, 0, 17), 2.8, (0, 160, 90), part=3, scale=(1, 0.6, 0.8))
        frames.append(render(m, k * 90 / 8 + 20, pitch_deg=24, size=(32, 34), anchor=(16, 28)))
    # a bold "?" on each frame
    out = []
    fnt = A.font('Black', 12)
    for f in frames:
        d = ImageDraw.Draw(f)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            d.text((16 + dx, 18 + dy), '?', font=fnt, fill=(120, 60, 0, 255), anchor='mm')
        d.text((16, 18), '?', font=fnt, fill=(255, 255, 255, 255), anchor='mm')
        out.append(f)
    return out


def mielie_mesh(roll):
    m = Mesh()
    m.sphere((0, 0, 0), 7, (250, 210, 50), part=1, scale=(0.55, 1.0, 0.55))
    for s in (-1, 1):
        m.box((s * 3, -3, 0), (2, 10, 5), (90, 170, 60), part=2, top=(0.3, 0.6))
    # tilt by rotating vertices around y axis (roll)
    c, sn = math.cos(roll), math.sin(roll)
    m.v = [(x * c - z * sn, y, x * sn + z * c + 6) for x, y, z in m.v]
    return m


def hadeda_mesh(flap):
    m = Mesh()
    body = (120, 110, 96)
    m.sphere((0, 0, 10), 5, body, part=1, scale=(0.8, 1.3, 0.8))
    m.sphere((0, 6.5, 13), 2.8, (100, 92, 80), part=2)
    m.cyl((0, 11, 12), 0.8, 9, (60, 50, 40), 'y', 6, part=3, r2=0.4)
    m.box((0, -7, 10), (3, 5, 1), body, part=1)
    for s in (-1, 1):
        a = math.radians(flap * s)
        cx = s * 7 * math.cos(math.radians(flap))
        m.box((cx, 0, 11 + 7 * math.sin(math.radians(flap))), (12, 7, 1), (96, 120, 100), part=4)
        _ = a
    return m


def animal_meshes():
    # elephant
    e = Mesh()
    g = (150, 146, 142)
    e.shadow(26, 40)
    e.sphere((0, 0, 20), 12, g, part=1, scale=(0.85, 1.3, 0.85))
    for sx in (-1, 1):
        for sy in (-1, 1):
            e.cyl((sx * 6, sy * 9, 7), 3.5, 14, shade(g, 0.9), 'z', 10, part=2)
    e.sphere((0, 16, 24), 7.5, g, part=3)
    for s in (-1, 1):
        e.box((s * 7, 13, 24), (2, 9, 11), shade(g, 1.05), part=4)
        e.cyl((s * 3, 22, 18), 0.9, 6, (250, 246, 230), 'y', 6, part=5)
    e.cyl((0, 22, 14), 2.0, 14, g, 'z', 10, part=6, r2=1.3)
    for s in (-1, 1):
        e.sphere((s * 3.2, 22, 26), 0.9, (20, 20, 20), part=7, n=4, m=6)
    # sheep (Dorper: white body, black head)
    sp = Mesh()
    sp.shadow(16, 24)
    sp.sphere((0, 0, 10), 7, (244, 242, 236), part=1, scale=(0.85, 1.2, 0.8))
    for sx in (-1, 1):
        for sy in (-1, 1):
            sp.cyl((sx * 3, sy * 5, 3), 1.2, 6, (30, 30, 30), 'z', 6, part=2)
    sp.sphere((0, 9, 12), 3.6, (30, 30, 34), part=3, scale=(0.9, 1.2, 1))
    for s in (-1, 1):
        sp.box((s * 3.6, 8, 13), (3, 1.5, 1.5), (30, 30, 34), part=3)
    # Nguni cow (patches)
    cw = Mesh()
    cw.shadow(20, 36)
    cw.box((0, 0, 13), (12, 24, 11), (200, 120, 70), part=1)
    cw.box((3, 4, 13.5), (6.4, 9, 9), (250, 246, 240), part=2)
    cw.box((-3, -6, 13.5), (6.4, 8, 9), (60, 40, 30), part=3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cw.cyl((sx * 4, sy * 9, 4), 1.6, 9, (90, 60, 40), 'z', 6, part=4)
    cw.box((0, 15, 16), (7, 7, 7), (200, 120, 70), part=5)
    cw.box((0, 19, 14.5), (5, 2, 4), (230, 180, 160), part=6)
    for s in (-1, 1):
        cw.cyl((s * 5, 14, 20), 0.8, 6, (250, 240, 210), 'x', 6, part=7)
    return e, sp, cw


def fx_frames():
    out = []
    # dust 0..2
    for k in range(3):
        im, d = big(20, 16)
        for j in range(3 + k):
            E(d, 6 + j * 3, 10 - j, 4 + k, 3 + k, (200, 190, 170, 255))
        out.append(down(im, outline=False))
    # blue sparks 3..4, orange 5..6
    for col in ((90, 200, 255), (255, 150, 30)):
        for k in range(2):
            im, d = big(24, 16)
            for j in range(7):
                a = math.radians(rnd.uniform(200, 340))
                L(d, [(12, 14), (12 + math.cos(a) * rnd.uniform(5, 11), 14 + math.sin(a) * rnd.uniform(5, 11))],
                  col + (255,), 1.6)
            E(d, 12, 13, 3, 2, (255, 255, 255, 255))
            out.append(down(im, outline=False))
    # boost flames 7..8
    for k in range(2):
        im, d = big(22, 22)
        P(d, [(6, 22), (11, 2 + k * 3), (16, 22)], (255, 120, 20, 255))
        P(d, [(8, 22), (11, 8 + k * 2), (14, 22)], (255, 230, 80, 255))
        out.append(down(im, outline=False))
    # dizzy stars 9..10
    for k in range(2):
        im, d = big(28, 12)
        for j in range(3):
            a = math.radians(j * 120 + k * 60)
            x, y = 14 + math.cos(a) * 10, 6 + math.sin(a) * 3
            pts = []
            for q in range(10):
                rr = 3.5 if q % 2 == 0 else 1.5
                aa = math.radians(q * 36 - 90)
                pts.append((x + math.cos(aa) * rr, y + math.sin(aa) * rr))
            P(d, pts, (255, 220, 60, 255))
        out.append(down(im))
    # vuvuzela blast ring 11
    im, d = big(48, 20)
    d.ellipse([2 * S, 2 * S, 46 * S, 18 * S], outline=(255, 220, 80, 255), width=3 * S)
    d.ellipse([7 * S, 5 * S, 41 * S, 15 * S], outline=(255, 255, 255, 255), width=2 * S)
    out.append(down(im, outline=False))
    return out


def pothole_dropped():
    im, d = big(28, 12)
    E(d, 14, 6, 13, 5.5, (96, 92, 88, 255))
    E(d, 14, 6.5, 10, 4, (40, 36, 34, 255))
    E(d, 15, 7, 6, 2.5, (16, 14, 14, 255))
    return down(im)


# ================================================================== HUD item icons (16-bit strip)
def icon(k):
    im, d = big(32, 32)
    if k == 0:   # empty
        return down(im, False)
    if k in (1, 2):   # biltong strips
        n = 1 if k == 1 else 3
        for j in range(n):
            ox = (j - (n - 1) / 2) * 7
            P(d, [(10 + ox, 28), (14 + ox, 4), (22 + ox, 6), (18 + ox, 30)], (130, 50, 40))
            P(d, [(12 + ox, 24), (15 + ox, 8), (19 + ox, 9), (16 + ox, 25)], (170, 80, 60))
            for y in range(9, 26, 5):
                E(d, 16 + ox, y, 0.9, 0.9, (240, 220, 200))
    elif k in (3, 4):   # mielie(s)
        n = 1 if k == 3 else 3
        for j in range(n):
            ox = (j - (n - 1) / 2) * 7
            E(d, 16 + ox, 14, 5, 11, (250, 206, 50))
            for y in range(6, 24, 3):
                L(d, [(12 + ox, y), (20 + ox, y)], (220, 170, 30), 0.6)
            P(d, [(11 + ox, 30), (10 + ox, 16), (15 + ox, 26)], (80, 170, 60))
            P(d, [(21 + ox, 30), (22 + ox, 16), (17 + ox, 26)], (60, 150, 50))
    elif k == 5:   # hadeda head
        E(d, 13, 18, 10, 8, (120, 110, 96))
        E(d, 11, 15, 2, 2, (250, 250, 250))
        E(d, 11, 15, 1, 1, (0, 0, 0))
        L(d, [(4, 18), (-2 + 6, 28), (10, 31)], (60, 50, 40), 2)
        P(d, [(18, 12), (30, 8), (26, 20)], (96, 130, 100))
    elif k == 6:   # pothole
        E(d, 16, 18, 14, 9, (110, 106, 100))
        E(d, 16, 19, 11, 6.5, (36, 32, 30))
        E(d, 17, 20, 6, 3, (12, 10, 10))
        L(d, [(4, 10), (10, 14)], (250, 200, 40), 2)
        L(d, [(28, 8), (24, 13)], (250, 200, 40), 2)
    elif k == 7:   # vuvuzela
        P(d, [(4, 26), (24, 6), (30, 12), (10, 30)], (255, 190, 36))
        P(d, [(22, 4), (31, 13), (28, 16), (19, 7)], (0, 140, 80))
        E(d, 6, 28, 3, 3, (0, 110, 60))
    elif k == 8:   # protea shield
        P(d, [(16, 2), (29, 7), (27, 22), (16, 30), (5, 22), (3, 7)], (255, 190, 36))
        for a in range(0, 360, 36):
            ang = math.radians(a)
            P(d, [(16, 16), (16 + math.cos(ang) * 10, 16 + math.sin(ang) * 10),
                  (16 + math.cos(ang + 0.3) * 8, 16 + math.sin(ang + 0.3) * 8)], (240, 120, 160))
        E(d, 16, 16, 4, 4, (250, 220, 230))
    elif k == 9:   # baboon face
        E(d, 16, 16, 13, 13, (130, 110, 90))
        E(d, 16, 20, 8, 7, (200, 150, 140))
        E(d, 11, 13, 2, 2, (20, 20, 20))
        E(d, 21, 13, 2, 2, (20, 20, 20))
        E(d, 14, 21, 1, 1, (60, 30, 30))
        E(d, 18, 21, 1, 1, (60, 30, 30))
    elif k == 10:   # load shedding: candle + bolt
        R(d, 9, 14, 17, 30, (250, 246, 236), 2)
        E(d, 13, 10, 2.5, 4, (255, 170, 30))
        P(d, [(24, 2), (18, 16), (23, 16), (19, 30), (30, 12), (25, 12), (29, 2)], (255, 220, 40))
    elif k == 11:   # cheetah head
        E(d, 16, 17, 13, 12, (240, 190, 90))
        for (x, y) in ((8, 12), (24, 12), (10, 22), (22, 22), (16, 8), (6, 18), (26, 18)):
            E(d, x, y, 1.4, 1.4, (40, 30, 20))
        E(d, 11, 15, 2, 2, (30, 30, 30))
        E(d, 21, 15, 2, 2, (30, 30, 30))
        L(d, [(11, 17), (12, 24)], (30, 30, 30), 1)
        L(d, [(21, 17), (20, 24)], (30, 30, 30), 1)
        E(d, 16, 23, 2.5, 1.5, (40, 30, 30))
        for s in (-1, 1):
            P(d, [(16 + s * 12, 4), (16 + s * 7, 8), (16 + s * 11, 10)], (240, 190, 90))
    return down(im)


def main():
    # scenery sheet
    sc = [f() for f in SCENERY]
    cw = max(f.width for f in sc)
    ch = max(f.height for f in sc)
    save_sheet(canvas_bottom(sc, cw, ch), 'scenery', anchor_y=0)
    prev = Image.new('RGBA', (sum(f.width + 4 for f in sc), ch), (110, 170, 230, 255))
    x = 0
    for f in sc:
        prev.alpha_composite(f, (x, ch - f.height))
        x += f.width + 4
    prev.save(os.path.join(PREV, 'scenery.png'))
    # item box
    ib = itembox_frames()
    save_sheet(ib, 'itembox', anchor_y=34 - 28)
    # thrown things: mielie 0..3, hadeda 4..7, pothole 8
    proj = [render(mielie_mesh(k * math.pi / 2), 0, size=(24, 24), anchor=(12, 18)) for k in range(4)]
    proj += [render(hadeda_mesh(f), 0, size=(28, 28), anchor=(14, 22)) for f in (40, 10, -25, 10)]
    proj.append(pothole_dropped())
    cwp = max(f.width for f in proj)
    chp = max(f.height for f in proj)
    save_sheet(canvas_bottom(proj, cwp, chp), 'proj', anchor_y=4)
    # fx
    fx = fx_frames()
    save_sheet(canvas_bottom(fx, max(f.width for f in fx), max(f.height for f in fx)), 'fx', anchor_y=0)
    # animals: elephant 0..7, sheep 8..15, cow 16..23 (8 directions)
    e, sp, cwm = animal_meshes()
    an = []
    for m in (e, sp, cwm):
        for k in range(8):
            an.append(render(m, k * 45, size=(60, 56), anchor=(30, 42)))
    save_sheet(an, 'hazard', anchor_y=56 - 42)
    # icons (16-bit strip for the HUD)
    ic = [icon(k) for k in range(12)]
    strip = Image.new('RGBA', (32 * 12, 32), (0, 0, 0, 0))
    for k, f in enumerate(ic):
        strip.alpha_composite(f, (k * 32, 0))
    A.save_img_bin(strip, os.path.join(DATA, 'icons.bin'))
    # preview sheet
    pv = Image.new('RGBA', (600, 200), (90, 150, 90, 255))
    for k, f in enumerate(ib):
        pv.alpha_composite(f, (k * 34, 0))
    for k, f in enumerate(proj):
        pv.alpha_composite(f, (k * 30, 40))
    for k, f in enumerate(fx):
        pv.alpha_composite(f, (k * 50, 72))
    for k, f in enumerate(an[::2]):
        pv.alpha_composite(f, (k * 50, 100))
    pv.alpha_composite(strip, (0, 160))
    pv.save(os.path.join(PREV, 'props.png'))


if __name__ == '__main__':
    main()
