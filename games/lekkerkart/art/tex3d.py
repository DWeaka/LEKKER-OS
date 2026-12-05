"""Lekker Kart 3D textures (DS paletted textures).

.bin: u16 w, h, fmt (3 = 16 colours 4bpp, 4 = 256 colours 8bpp), ncol, flags (1 = colour 0 transparent), pad
      u16 pal[ncol]; pixels (8bpp: w*h bytes / 4bpp: w*h/2 bytes, low nibble first)
Theme textures: t<theme>_<name>.bin   common: c_<name>.bin   scenery billboards: sc<id>.bin   panoramas: pano<t>.bin
"""
import math
import os
import random
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GAME = os.path.dirname(HERE)
DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
rng = np.random.default_rng(3)


def c555(r, g, b):
    return (int(r) >> 3) | ((int(g) >> 3) << 5) | ((int(b) >> 3) << 10)


def save_tex(img, name, colors=256, transparent=False):
    """img: RGBA (alpha < 128 = transparent when transparent=True)."""
    img = img.convert('RGBA')
    w, h = img.size
    a = np.array(img)
    opaque = a[..., 3] >= 128 if transparent else np.ones(a.shape[:2], bool)
    ncol = colors - (1 if transparent else 0)
    pix = a[..., :3][opaque]
    uniq = len(np.unique(pix.reshape(-1, 3), axis=0)) if len(pix) else 1
    n = max(1, min(ncol, uniq))
    strip = Image.fromarray(pix.reshape(1, -1, 3).astype(np.uint8)) if len(pix) else Image.new('RGB', (1, 1))
    q = strip.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[:n * 3]
    qi = np.array(q).reshape(-1)
    idx = np.zeros(a.shape[:2], np.uint8)
    off = 1 if transparent else 0
    idx[opaque] = qi + off
    pal16 = ([0] if transparent else []) + [c555(pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2]) for i in range(n)]
    fmt = 3 if colors <= 16 else 4
    npal = 16 if fmt == 3 else max(16, len(pal16))
    pal16 += [0] * (npal - len(pal16))
    out = bytearray(struct.pack('<6H', w, h, fmt, npal, 1 if transparent else 0, 0))
    out += struct.pack('<%dH' % npal, *pal16)
    if fmt == 4:
        out += idx.tobytes()
    else:
        flat = idx.reshape(-1)
        out += bytes((int(flat[i]) & 15) | ((int(flat[i + 1]) & 15) << 4) for i in range(0, len(flat), 2))
    while len(out) % 4:
        out += b'\0'
    with open(os.path.join(DATA, name + '.bin'), 'wb') as f:
        f.write(out)
    # preview of what the DS shows
    pv = np.zeros((h, w, 4), np.uint8)
    for k, c in enumerate(pal16):
        m = idx == k
        pv[m] = ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3, 0 if (transparent and k == 0) else 255)
    return Image.fromarray(pv, 'RGBA'), len(out)


# ------------------------------------------------------------------ procedural helpers
def noise(w, h, scale, seed, octaves=3):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp = 1.0
    tot = 0
    for o in range(octaves):
        s = max(1, int(scale / (2 ** o)))
        gw, gh = w // s + 2, h // s + 2
        g = r.random((gh, gw))
        g[:, -1] = g[:, 0]
        g[-1, :] = g[0, :]
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(((gw - 1) * s, (gh - 1) * s), Image.BICUBIC)
        a = np.array(im, float)[:h, :w] / 255.0
        # make tileable by wrapping (grid is periodic because last row/col copy the first)
        out += a * amp
        tot += amp
        amp *= 0.5
    return out / tot


def tile_noise(w, h, cells, seed):
    """seamless value noise: periodic lattice of `cells` cells"""
    r = np.random.default_rng(seed)
    g = r.random((cells, cells))
    ys, xs = np.mgrid[0:h, 0:w]
    fx, fy = xs * cells / w, ys * cells / h
    x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    x1, y1 = (x0 + 1) % cells, (y0 + 1) % cells
    x0, y0 = x0 % cells, y0 % cells
    a = g[y0, x0] * (1 - tx) + g[y0, x1] * tx
    b = g[y1, x0] * (1 - tx) + g[y1, x1] * tx
    return a * (1 - ty) + b * ty


