"""Top-screen world art: road tile, intersection, skyline layers, vehicles, props, people, fx."""
import math
import random

import numpy as np
from PIL import Image

from artlib import Cv, save_bin, add_shadow, sheet, OUTLINE, shade, mix, rgba, noise

R = random.Random(2026)

ASPH = (66, 68, 76)
WHITE = (238, 238, 230)
YELLOW = (240, 188, 36)
KERB = (198, 196, 188)
PAVE = (200, 190, 172)
VERGE = (128, 150, 66)

ROUTE_COLS = [(255, 184, 28), (0, 160, 96), (40, 130, 235)]   # TOWN, LOCAL, BLOCK
SKY_H = 28


# ======================================================================== road
def side_strip(seed, h=128, inter=False):
    """Left-hand side (x 0..50) of road: buildings, pavement, verge, kerb. Returns 4x canvas."""
    r = random.Random(seed)
    c = Cv(50, h)
    # pavement slabs
    c.rect(14, 0, 36, h, fill=PAVE)
    for y in range(0, h, 11):
        for x0 in (14, 25):
            k = r.uniform(0.93, 1.05)
            c.rect(x0 + 0.5, y + 0.5, x0 + 11, y + 11, fill=shade(PAVE, k))
    for y in range(0, h + 1, 11):
        c.rect(14, y, 36, y + 0.6, fill=(170, 160, 144))
    c.rect(24.7, 0, 25.4, h, fill=(170, 160, 144))
    # a few cracks
    for _ in range(3):
        x, y = r.uniform(16, 33), r.uniform(4, h - 8)
        c.line([(x, y), (x + r.uniform(-3, 3), y + r.uniform(2, 5)), (x + r.uniform(-4, 4), y + r.uniform(5, 8))],
               fill=(150, 140, 126), width=0.5)
    # grass verge
    c.rect(36, 0, 45, h, fill=VERGE)
    for _ in range(70):
        x, y = r.uniform(36, 44), r.uniform(0, h)
        col = r.choice([(108, 134, 54), (150, 160, 74), (164, 150, 84), (96, 124, 50), (140, 168, 80)])
        rr = r.uniform(0.8, 2.0)
        for yy in (y, y - h, y + h):
            c.ell(x - rr, yy - rr * 0.7, x + rr, yy + rr * 0.7, fill=col)
    # dirt patches
    for _ in range(2):
        x, y = r.uniform(38, 42), r.uniform(8, h - 16)
        c.ell(x - 2.5, y, x + 2.5, y + r.uniform(5, 9), fill=(170, 140, 96))
    # kerb
    c.rect(45, 0, 50, h, fill=KERB)
    c.rect(45, 0, 46, h, fill=(226, 224, 216))
    c.rect(49, 0, 50, h, fill=(120, 118, 114))
    for y in range(0, h, 16):
        c.rect(45, y, 50, y + 0.6, fill=(150, 148, 142))
    # buildings / rooftops (x 0..14), segments summing to h
    segs = []
    left = h
    while left > 0:
        L = min(left, r.choice([36, 40, 44, 48, 52]))
        if left - L < 24:
            L = left
        segs.append(L)
        left -= L
    y = 0
    kinds = ['iron', 'tile', 'flat', 'shop', 'iron', 'flat', 'tile', 'shop']
    r.shuffle(kinds)
    for i, L in enumerate(segs):
        kind = kinds[i % len(kinds)]
        if kind == 'iron':
            base = r.choice([(150, 162, 170), (120, 140, 150), (170, 90, 70)])
            c.rect(0, y, 13, y + L, fill=base)
            for yy in np.arange(y + 1.5, y + L, 2.5):
                c.rect(0, yy, 13, yy + 0.8, fill=shade(base, 0.82))
        elif kind == 'tile':
            base = r.choice([(176, 84, 58), (150, 70, 50), (190, 110, 70)])
            c.rect(0, y, 13, y + L, fill=base)
            for yy in np.arange(y + 2, y + L, 3):
                c.rect(0, yy, 13, yy + 0.7, fill=shade(base, 0.8))
            c.rect(6, y, 7, y + L, fill=shade(base, 1.2))
        elif kind == 'flat':
            base = r.choice([(206, 204, 196), (220, 210, 186), (190, 196, 200)])
            c.rect(0, y, 13, y + L, fill=base)
            c.rect(2, y + 6, 9, y + 13, fill=(150, 156, 162), outline=(110, 114, 120), width=0.6)  # aircon
            c.circ(5.5, y + 9.5, 2, fill=(90, 96, 104))
            c.rect(3, y + L - 12, 8, y + L - 5, fill=(80, 110, 160))  # water tank / solar
        else:  # shop with colourful awning over the pavement
            base = (226, 220, 206)
            c.rect(0, y, 13, y + L, fill=base)
            awn = r.choice([[(220, 60, 50), (250, 250, 245)], [(0, 130, 80), (255, 190, 40)], [(40, 90, 200), (250, 250, 245)],
                            [(255, 184, 28), (30, 30, 30)]])
            ay0, ay1 = y + 4, y + L - 4
            for k, yy in enumerate(np.arange(ay0, ay1, 4)):
                c.rect(9, yy, 19, min(ay1, yy + 4), fill=awn[k % 2])
            c.rect(9, ay0, 19, ay1, outline=(60, 40, 40, 255), width=0.6)
            c.rect(19, ay0 + 1, 20.5, ay1 + 1, fill=(150, 140, 124))  # awning shadow on pavement
        # parapet & gap shadow
        c.rect(0, y, 13.5, y + L, outline=(70, 66, 70, 255), width=0.7)
        c.rect(13, y, 15, y + L, fill=(150, 142, 128))
        y += L
    return c


