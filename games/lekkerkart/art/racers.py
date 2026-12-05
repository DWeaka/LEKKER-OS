"""Lekker Kart racers: 8 original characters and their vehicles, built from simple 3D shapes.

Outputs (data/): racer<N>.bin  16 rotation frames (8-bit sheet), and the portraits / head icons via ui.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from r3d import Mesh, render  # noqa: E402
from sheet8 import save_sheet  # noqa: E402

DETAIL = 1.0   # tessellation (3D export uses lower values)
TYRE = (34, 34, 38)
GLASS = (96, 140, 176)
BLACK = (36, 36, 40)
CHROME = (196, 196, 204)
REDL = (230, 40, 40)
HEADL = (255, 248, 200)
GOLD = (255, 190, 36)
GREEN = (0, 140, 80)
WHITE = (242, 242, 238)


def lights(m, w, front, rear, z, col=WHITE):
    for s in (-1, 1):
        m.box((s * w, front + 0.4, z), (6, 1.2, 3), HEADL, part=7)
        m.box((s * w, rear - 0.4, z), (4, 1.2, 3), REDL, part=7)


def driver(m, h, x, y, zs, skin, shirt, hair=None, hat=None, beard=None, glasses=None, helmet=None, extra=None,
           arms_fwd=10, lean=0):
    """Seated driver: torso, arms, head. Head pieces also go to mesh h (for icons)."""
    m.box((x, y + lean * 0.3, zs + 6), (12, 8, 12), shirt, part=3, top=(0.82, 0.9), topoff=(0, lean))
    for s in (-1, 1):
        m.box((x + s * 6.2, y + 4 + lean, zs + 8), (3.5, arms_fwd, 3.5), shirt, part=4)
        m.sphere((x + s * 5, y + 4 + lean + arms_fwd / 2, zs + 7.5), 2.0, skin, part=4, n=6, m=8)
    hy = y + lean + 0.5
    k = 1.3                       # big cartoon heads
    hz = zs + 18 + 1.5

    def P(dx, dy, dz):
        return (x + dx * k, hy + dy * k, hz + dz * k)

    for mm in (m, h):
        mm.sphere(P(0, 0, 0), 6.5 * k, skin, part=5)
        for s in (-1, 1):
            mm.sphere(P(s * 2.4, 5.6, 1), 1.15 * k, (24, 20, 24), part=6, n=5, m=6)
        mm.sphere(P(0, 6.3, -1), 1.3 * k, tuple(int(c * 0.85) for c in skin), part=5, n=5, m=6)
        mm.box(P(0, 5.9, -3.2), (3.2 * k, 1.0, 0.9 * k), (150, 50, 50), part=6)
        if hair:
            mm.sphere(P(0, -1.1, 1.6), 6.7 * k, hair, part=8, scale=(1.0, 0.95, 0.85))
        if beard:
            mm.sphere(P(0, 3.2, -3.4), 5.0 * k, beard, part=8, scale=(1.05, 0.75, 0.8))
        if glasses:
            mm.box(P(0, 6.2, 1.2), (9.5 * k, 1.0, 2.2 * k), glasses, part=6)
        if helmet:
            mm.sphere(P(0, -1.4, 0.8), 7.4 * k, helmet, part=8, scale=(1.02, 1.0, 1.0))
            mm.box(P(0, 1.0, 7.4), (2.2 * k, 12 * k, 1.2 * k), (30, 30, 34), part=8)
        if hat:
            kind, col = hat
            if kind == 'bush':
                mm.cyl(P(0, 0, 5), 10 * k, 1.0 * k, col, 'z', 18, part=8)
                mm.cyl(P(0, 0, 8), 5.8 * k, 5.5 * k, col, 'z', 14, part=8, r2=4.8 * k)
                mm.cyl(P(0, 0, 6.2), 6.0 * k, 1.4 * k, (70, 50, 30), 'z', 14, part=8)
            elif kind == 'capback':
                mm.sphere(P(0, 0.4, 3.2), 6.7 * k, col, part=8, scale=(1, 1, 0.62))
                mm.box(P(0, -6.8, 3.6), (8 * k, 6 * k, 1.0 * k), col, part=8)
            elif kind == 'flat':
                mm.sphere(P(0, -0.4, 3.4), 6.9 * k, col, part=8, scale=(1, 1.05, 0.45))
                mm.box(P(0, 5.8, 3.2), (9 * k, 5 * k, 1.0 * k), col, part=8)
            elif kind == 'bucket':
                mm.sphere(P(0, -0.2, 3.6), 6.6 * k, col, part=8, scale=(1, 1, 0.7))
                mm.cyl(P(0, 0, 3.0), 9.0 * k, 1.4 * k, col, 'z', 18, part=8, r2=7.2 * k)
            elif kind == 'doek':
                mm.sphere(P(0, -0.8, 2.4), 7.3 * k, col[0], part=8, scale=(1.02, 1.0, 0.88))
                mm.sphere(P(0, -1.6, 8.6), 3.8 * k, col[1], part=8)
                mm.box(P(0, 2.5, 4.6), (13.6 * k, 2.4 * k, 1.6 * k), col[1], part=8)
            elif kind == 'bun':
                mm.sphere(P(0, -5.2, 5.6), 3.3 * k, col, part=8)
        if extra:
            extra(mm, P)


# ------------------------------------------------------------------ the eight racers
def jan():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(46, 64)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.wheel(sx * 15.5, sy * 17, 7.5, 6)
    m.box((0, 0, 5.5), (33, 55, 3), (70, 70, 76), part=1)
    m.box((0, 0, 10), (32, 54, 8), WHITE, part=1)
    for s in (-1, 1):
        m.box((s * 15, -13.5, 16.5), (2, 25, 6), WHITE, part=1)
    m.box((0, -26, 16.5), (32, 2, 6), WHITE, part=2)
    m.box((0, -26.8, 15), (10, 0.6, 3), (250, 214, 40), part=7)  # plate
    m.cyl((0, -13, 15.5), 5.5, 3, TYRE, 'z', 14, part=9, capcolor=(60, 60, 64))
    m.box((0, 18, 15.5), (30, 18, 3.5), WHITE, part=2, top=(0.95, 0.9))
    m.box((0, 9.5, 21), (29, 1.4, 10), GLASS, part=2, topoff=(0, -3))
    m.box((0, -2, 26), (30, 2, 2), BLACK, part=2)
    for s in (-1, 1):
        m.box((s * 14, -2, 20), (2, 2, 12), BLACK, part=2)
    m.box((0, 28, 10), (33, 2, 4), (70, 70, 76), part=1)
    lights(m, 11, 27.2, -26.2, 12)
    driver(m, h, 0, 0, 13, (232, 182, 150), (186, 164, 104), hair=(120, 76, 40), beard=(118, 74, 40),
           hat=('bush', (156, 126, 74)))
    return m, h


def steven():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(24, 58)
    m.wheel(0.01, 19, 9.5, 5)
    m.wheel(0.01, -19, 9.5, 5)
    red = (214, 40, 40)
    m.box((0, 2, 16), (8, 30, 7), red, part=1, top=(0.8, 0.9))
    m.box((0, 9, 21.5), (11, 12, 5), red, part=2, top=(0.85, 0.85))
    m.box((0, 9, 24.2), (4, 12.4, 0.6), GOLD, part=2)
    m.box((0, -7, 21), (9, 16, 3), BLACK, part=1)
    m.box((0, -19, 19.5), (7, 11, 2), red, part=2)
    m.box((0, -24.6, 18), (4, 0.6, 2.5), REDL, part=7)
    for s in (-1, 1):
        m.cyl((s * 5, -10, 11), 1.6, 20, CHROME, 'y', 10, part=2)
    m.box((0, 17, 18), (3, 3, 18), CHROME, part=2, topoff=(0, -4))
    m.box((0, 14, 29), (20, 2, 2), BLACK, part=2)
    m.cyl((0, 21.5, 25), 3.2, 2, HEADL, 'y', 12, part=7)
    driver(m, h, 0, -1, 19, (132, 86, 58), (44, 44, 50), helmet=(255, 192, 40), arms_fwd=12, lean=3)
    return m, h


def sipho():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(46, 66)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.wheel(sx * 16, sy * 20, 7, 6)
    m.box((0, 0, 13), (36, 58, 14), WHITE, part=1)
    m.box((0, -2, 27), (35, 52, 14), WHITE, part=1, top=(0.93, 0.95))
    m.box((0, -2, 27.8), (35.8, 46, 7), (64, 88, 114), part=2)
    m.box((0, -28.4, 27.8), (27, 0.8, 7), (64, 88, 114), part=2)
    m.box((0, 24.4, 27.6), (30, 0.8, 8), GLASS, part=2, topoff=(0, -2))
    m.box((0, 0, 17.5), (36.8, 58.8, 2.6), GREEN, part=3)
    m.box((0, 0, 14.6), (36.8, 58.8, 1.8), GOLD, part=3)
    m.box((0, 27.5, 12.5), (34, 5, 12), WHITE, part=1, top=(1, 0.6))
    m.box((0, -29.3, 11.5), (10, 0.6, 4), (250, 214, 40), part=7)
    lights(m, 12, 30, -29, 10)
    m.box((0, 4, 34.4), (15, 13, 1.2), (30, 30, 34), part=2)
    m.box((0, -14, 35.6), (22, 16, 1.5), BLACK, part=2)   # roof rack
    m.box((0, -14, 38), (14, 10, 4), (200, 60, 40), part=3)  # luggage
    driver(m, h, 0, 4, 23, (104, 66, 42), (40, 96, 210), hat=('capback', (214, 40, 40)), arms_fwd=8)
    return m, h


def thandi():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(44, 58)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.wheel(sx * 15, sy * 17, 7, 6)
    red = (224, 44, 56)
    m.box((0, 0, 12), (34, 50, 12), red, part=1, top=(0.95, 0.95))
    m.box((0, 17, 19.5), (31, 14, 3), red, part=2, top=(0.9, 0.8))
    m.box((0, -19, 20), (31, 12, 4), red, part=2)
    m.box((0, 9, 23), (30, 1.4, 8), GLASS, part=2, topoff=(0, -3))
    m.box((0, -5, 21), (12, 3, 8), BLACK, part=2)
    m.box((0, -25.4, 13), (10, 0.6, 3.5), (250, 214, 40), part=7)
    lights(m, 11, 25, -25, 15)
    driver(m, h, 0, 0, 14, (102, 64, 42), (60, 146, 232), hat=('doek', ((255, 140, 30), (0, 150, 90))),
           extra=lambda mm, P: [mm.sphere(P(s * 6.6, 0.5, -3.5), 1.8, GOLD, part=8, n=5, m=6) for s in (-1, 1)])
    return m, h


def vusi():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(46, 60)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.wheel(sx * 16, sy * 17.5, 7.5, 7, hub=(255, 200, 40))
    blk = (40, 40, 46)
    m.box((0, 0, 11), (36, 54, 10), blk, part=1, top=(0.97, 0.95))
    m.box((0, 16, 17), (32, 18, 2.4), blk, part=2, top=(0.92, 0.9))
    m.box((0, 0, 16.4), (5, 54.4, 0.8), GOLD, part=3)
    m.box((0, 9, 21), (31, 1.4, 8), (70, 80, 96), part=2, topoff=(0, -3))
    m.box((0, -25.5, 22), (36, 4, 1.6), blk, part=2)
    for s in (-1, 1):
        m.box((s * 12, -25.5, 18.5), (2, 2, 6), blk, part=2)
        m.cyl((s * 6, -27.6, 8.5), 1.8, 3, CHROME, 'y', 10, part=2)
    m.box((0, -27.3, 12), (10, 0.6, 3.5), (250, 214, 40), part=7)
    lights(m, 12, 27, -27, 12)
    driver(m, h, 0, -1, 12, (88, 58, 40), (244, 244, 244), hat=('bucket', (250, 250, 250)), glasses=(20, 20, 24),
           extra=lambda mm, P: mm.box(P(0, 4.0, -9.0), (7, 0.8, 0.9), GOLD, part=4))
    return m, h


def koos():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(48, 60)
    yel = (250, 200, 30)
    for s in (-1, 1):
        m.wheel(s * 16, -12, 12.5, 8, hub=yel)
        m.wheel(s * 12, 18, 7, 5, hub=yel)
    grn = (40, 140, 62)
    m.box((0, 0, 9), (10, 44, 6), (64, 64, 64), part=1)
    m.box((0, 10, 16.5), (16, 28, 12), grn, part=1, top=(0.9, 0.95))
    m.box((0, 24.4, 16), (14, 0.8, 10), (30, 30, 30), part=7)
    m.cyl((0, 20, 26), 1.6, 12, (40, 40, 40), 'z', 10, part=2)
    m.box((0, -11, 19), (14, 10, 3), (30, 30, 30), part=2)
    m.box((0, -16, 24), (14, 2, 8), (30, 30, 30), part=2)
    for s in (-1, 1):
        m.box((s * 16, -12, 25.6), (9.6, 22, 2), grn, part=2, top=(1, 0.8))
    m.box((0, 25, 13), (6, 1, 3), HEADL, part=7)
    driver(m, h, 0, -9, 20, (236, 186, 160), (50, 88, 166), hair=(236, 236, 236), beard=(240, 240, 240),
           hat=('flat', (134, 104, 72)), arms_fwd=11)
    return m, h


def lerato():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(24, 54)
    m.wheel(0.01, 17, 6.5, 5)
    m.wheel(0.01, -17, 6.5, 5)
    teal = (0, 172, 172)
    m.box((0, -6, 13), (12, 22, 10), teal, part=1, top=(0.85, 0.9))
    m.box((0, 4, 8), (10, 12, 2), teal, part=1)
    m.box((0, 14, 16), (12, 3, 16), teal, part=2, topoff=(0, -2), top=(0.8, 1))
    m.box((0, 13, 26), (16, 2, 2), BLACK, part=2)
    m.cyl((0, 16, 22), 2.6, 1.6, HEADL, 'y', 10, part=7)
    m.box((0, -16, 23), (16, 13, 13), (242, 132, 30), part=3)
    m.box((0, -16, 29.8), (16.6, 13.6, 1.2), (255, 222, 60), part=3)
    m.box((0, -4, 19), (10, 12, 2.5), BLACK, part=1)
    m.box((0, -23, 14), (4, 0.6, 2.5), REDL, part=7)
    driver(m, h, 0, -2, 18, (130, 84, 56), (146, 62, 176), helmet=(255, 112, 172), arms_fwd=11, lean=2)
    return m, h


def ouma():
    m, h = Mesh(DETAIL), Mesh(DETAIL)
    m.shadow(42, 60)
    m.wheel(0.01, 21, 6.5, 5)
    for s in (-1, 1):
        m.wheel(s * 14, -15, 7, 5)
    yel = (250, 204, 44)
    m.box((0, -10, 14), (32, 26, 14), yel, part=1, top=(0.95, 0.95))
    m.box((0, 11, 13), (16, 20, 11), yel, part=1, top=(0.8, 0.85))
    m.box((0, -10, 12), (32.6, 26.6, 2), GREEN, part=3)
    m.box((0, -2, 51), (34, 44, 2.5), GREEN, part=2)
    m.box((0, -2, 52.5), (30, 40, 0.8), GOLD, part=2)
    for s in (-1, 1):
        m.box((s * 15, -20, 34), (1.5, 1.5, 32), BLACK, part=2)
        m.box((s * 11, 17, 34), (1.5, 1.5, 32), BLACK, part=2)
    m.box((0, 17.5, 28), (22, 1.2, 14), GLASS, part=2)
    m.box((0, -10, 23), (24, 6, 6), (180, 60, 60), part=3)   # back seat
    m.box((0, -23.4, 12), (8, 0.6, 3), (250, 214, 40), part=7)
    for s in (-1, 1):
        m.box((s * 12, -23.3, 16), (3, 0.6, 2.5), REDL, part=7)
    m.box((0, 21.3, 16), (5, 0.8, 3), HEADL, part=7)
    driver(m, h, 0, 3, 17, (240, 206, 186), (240, 132, 172), hair=(206, 206, 212), hat=('bun', (206, 206, 212)),
           glasses=(80, 50, 24), arms_fwd=10)
    return m, h


RACERS = [('Jan', jan), ('Steven', steven), ('Sipho', sipho), ('Thandi', thandi), ('Vusi', vusi),
          ('Oom Koos', koos), ('Lerato', lerato), ('Ouma Sannie', ouma)]

FRAMES = 16
CANVAS = (80, 76)
ANCHOR = (40, 56)


def build_all(preview=True):
    from PIL import Image
    sheet_prev = Image.new('RGBA', (CANVAS[0] * 8, CANVAS[1] * len(RACERS)), (120, 170, 120, 255))
    portraits = []
    heads = []
    for r, (name, fn) in enumerate(RACERS):
        m, h = fn()
        frames = [render(m, k * 360 / FRAMES, size=CANVAS, anchor=ANCHOR) for k in range(FRAMES // 2 + 1)]   # 9 frames; the rest are mirrored
        save_sheet(frames, f'racer{r}', anchor_y=CANVAS[1] - ANCHOR[1])
        if preview:
            for k in range(8):
                f = frames[k * 2] if k * 2 <= 8 else frames[16 - k * 2].transpose(Image.FLIP_LEFT_RIGHT)
                sheet_prev.alpha_composite(f, (k * CANVAS[0], r * CANVAS[1]))
        portraits.append(render(m, 205, pitch_deg=18, size=(120, 110), anchor=(60, 82), unit=1.55))
        heads.append(render(h, 180, pitch_deg=8, size=(24, 24), anchor=(12, -11), unit=0.62, inner=False))
        print(name, 'done')
    if preview:
        sheet_prev.save(os.path.join(os.path.dirname(HERE), 'preview', 'racers.png'))
    save_sheet(portraits, 'portraits', anchor_y=0)
    save_sheet(heads, 'heads', anchor_y=0)
    return portraits, heads


if __name__ == '__main__':
    p, hd = build_all()
    from PIL import Image
    im = Image.new('RGBA', (120 * 4, 110 * 2), (120, 170, 120, 255))
    for i, x in enumerate(p):
        im.alpha_composite(x, ((i % 4) * 120, (i // 4) * 110))
    im.save(os.path.join(os.path.dirname(HERE), 'preview', 'portraits.png'))
    im = Image.new('RGBA', (24 * 8, 24), (40, 90, 60, 255))
    for i, x in enumerate(hd):
        im.alpha_composite(x, (i * 24, 0))
    im.resize((24 * 8 * 3, 72), Image.NEAREST).save(os.path.join(os.path.dirname(HERE), 'preview', 'heads.png'))