def fbm(w, h, seed, cells=(4, 8, 16, 32), weights=(0.5, 0.25, 0.15, 0.1)):
    return sum(tile_noise(w, h, c, seed + i) * wt for i, (c, wt) in enumerate(zip(cells, weights))) / sum(weights)


def colorize(n, c0, c1):
    c0, c1 = np.array(c0, float), np.array(c1, float)
    return (c0[None, None, :] * (1 - n[..., None]) + c1[None, None, :] * n[..., None])


def to_img(arr, alpha=None):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(a, 'RGB').convert('RGBA')
    if alpha is not None:
        im.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8)))
    return im


# ------------------------------------------------------------------ themes
THEMES = {
    0: dict(name='pretoria', ground=((70, 132, 50), (118, 176, 78)), patch=((140, 92, 196), (196, 156, 236)),
            road=((74, 76, 84), (100, 102, 110)), line=(246, 246, 240), cline=(246, 246, 240),
            kerb=((0, 136, 76), (255, 186, 36)), verge=((120, 110, 92), (150, 140, 116)), wall='barrier',
            hill=((92, 150, 70), (130, 180, 96)), water=((40, 110, 190), (80, 160, 230))),
    1: dict(name='joburg', ground=((128, 124, 114), (160, 156, 144)), patch=((210, 180, 90), (236, 210, 124)),
            road=((58, 58, 64), (82, 82, 88)), line=(246, 246, 240), cline=(250, 210, 60),
            kerb=((214, 48, 40), (246, 246, 240)), verge=((150, 146, 136), (176, 172, 160)), wall='barrier',
            hill=((200, 176, 100), (226, 204, 130)), water=((40, 110, 190), (80, 160, 230))),
    2: dict(name='durban', ground=((222, 198, 146), (246, 228, 182)), patch=((96, 160, 72), (136, 196, 100)),
            road=((80, 82, 92), (106, 108, 116)), line=(246, 246, 240), cline=(246, 246, 240),
            kerb=((30, 110, 200), (246, 246, 240)), verge=((200, 184, 140), (226, 210, 168)), wall='barrier',
            hill=((100, 160, 80), (140, 190, 100)), water=((20, 110, 196), (70, 176, 232))),
    3: dict(name='soweto', ground=((96, 88, 74), (128, 118, 98)), patch=((120, 104, 70), (150, 132, 92)),
            road=((54, 54, 62), (74, 74, 82)), line=(236, 236, 220), cline=(240, 210, 70),
            kerb=((200, 50, 44), (236, 236, 226)), verge=((110, 100, 84), (134, 124, 104)), wall='barrier',
            hill=((90, 84, 72), (120, 110, 92)), water=((30, 60, 110), (50, 90, 140))),
    4: dict(name='capetown', ground=((96, 128, 70), (136, 160, 90)), patch=((150, 140, 128), (184, 176, 164)),
            road=((66, 66, 76), (90, 90, 98)), line=(246, 246, 240), cline=(246, 246, 240),
            kerb=((206, 50, 44), (246, 246, 240)), verge=((130, 124, 110), (160, 152, 136)), wall='stone',
            hill=((110, 120, 100), (140, 150, 126)), water=((30, 100, 170), (70, 150, 210))),
    5: dict(name='kruger', ground=((190, 160, 84), (222, 194, 116)), patch=((104, 128, 52), (140, 162, 72)),
            road=((160, 104, 64), (196, 136, 90)), line=None, cline=None,
            kerb=((150, 120, 80), (170, 140, 96)), verge=((170, 140, 84), (196, 166, 104)), wall='rock',
            hill=((150, 140, 100), (180, 170, 120)), water=((60, 110, 120), (90, 140, 150))),
    6: dict(name='karoo', ground=((198, 154, 104), (228, 188, 134)), patch=((136, 130, 80), (172, 162, 104)),
            road=((140, 88, 56), (176, 120, 80)), line=None, cline=None,
            kerb=((150, 100, 70), (170, 120, 84)), verge=((180, 136, 94), (204, 160, 112)), wall='rock',
            hill=((170, 112, 76), (200, 140, 96)), water=((60, 110, 120), (90, 140, 150))),
    7: dict(name='drakensberg', ground=((72, 130, 60), (112, 166, 84)), patch=((130, 130, 124), (166, 166, 158)),
            road=((70, 70, 78), (94, 94, 100)), line=(246, 246, 240), cline=(246, 246, 240),
            kerb=((246, 246, 240), (206, 50, 44)), verge=((110, 120, 90), (140, 150, 112)), wall='rock',
            hill=((110, 120, 100), (150, 156, 140)), water=((40, 120, 190), (80, 160, 220))),
}


