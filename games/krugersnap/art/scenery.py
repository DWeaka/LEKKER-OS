"""Savanna scenery layers for Lekker Kruger Snap (all procedural, drawn at 4x then downsampled)."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from rig import Sprite, Drawer, mul, mix, S

R = random.Random(2026)


def noise2(w, h, scale, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0
    for o in range(octaves):
        sw, sh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
        g = rng.random((sh, sw)).astype(np.float32)
        # make it tile horizontally
        g[:, -1] = g[:, 0]
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im).astype(np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
        scale /= 2
    return out / tot


def vgrad_arr(w, h, stops):
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        col = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
        out[:, :, c] = col[:, None]
    return out


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


def down(big, w, h):
    return big.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')


def harden(im, thr=120):
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] >= thr, 255, 0)
    return Image.fromarray(a, 'RGBA')


# ------------------------------------------------------------------ SKIES (256 x 112)
SKY_W, SKY_H = 256, 112


def sky(kind):
    w, h = SKY_W, SKY_H
    if kind == 'm':
        stops = [(0, (96, 156, 214)), (0.45, (164, 196, 226)), (0.78, (246, 214, 186)), (1, (255, 226, 176))]
        sun, sunc, glowc = (200, 74), 11, (255, 236, 190)
    elif kind == 'a':
        stops = [(0, (58, 100, 176)), (0.4, (150, 150, 190)), (0.72, (250, 170, 110)), (1, (255, 196, 96))]
        sun, sunc, glowc = (58, 82), 14, (255, 200, 110)
    else:
        stops = [(0, (6, 10, 30)), (0.6, (16, 26, 62)), (1, (40, 52, 96))]
        sun, sunc, glowc = (196, 30), 8, (200, 210, 240)
    arr = vgrad_arr(w, h, stops)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - sun[0]) ** 2 + ((yy - sun[1]) * 1.25) ** 2)
    if kind != 'n':
        g = np.exp(-d / 38.0)[..., None]
        arr = arr * (1 - g * 0.8) + np.array(glowc, np.float32) * g * 0.8
        g2 = np.exp(-d / 10.0)[..., None]
        arr = arr * (1 - g2) + np.array((255, 248, 226), np.float32) * g2
    else:
        g = np.exp(-d / 26.0)[..., None]
        arr = arr * (1 - g * 0.45) + np.array(glowc, np.float32) * g * 0.45
        # milky way band
        band = np.exp(-((yy - (xx * 0.28 + 4)) ** 2) / 260.0) * (0.5 + 0.5 * noise2(w, h, 18, 5))
        arr += band[..., None] * np.array([30, 30, 44], np.float32)
        rng = np.random.default_rng(7)
        for i in range(170):
            x, y = rng.integers(0, w), rng.integers(0, int(h * 0.92))
            b = rng.random()
            c = 150 + 105 * b
            arr[y, x] = [c, c, min(255, c + 20)]
            if b > 0.85 and 0 < x < w - 1 and 0 < y < h - 1:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    arr[y + dy, x + dx] = arr[y + dy, x + dx] * 0.5 + np.array([c, c, c]) * 0.35
    im = to_img(arr).convert('RGBA')
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = Drawer(ImageDraw.Draw(big))
    if kind == 'n':  # moon with craters
        d.circ(sun[0], sun[1], sunc, (236, 238, 226, 255))
        d.circ(sun[0] - 2, sun[1] - 2, 2.2, (206, 208, 200, 255))
        d.circ(sun[0] + 3, sun[1] + 2, 1.6, (212, 214, 204, 255))
        d.circ(sun[0] - 1, sun[1] + 4, 1.2, (214, 216, 206, 255))
    else:
        d.circ(sun[0], sun[1], sunc * 0.62, (255, 252, 236, 255))
        # soft clouds baked far away
        rnd = random.Random(3 if kind == 'm' else 4)
        for i in range(6):
            cx, cy = rnd.uniform(0, w), rnd.uniform(14, 60)
            cw = rnd.uniform(26, 50)
            top = (255, 236, 226) if kind == 'm' else (255, 206, 150)
            bot = (214, 172, 186) if kind == 'm' else (196, 120, 120)
            for k in range(7):
                ex = cx + (k - 3) * cw / 7
                ey = cy + abs(k - 3) * 0.6
                r = cw / 6 * (1 - abs(k - 3) / 5)
                d.ell(ex, ey + 1.2, r * 1.3, r * 0.55, bot + (150,))
                d.ell(ex, ey, r * 1.2, r * 0.45, top + (130,))
    im.alpha_composite(down(big, w, h))
    return im.convert('RGB')


# ------------------------------------------------------------------ HILLS (512 x 46) koppies
def hills():
    w, h = 512, 46
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = Drawer(ImageDraw.Draw(big))
    rnd = random.Random(12)
    # far long ridge
    pts = [(0, h)]
    for x in range(0, w + 1, 4):
        y = 26 + 6 * math.sin(x / 512 * 2 * math.pi * 2) + 3 * math.sin(x / 512 * 2 * math.pi * 7 + 1)
        pts.append((x, y))
    pts.append((w, h))
    d.poly(pts, (190, 160, 200, 255))
    # koppies: granite domes with boulders (wrap-safe positions)
    for cx, cw, ch in ((60, 70, 30), (190, 46, 22), (300, 90, 36), (430, 60, 26)):
        for off in (0, -w, w):
            x0 = cx + off
            pts = []
            for i in range(41):
                t = i / 40
                x = x0 - cw / 2 + cw * t
                y = h - ch * (math.sin(math.pi * t) ** 0.7) - (2 * math.sin(t * 19) if 0.15 < t < 0.85 else 0)
                pts.append((x, y))
            d.poly(pts + [(x0 + cw / 2, h), (x0 - cw / 2, h)], (150, 120, 168, 255))
            for b in range(5):
                bx = x0 + rnd.uniform(-cw * 0.3, cw * 0.3)
                by = h - ch * rnd.uniform(0.55, 0.95)
                br = rnd.uniform(3, 6)
                d.ell(bx, by, br * 1.3, br, (168, 138, 180, 255))
                d.ell(bx - br * 0.3, by - br * 0.3, br * 0.8, br * 0.5, (190, 164, 196, 255))
    im = harden(down(big, w, h))
    return im


def tint(im, mul_rgb, add=(0, 0, 0)):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    a[..., 0] = a[..., 0] * mul_rgb[0] + add[0]
    a[..., 1] = a[..., 1] * mul_rgb[1] + add[1]
    a[..., 2] = a[..., 2] * mul_rgb[2] + add[2]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------ TREES (640 x 92)
TREE_W, TREE_H = 640, 92
HAZE = (214, 190, 160)


def canopy(sp, cx, cy, w, h, lit, dark, flat=True, seed=0):
    rnd = random.Random(seed)

    def shape(d):
        n = int(w / 3)
        for i in range(n):
            t = i / max(1, n - 1)
            x = cx - w / 2 + w * t
            yo = (abs(t - 0.5) * 2) ** 2 * h * (0.35 if flat else 0.9)
            r = h * (0.5 if flat else 0.6) * (1 - 0.3 * abs(t - 0.5)) * rnd.uniform(0.8, 1.15)
            d.ell(x, cy + yo * 0.5, r * 1.2, r * (0.55 if flat else 0.9))

    def pat(d):
        for i in range(int(w * h / 6)):
            x = rnd.uniform(cx - w / 2, cx + w / 2)
            y = rnd.uniform(cy - h, cy + h)
            fy = (y - (cy - h * 0.5)) / (h * 1.2)
            c = mix(lit, dark, max(0, min(1, fy + rnd.uniform(-0.25, 0.25))))
            d.ell(x, y, rnd.uniform(1, 2.2), rnd.uniform(0.6, 1.4), c + (255,))
    sp.part(shape, mix(lit, dark, 0.5), pat, shade=0.5, blur=3, rim=(255, 226, 150), rim_amt=0.5)


def trunk(sp, base, pts_list, col, wbase):
    for pts in pts_list:
        ws = [wbase * (1 - 0.75 * i / max(1, len(pts) - 1)) for i in range(len(pts))]
        sp.part(lambda d, pts=pts, ws=ws: d.curve([base] + pts, [wbase * 1.1] + ws), col, shade=0.6, blur=1.2)


def acacia(sp, x, by, s, seed):
    rnd = random.Random(seed)
    tc = (92, 70, 58)
    top = by - 38 * s
    br = []
    for k in (-1, -0.4, 0.4, 1):
        br.append([(x + k * 3 * s, by - 18 * s), (x + k * 14 * s + rnd.uniform(-2, 2), top + 4 * s)])
    trunk(sp, (x, by), br, tc, 3.2 * s)
    canopy(sp, x, top, 58 * s, 9 * s, (170, 168, 84), (70, 86, 44), True, seed)


def marula(sp, x, by, s, seed):
    tc = (100, 84, 70)
    trunk(sp, (x, by), [[(x - 1, by - 14 * s), (x - 8 * s, by - 26 * s)], [(x + 1, by - 16 * s), (x + 9 * s, by - 28 * s)]], tc, 4 * s)
    canopy(sp, x, by - 32 * s, 40 * s, 13 * s, (158, 166, 80), (60, 82, 46), False, seed)


def baobab(sp, x, by, s, seed):
    tc = (150, 128, 116)
    sp.part(lambda d: d.poly([(x - 10 * s, by), (x - 7 * s, by - 34 * s), (x + 7 * s, by - 34 * s), (x + 11 * s, by)]), tc, shade=0.7, blur=3)
    for k in (-1, -0.5, 0, 0.5, 1):
        sp.part(lambda d, k=k: d.curve([(x + k * 5 * s, by - 32 * s), (x + k * 12 * s, by - 42 * s), (x + k * 16 * s, by - 46 * s + abs(k) * 3 * s)], [4 * s, 2.6 * s, 1.4 * s]), tc, shade=0.5, blur=1)
    for k in (-1, -0.5, 0.5, 1):
        sp.part(lambda d, k=k: d.ell(x + k * 15 * s, by - 47 * s, 5 * s, 3 * s), (130, 146, 70), shade=0.5, blur=1.5)


def fevertree(sp, x, by, s, seed):
    tc = (196, 196, 96)
    trunk(sp, (x, by), [[(x + 1, by - 20 * s), (x - 6 * s, by - 34 * s)], [(x, by - 22 * s), (x + 8 * s, by - 36 * s)], [(x, by - 30 * s), (x + 1, by - 40 * s)]], tc, 2.6 * s)
    canopy(sp, x, by - 38 * s, 36 * s, 7 * s, (188, 184, 96), (100, 110, 56), True, seed)


def trees():
    w, h = TREE_W, TREE_H
    sp = Sprite(w, h)
    by = h - 2
    rnd = random.Random(99)
    # distant small trees (hazy)
    layout = [('a', 20, 0.55), ('m', 62, 0.5), ('a', 100, 0.45), ('a', 128, 0.6), ('f', 176, 0.6), ('m', 206, 0.42),
              ('b', 240, 1.15), ('a', 310, 1.05), ('m', 352, 0.48), ('m', 372, 0.7), ('a', 420, 0.5), ('f', 446, 0.45),
              ('a', 470, 1.2), ('a', 512, 0.42), ('f', 540, 0.85), ('m', 596, 0.62), ('a', 622, 0.4)]
    fns = {'a': acacia, 'm': marula, 'b': baobab, 'f': fevertree}
    # distant scrub band along the horizon (wraps)
    def scrub(d):
        for i in range(260):
            x = (i * 2.47 + rnd.uniform(-1, 1)) % w
            r = rnd.uniform(2, 5)
            for off in (0, -w, w):
                d.ell(x + off, by - 1 - r * 0.4, r * 1.4, r)
    sp.part(scrub, (104, 110, 62), lambda d: [d.ell(rnd.uniform(0, w), by - rnd.uniform(0, 8), 1.2, 0.8, (150, 150, 80, 255)) for i in range(500)], shade=0.4, blur=2)
    for i, (k, x, s) in enumerate(sorted(layout, key=lambda t: t[2])):
        fns[k](sp, x, by - (1 - s) * 5, s, i * 7 + 3)
    out, _, _ = sp_finish_fixed(sp)
    # aerial perspective haze
    a = np.asarray(out).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.8 + np.array(HAZE, np.float32) * 0.2
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def sp_finish_fixed(sp, outline_px=0.6):
    """finish without cropping (layers need fixed geometry)"""
    im = sp.img
    a = im.split()[3]
    k = max(1, int(outline_px * S)) * 2 + 1
    dil = a.point(lambda v: 255 if v > 100 else 0).filter(ImageFilter.MaxFilter(k))
    base = Image.new('RGBA', im.size, (0, 0, 0, 0))
    base.paste(Image.new('RGBA', im.size, tuple(sp.outline) + (255,)), (0, 0), dil)
    base.alpha_composite(im)
    small = harden(down(base, sp.w, sp.h))
    return small, None, None


# ------------------------------------------------------------------ GROUND (512 x 84), per-row parallax
GROUND_W, GROUND_H = 512, 84


def ground():
    w, h = GROUND_W, GROUND_H
    stops = [(0, (222, 196, 146)), (0.12, (214, 178, 112)), (0.45, (204, 156, 80)), (1, (176, 122, 56))]
    arr = vgrad_arr(w, h, stops)
    n = noise2(w, h, 40, 3)
    arr *= (0.88 + 0.24 * n)[..., None]
    im = to_img(arr).convert('RGBA')
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = Drawer(ImageDraw.Draw(big))
    rnd = random.Random(5)
    # darker patches / shadows
    for i in range(60):
        x, y = rnd.uniform(0, w), rnd.uniform(4, h)
        sc = 0.3 + y / h
        for off in (0, -w, w):
            d.ell(x + off, y, rnd.uniform(6, 22) * sc, rnd.uniform(0.8, 2.4) * sc, (150, 110, 52, 90))
    # grass strokes, denser & longer towards the front
    for i in range(5200):
        y = h * (rnd.random() ** 0.7)
        x = rnd.uniform(0, w)
        sc = 0.25 + 1.0 * y / h
        ln = rnd.uniform(1.0, 3.2) * sc
        lean = rnd.uniform(-0.6, 0.6) * ln
        c = rnd.choice([(236, 204, 130), (170, 120, 58), (214, 170, 92), (246, 220, 150), (140, 100, 50)])
        for off in (0, -w, w):
            d.line([(x + off, y), (x + off + lean, y - ln)], 0.35 + 0.35 * sc, c + (200,))
    # pebbles
    for i in range(40):
        x, y = rnd.uniform(0, w), rnd.uniform(h * 0.4, h)
        r = rnd.uniform(0.6, 1.6) * (y / h)
        d.ell(x, y, r * 1.4, r, (196, 180, 160, 255))
    im.alpha_composite(down(big, w, h))
    return im.convert('RGB')


# ------------------------------------------------------------------ BUSHES (512 x 48), screen y 94..141
BUSH_W, BUSH_H = 512, 48


def bushes():
    w, h = BUSH_W, BUSH_H
    sp = Sprite(w, h, outline=(52, 48, 28))
    by = h - 2
    rnd = random.Random(31)
    items = []
    x = 30
    while x < w - 40:
        kind = rnd.choice(['bush', 'bush', 'bush', 'dry', 'mound', 'rock'])
        items.append((kind, x))
        x += rnd.uniform(50, 95)
    for kind, x in items:
        if kind == 'bush':
            bw, bh = rnd.uniform(26, 44), rnd.uniform(16, 26)
            lit, dark = rnd.choice([((150, 160, 70), (52, 74, 36)), ((176, 166, 80), (80, 86, 40)), ((128, 150, 72), (44, 66, 36))])

            def shp(d, x=x, bw=bw, bh=bh):
                for k in range(6):
                    t = k / 5
                    d.ell(x - bw / 2 + bw * t, by - bh * 0.5 - math.sin(t * math.pi) * bh * 0.35, bw * 0.24, bh * 0.45)
                d.ell(x, by - bh * 0.3, bw * 0.55, bh * 0.35)

            def pat(d, x=x, bw=bw, bh=bh, lit=lit, dark=dark):
                for i in range(int(bw * bh / 3)):
                    px, py = x + rnd.uniform(-bw / 2, bw / 2), by - rnd.uniform(0, bh * 1.1)
                    t = 1 - (by - py) / (bh * 1.1)
                    c = mix(lit, dark, max(0, min(1, t + rnd.uniform(-0.3, 0.3))))
                    d.ell(px, py, rnd.uniform(0.8, 1.8), rnd.uniform(0.6, 1.2), c + (255,))
            sp.part(shp, mix(lit, dark, 0.5), pat, shade=0.6, blur=3, rim=(255, 230, 150), rim_amt=0.5)
        elif kind == 'dry':
            for k in range(14):
                a = math.radians(-90 + rnd.uniform(-60, 60))
                ln = rnd.uniform(10, 20)
                sp.part(lambda d, a=a, ln=ln, x=x: d.curve([(x, by), (x + math.cos(a) * ln * 0.5, by + math.sin(a) * ln * 0.5), (x + math.cos(a) * ln, by + math.sin(a) * ln - 2)], [1.4, 1, 0.6]),
                        (130, 100, 70), shade=0.3, blur=0.5)
        elif kind == 'mound':
            mh = rnd.uniform(20, 30)
            sp.part(lambda d, x=x, mh=mh: d.poly([(x - 9, by), (x - 4, by - mh * 0.6), (x - 2, by - mh), (x + 2, by - mh * 0.9), (x + 4, by - mh * 0.5), (x + 10, by)]),
                    (190, 112, 66), lambda d, x=x: [d.line([(x - 6, by - k * 4), (x + 6, by - k * 4 - 1)], 0.6, (160, 90, 54, 200)) for k in range(1, 7)], shade=0.7, blur=2)
        else:
            sp.part(lambda d, x=x: (d.ell(x, by - 4, 9, 5), d.ell(x + 6, by - 3, 6, 4)), (150, 140, 130), shade=0.7, blur=2)
    out, _, _ = sp_finish_fixed(sp, 0.7)
    a = np.asarray(out).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.9 + np.array(HAZE, np.float32) * 0.1
    out = Image.fromarray(a.astype(np.uint8), 'RGBA')
    alpha = np.asarray(out)[..., 3]
    cover = []
    for x in range(w):
        ys = np.nonzero(alpha[:, x])[0]
        cover.append(int(ys[0]) if len(ys) else h)
    return out, cover


# ------------------------------------------------------------------ FRONT GRASS (512 x 30)
GRASS_W, GRASS_H = 512, 30


def front_grass():
    w, h = GRASS_W, GRASS_H
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = Drawer(ImageDraw.Draw(big))
    rnd = random.Random(77)
    x = 6
    while x < w - 10:
        n = rnd.randint(9, 18)
        th = rnd.uniform(14, 27)
        for k in range(n):
            bx = x + rnd.uniform(-6, 6)
            ln = th * rnd.uniform(0.6, 1.0)
            lean = rnd.uniform(-7, 7)
            c = rnd.choice([(232, 186, 98), (204, 150, 66), (246, 212, 128), (178, 126, 56)])
            pts = [(bx, h + 1), (bx + lean * 0.3, h - ln * 0.5), (bx + lean, h - ln)]
            d.curve(pts, [1.5, 1.0, 0.3], c + (255,))
            if rnd.random() < 0.3:  # seed head
                d.rell(bx + lean, h - ln - 1.5, 0.9, 2.4, math.degrees(math.atan2(lean, ln)), (250, 226, 160, 255))
        x += rnd.uniform(18, 46)
    out = harden(down(big, w, h))
    return out


# ------------------------------------------------------------------ WATERHOLE (150 x 26)
def waterhole():
    w, h = 150, 26
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = Drawer(ImageDraw.Draw(big))
    d.ell(75, 13, 74, 12.5, (122, 88, 52, 255))  # mud rim
    d.ell(75, 13.5, 70, 10.4, (150, 112, 70, 255))
    big2 = Image.new('RGBA', big.size, (0, 0, 0, 0))
    dd = Drawer(ImageDraw.Draw(big2))
    dd.ell(75, 13.6, 66, 9.2, (255, 255, 255, 255))
    m = big2.split()[3]
    wat = vgrad_arr(w * S, h * S, [(0, (120, 170, 196)), (0.5, (86, 136, 170)), (1, (60, 104, 140))])
    wim = to_img(wat).convert('RGBA')
    wd = Drawer(ImageDraw.Draw(wim))
    rnd = random.Random(2)
    for i in range(16):
        x, y = rnd.uniform(16, 134), rnd.uniform(7, 21)
        wd.line([(x, y), (x + rnd.uniform(5, 12), y)], 0.5, (200, 230, 236))
    big.paste(wim, (0, 0), m)
    # reeds
    for side in (8, 142):
        for k in range(9):
            x = side + rnd.uniform(-5, 5)
            d.curve([(x, 15), (x + rnd.uniform(-2, 2), 6), (x + rnd.uniform(-3, 3), rnd.uniform(-1, 3))], [1.2, 0.9, 0.5], (112, 130, 58, 255))
    return harden(down(big, w, h))


# ------------------------------------------------------------------ DEAD TREE (fish eagle perch)
def deadtree():
    w, h = 50, 84
    sp = Sprite(w, h, outline=(50, 44, 40))
    c = (176, 166, 156)
    by = h - 2
    trunk(sp, (24, by), [[(25, by - 30), (22, by - 52), (26, by - 66)], [(24, by - 34), (38, by - 52), (44, by - 58)],
                         [(23, by - 26), (10, by - 46), (6, by - 50)]], c, 6)
    sp.part(lambda d: d.limb([(14, by - 61), (36, by - 61)], [2.4, 2]), c, shade=0.5, blur=0.8)
    out, _, _ = sp_finish_fixed(sp, 0.8)
    return out, (25, by - 63)
