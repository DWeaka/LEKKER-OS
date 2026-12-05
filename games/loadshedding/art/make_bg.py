"""Parallax background layers (lit + power-off variants) for Lekker Load Shedding Dash."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa


def periodic_noise(w, seed, terms):
    r = rnd(seed)
    xs = np.arange(w)
    y = np.zeros(w)
    for per, amp in terms:
        ph = r.random() * 2 * math.pi
        y += amp * np.sin(2 * math.pi * xs * per / w + ph)
    return y


# ------------------------------------------------------------------ sky
def sky(lit=True):
    W, H = 256, SKY_H
    stops = [(0, (30, 16, 62)), (0.28, (78, 30, 104)), (0.52, (166, 54, 108)),
             (0.72, (232, 100, 78)), (0.88, (255, 160, 80)), (1, (255, 196, 110))]
    im = grad_img(W, H, stops)
    # sun low on the right
    sx, sy, sr = 204, 72, 16
    comp(im, blur_layer(im.size, lambda d: d.ellipse([sx - 70, sy - 46, sx + 70, sy + 46], fill=(255, 190, 90, 120)), 24))
    comp(im, blur_layer(im.size, lambda d: d.ellipse([sx - 34, sy - 30, sx + 34, sy + 30], fill=(255, 220, 140, 170)), 10))
    b, d = big(W, H)
    d.ellipse([(sx - sr) * S, (sy - sr) * S, (sx + sr) * S, (sy + sr) * S], fill=(255, 236, 170, 255))
    d.ellipse([(sx - sr + 4) * S, (sy - sr + 3) * S, (sx + sr - 3) * S, (sy + sr - 4) * S], fill=(255, 248, 210, 255))
    comp(im, down(b))
    # long streaky clouds lit from below
    r = rnd(11)
    clouds = [(20, 30, 90, 5), (110, 22, 120, 4), (150, 46, 110, 5), (-10, 58, 120, 6), (60, 72, 90, 4), (180, 70, 90, 4),
              (210, 36, 70, 3)]
    b, d = big(W, H)
    for cx, cy, cw, ch in clouds:
        base = lerpc((120, 50, 110), (210, 90, 100), cy / 80)
        under = lerpc((240, 120, 120), (255, 190, 120), cy / 80)
        for k in range(5):
            ox = r.randint(-10, 10)
            oy = r.randint(-1, 2)
            w2 = cw * r.uniform(0.4, 0.8)
            d.rounded_rectangle([(cx + ox) * S, (cy + oy) * S, (cx + ox + w2) * S, (cy + oy + ch) * S], radius=ch * S // 2,
                                fill=base + (230,))
        d.rounded_rectangle([(cx + 6) * S, (cy + ch - 2) * S, (cx + cw - 10) * S, (cy + ch) * S], radius=S * 2, fill=under + (255,))
    comp(im, down(b).filter(ImageFilter.GaussianBlur(0.4)))
    # birds
    b, d = big(W, H)
    for bx, by in [(60, 40), (68, 44), (75, 38), (140, 28)]:
        d.line([(bx * S, by * S), ((bx + 3) * S, (by + 2) * S), ((bx + 6) * S, by * S)], fill=(40, 20, 50, 255), width=S)
    comp(im, down(b))
    if not lit:
        im = night(im, (0.42, 0.36, 0.56), (6, 6, 20))
        # stars
        r = rnd(5)
        px = im.load()
        for _ in range(70):
            x, y = r.randrange(W), r.randrange(0, 70)
            v = r.randint(150, 255)
            px[x, y] = (v, v, min(255, v + 20), 255)
            if r.random() < 0.15 and x + 1 < W:
                px[x + 1, y] = (v // 2, v // 2, v // 2 + 20, 255)
    return im.convert('RGB')


# ------------------------------------------------------------------ hills
def hills(lit=True):
    W, H = HILLS_W, HILLS_H
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    b, d = big(W, H)
    far = 22 + periodic_noise(W, 1, [(2, 5), (5, 3), (11, 1.5)])
    # far ridge
    pts = [(0, H * S)] + [(x * S, far[x] * S) for x in range(W)] + [(W * S, far[0] * S), (W * S, H * S)]
    d.polygon(pts, fill=(132, 72, 122, 255))
    # mine dump (flat top) on far ridge
    d.polygon([(300 * S, 40 * S), (322 * S, 17 * S), (378 * S, 17 * S), (402 * S, 40 * S)], fill=(150, 86, 116, 255))
    d.polygon([(322 * S, 17 * S), (378 * S, 17 * S), (380 * S, 19 * S), (321 * S, 19 * S)], fill=(210, 130, 120, 255))
    # water tower
    d.rectangle([84 * S, 16 * S, 86 * S, 32 * S], fill=(96, 54, 98, 255))
    d.rectangle([90 * S, 16 * S, 92 * S, 32 * S], fill=(96, 54, 98, 255))
    d.polygon([(78 * S, 8 * S), (98 * S, 8 * S), (92 * S, 17 * S), (84 * S, 17 * S)], fill=(96, 54, 98, 255))
    d.rectangle([80 * S, 5 * S, 96 * S, 8 * S], fill=(96, 54, 98, 255))
    # near ridge
    near = 36 + periodic_noise(W, 2, [(3, 4), (7, 2), (13, 1)])
    pts = [(0, H * S)] + [(x * S, near[x] * S) for x in range(W)] + [(W * S, near[0] * S), (W * S, H * S)]
    d.polygon(pts, fill=(86, 46, 96, 255))
    # pylons along the near ridge with sagging cables (period 128 so the layer tiles)
    tops = []
    for k in range(4):
        px = 40 + k * 128
        gy = near[px] + 1
        ty = gy - 26
        tops.append((px, ty))
        c = (52, 28, 64, 255)
        d.line([((px - 6) * S, gy * S), (px * S, ty * S), ((px + 6) * S, gy * S)], fill=c, width=S)
        for j in range(1, 5):
            yy = ty + (gy - ty) * j / 5
            hw = 6 * j / 5
            d.line([((px - hw) * S, yy * S), ((px + hw) * S, yy * S)], fill=c, width=max(1, S // 2))
            d.line([((px - hw) * S, yy * S), ((px + hw * 0.8) * S, (yy + 5) * S)], fill=c, width=max(1, S // 2))
        d.line([((px - 8) * S, (ty + 4) * S), ((px + 8) * S, (ty + 4) * S)], fill=c, width=S)
        d.line([((px - 6) * S, (ty + 9) * S), ((px + 6) * S, (ty + 9) * S)], fill=c, width=S)
    for k in range(4):
        x0, y0 = tops[k]
        x1, y1 = tops[(k + 1) % 4]
        if k == 3:
            x1 += W
        for off, arm in ((4, 8), (9, 6)):
            pts = []
            for i in range(41):
                t = i / 40
                x = x0 + (x1 - x0) * t
                y = y0 + off + (y1 - y0) * t + 6 * math.sin(math.pi * t)
                pts.append((x * S, y * S))
            for sgn in (-1, 1):
                d.line([(p[0] + sgn * arm * S, p[1]) for p in pts], fill=(60, 30, 66, 200), width=max(1, S // 2))
            if k == 3:
                for sgn in (-1, 1):
                    d.line([(p[0] - W * S + sgn * arm * S, p[1]) for p in pts], fill=(60, 30, 66, 200), width=max(1, S // 2))
    # elevated highway along the bottom with pillars
    hy = 47
    d.rectangle([0, hy * S, W * S, (hy + 4) * S], fill=(70, 38, 80, 255))
    d.rectangle([0, (hy - 1) * S, W * S, hy * S], fill=(150, 90, 120, 255))
    for x in range(8, W, 32):
        d.rectangle([x * S, (hy + 4) * S, (x + 3) * S, H * S], fill=(62, 34, 74, 255))
    # rim light on ridges from the sun
    comp(im, down(b))
    px = im.load()
    for x in range(W):
        for yy in (int(far[x]), int(near[x])):
            if 0 <= yy < H and px[x, yy][3] > 0:
                c = px[x, yy]
                px[x, yy] = lerpc(c, (255, 170, 120, 255), 0.45)
    # township lights on the slopes
    r = rnd(7)
    lights = []
    for _ in range(80):
        x = r.randrange(2, W - 2)
        y = r.uniform(near[x] + 3, hy - 2)
        lights.append((x, int(y)))
    if lit:
        for x, y in lights:
            col = r.choice([(255, 220, 130), (255, 200, 100), (255, 240, 190)])
            px[x, y] = col + (255,)
    else:
        im = night(im, (0.34, 0.32, 0.50), (4, 4, 14))
        px = im.load()
        # a handful of homes with solar/inverters still glowing
        for x, y in lights[::9]:
            px[x, y] = (255, 210, 120, 255)
    # cell mast red light
    px[204, int(near[204]) - 12] = (255, 60, 60, 255)
    for yy in range(int(near[204]) - 11, int(near[204])):
        px[204, yy] = (50, 26, 60, 255) if not lit else (60, 30, 70, 255)
    return harden(im)


# ------------------------------------------------------------------ houses
BRICK = (170, 86, 56)
BRICK_SH = (128, 62, 56)


def brick_wall(d, x0, y0, x1, y1, base=BRICK, seed=0, s=S):
    r = rnd(seed)
    d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=base + (255,))
    bh = 2.5
    row = 0
    y = y0
    while y < y1:
        off = 0 if row % 2 == 0 else 3
        x = x0 - off
        while x < x1:
            c = shade(base, r.uniform(0.82, 1.12))
            d.rectangle([max(x0, x) * s, y * s, min(x1, x + 5.4) * s, min(y1, y + bh - 0.6) * s], fill=c + (255,))
            x += 6
        y += bh
        row += 1


def window(d, x, y, w, h, lit, bars=True, s=S, curtain=None):
    frame = (232, 226, 210)
    d.rectangle([(x - 1) * s, (y - 1) * s, (x + w + 1) * s, (y + h + 1) * s], fill=frame + (255,))
    if lit:
        d.rectangle([x * s, y * s, (x + w) * s, (y + h) * s], fill=(255, 196, 92, 255))
        d.rectangle([(x + 1) * s, (y + 1) * s, (x + w - 1) * s, (y + h * 0.6) * s], fill=(255, 226, 150, 255))
        if curtain:
            d.rectangle([x * s, y * s, (x + w * 0.28) * s, (y + h) * s], fill=curtain + (255,))
            d.rectangle([(x + w * 0.72) * s, y * s, (x + w) * s, (y + h) * s], fill=curtain + (255,))
    else:
        d.rectangle([x * s, y * s, (x + w) * s, (y + h) * s], fill=(58, 52, 86, 255))
        d.polygon([(x * s, (y + h) * s), ((x + w * 0.5) * s, y * s), ((x + w * 0.75) * s, y * s), ((x + w * 0.25) * s, (y + h) * s)],
                  fill=(84, 74, 112, 255))
    d.line([((x + w / 2) * s, y * s), ((x + w / 2) * s, (y + h) * s)], fill=frame + (255,), width=max(1, s // 2))
    if bars:
        bc = (40, 30, 34, 255)
        for i in range(1, 4):
            bx = x + w * i / 4
            d.line([(bx * s, y * s), (bx * s, (y + h) * s)], fill=bc, width=max(1, s // 2))
        d.line([(x * s, (y + h / 2) * s), ((x + w) * s, (y + h / 2) * s)], fill=bc, width=max(1, s // 2))
        # diamond burglar-bar motif
        cx, cy = x + w / 2, y + h / 2
        d.polygon([(cx * s, (cy - 2) * s), ((cx + 2) * s, cy * s), (cx * s, (cy + 2) * s), ((cx - 2) * s, cy * s)], outline=bc)


def window_glow(im, x, y, w, h):
    comp(im, blur_layer(im.size, lambda d: d.rectangle([x - 2, y - 2, x + w + 2, y + h + 2], fill=(255, 180, 80, 110)), 4))


def hip_roof(d, x0, x1, ytop, ybase, col, s=S):
    w = x1 - x0
    d.polygon([((x0 - 4) * s, ybase * s), ((x0 + w * 0.25) * s, ytop * s), ((x1 - w * 0.25) * s, ytop * s), ((x1 + 4) * s, ybase * s)],
              fill=col + (255,))
    # tile rows
    for yy in np.arange(ytop + 2, ybase, 2.2):
        t = (yy - ytop) / (ybase - ytop)
        xa = x0 + w * 0.25 - (w * 0.25 + 4) * t
        xb = x1 - w * 0.25 + (w * 0.25 + 4) * t
        d.line([(xa * s, yy * s), (xb * s, yy * s)], fill=shade(col, 0.78) + (255,), width=max(1, s // 2))
    # sunlit right hip
    d.polygon([((x1 - w * 0.25) * s, ytop * s), ((x1 + 4) * s, ybase * s), ((x1 - w * 0.12) * s, ybase * s)],
              fill=lerpc(col, (255, 150, 90), 0.45) + (255,))
    d.line([((x0 + w * 0.25) * s, ytop * s), ((x1 - w * 0.25) * s, ytop * s)], fill=(255, 170, 110, 255), width=s)
    d.rectangle([(x0 - 4) * s, ybase * s, (x1 + 4) * s, (ybase + 1) * s], fill=(70, 40, 50, 255))
    d.rectangle([x0 * s, (ybase + 1) * s, x1 * s, (ybase + 3) * s], fill=(90, 40, 50, 150))


def houses(lit=True):
    W, H = HOUSES_W, HOUSES_H
    GY = 92  # yard ground line (local)
    b, d = big(W, H)
    glows = []
    # yards: grass/dirt band across whole width (tiles)
    d.rectangle([0, (GY - 1) * S, W * S, H * S], fill=(96, 92, 56, 255))
    r = rnd(3)
    for _ in range(500):
        x = r.uniform(0, W)
        y = r.uniform(GY, H)
        d.line([(x * S, y * S), ((x + r.uniform(-1, 1)) * S, (y - r.uniform(1, 3)) * S)],
               fill=r.choice([(120, 120, 60, 255), (80, 84, 48, 255), (140, 120, 70, 255)]), width=S // 2)
    # overhead power line poles (period 192)
    for k in range(4):
        px = 96 + k * 192
        d.rectangle([(px - 1) * S, 20 * S, (px + 1) * S, GY * S], fill=(74, 50, 44, 255))
        d.rectangle([(px - 6) * S, 22 * S, (px + 6) * S, 23 * S], fill=(74, 50, 44, 255))

    # 1. face-brick bungalow with tiled hip roof
    x0, x1 = 8, 126
    brick_wall(d, x0, 50, x1, GY, BRICK, 1)
    hip_roof(d, x0, x1, 28, 50, (150, 56, 44))
    window(d, 20, 58, 22, 18, lit, curtain=(60, 130, 90))
    window(d, 86, 58, 22, 18, lit, curtain=(200, 80, 60))
    glows += [(20, 58, 22, 18), (86, 58, 22, 18)]
    d.rectangle([56 * S, 60 * S, 72 * S, GY * S], fill=(110, 60, 40, 255))  # door
    d.rectangle([56 * S, 60 * S, 72 * S, 62 * S], fill=(80, 40, 30, 255))
    d.ellipse([68 * S, 74 * S, 70 * S, 76 * S], fill=(230, 190, 80, 255))
    # security gate over door
    for i in range(5):
        d.line([((56 + i * 4) * S, 60 * S), ((56 + i * 4) * S, GY * S)], fill=(30, 26, 30, 255), width=S // 2)
    # satellite dish
    d.ellipse([104 * S, 30 * S, 116 * S, 42 * S], fill=(220, 214, 220, 255), outline=(100, 90, 110, 255), width=S // 2)
    d.line([(110 * S, 36 * S), (114 * S, 32 * S)], fill=(80, 70, 80, 255), width=S // 2)

    # 2. jacaranda tree
    tx = 160
    d.polygon([((tx - 3) * S, GY * S), ((tx - 1) * S, 50 * S), ((tx + 2) * S, 50 * S), ((tx + 4) * S, GY * S)], fill=(70, 40, 40, 255))
    d.line([(tx * S, 56 * S), ((tx - 14) * S, 42 * S)], fill=(70, 40, 40, 255), width=S * 2)
    d.line([(tx * S, 52 * S), ((tx + 16) * S, 38 * S)], fill=(70, 40, 40, 255), width=S * 2)
    rr = rnd(21)
    for layer, cols in enumerate([[(96, 52, 130), (110, 60, 150)], [(140, 84, 184), (156, 96, 200)], [(186, 126, 226), (210, 160, 240)]]):
        for _ in range(110 - layer * 30):
            cx = tx + rr.gauss(0, 13) + layer * 2
            cy = 34 + rr.gauss(0, 7) - layer * 2
            rad = rr.uniform(1.5, 3.2)
            col = rr.choice(cols)
            d.ellipse([(cx - rad) * S, (cy - rad) * S, (cx + rad) * S, (cy + rad) * S], fill=col + (255,))
    for _ in range(40):  # fallen blossoms
        cx = tx + rr.gauss(0, 18)
        cy = rr.uniform(GY, H - 2)
        d.ellipse([cx * S, cy * S, (cx + 1.5) * S, (cy + 1) * S], fill=(176, 112, 214, 255))

    # 3. corrugated-iron roof house, pastel turquoise
    x0, x1 = 196, 300
    d.rectangle([x0 * S, 52 * S, x1 * S, GY * S], fill=(96, 170, 168, 255))
    d.rectangle([x0 * S, 52 * S, (x0 + 3) * S, GY * S], fill=(70, 130, 140, 255))
    d.polygon([((x0 - 5) * S, 54 * S), ((x0 + 10) * S, 38 * S), ((x1 - 4) * S, 38 * S), ((x1 + 6) * S, 54 * S)], fill=(150, 150, 160, 255))
    for xx in range(x0 - 3, x1 + 6, 3):
        d.line([(xx * S, 54 * S), ((xx + 3) * S, 38 * S)], fill=(118, 116, 132, 255), width=S // 2)
    d.line([((x0 + 10) * S, 38 * S), ((x1 - 4) * S, 38 * S)], fill=(255, 190, 140, 255), width=S)
    # rust patch + bricks holding roof down (very lekker)
    d.ellipse([230 * S, 42 * S, 246 * S, 48 * S], fill=(150, 90, 60, 255))
    for bx in (214, 262, 284):
        d.rectangle([bx * S, 36 * S, (bx + 5) * S, 39 * S], fill=(170, 86, 56, 255))
    window(d, 208, 60, 20, 16, lit, curtain=(220, 180, 60))
    glows.append((208, 60, 20, 16))
    d.rectangle([240 * S, 60 * S, 254 * S, GY * S], fill=(200, 100, 60, 255))
    window(d, 266, 62, 16, 13, lit, bars=True)
    glows.append((266, 62, 16, 13))
    # green water tank on a stand
    d.rectangle([302 * S, 64 * S, 304 * S, GY * S], fill=(60, 50, 50, 255))
    d.rectangle([320 * S, 64 * S, 322 * S, GY * S], fill=(60, 50, 50, 255))
    d.rounded_rectangle([300 * S, 44 * S, 324 * S, 66 * S], radius=4 * S, fill=(40, 110, 70, 255))
    for yy in (50, 56, 62):
        d.line([(300 * S, yy * S), (324 * S, yy * S)], fill=(30, 86, 56, 255), width=S // 2)
    d.rectangle([318 * S, 44 * S, 324 * S, 66 * S], fill=(90, 150, 90, 255))

    # 4. double-storey face-brick with balcony (the neighbour with the inverter)
    x0, x1 = 336, 466
    brick_wall(d, x0, 26, x1, GY, (178, 96, 62), 4)
    hip_roof(d, x0, x1, 4, 26, (60, 60, 72))
    d.rectangle([(x0 - 2) * S, 56 * S, (x1 + 2) * S, 58 * S], fill=(220, 214, 200, 255))  # balcony slab
    for xx in range(x0, x1, 4):
        d.line([(xx * S, 47 * S), (xx * S, 56 * S)], fill=(40, 36, 40, 255), width=S // 2)
    d.line([(x0 * S, 47 * S), (x1 * S, 47 * S)], fill=(40, 36, 40, 255), width=S)
    INV = True  # this house always has lights
    window(d, 348, 32, 26, 14, True if INV else lit, curtain=(170, 60, 90))
    window(d, 420, 32, 26, 14, True, curtain=(60, 90, 170))
    window(d, 352, 64, 30, 18, True)
    window(d, 404, 64, 18, 18, True)
    window(d, 428, 64, 26, 18, True, curtain=(200, 160, 60))
    inv_glows = [(348, 32, 26, 14), (420, 32, 26, 14), (352, 64, 30, 18), (404, 64, 18, 18), (428, 64, 26, 18)]
    # solar panels on roof
    for k in range(3):
        xx = 380 + k * 13
        d.polygon([(xx * S, 14 * S), ((xx + 12) * S, 14 * S), ((xx + 10) * S, 22 * S), ((xx - 2) * S, 22 * S)], fill=(40, 60, 120, 255),
                  outline=(150, 170, 220, 255))

    # 5. spaza shop
    x0, x1 = 480, 562
    d.rectangle([x0 * S, 40 * S, x1 * S, GY * S], fill=(236, 200, 70, 255))
    d.rectangle([x0 * S, 40 * S, x1 * S, 46 * S], fill=(0, 120, 74, 255))
    d.rectangle([(x0 - 2) * S, 36 * S, (x1 + 2) * S, 40 * S], fill=(220, 214, 200, 255))
    d.rectangle([x0 * S, 76 * S, x1 * S, GY * S], fill=(0, 120, 74, 255))
    f = font('Black', 11 * S)
    d.text((521 * S, 55 * S), 'SPAZA', font=f, fill=(190, 40, 40, 255), anchor='mm')
    f2 = font('Bold', 5 * S)
    d.text((521 * S, 66 * S), 'BREAD * AIRTIME * ICE', font=f2, fill=(20, 60, 40, 255), anchor='mm')
    # serving hatch with grille
    d.rectangle([494 * S, 69 * S, 548 * S, 78 * S], fill=(255, 210, 120, 255) if lit else (50, 46, 70, 255))
    if lit:
        glows.append((494, 69, 54, 9))
    for xx in range(494, 549, 3):
        d.line([(xx * S, 69 * S), (xx * S, 78 * S)], fill=(40, 34, 30, 255), width=S // 2)
    # 6. aloe plants
    for ax, ah in ((572, 18), (590, 13)):
        for k in range(-3, 4):
            ang = k * 0.32
            d.polygon([(ax * S, GY * S), ((ax + math.sin(ang) * ah + 1.5) * S, (GY - math.cos(ang) * ah) * S),
                       ((ax + 2) * S, GY * S)], fill=(70, 120, 90, 255))
        d.line([(ax * S, (GY - ah) * S), ((ax + 1) * S, (GY - ah - 12) * S)], fill=(90, 70, 50, 255), width=S)
        d.ellipse([(ax - 2) * S, (GY - ah - 16) * S, (ax + 3) * S, (GY - ah - 9) * S], fill=(255, 110, 50, 255))

    # 7. RDP house, sunshine yellow with solar geyser
    x0, x1 = 610, 738
    d.rectangle([x0 * S, 48 * S, x1 * S, GY * S], fill=(232, 196, 120, 255))
    d.rectangle([x0 * S, 48 * S, (x0 + 4) * S, GY * S], fill=(190, 150, 100, 255))
    d.polygon([((x0 - 4) * S, 50 * S), ((x0 + 30) * S, 32 * S), ((x1 - 30) * S, 32 * S), ((x1 + 4) * S, 50 * S)], fill=(110, 70, 70, 255))
    d.line([((x0 + 30) * S, 32 * S), ((x1 - 30) * S, 32 * S)], fill=(255, 170, 110, 255), width=S)
    d.polygon([(690 * S, 34 * S), (716 * S, 34 * S), (720 * S, 42 * S), (686 * S, 42 * S)], fill=(40, 60, 120, 255), outline=(150, 170, 220, 255))
    d.rounded_rectangle([690 * S, 28 * S, 716 * S, 33 * S], radius=2 * S, fill=(220, 220, 220, 255))
    window(d, 622, 58, 22, 16, lit, curtain=(0, 120, 74))
    glows.append((622, 58, 22, 16))
    d.rectangle([660 * S, 58 * S, 676 * S, GY * S], fill=(0, 90, 140, 255))
    window(d, 696, 58, 22, 16, lit, curtain=(200, 60, 60))
    glows.append((696, 58, 22, 16))
    # washing line in the yard
    d.line([(742 * S, 60 * S), (742 * S, GY * S)], fill=(90, 80, 70, 255), width=S)
    d.line([(764 * S, 60 * S), (764 * S, GY * S)], fill=(90, 80, 70, 255), width=S)
    d.line([(742 * S, 62 * S), (764 * S, 64 * S)], fill=(200, 200, 200, 255), width=S // 2)
    for cx, col in ((746, (0, 120, 74)), (752, (255, 184, 28)), (758, (224, 60, 49))):
        d.rectangle([cx * S, 63 * S, (cx + 5) * S, 72 * S], fill=col + (255,))

    # overhead cables across the top (drawn last so they are in front)
    for k in range(4):
        xa = 96 + k * 192
        xb = xa + 192
        for off in (0, 3):
            pts = []
            for i in range(49):
                t = i / 48
                pts.append(((xa + (xb - xa) * t) * S, (23 + off + 7 * math.sin(math.pi * t)) * S))
            d.line(pts, fill=(40, 26, 36, 255), width=S)
            if xb > W:
                d.line([(p[0] - W * S, p[1]) for p in pts], fill=(40, 26, 36, 255), width=S)
    im = down(b)
    # long dusk shadows to the left of houses in the yard
    if lit:
        for gx, gy, gw, gh in glows:
            window_glow(im, gx, gy, gw, gh)
        for gx, gy, gw, gh in inv_glows:
            window_glow(im, gx, gy, gw, gh)
        im = harden(im)
    else:
        im = harden(im)
        im = night(im)
        # re-draw the inverter house windows (still lit) and a candle in the spaza
        b2, d2 = big(W, H)
        window(d2, 348, 32, 26, 14, True, curtain=(170, 60, 90))
        window(d2, 420, 32, 26, 14, True, curtain=(60, 90, 170))
        window(d2, 352, 64, 30, 18, True)
        window(d2, 404, 64, 18, 18, True)
        window(d2, 428, 64, 26, 18, True, curtain=(200, 160, 60))
        lay = down(b2)
        comp(im, lay)
        for gx, gy, gw, gh in inv_glows:
            window_glow(im, gx, gy, gw, gh)
        # candle-lit spaza hatch (dim orange)
        b3, d3 = big(W, H)
        d3.rectangle([494 * S, 69 * S, 548 * S, 78 * S], fill=(120, 60, 30, 255))
        d3.ellipse([519 * S, 71 * S, 523 * S, 76 * S], fill=(255, 200, 90, 255))
        for xx in range(494, 549, 3):
            d3.line([(xx * S, 69 * S), (xx * S, 78 * S)], fill=(20, 16, 20, 255), width=S // 2)
        comp(im, down(b3))
        im = harden(im)
    return im


# ------------------------------------------------------------------ street (walls + pavement)
def street(lit=True):
    W, H = STREET_W, STREET_H
    WT, WB = 16, 50          # wall top / wall base (local)
    PV, KB = 50, 73          # pavement top, kerb top
    b, d = big(W, H)
    r = rnd(9)
    # pavement: grass verge with a worn sandy path
    d.rectangle([0, PV * S, W * S, KB * S], fill=(104, 112, 58, 255))
    d.rectangle([0, (PV + 7) * S, W * S, (KB - 3) * S], fill=(186, 146, 96, 255))
    for _ in range(900):
        x = r.uniform(0, W)
        y = r.uniform(PV, KB)
        on_path = PV + 7 < y < KB - 3
        if on_path:
            c = r.choice([(170, 130, 84), (200, 160, 110), (160, 120, 80)])
            d.ellipse([x * S, y * S, (x + r.uniform(0.6, 1.6)) * S, (y + r.uniform(0.4, 1)) * S], fill=c + (255,))
        else:
            c = r.choice([(130, 140, 64), (84, 96, 48), (150, 150, 80), (110, 124, 56)])
            d.line([(x * S, y * S), ((x + r.uniform(-1, 1)) * S, (y - r.uniform(1, 3)) * S)], fill=c + (255,), width=S // 2)
    # kerb + road
    d.rectangle([0, KB * S, W * S, (KB + 4) * S], fill=(176, 170, 164, 255))
    d.rectangle([0, KB * S, W * S, (KB + 1) * S], fill=(220, 214, 206, 255))
    d.rectangle([0, (KB + 4) * S, W * S, H * S], fill=(58, 54, 66, 255))
    for _ in range(300):
        x = r.uniform(0, W)
        y = r.uniform(KB + 4, H)
        c = r.choice([(70, 66, 80), (48, 46, 56), (84, 78, 90)])
        d.point((x * S, y * S), fill=c + (255,))
    for x in range(0, W, 32):
        d.rectangle([x * S, (H - 2) * S, (x + 16) * S, H * S], fill=(250, 220, 90, 255))

    # ---- walls ----
    def coping(x0, x1, y):
        d.rectangle([(x0 - 1) * S, (y - 2) * S, (x1 + 1) * S, y * S], fill=(200, 190, 180, 255))
        d.rectangle([(x0 - 1) * S, (y - 2) * S, (x1 + 1) * S, (y - 1.4) * S], fill=(255, 200, 150, 255))

    def spikes(x0, x1, y, h=6, gap=4, col=(30, 40, 36)):
        d.line([(x0 * S, (y - 2) * S), (x1 * S, (y - 2) * S)], fill=col + (255,), width=S)
        for x in np.arange(x0 + 1, x1, gap):
            d.line([(x * S, y * S), (x * S, (y - h) * S)], fill=col + (255,), width=S // 2 + 1)
            d.polygon([((x - 1) * S, (y - h) * S), (x * S, (y - h - 2.5) * S), ((x + 1) * S, (y - h) * S)], fill=col + (255,))

    # a) face-brick wall with spikes  (0..140)
    brick_wall(d, 0, WT + 6, 140, WB, BRICK, 31)
    coping(0, 140, WT + 6)
    spikes(0, 140, WT + 4)
    for px_ in (0, 46, 93, 138):  # pillars
        brick_wall(d, px_, WT + 1, px_ + 8, WB, (160, 80, 54), 32 + px_)
        d.rectangle([(px_ - 1) * S, (WT - 1) * S, (px_ + 9) * S, (WT + 1) * S], fill=(210, 200, 190, 255))
    # armed response sign
    d.polygon([(64 * S, 26 * S), (82 * S, 26 * S), (82 * S, 36 * S), (73 * S, 41 * S), (64 * S, 36 * S)], fill=(0, 70, 150, 255),
              outline=(250, 250, 250, 255))
    fs = font('Black', 4 * S)
    d.text((73 * S, 30 * S), '24HR', font=fs, fill=(255, 220, 60, 255), anchor='mm')
    d.text((73 * S, 35 * S), 'ARMED', font=font('Bold', 3 * S), fill=(255, 255, 255, 255), anchor='mm')

    # b) palisade fence with gate (140..300) - see-through
    c = (40, 70, 52)
    for x in np.arange(141, 300, 4.5):
        d.rectangle([x * S, (WT - 2) * S, (x + 2) * S, WB * S], fill=c + (255,))
        d.polygon([((x - 0.6) * S, (WT - 2) * S), ((x + 1) * S, (WT - 7) * S), ((x + 2.6) * S, (WT - 2) * S)], fill=c + (255,))
        d.line([((x + 1.6) * S, (WT - 1) * S), ((x + 1.6) * S, WB * S)], fill=(90, 130, 100, 255), width=max(1, S // 3))
    for yy in (WT + 2, WB - 6):
        d.rectangle([140 * S, yy * S, 300 * S, (yy + 2) * S], fill=c + (255,))
    brick_wall(d, 214, WT - 4, 224, WB, (160, 80, 54), 41)
    d.rectangle([213 * S, (WT - 6) * S, 225 * S, (WT - 4) * S], fill=(210, 200, 190, 255))
    # "Pasop vir die hond" sign
    d.rectangle([168 * S, 26 * S, 200 * S, 38 * S], fill=(250, 240, 200, 255), outline=(180, 30, 30, 255), width=S // 2)
    d.text((184 * S, 29.5 * S), 'PASOP VIR', font=font('Black', 4 * S), fill=(180, 30, 30, 255), anchor='mm')
    d.text((184 * S, 34.5 * S), 'DIE HOND!', font=font('Black', 4 * S), fill=(20, 20, 20, 255), anchor='mm')
    # c) vibracrete precast wall with electric fence (300..420)
    for k, x in enumerate(range(300, 420, 24)):
        d.rectangle([x * S, (WT + 2) * S, (x + 24) * S, WB * S], fill=(176, 168, 170, 255))
        for yy in range(WT + 4, WB, 6):
            d.rectangle([(x + 3) * S, yy * S, (x + 21) * S, (yy + 4) * S], fill=(156, 148, 152, 255))
            d.ellipse([(x + 9) * S, (yy + 0.5) * S, (x + 15) * S, (yy + 3.5) * S], fill=(140, 132, 138, 255))
        d.rectangle([x * S, (WT) * S, (x + 3) * S, WB * S], fill=(196, 188, 186, 255))
        d.rectangle([(x + 1) * S, (WT - 8) * S, (x + 2) * S, WT * S], fill=(60, 60, 66, 255))  # electric fence post
    for yy in (WT - 7, WT - 4, WT - 1):
        d.line([(300 * S, yy * S), (420 * S, yy * S)], fill=(150, 150, 160, 255), width=max(1, S // 3))
    d.rectangle([348 * S, (WT + 6) * S, 366 * S, (WT + 13) * S], fill=(255, 210, 0, 255))
    d.text((357 * S, (WT + 9.5) * S), 'DANGER', font=font('Black', 3 * S), fill=(0, 0, 0, 255), anchor='mm')
    # d) face-brick wall with tile coping (420..512)
    brick_wall(d, 420, WT + 4, 512, WB, (184, 96, 60), 51)
    d.rectangle([419 * S, (WT + 1) * S, 512 * S, (WT + 4) * S], fill=(150, 56, 44, 255))
    d.rectangle([419 * S, (WT + 1) * S, 512 * S, (WT + 2) * S], fill=(230, 130, 90, 255))
    d.rectangle([466 * S, 26 * S, 484 * S, 34 * S], fill=(230, 230, 220, 255))
    d.text((475 * S, 30 * S), 'No. 14', font=font('Bold', 4 * S), fill=(30, 30, 30, 255), anchor='mm')
    # wall base shadow line
    d.rectangle([0, (WB - 1) * S, W * S, WB * S], fill=(60, 40, 40, 255))
    # dusk sun rakes along the wall top: warm highlight
    im = down(b)
    # long shadow band at the base of the wall onto the verge
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([0, PV, W, PV + 5], fill=(40, 10, 60, 90))
    comp(im, sh.filter(ImageFilter.GaussianBlur(1.5)))
    if lit:
        # pools of light under the street lights at x=128 and x=384 (lamp heads hang to the right)
        for lx in (128 + 16, 384 + 16):
            comp(im, blur_layer(im.size, lambda dd: dd.ellipse([lx - 34, PV + 2, lx + 34, KB + 6], fill=(255, 210, 120, 120)), 6))
            comp(im, blur_layer(im.size, lambda dd: dd.ellipse([lx - 24, WT, lx + 24, WB + 4], fill=(255, 200, 110, 70)), 8))
        return harden(im)
    im = harden(im)
    return night(im)


# ------------------------------------------------------------------ street light pole sprite
def pole(lit=True):
    W, H = 36, 118
    b, d = big(W, H)
    c = (70, 68, 82, 255)
    cl = (150, 140, 160, 255)
    x = 6
    d.rectangle([(x - 2) * S, 100 * S, (x + 4) * S, H * S], fill=c)
    d.rectangle([x * S, 8 * S, (x + 2) * S, H * S], fill=c)
    d.rectangle([(x + 1.5) * S, 8 * S, (x + 2) * S, H * S], fill=cl)
    # crook arm
    d.arc([x * S, 2 * S, (x + 24) * S, 18 * S], 180, 270, fill=c, width=2 * S)
    d.line([((x + 12) * S, 2 * S), ((x + 24) * S, 2 * S)], fill=c, width=2 * S)
    # lamp head
    d.polygon([((x + 16) * S, 1 * S), ((x + 30) * S, 1 * S), ((x + 28) * S, 6 * S), ((x + 18) * S, 6 * S)], fill=(90, 88, 100, 255))
    if lit:
        d.ellipse([(x + 17) * S, 4 * S, (x + 29) * S, 9 * S], fill=(255, 244, 200, 255))
    else:
        d.ellipse([(x + 17) * S, 4 * S, (x + 29) * S, 9 * S], fill=(120, 120, 130, 255))
    # sticker / poster on pole
    d.rectangle([(x - 1) * S, 70 * S, (x + 3) * S, 78 * S], fill=(255, 184, 28, 255))
    im = harden(down(b))
    if not lit:
        im = night(im)
        px = im.load()
    return im


# ------------------------------------------------------------------ set pieces
def charge_shop(lit=True):
    """Container spaza with a phone-charging service = the charging point."""
    W, H = 108, 92
    b, d = big(W, H)
    # container body (green & gold)
    d.rectangle([4 * S, 18 * S, 104 * S, 90 * S], fill=(0, 112, 70, 255))
    for x in range(6, 104, 4):
        d.line([(x * S, 18 * S), (x * S, 90 * S)], fill=(0, 92, 58, 255), width=S // 2)
    d.rectangle([4 * S, 18 * S, 7 * S, 90 * S], fill=(0, 80, 50, 255))
    d.rectangle([101 * S, 18 * S, 104 * S, 90 * S], fill=(120, 200, 140, 255))  # sunlit edge
    # roof sign board
    d.rounded_rectangle([0, 0, 108 * S, 20 * S], radius=3 * S, fill=(255, 184, 28, 255) if lit else (110, 90, 60, 255),
                        outline=(40, 30, 20, 255), width=S)
    d.text((54 * S, 7 * S), 'PHONE CHARGING', font=font('Black', 8 * S), fill=(20, 40, 30, 255), anchor='mm')
    d.text((54 * S, 15 * S), 'R5 - SHARP SHARP!', font=font('Bold', 5 * S), fill=(180, 30, 30, 255), anchor='mm')
    # hatch
    hatch = (255, 220, 140, 255) if lit else (40, 40, 60, 255)
    d.rectangle([14 * S, 30 * S, 94 * S, 62 * S], fill=hatch)
    if lit:
        d.rectangle([14 * S, 30 * S, 94 * S, 40 * S], fill=(255, 238, 190, 255))
    # awning
    for i in range(10):
        col = (224, 60, 49, 255) if i % 2 == 0 else (250, 250, 247, 255)
        d.polygon([((10 + i * 9) * S, 24 * S), ((19 + i * 9) * S, 24 * S), ((19 + i * 9) * S, 30 * S), ((10 + i * 9) * S, 30 * S)], fill=col)
    # shelf with phones on charge (screens glowing) + multiplug
    d.rectangle([14 * S, 50 * S, 94 * S, 53 * S], fill=(120, 80, 50, 255))
    for k in range(6):
        px = 20 + k * 12
        d.rounded_rectangle([px * S, 41 * S, (px + 6) * S, 50 * S], radius=S, fill=(30, 30, 40, 255))
        scr = (120, 220, 255, 255) if lit else (20, 20, 30, 255)
        d.rectangle([(px + 1) * S, 42 * S, (px + 5) * S, 48 * S], fill=scr)
        if lit:
            d.rectangle([(px + 2) * S, 46 * S, (px + 4) * S, 47 * S], fill=(80, 255, 120, 255))
        d.line([((px + 3) * S, 50 * S), ((px + 3) * S, 56 * S), (54 * S, 58 * S)], fill=(20, 20, 20, 255), width=S // 2)
    d.rounded_rectangle([40 * S, 56 * S, 68 * S, 61 * S], radius=S, fill=(240, 240, 240, 255))
    d.ellipse([62 * S, 57 * S, 65 * S, 60 * S], fill=(255, 60, 60, 255) if lit else (90, 40, 40, 255))
    # grille
    for x in range(14, 95, 4):
        d.line([(x * S, 30 * S), (x * S, 62 * S)], fill=(30, 30, 34, 255), width=S // 2)
    # counter
    d.rectangle([10 * S, 62 * S, 98 * S, 66 * S], fill=(200, 160, 110, 255))
    # hand-painted lettering
    d.text((54 * S, 74 * S), 'AIRTIME * DATA', font=font('Black', 6 * S), fill=(255, 214, 110, 255), anchor='mm')
    d.text((54 * S, 82 * S), 'ICE * COLD DRINKS', font=font('Bold', 5 * S), fill=(250, 250, 247, 255), anchor='mm')
    # big plug icon
    im = down(b)
    if lit:
        im2 = Image.new('RGBA', im.size, (0, 0, 0, 0))
        comp(im2, im)
        im = im2
    im = harden(im)
    if not lit:
        im = night(im)
    return im


def robot():
    """Traffic light that's out (always - classic). Also 'ROBOT OUT' board."""
    W, H = 34, 116
    b, d = big(W, H)
    c = (60, 60, 70, 255)
    d.rectangle([14 * S, 20 * S, 18 * S, H * S], fill=c)
    d.rectangle([17 * S, 20 * S, 18 * S, H * S], fill=(140, 140, 150, 255))
    for k in range(9):  # black & white bands on pole
        if k % 2 == 0:
            d.rectangle([14 * S, (60 + k * 4) * S, 18 * S, (64 + k * 4) * S], fill=(230, 230, 230, 255))
    d.rounded_rectangle([8 * S, 0, 24 * S, 38 * S], radius=2 * S, fill=(30, 30, 34, 255), outline=(240, 200, 30, 255), width=S)
    for i, col in enumerate([(90, 30, 30), (90, 76, 24), (24, 70, 40)]):
        d.ellipse([11 * S, (3 + i * 11.5) * S, 21 * S, (13 + i * 11.5) * S], fill=col + (255,))
        d.chord([11 * S, (3 + i * 11.5) * S, 21 * S, (13 + i * 11.5) * S], 200, 340, fill=shade(col, 1.4) + (255,))
    # "ROBOT OUT" hand-written board tied to the pole
    d.rectangle([0, 44 * S, 34 * S, 58 * S], fill=(240, 228, 196, 255), outline=(90, 60, 40, 255), width=S // 2)
    d.text((17 * S, 48 * S), 'ROBOT OUT', font=font('Black', 5 * S), fill=(200, 30, 30, 255), anchor='mm')
    d.text((17 * S, 54 * S), '4-WAY STOP', font=font('Bold', 4 * S), fill=(30, 30, 30, 255), anchor='mm')
    return harden(down(b))


def taxi():
    """Tiny distant minibus taxi with headlights (faces right)."""
    W, H = 20, 9
    b, d = big(W, H)
    d.rounded_rectangle([0, 1 * S, 19 * S, 7 * S], radius=2 * S, fill=(230, 226, 220, 255))
    d.rectangle([2 * S, 2 * S, 16 * S, 4 * S], fill=(60, 70, 90, 255))
    d.line([(0, 5 * S), (19 * S, 5 * S)], fill=(0, 120, 74, 255), width=S)
    d.ellipse([3 * S, 6 * S, 6 * S, 9 * S], fill=(20, 20, 20, 255))
    d.ellipse([13 * S, 6 * S, 16 * S, 9 * S], fill=(20, 20, 20, 255))
    d.rectangle([18 * S, 4 * S, 20 * S, 6 * S], fill=(255, 250, 200, 255))
    d.rectangle([0, 4 * S, 1 * S, 6 * S], fill=(255, 40, 40, 255))
    return harden(down(b))


def main():
    s_lit, s_dark = sky(True), sky(False)
    save(s_lit, 'sky')
    save(s_dark, 'sky_d')
    save(hills(True), 'hills')
    save(hills(False), 'hills_d')
    save(houses(True), 'houses')
    save(houses(False), 'houses_d')
    save(street(True), 'street')
    save(street(False), 'street_d')
    save(pole(True), 'pole')
    save(pole(False), 'pole_d')
    save(charge_shop(True), 'shop')
    save(charge_shop(False), 'shop_d')
    save(robot(), 'robot')
    save(taxi(), 'taxi')


if __name__ == '__main__':
    main()