def tex_road(t, seed):
    T = THEMES[t]
    n = fbm(64, 64, seed)
    fine = rng.random((64, 64)) * 0.25
    img = colorize(np.clip(n * 0.8 + fine, 0, 1), *T['road'])
    dirt = T['line'] is None
    if dirt:
        # wheel ruts and pebbles on dirt roads
        for cx in (16, 48):
            for y in range(64):
                for x in range(cx - 4, cx + 5):
                    img[y, x] *= 0.86 + 0.04 * math.cos((x - cx) * 0.8)
        for _ in range(60):
            x, y = rng.integers(0, 64, 2)
            img[y, x] = np.array(T['road'][1]) * 1.15
    else:
        # cracks / tar patches
        for _ in range(3):
            x, y = rng.integers(8, 56, 2)
            for k in range(12):
                x = (x + rng.integers(-1, 2)) % 64
                y = (y + 1) % 64
                img[y, x] *= 0.7
        line = np.array(T['line'], float)
        cline = np.array(T['cline'], float)
        img[:, 2:4] = line             # edge lines
        img[:, 60:62] = line
        img[0:32, 31:33] = cline       # centre dash (repeats every texture height)
    return to_img(img)


def tex_kerb(t):
    T = THEMES[t]
    img = np.zeros((32, 16, 3))
    a, b = np.array(T['kerb'][0], float), np.array(T['kerb'][1], float)
    img[:16] = a
    img[16:] = b
    for x in range(16):                # rounded bevel shading across the kerb
        k = 0.78 + 0.3 * math.sin(math.pi * (x + 0.5) / 16)
        img[:, x] *= k
    return to_img(img)


def tex_simple(c0, c1, seed, size=32, cells=(4, 8, 16), speck=0.2):
    n = fbm(size, size, seed, cells=cells, weights=(0.5, 0.3, 0.2)[:len(cells)])
    n = np.clip(n + (rng.random((size, size)) - 0.5) * speck, 0, 1)
    return to_img(colorize(n, c0, c1))


def tex_ground(t):
    T = THEMES[t]
    n = fbm(64, 64, 100 + t)
    img = colorize(n, *T['ground'])
    r = np.random.default_rng(200 + t)
    # little blades / pebbles
    for _ in range(220):
        x, y = r.integers(0, 64, 2)
        k = r.uniform(0.75, 1.2)
        img[y, x] = np.clip(img[y, x] * k, 0, 255)
        if t in (0, 4, 7):
            img[(y - 1) % 64, x] = np.clip(img[(y - 1) % 64, x] * (k * 1.05), 0, 255)
    return to_img(img)


def tex_patch(t):
    """irregular blob with transparent edges (petals, grass tufts, scrub, rocks)."""
    T = THEMES[t]
    n = fbm(64, 64, 300 + t, cells=(4, 8), weights=(0.6, 0.4))
    ys, xs = np.mgrid[0:64, 0:64]
    d = np.sqrt((xs - 31.5) ** 2 + (ys - 31.5) ** 2) / 32
    shape = (1 - d) + (n - 0.5) * 0.7
    alpha = (shape > 0.32).astype(float)
    img = colorize(np.clip(n * 1.2 - 0.1, 0, 1), *T['patch'])
    r = np.random.default_rng(400 + t)
    for _ in range(200):
        x, y = r.integers(0, 64, 2)
        img[y, x] = np.clip(img[y, x] * r.uniform(0.8, 1.25), 0, 255)
    return to_img(img, alpha)