def road_tile(h=128):
    c = Cv(256, h)
    c.rect(50, 0, 206, h, fill=ASPH)
    for lc in (76, 128, 180):
        for o in (-9, 9):
            c.rect(lc + o - 3, 0, lc + o + 3, h, fill=shade(ASPH, 0.9))
    # patch + cracks + manhole
    c.rect(112, 72, 142, 98, fill=(76, 77, 84), outline=(56, 57, 62, 255), width=0.7)
    c.line([(60, 20), (66, 26), (64, 34), (70, 40)], fill=(46, 47, 52), width=0.7)
    c.line([(170, 96), (176, 100), (174, 108)], fill=(46, 47, 52), width=0.7)
    c.circ(186, 30, 5, fill=(86, 86, 92), outline=(44, 44, 50, 255), width=0.8)
    for k in range(-3, 4, 2):
        c.line([(182, 30 + k), (190, 30 + k)], fill=(60, 60, 66), width=0.6)
    c.ell(70, 100, 80, 106, fill=(52, 52, 60))   # oil stain
    # edge lines & lane dashes
    c.rect(53, 0, 55.5, h, fill=YELLOW)
    c.rect(200.5, 0, 203, h, fill=YELLOW)
    for y in range(0, h, 32):
        c.rect(100.8, y, 103.2, y + 16, fill=WHITE)
        c.rect(152.8, y, 155.2, y + 16, fill=WHITE)
    left = side_strip(11, h).im
    right = side_strip(23, h).im.transpose(Image.FLIP_LEFT_RIGHT)
    c.im.paste(left, (0, 0))
    c.im.paste(right, (206 * 4, 0))
    im = c.img().convert('RGB')
    a = np.asarray(im).astype(float)
    n = noise(h, 256, 3.2)[..., None]
    a[:, 50:206] += n[:, 50:206]
    a[:, 36:45] += noise(h, 9, 6)[..., None]
    a[:, 211:220] += noise(h, 9, 6)[..., None]
    a[:, 14:36] += noise(h, 22, 2.5)[..., None]
    a[:, 220:242] += noise(h, 22, 2.5)[..., None]
    # aggregate sparkle
    sp = np.random.default_rng(5).random((h, 156)) > 0.985
    a[:, 50:206][sp] += 18
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def intersection():
    H = 78
    c = Cv(256, H)
    c.rect(0, 0, 256, H, fill=ASPH)
    # tyre wear on our lanes stays visible near the stop line
    for lc in (76, 128, 180):
        for o in (-9, 9):
            c.rect(lc + o - 3, 60, lc + o + 3, H, fill=shade(ASPH, 0.9))
    # pavement corners (left), drawn on a side canvas then mirrored
    def corners(seed):
        r = random.Random(seed)
        s = Cv(50, H)
        for (y0, y1, rad_top) in ((62, H + 30, True), (-30, 10, False)):
            m = s.mask('rect', -30, y0, 50, y1, r=10)
            s.im.paste(Image.new('RGBA', s.im.size, rgba(PAVE)), (0, 0), m)
            # slabs
            for yy in range(int(max(0, y0)), int(min(H, y1)), 11):
                for x0 in (0, 11, 22):
                    pass
            # verge band and kerb outline
            mv = s.mask('rect', -30, y0 + 4, 45, y1 - 4, r=7)
            ins = s.mask('rect', -30, y0 + 9, 36, y1 - 9, r=4)
            vb = Image.new('RGBA', s.im.size, rgba(VERGE))
            from PIL import ImageChops
            s.im.paste(vb, (0, 0), ImageChops.subtract(mv, ins))
            s.rect(-30, y0, 50, y1, outline=rgba(KERB), width=4, r=10)
            s.rect(-30, y0 + 3.5, 46.5, y1 - 3.5, outline=(120, 118, 114, 255), width=0.8, r=7)
            s.rect(-30, y0, 50, y1, outline=(226, 224, 216, 255), width=0.8, r=10)
        # the far corner of the building block
        s.rect(0, -30, 13, 0, fill=(150, 162, 170))
        return s.im
    c.im.paste(corners(3), (0, 0), corners(3))
    rc = corners(4).transpose(Image.FLIP_LEFT_RIGHT)
    c.im.paste(rc, (206 * 4, 0), rc)
    # cross street centre dashes & edge lines
    for x in range(0, 256, 24):
        c.rect(x + 2, 35, x + 14, 37, fill=WHITE)
    # zebra crossings (bars parallel to our travel)
    for (y0, y1) in ((0.5, 9.5), (63.5, 73)):
        for x in np.arange(53, 203, 8):
            c.rect(x, y0, x + 5, y1, fill=WHITE)
    # stop line
    c.rect(52, 75, 204, 78, fill=WHITE)
    # yellow edges continue
    c.rect(53, 63, 55.5, 74, fill=YELLOW)
    c.rect(200.5, 63, 203, 74, fill=YELLOW)
    im = c.img().convert('RGB')
    a = np.asarray(im).astype(float)
    a += noise(H, 256, 2.6)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


# ======================================================================== sky
STAGES = {
    # sky top, sky horizon, sun pos, far silhouette, near silhouette, window lights?, cloud colour
    'morning': dict(top=(110, 160, 225), hor=(255, 196, 150), sun=(60, 20), far=(132, 140, 170), near=(76, 80, 108),
                    lit=0.25, cloud=(255, 226, 214), dump=(222, 196, 150)),
    'midday': dict(top=(52, 132, 228), hor=(176, 218, 250), sun=(200, 2), far=(120, 140, 168), near=(64, 76, 96),
                   lit=0.0, cloud=(250, 250, 255), dump=(226, 204, 150)),
    'evening': dict(top=(64, 42, 112), hor=(255, 128, 64), sun=(300, 22), far=(96, 60, 108), near=(46, 30, 58),
                    lit=0.75, cloud=(255, 160, 120), dump=(190, 120, 100)),
}


def sky_layer(st):
    p = STAGES[st]
    W = 256
    c = Cv(W, SKY_H)
    m = c.mask('rect', 0, 0, W, SKY_H)
    c.grad(m, [(0, p['top']), (1, p['hor'])], 0, 0, W, SKY_H)
    sx, sy = p['sun']
    sx = sx % W
    c.glow(sx, sy, 14, (255, 240, 200), 150)
    c.circ(sx, sy, 4, fill=(255, 246, 220))
    r = random.Random(st)
    for _ in range(5):
        x, y = r.uniform(0, W), r.uniform(3, 14)
        w = r.uniform(18, 34)
        for xx in (x, x - W, x + W):
            for k in range(4):
                ox = xx + k * w / 4
                c.ell(ox - 6, y - 2.5 + (k % 2), ox + 8, y + 3, fill=rgba(p['cloud'], 150))
    return c.img().convert('RGB')


def far_layer(st):
    p = STAGES[st]
    W = 384
    c = Cv(W, SKY_H)
    r = random.Random(9)
    col = rgba(p['far'])
    lit = p['lit']
    # mine dumps
    for x in (20, 150, 290):
        c.poly([(x, SKY_H), (x + 8, 17), (x + 34, 16), (x + 46, SKY_H)], fill=rgba(p['dump']))
        c.rect(x + 9, 16, x + 33, 17.2, fill=rgba(shade(p['dump'], 1.12)))

    def windows(x0, y0, x1, y1, step=2.5):
        for yy in np.arange(y0 + 1, y1 - 1, step):
            for xx in np.arange(x0 + 1, x1 - 1, 2.2):
                if r.random() < lit:
                    c.rect(xx, yy, xx + 0.9, yy + 0.9, fill=(255, 220, 120, 255))
                elif r.random() < 0.35:
                    c.rect(xx, yy, xx + 0.9, yy + 0.9, fill=rgba(shade(p['far'], 1.18)))
    x = 0
    while x < W:
        w = r.uniform(7, 15)
        hgt = r.uniform(7, 17)
        if 92 <= x <= 120 or 200 <= x <= 230:
            x += w
            continue
        c.rect(x, SKY_H - hgt, x + w, SKY_H, fill=col)
        c.rect(x, SKY_H - hgt, x + 1, SKY_H, fill=rgba(shade(p['far'], 1.1)))
        if r.random() < 0.3:
            c.rect(x + w / 2 - 0.4, SKY_H - hgt - 3, x + w / 2 + 0.4, SKY_H - hgt, fill=col)
        windows(x, SKY_H - hgt, x + w, SKY_H)
        x += w + r.uniform(-2, 3)
    # the tall round tower
    tx = 106
    c.rect(tx - 1.6, 5, tx + 1.6, SKY_H, fill=col)
    c.rect(tx - 1.6, 5, tx - 0.7, SKY_H, fill=rgba(shade(p['far'], 1.15)))
    c.ell(tx - 4.5, 4.5, tx + 4.5, 8.5, fill=col)
    c.rect(tx - 4, 6, tx + 4, 9.5, fill=col)
    c.rect(tx - 4, 6.6, tx + 4, 7.3, fill=rgba(shade(p['far'], 1.25)))
    c.rect(tx - 0.4, 0, tx + 0.4, 5, fill=col)
    c.circ(tx, 0.6, 0.7, fill=(255, 80, 60, 255))
    # the cylindrical apartment block
    cx = 216
    m = c.mask('rect', cx - 9, 5, cx + 9, SKY_H)
    c.grad(m, [(0, shade(p['far'], 1.25)), (0.4, p['far']), (1, shade(p['far'], 0.72))], cx - 9, 0, cx + 9, 0, axis='h')
    c.ell(cx - 9, 3.6, cx + 9, 6.4, fill=rgba(shade(p['far'], 0.9)))
    c.rect(cx - 9, 5, cx + 9, 7.2, fill=rgba(mix(p['far'], (230, 60, 50), 0.55)))  # sign band
    for yy in np.arange(8.5, SKY_H, 1.8):
        for xx in np.arange(cx - 8, cx + 8, 1.6):
            if r.random() < 0.35 + lit * 0.5:
                c.rect(xx, yy, xx + 0.7, yy + 0.7, fill=(255, 220, 120, 255) if r.random() < lit + 0.1 else rgba(shade(p['far'], 1.3)))
    return c.img()


