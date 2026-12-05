"""Lekker Springbok Kick - procedural art. Run: python -I art/make_art.py
Writes data/*.bin, source/art_gen.h, icon.bmp, cover.png, preview/art/*.png"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(GAME))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import lkassets as lk  # noqa: E402

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview', 'art')
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

GREEN = (0, 119, 73)
DGREEN = (0, 62, 38)
GOLD = (255, 184, 28)
GOLDL = (255, 214, 110)
WHITE = (250, 250, 247)
INK = (10, 22, 16)

HORIZON = 70          # screen row of the horizon in the stadium view (must match game.h)
PANO_W, PANO_H = 640, 106
gen = {}              # constants exported to source/art_gen.h


def save(img, name, preview=True):
    lk.save_img_bin(img, os.path.join(DATA, name + '.bin'))
    if preview:
        lk.ds_preview(img).save(os.path.join(PREV, name + '.png'))


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


def radial(w, h, cx, cy, r, power=2.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    return np.clip(1 - d, 0, 1) ** power


# =====================================================================================
# Stadium panorama (cylindrical skybox seen from the pitch, horizon at row HORIZON)
# =====================================================================================
def stand_top(x):
    c = abs(x - PANO_W / 2)
    t = min(1.0, max(0.0, (c - 120) / 170))
    top = 12 + 12 * (t ** 0.8)
    if 128 < c < 146:          # gap between end stand and side stands
        top = 30
    return int(top)


def crowd_layer(rng, w, h, light):
    """People texture: each person 2px wide, 3px tall (head + shirt)."""
    arr = np.zeros((h, w, 3))
    shirts = np.array([(0, 128, 72), (0, 98, 56), (24, 150, 86), (255, 192, 34), (238, 166, 20), (255, 214, 96),
                       (236, 236, 230), (26, 26, 28), (205, 52, 44), (34, 66, 160)], float)
    sw = np.array([.15, .13, .10, .14, .11, .07, .12, .08, .05, .05])
    skins = np.array([(92, 58, 38), (136, 92, 62), (186, 138, 98), (226, 186, 146), (62, 40, 30),
                      (255, 196, 40), (0, 120, 70)], float)
    kw = np.array([.22, .25, .17, .14, .12, .05, .05])
    for ry in range(0, h, 3):
        off = (ry // 3) % 2
        for cx in range(-off, w, 2):
            if rng.random() < 0.05:
                seat = (10, 40, 24) if rng.random() < .5 else (40, 32, 10)
                arr[ry:ry + 3, max(0, cx):cx + 2] = seat
                continue
            s = shirts[rng.choice(len(shirts), p=sw)]
            k = skins[rng.choice(len(skins), p=kw)]
            b = rng.uniform(0.75, 1.1)
            x0 = max(0, cx)
            arr[ry, x0:cx + 2] = k * b
            if ry + 1 < h:
                arr[ry + 1:ry + 3, x0:cx + 2] = s * b
            if ry + 2 < h:
                arr[ry + 2, x0:cx + 2] *= 0.72
    return arr * light[:, :, None] if light.ndim == 2 else arr * light


def make_pano():
    rng = np.random.default_rng(11)
    W, H = PANO_W, PANO_H
    img = np.zeros((H, W, 3))
    stops = [(0, (2, 5, 18)), (24, (8, 18, 48)), (44, (22, 38, 80)), (70, (40, 58, 100))]
    for y in range(H):
        for i in range(len(stops) - 1):
            if stops[i][0] <= y <= stops[i + 1][0]:
                t = (y - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                img[y] = np.array(stops[i][1]) * (1 - t) + np.array(stops[i + 1][1]) * t
                break
        else:
            img[y] = stops[-1][1]
    # stars
    for _ in range(70):
        x, y = rng.integers(0, W), rng.integers(0, 16)
        img[y, x] += rng.uniform(40, 120)
    # light dome / haze above the stadium
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dome = np.exp(-((yy - 30) / 18.0) ** 2) * (0.6 + 0.4 * np.cos((xx - W / 2) / W * math.pi))
    img += dome[:, :, None] * np.array([30, 42, 60])

    tops = np.array([stand_top(x) for x in range(W)])
    towers = [52, 196, 444, 588]
    # horizontal floodlight falloff for crowd lighting
    lightx = np.full(W, 0.62)
    for tx in towers:
        lightx += 0.38 * np.exp(-((np.arange(W) - tx) / 70.0) ** 2)
    lightx += 0.18 * np.exp(-((np.arange(W) - W / 2) / 120.0) ** 2)
    lightx = np.clip(lightx, 0, 1.12)

    upper = crowd_layer(rng, W, 30, np.ones((30, W)))
    lower = crowd_layer(rng, W, 37, np.ones((37, W)))
    for x in range(W):
        t = tops[x]
        # roof edge silhouette + underside
        img[t - 2:t, x] = (14, 16, 24)
        img[t:t + 5, x] = (22, 24, 34)
        if x % 6 == 0:
            img[t + 4, x] = (255, 240, 200)
        if x % 6 == 1:
            img[t + 4, x] = (180, 160, 120)
        # upper tier
        y0 = t + 5
        for y in range(y0, 40):
            depth = (y - y0) / max(1, 40 - y0)
            img[y, x] = upper[y - 12, x] * lightx[x] * (0.45 + 0.35 * depth)
        # fascia LED ribbon
        img[40:45, x] = (12, 12, 16)
        # lower tier
        for y in range(45, 82):
            depth = (y - 45) / 37
            img[y, x] = lower[y - 45, x] * lightx[x] * (0.72 + 0.36 * depth)
    # aisles / stairways
    for ax in range(23, W, 46):
        for x in (ax, ax + 1):
            for y in range(tops[x] + 5, 82):
                if 40 <= y < 45:
                    continue
                img[y, x] = (np.array((70, 70, 78)) if (y % 3) else np.array((40, 40, 46))) * lightx[x]
    # LED fascia ribbon text
    rib = Image.new('RGB', (W * 4, 5 * 4), (12, 12, 16))
    d = ImageDraw.Draw(rib)
    f = lk.font('Bold', 17)
    x = 0
    k = 0
    words = ['LEKKER BOKKE', 'AYOBA!', 'GREEN & GOLD', 'SHARP SHARP']
    while x < W * 4:
        col = GOLD if k % 2 == 0 else (60, 220, 120)
        d.text((x, 0), words[k % len(words)], font=f, fill=col)
        x += int(f.getlength(words[k % len(words)])) + 40
        d.ellipse([x - 26, 6, x - 16, 14], fill=(200, 200, 200))
        k += 1
    rib = np.array(rib.resize((W, 5), Image.LANCZOS)).astype(float)
    img[40:45] = rib
    # big screen in the end stand
    bx0, by0, bx1, by1 = 280, 15, 360, 38
    img[by0 - 1:by1 + 1, bx0 - 1:bx1 + 1] = (8, 8, 10)
    img[by0:by1, bx0:bx1] = (40, 44, 52)
    img[by0 + 2:by1 - 2, bx0 + 2:bx1 - 2] = (4, 14, 30)
    for y in range(by0 + 2, by1 - 2, 2):
        img[y, bx0 + 2:bx1 - 2] *= 0.8
    img[by1 + 1:by1 + 3, 318:322] = (30, 30, 36)
    gen['BIGSCREEN_X'] = bx0 + 2
    gen['BIGSCREEN_Y'] = by0 + 2
    gen['BIGSCREEN_W'] = bx1 - bx0 - 4
    gen['BIGSCREEN_H'] = by1 - by0 - 4
    # floodlight towers
    for tx in towers:
        top = 3
        rt = tops[tx]
        for y in range(top + 10, rt):
            spread = (y - top) * 0.06
            for sx in (-1, 1):
                xx_ = int(round(tx + sx * (3 + spread)))
                img[y, xx_] = (52, 56, 66)
            if (y - top) % 5 == 0:
                img[y, int(tx - 3 - spread):int(tx + 4 + spread)] = (44, 48, 58)
        img[top:top + 10, tx - 12:tx + 12] = (30, 32, 40)
    glowL = np.zeros((H, W))
    for tx in towers:
        glowL += radial(W, H, tx, 8, 46, 2.2) * 1.0
        glowL += radial(W, H, tx, 8, 16, 1.5) * 1.5
    img += glowL[:, :, None] * np.array([170, 190, 230])
    for tx in towers:
        top = 3
        for ly in range(3):
            for lx in range(5):
                x = tx - 10 + lx * 4
                y = top + 1 + ly * 3
                img[y:y + 2, x:x + 3] = (255, 255, 250)
    # perimeter LED ad boards (rows 82..90)
    boards = Image.new('RGB', (W * 4, 9 * 4))
    d = ImageDraw.Draw(boards)
    f = lk.font('Black', 26)
    ads = [('LEKKER STUDIOS', GREEN, GOLD), ('SHARP SHARP', (14, 14, 16), WHITE), ('AYOBA!', GOLD, DGREEN),
           ('BRAAI TIME', (20, 40, 130), WHITE), ('BOKKE!', GREEN, WHITE), ('HOWZIT', (14, 14, 16), GOLD),
           ('VUVU FM', (180, 40, 36), WHITE), ('JA-NEE', GOLD, (14, 14, 16))]
    x = 0
    i = 0
    while x < W * 4:
        txt, bg, fg = ads[i % len(ads)]
        wpx = int(f.getlength(txt)) + 60
        d.rectangle([x, 0, x + wpx, 36], fill=bg)
        d.rectangle([x, 0, x + wpx, 3], fill=tuple(min(255, c + 60) for c in bg))
        d.text((x + 30, 18), txt, font=f, fill=fg, anchor='lm')
        d.rectangle([x + wpx - 2, 0, x + wpx, 36], fill=(5, 5, 5))
        x += wpx
        i += 1
    img[82:91] = np.array(boards.resize((W, 9), Image.LANCZOS)).astype(float)
    # in-goal grass beyond the dead ball line (in shadow)
    for y in range(91, H):
        t = (y - 91) / (H - 91)
        img[y] = np.array((10, 46, 24)) * (1 - t) + np.array((16, 66, 34)) * t
        img[y] *= (0.9 + 0.1 * ((np.arange(W) // 24) % 2))[:, None]
    # shadow under the ad boards
    img[91] *= 0.55
    img[92] *= 0.75
    # flag positions for animated crowd flags
    flags = []
    for i in range(36):
        x = int(rng.integers(8, W - 12))
        if 274 < x < 366:
            continue
        upper_t = rng.random() < 0.35 and tops[x] + 8 < 36
        y = int(rng.integers(tops[x] + 8, 37)) if upper_t else int(rng.integers(50, 74))
        flags.append((x, y, int(rng.integers(0, 3)), int(rng.integers(0, 4))))
    gen['flags'] = flags
    return to_img(img)


# =====================================================================================
# Rugby ball - tumbling frames (seen from behind, end over end) + big ball on tee
# =====================================================================================
def shade_ball(im, cx, cy, rx, ry):
    a = np.array(im).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    nx = (xx - cx) / rx
    ny = (yy - cy) / ry
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    L = np.array([-0.45, -0.6, 0.66])
    L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    shade = 0.42 + 0.68 * diff
    a[:, :, :3] *= shade[:, :, None]
    # rim light (stadium lights from behind)
    rim = np.clip(1 - nz, 0, 1) ** 3 * 60
    a[:, :, :3] += rim[:, :, None] * np.array([0.7, 0.8, 1.0])
    # specular
    spec = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1) ** 24 * 255
    a[:, :, :3] += spec[:, :, None]
    a[:, :, :3] = np.clip(a[:, :, :3], 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def ball_frame(phi, size=32, S=8):
    W = size * S
    L = 0.92 * W
    Bw = 0.62 * W
    cx = cy = W / 2
    a = 0.5 * math.sqrt((L * math.cos(phi)) ** 2 + (Bw * math.sin(phi)) ** 2)
    b = Bw / 2
    mask = Image.new('L', (W, W), 0)
    ImageDraw.Draw(mask).ellipse([cx - b, cy - a, cx + b, cy + a], fill=255)
    col = Image.new('RGBA', (W, W), (246, 246, 240, 255))
    d = ImageDraw.Draw(col)
    # green tips
    tip = L / 2 * math.cos(phi)
    tr = Bw * 0.34
    for s in (-1, 1):
        ty = cy + s * tip
        d.ellipse([cx - tr, ty - tr * (0.55 + 0.45 * abs(math.sin(phi))), cx + tr, ty + tr * (0.55 + 0.45 * abs(math.sin(phi)))],
                  fill=(0, 132, 74))
    # gold band round the middle
    bv = max(3, b * abs(math.sin(phi)))
    for k, c in ((0, (255, 188, 30)), (1, (0, 110, 62))):
        wdt = S * (2.6 if k == 0 else 0.9)
        off = (-1 if k else 0) * S * 2.2
        d.ellipse([cx - b - 4, cy - bv + off, cx + b + 4, cy + bv + off], outline=c, width=int(wdt))
    # seam along the long axis
    d.line([(cx + b * 0.15, cy - a), (cx + b * 0.15, cy + a)], fill=(150, 150, 150), width=int(S * 0.6))
    col = shade_ball(col, cx, cy, b, a)
    out = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ol = Image.new('RGBA', (W, W), INK + (255,))
    big = mask.filter(ImageFilter.MaxFilter(int(S * 1.6) | 1))
    out.paste(ol, (0, 0), big)
    out.paste(col, (0, 0), mask)
    return out.resize((size, size), Image.LANCZOS)


def make_ball_frames():
    n = 8
    sheet = Image.new('RGBA', (32 * n, 32), (0, 0, 0, 0))
    for k in range(n):
        fr = ball_frame(k * math.pi / n)
        sheet.alpha_composite(fr, (32 * k, 0))
    return sheet


def make_tee_ball():
    """Big upright ball standing on the tee, as seen from behind/above (bottom screen)."""
    S = 6
    w, h = 64, 84
    W, H = w * S, h * S
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cx, cy = W / 2, H * 0.47
    rx, ry = W * 0.40, H * 0.44
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    col = Image.new('RGBA', (W, H), (246, 246, 240, 255))
    d = ImageDraw.Draw(col)
    d.ellipse([cx - rx * 0.7, cy - ry - rx * 0.2, cx + rx * 0.7, cy - ry + rx * 0.75], fill=(0, 132, 74))
    d.ellipse([cx - rx * 0.7, cy + ry - rx * 0.75, cx + rx * 0.7, cy + ry + rx * 0.2], fill=(0, 132, 74))
    for off, c, wd in ((0, (255, 188, 30), 3.2), (-4.5, (0, 110, 62), 1.2), (4.5, (0, 110, 62), 1.2)):
        d.arc([cx - rx - 10, cy - ry * 0.25 + off * S, cx + rx + 10, cy + ry * 0.25 + off * S], 0, 180,
              fill=c, width=int(wd * S))
    # seams + laces
    for sx in (-0.18, 0.18):
        d.arc([cx + sx * rx - rx * 0.9, cy - ry, cx + sx * rx + rx * 0.9, cy + ry], 70 if sx > 0 else -110,
              110 if sx > 0 else -70, fill=(160, 160, 160), width=S)
    for k in range(5):
        y = cy - ry * 0.55 + k * S * 3.2
        d.line([(cx - S * 2.6, y), (cx + S * 2.6, y)], fill=(250, 250, 250), width=int(S * 1.2))
        d.line([(cx - S * 2.6, y + S * 0.8), (cx + S * 2.6, y + S * 0.8)], fill=(120, 120, 120), width=int(S * 0.4))
    # tiny emblem print
    f = lk.font('Black', 8 * S // 2)
    d.text((cx + rx * 0.05, cy + ry * 0.48), 'LEKKER', font=f, fill=(0, 100, 58), anchor='mm')
    col = shade_ball(col, cx, cy, rx, ry)
    big = mask.filter(ImageFilter.MaxFilter(int(S * 1.6) | 1))
    im.paste(Image.new('RGBA', (W, H), INK + (255,)), (0, 0), big)
    im.paste(col, (0, 0), mask)
    return im.resize((w, h), Image.LANCZOS)


# =====================================================================================
# Bottom screen backdrops
# =====================================================================================
def grass_noise(rng, h, w, streak=6):
    n = rng.standard_normal((h + streak, w))
    k = np.ones(streak) / streak
    out = np.zeros((h, w))
    for i in range(streak):
        out += n[i:i + h]
    return out / math.sqrt(streak)


def make_tee_bg():
    rng = np.random.default_rng(5)
    W, H = 256, 192
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    # perspective: looking down at the turf, horizon far above the screen
    vy = -330.0
    depth = (H + 80 - vy) / (yy - vy)          # 1 at bottom, larger further up
    wx = (xx - 128) * depth / 22.0              # world metres-ish across
    stripe = (np.floor(wx / 1.6) % 2)
    base_a = np.array((34, 132, 58), float)
    base_b = np.array((26, 112, 48), float)
    img = base_a * (1 - stripe[:, :, None]) + base_b * stripe[:, :, None]
    noise = grass_noise(rng, H, W, 5)
    img *= (1 + 0.07 * noise)[:, :, None]
    fine = rng.standard_normal((H, W))
    img *= (1 + 0.05 * fine)[:, :, None]
    # floodlight pool around the tee and darker edges
    pool = np.exp(-(((xx - 128) / 150) ** 2 + ((yy - 140) / 120) ** 2))
    img *= (0.55 + 0.55 * pool)[:, :, None]
    # far end darker + bluish (night)
    fade = np.clip((90 - yy) / 90, 0, 1)
    img = img * (1 - 0.45 * fade[:, :, None]) + np.array((8, 20, 40)) * 0.45 * fade[:, :, None]
    # kicker's sprigs / scuff marks
    im = to_img(img).convert('RGBA')
    d = ImageDraw.Draw(im)
    for _ in range(12):
        x, y = rng.integers(40, 216), rng.integers(120, 186)
        d.ellipse([x, y, x + 3, y + 2], fill=(70, 60, 30, 255))
    # tee: shadow + gold plastic tee seen from above
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([96, 156, 176, 176], fill=(0, 20, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    S = 4
    tee = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tee)
    cx, cy = 128 * S, 160 * S
    d.ellipse([cx - 26 * S, cy - 8 * S, cx + 26 * S, cy + 8 * S], fill=(150, 90, 10, 255), outline=INK, width=S)
    d.ellipse([cx - 24 * S, cy - 7 * S, cx + 24 * S, cy + 5 * S], fill=(255, 170, 20, 255))
    d.ellipse([cx - 13 * S, cy - 5 * S, cx + 13 * S, cy + 3 * S], fill=(200, 120, 10, 255))
    for k in range(6):
        a = k * math.pi / 3
        d.line([(cx + math.cos(a) * 16 * S, cy + math.sin(a) * 5 * S - S),
                (cx + math.cos(a) * 23 * S, cy + math.sin(a) * 7 * S - S)], fill=(255, 210, 90, 255), width=S)
    im.alpha_composite(tee.resize((W, H), Image.LANCZOS))
    # vignette top for HUD
    a = np.array(im).astype(float)
    top = np.clip((26 - yy) / 26, 0, 1) * 0.55
    a[:, :, :3] *= (1 - top)[:, :, None]
    return Image.fromarray(a.astype(np.uint8), 'RGBA').convert('RGB')


RAD_S = 2.5714
RAD_X0, RAD_Y0 = 38, 8


def rad(X, Y):
    return RAD_X0 + (X + 35) * RAD_S, RAD_Y0 + (Y + 10) * RAD_S


def make_radar():
    rng = np.random.default_rng(3)
    W, H = 256, 192
    S = 4
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    Y = (yy - RAD_Y0) / RAD_S - 10
    X = (xx - RAD_X0) / RAD_S - 35
    stripe = np.floor(Y / 5) % 2
    img = np.array((30, 128, 56), float) * (1 - stripe[:, :, None]) + np.array((24, 110, 48), float) * stripe[:, :, None]
    ingoal = Y < 0
    img[ingoal] = img[ingoal] * 0.88 + np.array((0, 10, 6))
    img *= (1 + 0.05 * rng.standard_normal((H, W)))[:, :, None]
    lightm = 0.75 + 0.3 * np.exp(-((X / 50) ** 2 + ((Y - 22) / 50) ** 2))
    img *= lightm[:, :, None]
    outside = (np.abs(X) > 35) | (Y < -10)
    img[outside] = np.array((14, 40, 26)) * (0.9 + 0.1 * rng.random((outside.sum(), 1)))
    im = to_img(img).convert('RGBA')
    big = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    wl = (245, 245, 240, 255)

    def P(Xm, Ym):
        x, y = rad(Xm, Ym)
        return x * S, y * S

    def line(a, b, w=1.0, col=wl):
        d.line([P(*a), P(*b)], fill=col, width=int(w * S))

    line((-35, -10), (35, -10))
    line((-35, -10), (-35, 62))
    line((35, -10), (35, 62))
    line((-35, 0), (35, 0), 1.2)
    line((-35, 22), (35, 22), 1.2)
    line((-35, 50), (35, 50), 1.2)
    for Yd in (5, 40):
        for Xs in range(-33, 34, 6):
            line((Xs, Yd), (Xs + 2.5, Yd), 0.8)
    for Xd in (-30, -20, 20, 30):
        for Ys in range(2, 61, 6):
            line((Xd, Ys), (Xd, Ys + 2.5), 0.8)
    # posts (top view)
    line((-2.8, 0), (2.8, 0), 1.6, (255, 200, 40, 255))
    for xs in (-2.8, 2.8):
        x, y = P(xs, 0)
        d.ellipse([x - 2.2 * S, y - 2.2 * S, x + 2.2 * S, y + 2.2 * S], fill=(255, 255, 255, 255), outline=INK, width=S // 2)
    f = lk.font('Bold', 7 * S)
    for Ym, t in ((22, '22'), (40, '10'), (50, '50'), (5, '5')):
        for xs in (-26, 26):
            x, y = P(xs, Ym)
            d.text((x, y - 1 * S), t, font=f, fill=(255, 255, 255, 120), anchor='mb')
    im.alpha_composite(big.resize((W, H), Image.LANCZOS))
    # side panels
    a = np.array(im).astype(float)
    for x0, x1 in ((0, RAD_X0 - 4), (int(RAD_X0 + 70 * RAD_S) + 4, W)):
        for x in range(x0, x1):
            t = 0.5 + 0.5 * math.sin((x - x0) / max(1, x1 - x0) * math.pi)
            a[:, x, :3] = np.array((6, 30, 20)) + t * np.array((6, 18, 10))
        a[:, x0:x1, :3] *= (0.8 + 0.2 * np.cos(yy[:, x0:x1] / 192 * math.pi))[:, :, None]
    for gx in (RAD_X0 - 4, int(RAD_X0 + 70 * RAD_S) + 3):
        a[:, gx, :3] = GOLD
    gen['RAD_X1'] = int(RAD_X0 + 70 * RAD_S) + 4
    return Image.fromarray(a.astype(np.uint8), 'RGBA').convert('RGB')


def make_menu_bg():
    W, H = 256, 192
    img = lk.vgrad(W, H, [(0, (6, 44, 28)), (0.55, (2, 26, 16)), (1, (1, 14, 9))]).convert('RGBA')
    stripes = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(stripes)
    for k in range(-H, W, 18):
        d.polygon([(k, H), (k + 6, H), (k + 6 + H, 0), (k + H, 0)], fill=(255, 190, 40, 10))
    img.alpha_composite(stripes)
    lk.glow(img, [40, -60, 216, 60], (120, 170, 255), 70, 30)
    em = make_emblem(150).convert('RGBA')
    a = np.array(em).astype(float)
    a[:, :, 3] *= 0.07
    img.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (W - 128, 40))
    # turf strip at the bottom
    a = np.array(img).astype(float)
    for y in range(H - 20, H):
        t = (y - (H - 20)) / 20
        a[y, :, :3] = a[y, :, :3] * (1 - t) + np.array((20, 90, 40)) * t
    return Image.fromarray(a.astype(np.uint8), 'RGBA').convert('RGB')


# =====================================================================================
# Emblem (leaping antelope on a shield), logo, trophy
# =====================================================================================
def antelope(d, ox, oy, sc, col, S):
    def P(x, y):
        return ((ox + x * sc) * S, (oy + y * sc) * S)

    def thick(pts, w):
        d.line([P(*p) for p in pts], fill=col, width=max(1, int(w * sc * S)), joint='curve')
        for p in (pts[0], pts[-1]):
            x, y = P(*p)
            r = w * sc * S / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    # body (arched, leaping to the right)
    body = [(28, 50), (34, 43), (46, 40), (58, 40), (68, 42), (74, 47), (72, 55), (62, 59), (48, 60), (36, 58)]
    d.polygon([P(*p) for p in body], fill=col)
    # neck + head
    d.polygon([P(*p) for p in [(64, 44), (72, 30), (79, 24), (84, 27), (76, 38), (73, 48)]], fill=col)
    d.polygon([P(*p) for p in [(76, 22), (86, 23), (93, 29), (90, 32), (80, 30)]], fill=col)
    # horns (lyre) + ear
    thick([(80, 23), (77, 14), (79, 6), (83, 2)], 2.2)
    thick([(83, 23), (82, 14), (86, 7), (90, 5)], 2.0)
    d.polygon([P(*p) for p in [(78, 25), (70, 21), (74, 27)]], fill=col)
    # front legs tucked
    thick([(66, 55), (75, 62), (70, 70), (73, 74)], 3.4)
    thick([(60, 57), (66, 66), (60, 72), (62, 77)], 3.0)
    # hind legs stretched back
    thick([(36, 54), (24, 60), (14, 68), (6, 72)], 3.6)
    thick([(40, 57), (30, 66), (22, 76), (14, 80)], 3.2)
    # tail
    thick([(30, 47), (24, 44)], 2.4)


def make_emblem(size=64):
    S = 4
    W = size * S
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def shield(inset, col):
        i = inset * W / 64
        pts = []
        for k in range(21):
            t = k / 20
            pts.append((i + t * (W - 2 * i), i + 3 * W / 64 * math.sin(t * math.pi) * 0 + i * 0))
        top = [(W * 0.1 + i, i), (W * 0.9 - i, i)]
        right = [(W * 0.94 - i, W * 0.12 + i), (W * 0.92 - i, W * 0.55), (W * 0.5, W - i * 1.2 - W * 0.02)]
        left = [(W * 0.08 + i, W * 0.55), (W * 0.06 + i, W * 0.12 + i)]
        d.polygon(top + right + left, fill=col)

    shield(0, INK)
    shield(2.2, GOLD)
    shield(4.4, (0, 98, 58))
    # light diagonal sheen
    sheen = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(0, 0), (W * 0.55, 0), (0, W * 0.6)], fill=(255, 255, 255, 30))
    mask = Image.new('L', (W, W), 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(W * 0.1 + 18, 18), (W * 0.9 - 18, 18), (W * 0.94 - 18, W * 0.12 + 18), (W * 0.92 - 18, W * 0.55),
                (W * 0.5, W - 18 * 1.2 - W * 0.02), (W * 0.08 + 18, W * 0.55), (W * 0.06 + 18, W * 0.12 + 18)], fill=255)
    im.paste(Image.alpha_composite(im, sheen), (0, 0), mask)
    antelope(d, 6, 8, 0.52, GOLD, S)
    d.ellipse  # noqa
    return im.resize((size, size), Image.LANCZOS)


def make_logo():
    W, H = 252, 88
    S = 4
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = 70 * S
    avail = (W - 72) * S
    size = 31
    while lk.font('Black', size * S).getlength('SPRINGBOK') + 8 * S > avail:
        size -= 1
    f1 = lk.font('Black', 15 * S)
    f2 = lk.font('Black', size * S)
    f3 = lk.font('Black', 33 * S)
    lk.outline_text(d, (tx + 2 * S, 2 * S), 'LEKKER', f1, GOLD, INK, 3 * S)
    lk.outline_text(d, (tx + 2 * S, 22 * S), 'SPRINGBOK', f2, (0, 60, 36), (0, 30, 18), 4 * S)
    lk.outline_text(d, (tx, 20 * S), 'SPRINGBOK', f2, WHITE, (0, 74, 44), 4 * S)
    lk.outline_text(d, (tx + 2 * S, 47 * S), 'KICK!', f3, (120, 70, 0), (60, 30, 0), 4 * S)
    lk.outline_text(d, (tx, 45 * S), 'KICK!', f3, GOLD, INK, 4 * S)
    im = im.resize((W, H), Image.LANCZOS)
    em = make_emblem(70)
    im.alpha_composite(em, (0, 9))
    return im


def make_trophy():
    w, h = 80, 112
    S = 4
    W, H = w * S, h * S
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = W / 2
    ol = INK

    def gold_poly(pts):
        d.polygon(pts, fill=(230, 170, 30), outline=ol)

    # plinth
    d.rectangle([cx - 26 * S, 96 * S, cx + 26 * S, 110 * S], fill=(60, 34, 18), outline=ol, width=S)
    d.rectangle([cx - 22 * S, 99 * S, cx + 22 * S, 106 * S], fill=(200, 150, 40))
    d.rectangle([cx - 20 * S, 88 * S, cx + 20 * S, 96 * S], fill=(80, 46, 24), outline=ol, width=S)
    # stem + foot
    d.polygon([(cx - 16 * S, 88 * S), (cx + 16 * S, 88 * S), (cx + 8 * S, 80 * S), (cx - 8 * S, 80 * S)], fill=(230, 170, 30), outline=ol)
    d.rectangle([cx - 4 * S, 62 * S, cx + 4 * S, 80 * S], fill=(230, 170, 30), outline=ol, width=S)
    d.ellipse([cx - 8 * S, 66 * S, cx + 8 * S, 74 * S], fill=(240, 190, 50), outline=ol, width=S)
    # handles
    for s in (-1, 1):
        d.arc([cx + s * 22 * S - 12 * S, 20 * S, cx + s * 22 * S + 12 * S, 50 * S], 0, 360, fill=ol, width=7 * S)
        d.arc([cx + s * 22 * S - 12 * S, 20 * S, cx + s * 22 * S + 12 * S, 50 * S], 0, 360, fill=(230, 170, 30), width=4 * S)
    # bowl
    d.chord([cx - 24 * S, -2 * S, cx + 24 * S, 66 * S], 0, 180, fill=(230, 170, 30), outline=ol, width=S)
    d.rectangle([cx - 24 * S, 18 * S, cx + 24 * S, 32 * S], fill=(230, 170, 30))
    d.line([(cx - 24 * S, 18 * S), (cx - 24 * S, 32 * S)], fill=ol, width=S)
    d.line([(cx + 24 * S, 18 * S), (cx + 24 * S, 32 * S)], fill=ol, width=S)
    d.ellipse([cx - 25 * S, 12 * S, cx + 25 * S, 24 * S], fill=(250, 210, 90), outline=ol, width=S)
    d.ellipse([cx - 21 * S, 14 * S, cx + 21 * S, 22 * S], fill=(170, 110, 10))
    # lid + finial
    d.chord([cx - 14 * S, 2 * S, cx + 14 * S, 22 * S], 180, 360, fill=(230, 170, 30), outline=ol, width=S)
    d.ellipse([cx - 4 * S, -1 * S + 4, cx + 4 * S, 7 * S], fill=(250, 210, 90), outline=ol, width=S)
    # engraved band + tiny antelope
    d.line([(cx - 23 * S, 40 * S), (cx + 23 * S, 40 * S)], fill=(150, 100, 10), width=S)
    antelope(d, cx / S - 10, 42, 0.2, (150, 100, 10), S)
    im = im.resize((w, h), Image.LANCZOS)
    # metallic shading: bright left, dark right + specular streak
    a = np.array(im).astype(float)
    hh, ww = a.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(float)
    goldish = (a[:, :, 0] > 120) & (a[:, :, 2] < 120)
    t = (xx - 20) / 40
    shade = 1.25 - 0.55 * np.clip(t, 0, 1)
    shade += 0.5 * np.exp(-((xx - 30) / 3.0) ** 2)
    for c in range(3):
        a[:, :, c] = np.where(goldish, np.clip(a[:, :, c] * shade, 0, 255), a[:, :, c])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


# =====================================================================================
# Kicker (back view) + touch judge, via a little skeleton renderer
# =====================================================================================
SKIN = (150, 100, 68)
SKIN_D = (112, 72, 48)
JERSEY = (0, 124, 72)
JERSEY_D = (0, 84, 48)
SHORTS = (240, 240, 234)
SOCK = (0, 110, 64)
BOOT = (24, 24, 26)
HAIR = (24, 18, 14)

POSES = {
    'idle': dict(head=(22, 9), neck=(22, 16), sl=(14, 19), sr=(30, 19), el=(11, 29), er=(33, 29), hl=(12, 38),
                 hr=(32, 38), hipl=(18, 40), hipr=(26, 40), kl=(16, 54), kr=(28, 54), al=(15, 67), ar=(29, 67),
                 tl=(14, 71), tr=(30, 71)),
    'run1': dict(head=(23, 10), neck=(23, 17), sl=(15, 20), sr=(31, 20), el=(10, 30), er=(35, 25), hl=(8, 38),
                 hr=(31, 19), hipl=(19, 41), hipr=(27, 41), kl=(17, 51), kr=(29, 55), al=(16, 60), ar=(31, 63),
                 tl=(15, 63), tr=(32, 61)),
    'run2': dict(head=(24, 10), neck=(24, 17), sl=(16, 20), sr=(32, 20), el=(13, 27), er=(37, 30), hl=(16, 21),
                 hr=(38, 39), hipl=(20, 41), hipr=(28, 41), kl=(18, 55), kr=(30, 51), al=(17, 63), ar=(30, 60),
                 tl=(18, 61), tr=(29, 64)),
    'kick': dict(head=(23, 11), neck=(23, 18), sl=(14, 20), sr=(31, 21), el=(6, 22), er=(36, 30), hl=(0, 24),
                 hr=(38, 39), hipl=(18, 42), hipr=(27, 42), kl=(15, 56), kr=(26, 52), al=(14, 69), ar=(25, 60),
                 tl=(13, 72), tr=(25, 63)),
    'follow': dict(head=(22, 12), neck=(22, 19), sl=(13, 21), sr=(30, 21), el=(5, 20), er=(37, 25), hl=(0, 16),
                   hr=(42, 28), hipl=(17, 43), hipr=(26, 43), kl=(16, 57), kr=(27, 38), al=(16, 70), ar=(28, 30),
                   tl=(16, 73), tr=(29, 27)),
    'cheer': dict(head=(22, 13), neck=(22, 20), sl=(14, 22), sr=(30, 22), el=(9, 12), er=(35, 12), hl=(7, 2),
                  hr=(37, 2), hipl=(18, 43), hipr=(26, 43), kl=(15, 57), kr=(29, 57), al=(14, 69), ar=(30, 69),
                  tl=(13, 73), tr=(31, 73)),
    'sad': dict(head=(22, 13), neck=(22, 20), sl=(14, 22), sr=(30, 22), el=(5, 15), er=(39, 15), hl=(17, 8),
                hr=(27, 8), hipl=(18, 43), hipr=(26, 43), kl=(17, 57), kr=(27, 57), al=(16, 70), ar=(28, 70),
                tl=(15, 73), tr=(29, 73)),
}
KICKER_POSES = ['idle', 'run1', 'run2', 'kick', 'follow', 'cheer', 'sad']


def draw_person(p, w, h, kit, scale=1.0, number=None, flag=None, S=4):
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = S * scale

    def P(name):
        x, y = p[name] if isinstance(name, str) else name
        return (x * k, y * k)

    def seg(a, b, wd, col, outline=True):
        A, B = P(a), P(b)
        if outline:
            d.line([A, B], fill=INK, width=int((wd + 1.6) * k))
            for q in (A, B):
                r = (wd + 1.6) * k / 2
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=INK)
        d.line([A, B], fill=col, width=int(wd * k))
        for q in (A, B):
            r = wd * k / 2
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)

    def mid(a, b, t):
        A, B = p[a], p[b]
        return (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)

    # legs (outline pass then fill)
    for side in ('l', 'r'):
        hip, kn, an, toe = 'hip' + side, 'k' + side, 'a' + side, 't' + side
        seg(hip, kn, 5.4, kit['skin'])
        seg(kn, an, 4.4, kit['sock'])
        seg(mid(kn, an, 0.25), mid(kn, an, 0.4), 4.4, kit['trim'], outline=False)
        seg(an, toe, 4.6, kit['boot'])
    # shorts
    hl, hr = p['hipl'], p['hipr']
    sh = [(hl[0] - 3.2, hl[1] - 4), (hr[0] + 3.2, hr[1] - 4), (hr[0] + 4, hr[1] + 6), (hr[0] - 3, hr[1] + 7),
          ((hl[0] + hr[0]) / 2, hl[1] + 3), (hl[0] + 3, hl[1] + 7), (hl[0] - 4, hl[1] + 6)]
    d.polygon([(x * k, y * k) for x, y in sh], fill=kit['shorts'], outline=INK, width=int(k * 0.8))
    # torso (jersey)
    sl, sr = p['sl'], p['sr']
    tor = [(sl[0] - 1.5, sl[1] - 1), (sr[0] + 1.5, sr[1] - 1), (sr[0] + 0.5, sr[1] + 8), (hr[0] + 2.5, hr[1] - 2),
           (hl[0] - 2.5, hl[1] - 2), (sl[0] - 0.5, sl[1] + 8)]
    d.polygon([(x * k, y * k) for x, y in tor], fill=kit['shirt'], outline=INK, width=int(k * 0.9))
    # side panel shade + gold collar
    d.polygon([(x * k, y * k) for x, y in [tor[1], tor[2], tor[3], ((tor[3][0] + tor[2][0]) / 2 - 2, tor[3][1])]],
              fill=kit['shirt_d'])
    n = p['neck']
    d.ellipse([(n[0] - 4) * k, (n[1] - 1.5) * k, (n[0] + 4) * k, (n[1] + 2) * k], fill=kit['trim'], outline=INK, width=int(k * 0.6))
    if number:
        f = lk.font('Black', int(9 * k))
        cx = (sl[0] + sr[0]) / 2
        d.text((cx * k, (sl[1] + 11) * k), number, font=f, fill=kit['trim'], anchor='mm', stroke_width=int(k * 0.5),
               stroke_fill=kit['shirt_d'])
    # arms
    for side in ('l', 'r'):
        s_, e_, h_ = 's' + side, 'e' + side, 'h' + side
        seg(s_, e_, 4.6, kit['skin'])
        seg(s_, mid(s_, e_, 0.55), 5.4, kit['shirt'])
        seg(e_, h_, 3.8, kit['skin'])
        H = P(h_)
        r = 2.4 * k
        d.ellipse([H[0] - r, H[1] - r, H[0] + r, H[1] + r], fill=kit['skin'], outline=INK, width=int(k * 0.6))
    if flag:
        hx, hy = p[flag[0]]
        fx, fy = flag[1]
        seg((hx, hy), (fx, fy), 1.2, (60, 60, 60))
        fw = 6
        d.polygon([(fx * k, fy * k), ((fx + fw * flag[2]) * k, fy * k), ((fx + fw * flag[2]) * k, (fy + 5) * k),
                   (fx * k, (fy + 5) * k)], fill=flag[3], outline=INK)
    # head (back of head: hair) + ears
    hx, hy = p['head']
    d.ellipse([(hx - 6.5) * k, (hy - 0.5) * k, (hx - 3.5) * k, (hy + 3.5) * k], fill=kit['skin'], outline=INK, width=int(k * 0.6))
    d.ellipse([(hx + 3.5) * k, (hy - 0.5) * k, (hx + 6.5) * k, (hy + 3.5) * k], fill=kit['skin'], outline=INK, width=int(k * 0.6))
    d.rectangle([(n[0] - 2.4) * k, (hy + 2) * k, (n[0] + 2.4) * k, (n[1]) * k], fill=kit['skin'])
    d.ellipse([(hx - 5.6) * k, (hy - 6) * k, (hx + 5.6) * k, (hy + 5.5) * k], fill=kit['hair'], outline=INK, width=int(k * 0.8))
    d.arc([(hx - 4) * k, (hy - 4.5) * k, (hx + 2) * k, (hy + 1) * k], 200, 280, fill=(80, 70, 60), width=int(k * 0.8))
    return im.resize((w, h), Image.LANCZOS)


def make_kicker():
    kit = dict(skin=SKIN, sock=SOCK, trim=GOLD, boot=BOOT, shorts=SHORTS, shirt=JERSEY, shirt_d=JERSEY_D, hair=HAIR)
    w, h = 44, 76
    sheet = Image.new('RGBA', (w * len(KICKER_POSES), h), (0, 0, 0, 0))
    for i, name in enumerate(KICKER_POSES):
        fr = draw_person(POSES[name], w, h, kit, number='10')
        sheet.alpha_composite(fr, (i * w, 0))
    return sheet


def make_judge():
    kit = dict(skin=(120, 80, 56), sock=(20, 20, 22), trim=GOLD, boot=BOOT, shorts=(20, 20, 22), shirt=(20, 20, 24),
               shirt_d=(10, 10, 12), hair=HAIR)
    down = dict(POSES['idle'])
    up = dict(POSES['idle'])
    up['el'] = (36, 12)
    up['hr'] = (38, 2)
    up['er'] = (36, 11)
    w, h = 44, 76
    sheet = Image.new('RGBA', (w * 2, h), (0, 0, 0, 0))
    sheet.alpha_composite(draw_person(down, w, h, kit, flag=('hr', (36, 50), 1, (255, 200, 30))), (0, 0))
    sheet.alpha_composite(draw_person(up, w, h, kit, flag=('hr', (38, -8), 1, (255, 200, 30))), (w, 0))
    return sheet.resize((16 * 2, 28), Image.LANCZOS)


# =====================================================================================
# Small sprites: crowd flags, wind pennant, stylus, sparkle
# =====================================================================================
def make_flags():
    cols = [((0, 130, 74), GOLD), (GOLD, (0, 110, 64)), (WHITE, (0, 120, 70))]
    S = 4
    sheet = Image.new('RGBA', (10 * 4, 10 * 3), (0, 0, 0, 0))
    for ci, (bg, st) in enumerate(cols):
        for fr in range(4):
            im = Image.new('RGBA', (10 * S, 10 * S), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.line([(1.2 * S, 1 * S), (1.2 * S, 10 * S)], fill=(40, 40, 40), width=S)
            top, bot = [], []
            for i in range(9):
                x = 1.5 + i
                yo = 1.3 * math.sin(i * 0.8 - fr * math.pi / 2) * (i / 8)
                top.append((x * S, (1 + yo) * S))
                bot.append((x * S, (6 + yo) * S))
            d.polygon(top + bot[::-1], fill=bg, outline=INK)
            mid = [(x, y + 2.5 * S - S * 0.8) for x, y in top] + [(x, y - 2.5 * S + S * 0.8) for x, y in bot][::-1]
            d.polygon(mid, fill=st)
            sheet.alpha_composite(im.resize((10, 10), Image.LANCZOS), (fr * 10, ci * 10))
    return sheet


def make_pennant():
    S = 4
    w, h = 24, 18
    sheet = Image.new('RGBA', (w * 5, h), (0, 0, 0, 0))
    for fr in range(5):
        im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.line([(2 * S, 1 * S), (2 * S, 17 * S)], fill=(220, 220, 220), width=int(1.4 * S))
        d.ellipse([1 * S, 0, 3 * S, 2 * S], fill=GOLD)
        pts_t, pts_b = [], []
        for i in range(12):
            t = i / 11
            if fr < 4:
                x = 2.5 + t * 19
                yo = 1.4 * math.sin(t * 5 - fr * math.pi / 2) * t
                pts_t.append((x * S, (2 + yo + t * 3.2) * S))
                pts_b.append((x * S, (9 + yo - t * 3.2) * S))
            else:   # drooping (no wind)
                x = 2.5 + t * 6
                pts_t.append((x * S, (2 + t * 12) * S))
                pts_b.append(((2.5 + t * 1.5) * S, (2 + t * 13) * S))
        d.polygon(pts_t + pts_b[::-1], fill=(0, 130, 74), outline=INK)
        mid = [(x, y + (pb[1] - y) * 0.4) for (x, y), pb in zip(pts_t, pts_b)]
        mid2 = [(x, y + (pb[1] - y) * 0.6) for (x, y), pb in zip(pts_t, pts_b)]
        d.polygon(mid + mid2[::-1], fill=GOLD)
        sheet.alpha_composite(im.resize((w, h), Image.LANCZOS), (fr * w, 0))
    return sheet


def make_stylus():
    S = 4
    w, h = 14, 52
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(7 * S, 51 * S), (4 * S, 40 * S), (10 * S, 40 * S)], fill=(60, 60, 64), outline=INK)
    d.rounded_rectangle([3.5 * S, 2 * S, 10.5 * S, 41 * S], radius=3 * S, fill=(205, 210, 220), outline=INK, width=S)
    d.rectangle([5 * S, 4 * S, 6.2 * S, 38 * S], fill=(250, 250, 255))
    d.rectangle([3.5 * S, 30 * S, 10.5 * S, 33 * S], fill=GOLD)
    return im.resize((w, h), Image.LANCZOS)


# =====================================================================================
# Icon + cover
# =====================================================================================
def make_icon():
    S = 8
    W = 32 * S
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, W - 1], radius=6 * S, fill=(0, 92, 54))
    d.rounded_rectangle([0, 18 * S, W - 1, W - 1], radius=6 * S, fill=(20, 130, 56))
    d.rectangle([0, 18 * S, W - 1, 24 * S], fill=(20, 130, 56))
    for x in (8, 24):
        d.rectangle([(x - 1) * S, 2 * S, (x + 1) * S, 26 * S], fill=WHITE)
    d.rectangle([7 * S, 15 * S, 25 * S, 17 * S], fill=WHITE)
    d.rounded_rectangle([0, 0, W - 1, W - 1], radius=6 * S, outline=GOLD, width=2 * S)
    im = im.resize((32, 32), Image.LANCZOS)
    b = ball_frame(0.5, 32).resize((18, 18), Image.LANCZOS).rotate(-35, Image.BICUBIC, expand=False)
    im.alpha_composite(b, (8, 4))
    return im


def make_cover(pano, logo, trophy):
    W, H = 128, 115
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    crop = pano.crop((224, 0, 224 + 192, 106)).resize((W, int(106 * W / 192)), Image.LANCZOS)
    im.paste(crop, (0, 0))
    # pitch with stripes
    a = np.array(im).astype(float)
    for y in range(58, H):
        t = (y - 58) / (H - 58)
        stripe = (int((1 / (t + 0.08)) * 3) % 2)
        c = np.array((30, 130, 56) if stripe else (24, 108, 46)) * (0.55 + 0.5 * t)
        a[y, :, :3] = c
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(im)
    for x in (52, 76):
        d.rectangle([x - 1, 14, x, 66], fill=WHITE)
    d.rectangle([51, 50, 76, 51], fill=WHITE)
    lg = logo.resize((124, 43), Image.LANCZOS)
    im.alpha_composite(lg, (2, 70))
    b = ball_frame(0.7, 32).resize((16, 16), Image.LANCZOS)
    im.alpha_composite(b, (82, 24))
    d.line([(96, 44), (104, 60)], fill=(255, 220, 120), width=1)
    d.rectangle([0, 0, W - 1, H - 1], outline=GOLD)
    return im


def write_header():
    lines = ['// generated by art/make_art.py - do not edit', '#ifndef ART_GEN_H', '#define ART_GEN_H']
    for k, v in gen.items():
        if k == 'flags':
            continue
        lines.append(f'#define {k} {v}')
    fl = gen['flags']
    lines.append(f'#define PANO_W {PANO_W}')
    lines.append(f'#define PANO_H {PANO_H}')
    lines.append(f'#define N_CROWD_FLAGS {len(fl)}')
    lines.append('static const short crowdFlags[][4] = {')
    lines.append(',\n'.join(f'    {{{x}, {y}, {c}, {p}}}' for x, y, c, p in fl))
    lines.append('};')
    lines.append('#endif')
    with open(os.path.join(GAME, 'source', 'art_gen.h'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    pano = make_pano()
    save(pano, 'pano')
    save(make_ball_frames(), 'balls')
    save(make_tee_ball(), 'teeball')
    save(make_tee_bg(), 'teebg')
    save(make_radar(), 'radar')
    save(make_menu_bg(), 'menubg')
    em = make_emblem(20)
    save(em, 'emblem')
    logo = make_logo()
    save(logo, 'logo')
    tro = make_trophy()
    save(tro, 'trophy')
    save(make_kicker(), 'kicker')
    save(make_judge(), 'judge')
    save(make_flags(), 'cflags')
    save(make_pennant(), 'pennant')
    save(make_stylus(), 'stylus')
    icon = make_icon()
    icon.save(os.path.join(PREV, 'icon.png'))
    lk.save_icon_bmp(icon, os.path.join(GAME, 'icon.bmp'))
    cover = make_cover(pano, logo, tro)
    cover.convert('RGB').save(os.path.join(GAME, 'cover.png'))
    write_header()
    print('art done', gen.get('RAD_X1'))