def tex_wall(t):
    kind = THEMES[t]['wall']
    if kind == 'barrier':
        img = np.zeros((32, 32, 3))
        col = np.array(THEMES[t]['kerb'][0], float)
        img[:, :] = (220, 218, 210)
        img[:, :16] = col
        n = rng.random((32, 32)) * 18 - 9
        img += n[..., None]
        img[0:3] *= 1.1
        img[29:] *= 0.75
        return to_img(img)
    if kind == 'stone':
        img = colorize(fbm(32, 32, 7), (120, 110, 96), (170, 158, 140))
        for y in (7, 15, 23, 31):
            img[y] *= 0.6
        for y0 in range(0, 32, 8):
            off = 0 if (y0 // 8) % 2 else 8
            for x in range(off, 32, 16):
                img[y0:y0 + 8, x] *= 0.6
        return to_img(img)
    return to_img(colorize(fbm(32, 32, 9, cells=(4, 8, 16)), (96, 90, 84), (156, 148, 138)))


def tex_hill(t):
    T = THEMES[t]
    n = fbm(64, 64, 500 + t)
    img = colorize(n, *T['hill'])
    r = np.random.default_rng(600 + t)
    for _ in range(160):
        x, y = r.integers(0, 64, 2)
        img[y, x] *= r.uniform(0.8, 1.15)
    return to_img(img)


def tex_water(t):
    T = THEMES[t]
    ys, xs = np.mgrid[0:64, 0:64]
    w = (np.sin(xs / 64 * 2 * math.pi * 2 + np.sin(ys / 64 * 2 * math.pi * 3) * 1.5) * 0.5 + 0.5)
    n = fbm(64, 64, 700 + t, cells=(4, 8)) * 0.6 + w * 0.4
    img = colorize(n, *T['water'])
    img[(w > 0.93)] = (220, 240, 250)
    return to_img(img)


def tex_start():
    img = np.zeros((16, 32, 3))
    for y in range(16):
        for x in range(32):
            img[y, x] = (245, 245, 240) if ((x // 8) + (y // 8)) % 2 == 0 else (24, 24, 28)
    return to_img(img)


def tex_boost():
    im = Image.new('RGBA', (32, 32), (0, 150, 220, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 32, 2):
        d.line([(0, y), (31, y)], fill=(0, 170 + (y % 8) * 6, 235, 255))
    for k in range(2):
        y = 4 + k * 16
        d.polygon([(4, y + 10), (16, y), (28, y + 10), (28, y + 14), (16, y + 5), (4, y + 14)], fill=(255, 220, 60, 255))
    return im


def tex_pothole():
    im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = random.Random(4)
    pts = []
    for k in range(14):
        a = k / 14 * 2 * math.pi
        rr = r.uniform(11, 15)
        pts.append((16 + math.cos(a) * rr, 16 + math.sin(a) * rr * 0.9))
    d.polygon(pts, fill=(104, 98, 92, 255))
    pts2 = [(16 + (x - 16) * 0.75, 16 + (y - 16) * 0.75 + 1) for x, y in pts]
    d.polygon(pts2, fill=(40, 36, 34, 255))
    pts3 = [(16 + (x - 16) * 0.45, 16 + (y - 16) * 0.45 + 2) for x, y in pts]
    d.polygon(pts3, fill=(16, 14, 14, 255))
    for k in range(8):
        a = r.uniform(0, 6.28)
        d.ellipse([16 + math.cos(a) * 14 - 1.5, 16 + math.sin(a) * 13 - 1.5, 16 + math.cos(a) * 14 + 1.5,
                   16 + math.sin(a) * 13 + 1.5], fill=(130, 124, 116, 255))
    return im


def facade_office(seed):
    r = random.Random(seed)
    base = r.choice([(176, 172, 166), (150, 156, 166), (196, 186, 170), (140, 150, 160)])
    im = Image.new('RGBA', (64, 128), base + (255,))
    d = ImageDraw.Draw(im)
    for y in range(4, 128, 12):
        for x in range(4, 64, 15):
            lit = r.random() < 0.2
            d.rectangle([x, y, x + 10, y + 7], fill=(250, 220, 140) if lit else (70, 100, 132))
            d.line([x, y, x + 10, y], fill=(200, 220, 236))
    d.rectangle([0, 0, 2, 127], fill=tuple(int(c * 0.8) for c in base))
    return im


def facade_shop(seed, col):
    im = Image.new('RGBA', (64, 64), col + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 14], fill=(40, 120, 70))
    for x in range(0, 64, 8):
        d.polygon([(x, 14), (x + 8, 14), (x + 4, 20)], fill=(240, 240, 236) if (x // 8) % 2 else (214, 60, 50))
    d.rectangle([6, 28, 28, 50], fill=(70, 96, 126))
    d.rectangle([38, 26, 56, 63], fill=(96, 66, 44))
    return im


def facade_house(seed):
    r = random.Random(seed)
    col = r.choice([(240, 140, 120), (130, 200, 150), (240, 220, 120), (150, 180, 230), (236, 236, 226)])
    im = Image.new('RGBA', (64, 32), col + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 22, 20], fill=(70, 96, 126))
    d.line([15, 8, 15, 20], fill=(230, 230, 230))
    d.rectangle([38, 10, 50, 31], fill=(110, 70, 44))
    d.rectangle([0, 28, 63, 31], fill=tuple(int(c * 0.75) for c in col))
    return im


def tex_roof():
    im = Image.new('RGBA', (32, 32), (150, 156, 162, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, 32, 4):
        d.line([x, 0, x, 31], fill=(120, 126, 132))
        d.line([x + 1, 0, x + 1, 31], fill=(180, 186, 192))
    return im


def tex_thatch():
    img = colorize(fbm(32, 32, 77, cells=(4, 8, 16)), (160, 124, 64), (210, 172, 100))
    for y in range(0, 32, 3):
        img[y] *= 0.85
    return to_img(img)


def tex_mud():
    return tex_simple((214, 196, 166), (236, 222, 196), 88)


def tex_itembox():
    im = Image.new('RGBA', (32, 32), (255, 196, 40, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 31, 31], outline=(200, 130, 10))
    d.rectangle([13, 0, 18, 31], fill=(0, 140, 80))
    d.rectangle([0, 13, 31, 18], fill=(0, 140, 80))
    import lkassets as A  # noqa
    f = A.font('Black', 22)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((16 + dx, 16 + dy), '?', font=f, fill=(110, 50, 0), anchor='mm')
    d.text((16, 16), '?', font=f, fill=(255, 255, 255), anchor='mm')
    return im


def fx_textures():
    out = {}
    for name, col in (('spark_b', (110, 210, 255)), ('spark_o', (255, 150, 30)), ('spark_p', (255, 90, 220))):
        im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(8, 0), (10, 6), (16, 8), (10, 10), (8, 16), (6, 10), (0, 8), (6, 6)], fill=col + (255,))
        d.ellipse([6, 6, 10, 10], fill=(255, 255, 255, 255))
        out[name] = im
    im = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(2, 31), (8, 0), (14, 31)], fill=(255, 120, 20, 255))
    d.polygon([(5, 31), (8, 10), (11, 31)], fill=(255, 236, 90, 255))
    out['flame'] = im
    im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(5):
        a = k * 1.3
        d.ellipse([10 + math.cos(a) * 6 - 7, 14 + math.sin(a) * 4 - 6, 10 + math.cos(a) * 6 + 9, 14 + math.sin(a) * 4 + 8],
                  fill=(214, 204, 186, 255))
    out['dust'] = im
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(8 + math.cos(math.radians(k * 36 - 90)) * (7 if k % 2 == 0 else 3),
            8 + math.sin(math.radians(k * 36 - 90)) * (7 if k % 2 == 0 else 3)) for k in range(10)]
    d.polygon(pts, fill=(255, 220, 60, 255))
    out['star'] = im
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([2, 2, 61, 29], outline=(255, 220, 80, 255), width=3)
    d.ellipse([9, 6, 54, 25], outline=(255, 255, 255, 255), width=2)
    out['ring'] = im
    return out