def near_layer(st):
    p = STAGES[st]
    W = 384
    c = Cv(W, SKY_H)
    r = random.Random(31)
    col = rgba(p['near'])
    x = 0
    while x < W:
        w = r.uniform(14, 30)
        hgt = r.uniform(5, 11)
        c.rect(x, SKY_H - hgt, x + w, SKY_H, fill=col)
        c.rect(x, SKY_H - hgt, x + w, SKY_H - hgt + 0.8, fill=rgba(shade(p['near'], 1.25)))
        for yy in np.arange(SKY_H - hgt + 2, SKY_H - 2, 2.6):
            for xx in np.arange(x + 1.5, x + w - 1.5, 3):
                on = r.random() < p['lit'] * 0.8
                c.rect(xx, yy, xx + 1.2, yy + 1.2, fill=(255, 214, 110, 255) if on else rgba(shade(p['near'], 1.22)))
        x += w + r.uniform(0, 6)
    # jacaranda canopies + street lamps along the bottom
    jac = [(150, 100, 210), (126, 80, 186), (176, 130, 230)]
    if st == 'evening':
        jac = [mix(j, (60, 30, 70), 0.45) for j in jac]
    for x in np.arange(-4, W + 4, 15):
        xx = x + r.uniform(-3, 3)
        for k in range(5):
            ox, oy = xx + r.uniform(-6, 6), SKY_H - r.uniform(1, 5)
            rr = r.uniform(3, 5)
            for sh in (0, -W, W):
                c.circ(ox + sh, oy, rr, fill=rgba(jac[k % 3]))
    for x in np.arange(8, W, 48):
        c.rect(x, SKY_H - 13, x + 0.8, SKY_H, fill=(40, 40, 46, 255))
        c.rect(x, SKY_H - 13, x + 3.5, SKY_H - 12.2, fill=(40, 40, 46, 255))
        c.glow(x + 3, SKY_H - 11.5, 2.5, (255, 230, 160), 200 if st == 'evening' else 60, 1.2)
    # solid hedge line at very bottom so the strip meets the road cleanly
    c.rect(0, SKY_H - 1.5, W, SKY_H, fill=rgba(shade(jac[1], 0.6)))
    return c.img()


# ======================================================================== vehicles
def glass(c, pts, y0, y1, dark=(30, 44, 70), light=(110, 150, 190)):
    m = c.mask('poly', pts)
    c.grad(m, [(0, light), (1, dark)], 0, y0, 0, y1)
    c.poly(pts, outline=OUTLINE, width=0.6)