def billboard_textures():
    """roadside scenery art -> power-of-two textures (bottom-centred), size used by the mesh (texels)."""
    import props
    sizes = {}
    for sid, fn in enumerate(props.SCENERY):
        im = fn()
        w, h = im.size
        tw = 128 if w > 64 else 64
        th = 128 if h > 64 else 64
        k = min(tw / w, th / h)
        nw, nh = max(1, int(w * k)), max(1, int(h * k))
        big = im.resize((nw, nh), Image.LANCZOS)
        a = np.array(big)
        a[..., 3] = np.where(a[..., 3] >= 110, 255, 0)
        big = Image.fromarray(a, 'RGBA')
        canvas = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
        canvas.paste(big, ((tw - nw) // 2, th - nh), big)
        save_tex(canvas, f'sc{sid}', 256, True)
        # world size in texels: the 2D art was drawn at 0.3 texel per pixel
        sizes[sid] = (w * 0.3 * tw / nw, h * 0.3 * th / nh)
    return sizes


def panoramas():
    import pano
    for t in range(8):
        im = pano.make(t)
        im = im.resize((512, 32), Image.LANCZOS)
        a = np.array(im)
        a[..., 3] = np.where(a[..., 3] >= 120, 255, 0)
        save_tex(Image.fromarray(a, 'RGBA'), f'pano{t}', 256, True)


def main():
    sheet = Image.new('RGBA', (8 * 70, 9 * 70), (40, 40, 40, 255))
    total = 0
    for t in range(8):
        items = [('road', tex_road(t, 10 + t), 256, False), ('kerb', tex_kerb(t), 16, False),
                 ('verge', tex_simple(*THEMES[t]['verge'], 20 + t), 16, False), ('wall', tex_wall(t), 16, False),
                 ('ground', tex_ground(t), 256, False), ('patch', tex_patch(t), 16, True),
                 ('hill', tex_hill(t), 16, False), ('water', tex_water(t), 16, False)]
        for k, (name, im, cols, tr) in enumerate(items):
            pv, n = save_tex(im, f't{t}_{name}', cols, tr)
            total += n
            sheet.alpha_composite(pv.resize((64, 64), Image.NEAREST), (k * 70, t * 70))
    common = [('start', tex_start(), 16, False), ('boost', tex_boost(), 16, False), ('pothole', tex_pothole(), 16, True),
              ('office0', facade_office(1), 256, False), ('office1', facade_office(2), 256, False),
              ('shop', facade_shop(3, (226, 196, 150)), 256, False), ('house0', facade_house(4), 16, False),
              ('house1', facade_house(5), 16, False), ('house2', facade_house(6), 16, False),
              ('spaza', facade_shop(7, (60, 170, 210)), 256, False), ('roof', tex_roof(), 16, False),
              ('thatch', tex_thatch(), 16, False), ('mud', tex_mud(), 16, False), ('itembox', tex_itembox(), 16, False)]
    for k, (name, im, cols, tr) in enumerate(common):
        pv, n = save_tex(im, f'c_{name}', cols, tr)
        total += n
        sheet.alpha_composite(pv.resize((64, 64), Image.NEAREST), ((k % 8) * 70, (8 + k // 8) * 70 - 70 * (k // 8)))
    for name, im in fx_textures().items():
        pv, n = save_tex(im, f'fx_{name}', 16, True)
        total += n
    sizes = billboard_textures()
    panoramas()
    sheet.save(os.path.join(PREV, 'tex3d.png'))
    with open(os.path.join(HERE, 'scenery_sizes.py'), 'w') as f:
        f.write('# generated by tex3d.py: billboard world size (w, h) in texels per scenery id\nSIZES = %r\n' % sizes)
    print('theme+common texture bytes', total)


if __name__ == '__main__':
    main()