def taxi_cv(dent=0):
    c = Cv(32, 58)
    X, Y = 2, 2
    # wheels
    for wy in (9, 41):
        c.rect(X - 1, Y + wy, X + 2, Y + wy + 8, fill=(26, 26, 30), r=1)
        c.rect(X + 26, Y + wy, X + 29, Y + wy + 8, fill=(26, 26, 30), r=1)
    m = c.mask('rect', X, Y, X + 28, Y + 54, r=6)
    c.grad(m, [(0, (255, 255, 255)), (0.45, (242, 242, 238)), (1, (196, 200, 206))], X, 0, X + 28, 0, axis='h')
    c.rect(X, Y, X + 28, Y + 54, outline=OUTLINE, width=1.0, r=6)
    # bumper and headlights
    c.rect(X + 3, Y + 0.6, X + 25, Y + 2.2, fill=(160, 164, 170), r=1)
    c.ell(X + 2, Y + 1.5, X + 6.5, Y + 4.5, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    c.ell(X + 21.5, Y + 1.5, X + 26, Y + 4.5, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    # windscreen
    glass(c, [(X + 5, Y + 7), (X + 23, Y + 7), (X + 25.5, Y + 15), (X + 2.5, Y + 15)], Y + 7, Y + 15)
    c.line([(X + 8, Y + 13.5), (X + 13, Y + 8)], fill=(200, 225, 245), width=0.9)
    # roof panel
    m = c.mask('rect', X + 3.5, Y + 16, X + 24.5, Y + 50, r=3)
    c.grad(m, [(0, (255, 255, 255)), (1, (226, 228, 230))], X + 3.5, 0, X + 24.5, 0, axis='h')
    c.rect(X + 3.5, Y + 16, X + 24.5, Y + 50, outline=(170, 172, 180, 255), width=0.5, r=3)
    # livery stripes: green & gold along both sides
    c.rect(X + 0.8, Y + 17, X + 2.6, Y + 49, fill=(0, 132, 80))
    c.rect(X + 2.6, Y + 17, X + 3.6, Y + 49, fill=(255, 184, 28))
    c.rect(X + 25.4, Y + 17, X + 27.2, Y + 49, fill=(0, 132, 80))
    c.rect(X + 24.4, Y + 17, X + 25.4, Y + 49, fill=(255, 184, 28))
    # roof vent & badge
    c.rect(X + 10, Y + 20, X + 18, Y + 25, fill=(214, 216, 220), outline=(150, 152, 160, 255), width=0.5, r=1)
    c.circ(X + 14, Y + 36, 5.2, fill=(0, 120, 74), outline=(255, 184, 28, 255), width=1.0)
    c.text(X + 14, Y + 36.3, 'LL', 'Black', 5.2, (255, 214, 110))
    # rear window and tail lights
    glass(c, [(X + 5, Y + 50.5), (X + 23, Y + 50.5), (X + 22, Y + 53), (X + 6, Y + 53)], Y + 50, Y + 53)
    c.rect(X + 1.5, Y + 51, X + 4.5, Y + 53.5, fill=(200, 30, 30), r=0.6)
    c.rect(X + 23.5, Y + 51, X + 26.5, Y + 53.5, fill=(200, 30, 30), r=0.6)
    # mirrors
    c.rect(X - 2, Y + 9, X + 0.5, Y + 12, fill=(40, 40, 46), r=0.6)
    c.rect(X + 27.5, Y + 9, X + 30, Y + 12, fill=(40, 40, 46), r=0.6)
    if dent >= 1:
        dk = (110, 112, 120)
        c.poly([(X + 0.5, Y + 4), (X + 5, Y + 1), (X + 7, Y + 4), (X + 3, Y + 8)], fill=(170, 172, 178), outline=dk, width=0.6)
        c.line([(X + 12, Y + 8), (X + 15, Y + 11), (X + 13, Y + 14)], fill=(230, 240, 250), width=0.5)
        c.line([(X + 15, Y + 11), (X + 19, Y + 10)], fill=(230, 240, 250), width=0.5)
        c.line([(X + 4, Y + 28), (X + 7, Y + 33), (X + 5, Y + 38)], fill=dk, width=0.6)
        c.ell(X + 2, Y + 1.5, X + 6.5, Y + 4.5, fill=(80, 80, 80), outline=OUTLINE, width=0.5)
    if dent >= 2:
        dk = (100, 100, 108)
        c.poly([(X + 27.5, Y + 44), (X + 23, Y + 47), (X + 22, Y + 52), (X + 27, Y + 50)], fill=(160, 160, 166), outline=dk, width=0.6)
        c.line([(X + 20, Y + 26), (X + 23, Y + 30), (X + 21, Y + 34), (X + 24, Y + 40)], fill=dk, width=0.6)
        c.line([(X + 9, Y + 9), (X + 7, Y + 13)], fill=(230, 240, 250), width=0.5)
        c.rect(X + 3, Y + 0.2, X + 12, Y + 1.4, fill=(90, 90, 96))
        c.ell(X + 7, Y + 42, X + 12, Y + 46, fill=(150, 120, 90, 200))   # rust/mud splash
    return c


def finish(c, angle=0):
    im = c.im
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    w, h = round(im.width / c.s), round(im.height / c.s)
    return im.resize((w, h), Image.LANCZOS)


def pad_to(im, w, h):
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def sedan_cv(col, w=22, h=40, roof=None):
    c = Cv(w + 4, h + 2)
    X, Y = 2, 1
    for wy in (6, h - 13):
        c.rect(X - 1, Y + wy, X + 2, Y + wy + 7, fill=(26, 26, 30), r=1)
        c.rect(X + w - 2, Y + wy, X + w + 1, Y + wy + 7, fill=(26, 26, 30), r=1)
    m = c.mask('rect', X, Y, X + w, Y + h, r=6)
    c.grad(m, [(0, shade(col, 1.35)), (0.4, col), (1, shade(col, 0.68))], X, 0, X + w, 0, axis='h')
    c.rect(X, Y, X + w, Y + h, outline=OUTLINE, width=1.0, r=6)
    c.line([(X + 6, Y + 2), (X + 6, Y + 10)], fill=rgba(shade(col, 1.4)), width=0.6)
    c.ell(X + 1.5, Y + 1, X + 5.5, Y + 4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    c.ell(X + w - 5.5, Y + 1, X + w - 1.5, Y + 4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    glass(c, [(X + 4, Y + 11), (X + w - 4, Y + 11), (X + w - 2, Y + 17), (X + 2, Y + 17)], Y + 11, Y + 17)
    rc = roof or shade(col, 0.92)
    m = c.mask('rect', X + 2.5, Y + 17, X + w - 2.5, Y + h - 12, r=2)
    c.grad(m, [(0, shade(rc, 1.2)), (1, shade(rc, 0.85))], X + 2.5, 0, X + w - 2.5, 0, axis='h')
    glass(c, [(X + 2.5, Y + h - 12), (X + w - 2.5, Y + h - 12), (X + w - 4, Y + h - 7.5), (X + 4, Y + h - 7.5)],
          Y + h - 12, Y + h - 7.5, dark=(50, 70, 100), light=(30, 44, 70))
    c.rect(X + 1.2, Y + h - 3, X + 5, Y + h - 0.8, fill=(210, 30, 30), r=0.6)
    c.rect(X + w - 5, Y + h - 3, X + w - 1.2, Y + h - 0.8, fill=(210, 30, 30), r=0.6)
    c.rect(X - 1.8, Y + 11, X + 0.5, Y + 13.5, fill=rgba(shade(col, 0.6)), r=0.5)
    c.rect(X + w - 0.5, Y + 11, X + w + 1.8, Y + 13.5, fill=rgba(shade(col, 0.6)), r=0.5)
    return c


def bakkie_cv(col, cargo=0):
    w, h = 22, 44
    c = Cv(w + 4, h + 2)
    X, Y = 2, 1
    for wy in (6, h - 12):
        c.rect(X - 1, Y + wy, X + 2, Y + wy + 7, fill=(26, 26, 30), r=1)
        c.rect(X + w - 2, Y + wy, X + w + 1, Y + wy + 7, fill=(26, 26, 30), r=1)
    m = c.mask('rect', X, Y, X + w, Y + h, r=4)
    c.grad(m, [(0, shade(col, 1.35)), (0.4, col), (1, shade(col, 0.68))], X, 0, X + w, 0, axis='h')
    c.rect(X, Y, X + w, Y + h, outline=OUTLINE, width=1.0, r=4)
    c.rect(X + 3, Y + 0.5, X + w - 3, Y + 2, fill=(60, 60, 66), r=0.6)   # bull bar
    c.ell(X + 1.5, Y + 1.6, X + 5.5, Y + 4.4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    c.ell(X + w - 5.5, Y + 1.6, X + w - 1.5, Y + 4.4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    glass(c, [(X + 4, Y + 10), (X + w - 4, Y + 10), (X + w - 2, Y + 15), (X + 2, Y + 15)], Y + 10, Y + 15)
    c.rect(X + 2.5, Y + 15, X + w - 2.5, Y + 22, fill=rgba(shade(col, 0.95)), r=1.5)
    glass(c, [(X + 3, Y + 22), (X + w - 3, Y + 22), (X + w - 3, Y + 24), (X + 3, Y + 24)], Y + 22, Y + 24)
    # load bin
    c.rect(X + 2, Y + 25.5, X + w - 2, Y + h - 2, fill=(54, 50, 50), outline=rgba(shade(col, 0.6)), width=0.8, r=1)
    for yy in np.arange(Y + 27, Y + h - 3, 2.5):
        c.rect(X + 3, yy, X + w - 3, yy + 0.6, fill=(70, 66, 64))
    if cargo == 0:   # crates of fruit
        for (cx, cy) in ((X + 4, Y + 27), (X + 11.5, Y + 27), (X + 4, Y + 34)):
            c.rect(cx, cy, cx + 7, cy + 6.5, fill=(178, 128, 70), outline=(90, 60, 30, 255), width=0.6)
            for k in range(3):
                c.circ(cx + 1.8 + k * 1.8, cy + 2.2 + (k % 2) * 2, 1.2, fill=(255, 150, 30))
    else:            # sacks of mielie meal + a gas bottle
        for (cx, cy) in ((X + 3.5, Y + 27), (X + 3.5, Y + 33.5), (X + 10.5, Y + 30)):
            c.rect(cx, cy, cx + 7.5, cy + 6, fill=(236, 230, 210), outline=(140, 130, 110, 255), width=0.6, r=2)
            c.rect(cx + 2, cy + 2.4, cx + 5.5, cy + 3.6, fill=(0, 120, 74))
        c.circ(X + 15, Y + h - 6, 2.6, fill=(220, 50, 40), outline=OUTLINE, width=0.5)
    c.rect(X + 1.2, Y + h - 2.5, X + 5, Y + h - 0.6, fill=(210, 30, 30), r=0.6)
    c.rect(X + w - 5, Y + h - 2.5, X + w - 1.2, Y + h - 0.6, fill=(210, 30, 30), r=0.6)
    return c


def rival_cv():
    w, h = 26, 50
    c = Cv(w + 4, h + 2)
    X, Y = 2, 1
    for wy in (8, h - 14):
        c.rect(X - 1, Y + wy, X + 2, Y + wy + 8, fill=(26, 26, 30), r=1)
        c.rect(X + w - 2, Y + wy, X + w + 1, Y + wy + 8, fill=(26, 26, 30), r=1)
    col = (236, 226, 196)
    m = c.mask('rect', X, Y, X + w, Y + h, r=6)
    c.grad(m, [(0, shade(col, 1.2)), (0.45, col), (1, shade(col, 0.74))], X, 0, X + w, 0, axis='h')
    c.rect(X, Y, X + w, Y + h, outline=OUTLINE, width=1.0, r=6)
    c.ell(X + 2, Y + 1.5, X + 6, Y + 4.4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    c.ell(X + w - 6, Y + 1.5, X + w - 2, Y + 4.4, fill=(255, 246, 200), outline=OUTLINE, width=0.5)
    glass(c, [(X + 5, Y + 6.5), (X + w - 5, Y + 6.5), (X + w - 2.5, Y + 14), (X + 2.5, Y + 14)], Y + 6.5, Y + 14)
    c.rect(X + 0.8, Y + 15, X + 2.4, Y + h - 4, fill=(30, 70, 170))
    c.rect(X + w - 2.4, Y + 15, X + w - 0.8, Y + h - 4, fill=(30, 70, 170))
    c.rect(X + 2.4, Y + 15, X + 3.2, Y + h - 4, fill=(210, 40, 40))
    c.rect(X + w - 3.2, Y + 15, X + w - 2.4, Y + h - 4, fill=(210, 40, 40))
    # roof rack with luggage
    c.rect(X + 4.5, Y + 17, X + w - 4.5, Y + h - 6, outline=(70, 70, 76, 255), width=0.8, r=1)
    for yy in np.arange(Y + 20, Y + h - 7, 5):
        c.line([(X + 4.5, yy), (X + w - 4.5, yy)], fill=(90, 90, 96), width=0.6)
    c.rect(X + 6, Y + 19, X + 14, Y + 27, fill=(170, 60, 60), outline=OUTLINE, width=0.5, r=1)
    c.rect(X + 13, Y + 29, X + 20, Y + 38, fill=(60, 120, 170), outline=OUTLINE, width=0.5, r=1)
    c.rect(X + 7, Y + 33, X + 12.5, Y + 41, fill=(220, 190, 110), outline=OUTLINE, width=0.5, r=1)
    c.rect(X + 1.5, Y + h - 3, X + 5, Y + h - 0.8, fill=(210, 30, 30), r=0.6)
    c.rect(X + w - 5, Y + h - 3, X + w - 1.5, Y + h - 0.8, fill=(210, 30, 30), r=0.6)
    return c


def bus_cv():
    w, h = 30, 70
    c = Cv(w + 4, h + 2)
    X, Y = 2, 1
    col = (40, 110, 190)
    for wy in (8, h - 16, h - 8):
        c.rect(X - 1, Y + wy, X + 2, Y + wy + 6, fill=(26, 26, 30), r=1)
        c.rect(X + w - 2, Y + wy, X + w + 1, Y + wy + 6, fill=(26, 26, 30), r=1)
    m = c.mask('rect', X, Y, X + w, Y + h, r=4)
    c.grad(m, [(0, (250, 250, 250)), (0.5, (234, 236, 238)), (1, (190, 194, 200))], X, 0, X + w, 0, axis='h')
    c.rect(X, Y, X + w, Y + h, outline=OUTLINE, width=1.0, r=4)
    glass(c, [(X + 3, Y + 2), (X + w - 3, Y + 2), (X + w - 2, Y + 7), (X + 2, Y + 7)], Y + 2, Y + 7)
    c.rect(X + 1, Y + 8, X + 3, Y + h - 2, fill=col)
    c.rect(X + w - 3, Y + 8, X + w - 1, Y + h - 2, fill=col)
    for yy in np.arange(Y + 12, Y + h - 6, 14):
        c.rect(X + 8, yy, X + w - 8, yy + 6, fill=(200, 204, 210), outline=(150, 154, 160, 255), width=0.5, r=1)
    c.rect(X + 5, Y + h - 2.5, X + w - 5, Y + h - 0.8, fill=(210, 30, 30), r=0.6)
    return c


# ======================================================================== props
def pothole(seed, w, h):
    r = random.Random(seed)
    c = Cv(w, h)
    pts = []
    for k in range(14):
        a = 2 * math.pi * k / 14
        rr = r.uniform(0.78, 1.0)
        pts.append((w / 2 + math.cos(a) * (w / 2 - 1) * rr, h / 2 + math.sin(a) * (h / 2 - 1) * rr))
    c.poly(pts, fill=(104, 104, 108))
    inner = [(w / 2 + (x - w / 2) * 0.8, h / 2 + (y - h / 2) * 0.78 + 0.4) for x, y in pts]
    m = c.mask('poly', inner)
    c.grad(m, [(0, (18, 18, 22)), (0.6, (34, 34, 40)), (1, (52, 52, 58))], 0, 0, 0, h)
    for _ in range(6):
        x, y = r.uniform(2, w - 2), r.uniform(h * 0.5, h - 2)
        c.circ(x, y, r.uniform(0.5, 1.0), fill=(130, 130, 134))
    for _ in range(4):   # loose chunks around
        a = r.uniform(0, 2 * math.pi)
        c.circ(w / 2 + math.cos(a) * w * 0.46, h / 2 + math.sin(a) * h * 0.46, 0.7, fill=(110, 110, 114))
    return c.img()


def cone_cv(c, x, y, s=1.0):
    c.circ(x, y, 3.6 * s, fill=(255, 110, 20), outline=OUTLINE, width=0.6)
    c.circ(x, y, 2.4 * s, fill=(250, 250, 245))
    c.circ(x, y, 1.4 * s, fill=(255, 120, 30))
    c.circ(x - 0.5, y - 0.5, 0.5 * s, fill=(255, 220, 180))


def roadworks():
    w, h = 46, 74
    c = Cv(w, h)
    # dug up patch
    c.rect(6, 16, 40, 70, fill=(176, 140, 96), outline=(120, 90, 60, 255), width=0.8, r=3)
    r = random.Random(4)
    for _ in range(40):
        c.circ(r.uniform(8, 38), r.uniform(18, 68), r.uniform(0.4, 1.1), fill=r.choice([(150, 116, 80), (196, 160, 112), (130, 126, 120)]))
    c.ell(12, 30, 32, 50, fill=(90, 70, 50))
    c.ell(14, 32, 30, 46, fill=(60, 46, 34))
    c.rect(26, 54, 36, 66, fill=(90, 90, 96), outline=OUTLINE, width=0.6, r=1)   # sand bags / pipe
    c.rect(26.5, 58, 35.5, 59, fill=(70, 70, 76))
    # barrier
    c.rect(2, 4, 44, 11, fill=(250, 250, 245), outline=OUTLINE, width=0.8, r=1)
    for x in np.arange(2, 44, 6):
        c.poly([(x, 4.5), (x + 3, 4.5), (x + 6, 10.5), (x + 3, 10.5)], fill=(220, 40, 36))
    c.rect(2, 4, 44, 11, outline=OUTLINE, width=0.8, r=1)
    c.circ(5, 3, 1.6, fill=(255, 190, 40), outline=OUTLINE, width=0.4)
    c.circ(41, 3, 1.6, fill=(255, 190, 40), outline=OUTLINE, width=0.4)
    for (x, y) in ((5, 18), (41, 18), (4, 44), (42, 44), (5, 68), (41, 68)):
        cone_cv(c, x, y)
    return c


def goat_cv(frame):
    c = Cv(24, 18)
    body = (236, 232, 224)
    patch = (120, 80, 50)
    leg = (70, 56, 46)
    o = 1.2 if frame else -1.2
    for (lx, d) in ((7, o), (9.5, -o), (16, -o), (18.5, o)):
        c.line([(lx, 10), (lx + d, 16)], fill=leg, width=1.3)
    c.ell(4, 5, 20, 12.5, fill=body, outline=OUTLINE, width=0.7)
    c.ell(10, 5.5, 16, 10, fill=patch)
    c.line([(4.5, 7), (2.5, 3.5)], fill=body, width=1.4)                   # tail
    c.poly([(18, 7), (21, 3), (23.5, 5.5), (22.5, 9), (19, 9.5)], fill=body, outline=OUTLINE, width=0.6)  # head
    c.line([(20.5, 3.5), (19, 0.6)], fill=(110, 96, 80), width=0.9)       # horns
    c.line([(21.5, 3.6), (21, 0.4)], fill=(110, 96, 80), width=0.9)
    c.circ(22, 5.6, 0.6, fill=(20, 20, 20))
    c.line([(22.5, 9), (22.2, 11)], fill=(180, 170, 160), width=0.8)       # beard
    return c


def cow_cv(frame):
    c = Cv(36, 26)
    body = (240, 236, 228)
    leg = (80, 60, 50)
    o = 1.4 if frame else -1.4
    for (lx, d) in ((8, o), (11, -o), (24, -o), (27, o)):
        c.line([(lx, 14), (lx + d, 24)], fill=leg, width=2.0)
    c.ell(4, 6, 31, 18, fill=body, outline=OUTLINE, width=0.8)
    c.ell(8, 7, 15, 13, fill=(110, 60, 36))     # nguni patches
    c.ell(17, 10, 24, 17, fill=(40, 30, 28))
    c.ell(22, 6.5, 27, 10, fill=(110, 60, 36))
    c.line([(4.5, 9), (2, 16)], fill=body, width=1.2)
    c.circ(2, 16.5, 1.2, fill=(40, 30, 28))
    c.poly([(28, 7), (33, 6), (35.5, 10), (34.5, 14), (30, 13)], fill=body, outline=OUTLINE, width=0.7)
    c.circ(33.5, 13, 1.6, fill=(230, 160, 150))
    c.arc(26, 0.5, 34, 8, 200, 340, (230, 220, 190), width=1.2)   # horns
    c.circ(32, 8.5, 0.7, fill=(20, 20, 20))
    return c


def shadow_ellipse(img, x0, y0, x1, y1):
    big = Image.new('L', img.size, 0)
    from PIL import ImageDraw
    ImageDraw.Draw(big).ellipse([x0, y0, x1, y1], fill=255)
    return big


SKINS = [(122, 80, 54), (92, 58, 38), (156, 106, 74), (72, 48, 34), (170, 122, 86), (108, 70, 48)]
SHIRTS = [(255, 184, 28), (0, 140, 86), (220, 60, 50), (40, 100, 210), (245, 245, 240), (130, 70, 170)]
PANTS = [(40, 50, 90), (30, 30, 34), (110, 76, 50), (100, 100, 110), (170, 150, 100), (60, 90, 140)]
HEADS = ['doek_r', 'cap', 'hair', 'doek_y', 'hat', 'braids']


def person_cv(v, pose):
    """pose: 0 stand, 1 sign (arm up), 2 walk a, 3 walk b"""
    c = Cv(16, 26)
    skin, shirt, pant, head = SKINS[v], SHIRTS[v], PANTS[v], HEADS[v]
    # legs
    if pose in (2, 3):
        a, b = (0.8, -0.8) if pose == 2 else (-0.8, 0.8)
        c.rect(5 + a, 16.5, 7.6 + a, 23.5 - max(0, a) * 1.5, fill=pant, outline=OUTLINE, width=0.5)
        c.rect(8.4 + b, 16.5, 11 + b, 23.5 - max(0, b) * 1.5, fill=pant, outline=OUTLINE, width=0.5)
        c.rect(4.6 + a, 22.8 - max(0, a) * 1.5, 8 + a, 24.5 - max(0, a) * 1.5, fill=(26, 26, 26), r=0.6)
        c.rect(8 + b, 22.8 - max(0, b) * 1.5, 11.4 + b, 24.5 - max(0, b) * 1.5, fill=(26, 26, 26), r=0.6)
    else:
        c.rect(5, 16.5, 7.6, 23.5, fill=pant, outline=OUTLINE, width=0.5)
        c.rect(8.4, 16.5, 11, 23.5, fill=pant, outline=OUTLINE, width=0.5)
        c.rect(4.6, 22.8, 8, 24.5, fill=(26, 26, 26), r=0.6)
        c.rect(8, 22.8, 11.4, 24.5, fill=(26, 26, 26), r=0.6)
    # torso
    m = c.mask('rect', 3.8, 9, 12.2, 17.5, r=2)
    c.grad(m, [(0, shade(shirt, 1.15)), (1, shade(shirt, 0.8))], 3.8, 0, 12.2, 0, axis='h')
    c.rect(3.8, 9, 12.2, 17.5, outline=OUTLINE, width=0.6, r=2)
    # arms
    if pose == 1:
        c.line([(4.2, 10.5), (2.6, 16)], fill=OUTLINE, width=2.4)
        c.line([(4.2, 10.5), (2.6, 16)], fill=shirt, width=1.4)
        c.line([(11.8, 10.5), (14.2, 6), (14.4, 1.8)], fill=OUTLINE, width=2.4)
        c.line([(11.8, 10.5), (14.2, 6), (14.4, 1.8)], fill=shirt, width=1.4)
        c.circ(14.4, 1.6, 1.4, fill=skin, outline=OUTLINE, width=0.5)
    else:
        sw = {2: 0.9, 3: -0.9}.get(pose, 0)
        c.line([(4.2, 10.5), (2.8 - sw, 16.5)], fill=OUTLINE, width=2.4)
        c.line([(4.2, 10.5), (2.8 - sw, 16.5)], fill=shirt, width=1.4)
        c.line([(11.8, 10.5), (13.2 + sw, 16.5)], fill=OUTLINE, width=2.4)
        c.line([(11.8, 10.5), (13.2 + sw, 16.5)], fill=shirt, width=1.4)
        c.circ(2.8 - sw, 17, 1.1, fill=skin)
        c.circ(13.2 + sw, 17, 1.1, fill=skin)
    # head
    c.circ(8, 5.2, 3.9, fill=skin, outline=OUTLINE, width=0.6)
    c.circ(6.6, 5.6, 0.5, fill=(20, 20, 20))
    c.circ(9.4, 5.6, 0.5, fill=(20, 20, 20))
    c.arc(6.6, 5.8, 9.4, 7.8, 20, 160, (60, 30, 20), width=0.5)
    if head == 'doek_r' or head == 'doek_y':
        dc = (210, 40, 60) if head == 'doek_r' else (255, 190, 30)
        c.ell(3.6, -0.2, 12.4, 4.6, fill=dc, outline=OUTLINE, width=0.5)
        c.ell(9.5, -1.2, 13, 2.2, fill=shade(dc, 1.2), outline=OUTLINE, width=0.4)
        c.line([(4.5, 2.2), (11.5, 2.2)], fill=shade(dc, 0.75), width=0.5)
    elif head == 'cap':
        c.ell(4, 0.8, 12, 4.2, fill=(0, 120, 74), outline=OUTLINE, width=0.5)
        c.rect(7, 2.6, 14, 4, fill=(0, 100, 60), r=0.6)
    elif head == 'hair':
        c.ell(4.2, 1, 11.8, 4.2, fill=(26, 20, 18))
    elif head == 'hat':
        c.ell(2.2, 1.8, 13.8, 4.2, fill=(220, 200, 150), outline=OUTLINE, width=0.5)
        c.ell(5, 0, 11, 3, fill=(230, 212, 162), outline=OUTLINE, width=0.4)
        c.rect(5, 2, 11, 2.8, fill=(160, 60, 40))
    else:
        c.ell(4, 0.8, 12, 4.5, fill=(30, 22, 20))
        for xx in (4.2, 11.8):
            c.line([(xx, 3), (xx, 9)], fill=(30, 22, 20), width=1.0)
    return c


def hand_icon(c, ox, oy, sz, kind):
    """Draw a taxi hand sign inside a sz x sz box. kind 0 town (finger up), 1 local (down), 2 block (twirl)."""
    k = sz / 16.0
    skin = (176, 118, 78)
    flip = (kind == 1)

    def P(x, y):
        return (ox + x * k, oy + ((16 - y) if flip else y) * k)

    def R(x0, y0, x1, y1, **kw):
        a, b = P(x0, y0), P(x1, y1)
        c.rect(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), **kw)
    # fist with curled fingers (knuckle bumps on the right)
    R(4.2, 7.2, 12.8, 15.2, fill=skin, outline=OUTLINE, width=0.7 * k, r=2.4 * k)
    for yy in (9.4, 11.4, 13.4):
        a, b = P(8.2, yy), P(12.4, yy)
        c.line([a, b], fill=(120, 76, 50), width=0.5 * k)
    # index finger next to the thumb
    R(4.4, 0.6, 7.4, 9.0, fill=skin, outline=OUTLINE, width=0.7 * k, r=1.5 * k)
    R(4.9, 1.2, 5.9, 2.8, fill=(220, 170, 140), r=0.4 * k)   # nail
    # thumb wrapped across
    R(2.4, 8.6, 8.4, 11.2, fill=shade(skin, 1.08), outline=OUTLINE, width=0.6 * k, r=1.3 * k)
    # cuff
    R(4.6, 14.8, 12.2, 16.0, fill=(0, 120, 74), r=0.4 * k)
    if kind == 2:
        cx, cy = ox + 6 * k, oy + 3.0 * k
        c.arc(cx - 6.5 * k, cy - 3.4 * k, cx + 6.5 * k, cy + 3.4 * k, 200, 520, (40, 130, 235), width=1.4 * k)
        c.poly([(cx + 6.6 * k, cy - 0.6 * k), (cx + 4.0 * k, cy - 3.2 * k), (cx + 7.8 * k, cy - 3.6 * k)], fill=(40, 130, 235))


def bubble(kind):
    c = Cv(26, 28)
    col = ROUTE_COLS[kind]
    c.poly([(9, 19), (17, 19), (13, 26.5)], fill=rgba(col), outline=OUTLINE, width=0.7)
    c.rect(0.8, 0.8, 25.2, 21, fill=(255, 255, 255), outline=OUTLINE, width=0.8, r=6)
    c.rect(2, 2, 24, 19.8, outline=rgba(col), width=1.6, r=5)
    c.poly([(10.5, 19), (15.5, 19), (13, 23)], fill=rgba(col))
    hand_icon(c, 5, 2.4, 16.5, kind)
    return c


def jacaranda(seed, green=False):
    r = random.Random(seed)
    c = Cv(44, 44)
    cols = [(120, 76, 180), (150, 104, 214), (178, 138, 236), (98, 60, 150)]
    if green:
        cols = [(60, 120, 50), (86, 150, 60), (120, 176, 80), (44, 94, 40)]
    blobs = []
    for _ in range(9):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, 11)
        blobs.append((22 + math.cos(a) * d, 22 + math.sin(a) * d, r.uniform(8, 11)))
    for x, y, rr in blobs:
        c.circ(x, y, rr + 0.8, fill=OUTLINE)
    for x, y, rr in blobs:
        c.circ(x, y, rr, fill=cols[3])
    for x, y, rr in blobs:
        c.circ(x - 1.2, y - 1.2, rr - 1.6, fill=cols[0])
    for x, y, rr in blobs:
        c.circ(x - 2.4, y - 2.4, rr * 0.55, fill=cols[1])
    for _ in range(40):
        x, y = r.uniform(6, 38), r.uniform(6, 38)
        if min((x - bx) ** 2 + (y - by) ** 2 - (br - 2) ** 2 for bx, by, br in blobs) < 0:
            c.circ(x, y, r.uniform(0.6, 1.1), fill=cols[2] if r.random() < 0.7 else (250, 240, 255))
    return c


def fruit_stall():
    c = Cv(32, 36)
    # table with fruit peeking out below umbrella
    c.rect(3, 22, 29, 34, fill=(150, 104, 60), outline=OUTLINE, width=0.7, r=1)
    for i, col in enumerate([(255, 150, 20), (250, 220, 60), (220, 40, 40), (120, 190, 60)]):
        for k in range(3):
            c.circ(6 + i * 6.2 + (k % 2) * 1.6, 28 + (k - 1) * 1.8, 1.6, fill=col, outline=(60, 40, 20, 255), width=0.3)
    # umbrella segments
    cx, cy, rr = 16, 14, 13
    for k in range(8):
        a0, a1 = k * 45, (k + 1) * 45
        col = (0, 140, 86) if k % 2 else (255, 190, 40)
        c.d.pieslice([(cx - rr) * 4, (cy - rr) * 4, (cx + rr) * 4, (cy + rr) * 4], a0, a1, fill=col)
    c.circ(cx, cy, rr, outline=OUTLINE, width=0.8)
    c.circ(cx - 3, cy - 3, 5, fill=(255, 255, 255, 50))
    c.circ(cx, cy, 1.4, fill=(240, 240, 240), outline=OUTLINE, width=0.4)
    return c


def mielie_stand():
    c = Cv(26, 22)
    c.ell(2, 6, 24, 20, fill=(40, 40, 44), outline=OUTLINE, width=0.7)
    c.ell(4, 7.5, 22, 17.5, fill=(90, 40, 20))
    c.ell(6, 9, 20, 16, fill=(255, 120, 30))   # coals glow
    for k in range(4):
        x = 6 + k * 3.8
        c.rect(x, 8, x + 2.6, 17, fill=(250, 214, 70), outline=(140, 100, 20, 255), width=0.4, r=1.2)
        for yy in np.arange(9, 16.5, 1.4):
            c.line([(x + 0.4, yy), (x + 2.2, yy)], fill=(210, 160, 40), width=0.3)
    for k in range(5):
        c.line([(4, 9 + k * 2), (22, 9 + k * 2)], fill=(120, 120, 126), width=0.4)
    c.rect(18, 0, 25, 6, fill=(255, 255, 255), outline=OUTLINE, width=0.5, r=1)
    c.text(21.5, 3.1, 'R10', 'Bold', 3.4, (200, 40, 40))
    return c


def kiosk():
    c = Cv(24, 30)
    c.rect(2, 2, 22, 28, fill=(0, 120, 74), outline=OUTLINE, width=0.8, r=1)
    c.rect(3.5, 3.5, 20.5, 26.5, fill=(0, 140, 86))
    for yy in np.arange(5, 26, 3):
        c.line([(3.5, yy), (20.5, yy)], fill=(0, 110, 66), width=0.6)
    c.rect(4, 11, 20, 18, fill=(255, 184, 28), outline=OUTLINE, width=0.5, r=1)
    c.text(12, 14.6, 'AIRTIME', 'Black', 3.3, (0, 70, 42))
    return c


def bin_cv():
    c = Cv(12, 12)
    c.circ(6, 6, 4.6, fill=(0, 100, 60), outline=OUTLINE, width=0.7)
    c.circ(6, 6, 3.2, fill=(30, 30, 30))
    c.circ(5, 5, 1.0, fill=(240, 240, 230))
    return c


def robot_cv(state):
    c = Cv(12, 34)
    c.rect(5, 15, 7, 32, fill=(70, 74, 80), outline=OUTLINE, width=0.5)
    c.rect(5, 15, 5.8, 32, fill=(130, 134, 140))
    c.rect(3.5, 30.5, 8.5, 33, fill=(60, 60, 66), r=0.6)
    c.rect(1.2, 0.6, 10.8, 17, fill=(34, 36, 40), outline=OUTLINE, width=0.7, r=1.6)
    lamps = [(4, (255, 50, 40)), (8.8, (255, 180, 20)), (13.6, (40, 230, 90))]
    for i, (y, col) in enumerate(lamps):
        on = (i == state)
        if on:
            c.glow(6, y, 3.6, col, 170, 1.2)
            c.circ(6, y, 2.2, fill=col)
            c.circ(5.4, y - 0.6, 0.8, fill=(255, 255, 230))
        else:
            c.circ(6, y, 2.2, fill=rgba(shade(col, 0.28)))
        c.arc(3.4, y - 2.8, 8.6, y + 2.2, 200, 340, (20, 20, 20), width=0.8)
    return c


def puff(f):
    c = Cv(18, 18)
    r = random.Random(f + 1)
    rad = 3 + f * 2
    a = 230 - f * 40
    for _ in range(6):
        x, y = 9 + r.uniform(-3, 3), 9 + r.uniform(-3, 3)
        c.circ(x, y, rad * r.uniform(0.6, 1.0), fill=(190, 186, 180, a))
    for _ in range(4):
        x, y = 8 + r.uniform(-3, 3), 8 + r.uniform(-3, 3)
        c.circ(x, y, rad * 0.5, fill=(230, 228, 222, a))
    return c


def spark():
    c = Cv(16, 16)
    pts = []
    for k in range(10):
        a = math.pi * 2 * k / 10 - math.pi / 2
        rr = 7.5 if k % 2 == 0 else 3
        pts.append((8 + math.cos(a) * rr, 8 + math.sin(a) * rr))
    c.poly(pts, fill=(255, 230, 80), outline=(200, 80, 20, 255), width=0.8)
    c.circ(8, 8, 2.2, fill=(255, 255, 240))
    return c


def coin():
    c = Cv(12, 12)
    c.circ(6, 6, 5.2, fill=(255, 184, 28), outline=(130, 80, 10, 255), width=0.8)
    c.circ(6, 6, 3.6, outline=(255, 226, 120, 255), width=0.6)
    c.text(6, 6.3, 'R', 'Black', 6, (150, 90, 10))
    return c


def warn():
    c = Cv(14, 13)
    c.poly([(7, 0.8), (13.4, 12), (0.6, 12)], fill=(255, 196, 30), outline=OUTLINE, width=0.9)
    c.rect(6.3, 4, 7.7, 8.6, fill=(30, 30, 30))
    c.circ(7, 10.2, 0.85, fill=(30, 30, 30))
    return c


def arrow_left():
    c = Cv(22, 16)
    c.poly([(1, 8), (10, 0.8), (10, 5), (21, 5), (21, 11), (10, 11), (10, 15.2)], fill=(255, 196, 30), outline=OUTLINE, width=1.0)
    return c


# ======================================================================== build
def main():
    total = 0
    total += save_bin(road_tile(), 'road')
    total += save_bin(intersection(), 'inter')
    for st in ('morning', 'midday', 'evening'):
        total += save_bin(sky_layer(st), 'sky_' + st)
        total += save_bin(far_layer(st), 'far_' + st)
        total += save_bin(near_layer(st), 'near_' + st)
    # taxi: 3 dent levels x 3 leans (left, centre, right) on one sheet
    frames = []
    for dent in range(3):
        for ang in (8, 0, -8):
            im = finish(taxi_cv(dent), ang)
            frames.append(im)
    W = max(f.width for f in frames)
    H = max(f.height for f in frames)
    frames = [add_shadow(pad_to(f, W, H), 3, 3) for f in frames]
    im, sh, fw, fh = sheet(frames, 3)
    total += save_bin(im, 'taxi', sh)
    print('taxi frame', fw, fh)
    # cars sheet: sedan x5, bakkie x2, rival taxi, bus  (individual sizes -> separate bins)
    cars = [sedan_cv((210, 40, 40)), sedan_cv((40, 90, 200)), sedan_cv((250, 200, 40)), sedan_cv((190, 194, 200)),
            sedan_cv((30, 130, 90)), bakkie_cv((240, 240, 236), 0), bakkie_cv((140, 30, 40), 1), rival_cv(), bus_cv()]
    for i, cv in enumerate(cars):
        im, sh = add_shadow(finish(cv), 3, 3)
        total += save_bin(im, 'car%d' % i, sh)
    # cross traffic (facing right)
    for i, cv in enumerate([sedan_cv((210, 40, 40)), sedan_cv((40, 90, 200)), sedan_cv((190, 194, 200)), bakkie_cv((240, 240, 236), 0)]):
        im = finish(cv, -90)
        im, sh = add_shadow(im, 2, 3)
        total += save_bin(im, 'xcar%d' % i, sh)
    total += save_bin(pothole(1, 22, 14), 'hole0')
    total += save_bin(pothole(2, 16, 11), 'hole1')
    im, sh = add_shadow(roadworks().img(), 2, 2)
    total += save_bin(im, 'works', sh)
    # animals sheet: goat f0,f1 ; cow f0,f1
    g = [goat_cv(f).img() for f in (0, 1)]
    gs = [shadow_ellipse(x, 4, 13, 21, 18) for x in g]
    im, sh, fw, fh = sheet(list(zip(g, gs)))
    total += save_bin(im, 'goat', sh)
    cw = [cow_cv(f).img() for f in (0, 1)]
    cs = [shadow_ellipse(x, 5, 19, 32, 26) for x in cw]
    im, sh, fw, fh = sheet(list(zip(cw, cs)))
    total += save_bin(im, 'cow', sh)
    # people sheet: 6 variants (rows) x 4 poses (cols)
    fr = []
    for v in range(6):
        for p in range(4):
            pi = person_cv(v, p).img()
            fr.append((pi, shadow_ellipse(pi, 3, 22, 14, 26)))
    im, sh, fw, fh = sheet(fr, 4)
    total += save_bin(im, 'people', sh)
    print('person frame', fw, fh)
    im, sh, fw, fh = sheet([(bubble(k).img(), None) for k in range(3)])
    total += save_bin(im, 'bubbles')
    for i, (name, cv) in enumerate([('tree0', jacaranda(3)), ('tree1', jacaranda(8)), ('tree2', jacaranda(5, True))]):
        im, sh = add_shadow(cv.img(), 5, 4)
        total += save_bin(im, name, sh)
    for name, cv, d in [('stall', fruit_stall(), 3), ('mielie', mielie_stand(), 2), ('kiosk', kiosk(), 3), ('bin', bin_cv(), 2)]:
        im, sh = add_shadow(cv.img(), d, d)
        total += save_bin(im, name, sh)
    fr = []
    for s in range(3):
        ri = robot_cv(s).img()
        fr.append((ri, shadow_ellipse(ri, 2, 30, 10, 34)))
    im, sh, fw, fh = sheet(fr)
    total += save_bin(im, 'robot', sh)
    im, sh, fw, fh = sheet([(puff(f).img(), None) for f in range(4)])
    total += save_bin(im, 'puff')
    total += save_bin(spark().img(), 'spark')
    total += save_bin(coin().img(), 'coin')
    total += save_bin(warn().img(), 'warn')
    total += save_bin(arrow_left().img(), 'arrowl')
    print('road art bytes', total)


if __name__ == '__main__':
    main()
