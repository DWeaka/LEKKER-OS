"""Bottom-screen dashboard, title screen, logo, menu background, cover and icon."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from artlib import Cv, save_bin, add_shadow, sheet, OUTLINE, shade, mix, rgba, noise, GAME, OUT, lkassets
from art_road import hand_icon, ROUTE_COLS, SKINS, taxi_cv, finish

GREEN = (0, 119, 73)
GREEN_D = (0, 70, 42)
GOLD = (255, 184, 28)
GOLD_L = (255, 214, 110)
LEATHER = (44, 44, 50)


def stitch(c, pts, col=GOLD, dash=2.0, gap=1.6, width=0.6):
    """Dashed stitching along a polyline."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        t = 0
        while t < L:
            t1 = min(L, t + dash)
            c.line([(x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L), (x0 + (x1 - x0) * t1 / L, y0 + (y1 - y0) * t1 / L)],
                   fill=col, width=width)
            t += dash + gap


def panel(c, x0, y0, x1, y1, r=6, title=None):
    c.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1.5, fill=(70, 70, 78), r=r + 1)
    m = c.mask('rect', x0, y0, x1, y1, r=r)
    c.grad(m, [(0, (16, 18, 22)), (1, (30, 32, 38))], 0, y0, 0, y1)
    c.rect(x0, y0, x1, y1, outline=(10, 10, 12, 255), width=0.8, r=r)
    stitch(c, [(x0 + r, y0 - 2.6), (x1 - r, y0 - 2.6)], col=(200, 150, 40), dash=2.2, gap=1.6, width=0.5)


def dashboard():
    W, H = 256, 192
    c = Cv(W, H)
    # windscreen view: soft blurred street outside
    out = Cv(W, 52)
    m = out.mask('rect', 0, 0, W, 52)
    out.grad(m, [(0, (130, 190, 240)), (0.55, (200, 225, 245)), (0.56, (150, 150, 160)), (1, (110, 112, 120))], 0, 0, 0, 52)
    r = random.Random(3)
    for x in range(-10, W, 22):
        h = r.uniform(10, 26)
        col = r.choice([(170, 160, 150), (190, 180, 170), (150, 160, 175), (200, 120, 100)])
        out.rect(x, 30 - h, x + r.uniform(14, 22), 30, fill=col)
    for x in range(0, W, 30):
        out.circ(x + r.uniform(0, 10), 28, r.uniform(6, 10), fill=(150, 110, 200))
    oi = out.im.filter(ImageFilter.GaussianBlur(4 * 2.2))
    c.im.paste(oi, (0, 0))
    # A-pillars & sun visor
    c.poly([(0, 0), (14, 0), (6, 52), (0, 52)], fill=(30, 30, 34))
    c.poly([(W, 0), (W - 14, 0), (W - 6, 52), (W, 52)], fill=(30, 30, 34))
    c.rect(0, 0, W, 3, fill=(36, 36, 40))
    # dashboard body
    m = c.mask('poly', [(0, 46), (60, 44), (128, 42), (196, 44), (W, 46), (W, H), (0, H)])
    c.grad(m, [(0, (64, 64, 72)), (0.06, LEATHER), (1, (26, 26, 30))], 0, 42, 0, H)
    c.line([(0, 46), (60, 44), (128, 42), (196, 44), (W, 46)], fill=(110, 110, 120), width=1.0)
    stitch(c, [(0, 49), (60, 47), (128, 45), (196, 47), (W, 49)], col=GOLD, width=0.6)
    stitch(c, [(0, 51), (60, 49), (128, 47), (196, 49), (W, 51)], col=(0, 150, 90), width=0.6)
    # rear view mirror
    c.rect(126, 0, 130, 4, fill=(20, 20, 22))
    c.rect(100, 2, 156, 13, fill=(24, 24, 28), r=4)
    m = c.mask('rect', 102, 3.5, 154, 11.5, r=3)
    c.grad(m, [(0, (170, 200, 230)), (1, (90, 110, 140))], 0, 3.5, 0, 11.5)
    c.line([(110, 10), (118, 4)], fill=(230, 240, 255), width=0.8)
    # panels
    panel(c, 4, 56, 98, 130, title='SEATS')
    panel(c, 160, 56, 252, 130)
    # instrument hood + speedo
    c.ell(92, 58, 164, 136, fill=(22, 22, 26))
    c.arc(92, 58, 164, 136, 180, 360, (80, 80, 90), width=1.2)
    cx, cy, rr = 128, 100, 31
    m = c.mask('circ', cx, cy, rr)
    c.radial(m, cx, cy - 6, rr, (40, 44, 52), (8, 8, 12))
    c.circ(cx, cy, rr, outline=(170, 170, 180, 255), width=1.2)
    c.circ(cx, cy, rr - 1.4, outline=(40, 40, 46, 255), width=0.8)
    # speed arc 210deg..-30deg  (0..140 km/h)
    a0, a1 = 150, 390
    c.arc(cx - rr + 4, cy - rr + 4, cx + rr - 4, cy + rr - 4, a0, a0 + (a1 - a0) * 0.6, (0, 170, 100), width=2.2)
    c.arc(cx - rr + 4, cy - rr + 4, cx + rr - 4, cy + rr - 4, a0 + (a1 - a0) * 0.6, a0 + (a1 - a0) * 0.85, GOLD, width=2.2)
    c.arc(cx - rr + 4, cy - rr + 4, cx + rr - 4, cy + rr - 4, a0 + (a1 - a0) * 0.85, a1, (230, 60, 50), width=2.2)
    for k in range(15):
        a = math.radians(a0 + (a1 - a0) * k / 14)
        r0 = rr - 8 if k % 2 == 0 else rr - 6.5
        c.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * (rr - 3), cy + math.sin(a) * (rr - 3))],
               fill=(235, 235, 235), width=0.8 if k % 2 == 0 else 0.5)
    for k, lab in enumerate(['0', '40', '80', '120']):
        a = math.radians(a0 + (a1 - a0) * (k * 40) / 140)
        c.text(cx + math.cos(a) * (rr - 14), cy + math.sin(a) * (rr - 14), lab, 'SemiBold', 5.5, (220, 220, 220))
    c.text(cx, cy + 17, 'km/h', 'SemiBold', 5, (150, 150, 160))
    # steering wheel (rim + spokes) at the bottom
    wx, wy = 128, 216
    c.circ(wx, wy, 70, fill=(18, 18, 20))
    c.circ(wx, wy, 69, fill=(40, 40, 46))
    c.circ(wx, wy, 60, fill=(0, 0, 0, 0))
    m = c.mask('circ', wx, wy, 60)
    c.im.paste(Image.new('RGBA', c.im.size, (0, 0, 0, 0)), (0, 0), m)
    # redraw the dash behind the wheel inside the rim
    inner = Cv(W, H)
    mm = inner.mask('poly', [(0, 46), (128, 42), (W, 46), (W, H), (0, H)])
    inner.grad(mm, [(0, (64, 64, 72)), (0.06, LEATHER), (1, (26, 26, 30))], 0, 42, 0, H)
    c.im.paste(inner.im, (0, 0), m)
    # rim highlight and grip stitching
    c.arc(wx - 69, wy - 69, wx + 69, wy + 69, 200, 340, (90, 90, 100), width=1.4)
    c.arc(wx - 64.5, wy - 64.5, wx + 64.5, wy + 64.5, 205, 335, (200, 150, 40), width=0.5)
    # spokes
    c.poly([(wx - 62, 182), (wx - 24, 178), (wx - 24, 192), (wx - 62, 192)], fill=(36, 36, 42))
    c.poly([(wx + 62, 182), (wx + 24, 178), (wx + 24, 192), (wx + 62, 192)], fill=(36, 36, 42))
    c.line([(wx - 62, 182), (wx - 24, 178)], fill=(90, 90, 100), width=0.8)
    c.line([(wx + 62, 182), (wx + 24, 178)], fill=(90, 90, 100), width=0.8)
    # sticker on the dash (right)
    st = Cv(64, 40)
    st.rect(1, 1, 63, 39, fill=(255, 255, 255), outline=OUTLINE, width=0.8, r=6)
    st.rect(3, 3, 61, 37, fill=GREEN, r=5)
    st.rect(3, 26, 61, 31, fill=GOLD)
    st.rect(3, 31, 61, 37, fill=(12, 12, 12), r=0)
    st.text(32, 11, 'LEKKER', 'Black', 10, GOLD_L, outline=GREEN_D, ow=0.8)
    st.text(32, 21.5, 'RIDE!', 'Black', 9, (255, 255, 255), outline=GREEN_D, ow=0.8)
    sti = st.im.rotate(-8, resample=Image.BICUBIC, expand=True)
    c.im.alpha_composite(sti, (194 * 4, 138 * 4))
    # small label above drop button
    img = c.img().convert('RGB')
    a = np.asarray(img).astype(float)
    a[52:, :] += noise(H - 52, W, 1.6)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def route_board(kind):
    names = ['TOWN', 'LOCAL', 'BLOCK']
    col = ROUTE_COLS[kind]
    c = Cv(100, 44)
    c.rect(0.5, 0.5, 99.5, 43.5, fill=(250, 246, 232), outline=OUTLINE, width=1.0, r=5)
    c.rect(2.5, 2.5, 97.5, 41.5, fill=rgba(col), r=4)
    m = c.mask('rect', 4.5, 4.5, 95.5, 39.5, r=3)
    c.grad(m, [(0, (30, 34, 32)), (1, (14, 16, 16))], 0, 4.5, 0, 39.5)
    c.circ(22, 22, 15, fill=(255, 255, 255), outline=rgba(col), width=1.6)
    hand_icon(c, 10, 9.5, 24, kind)
    c.text(62, 12, 'ROUTE', 'Bold', 7, rgba(col))
    c.text(62, 27, names[kind], 'Black', 15, (255, 255, 255), outline=(0, 0, 0), ow=0.6)
    return c


def fare_meter():
    c = Cv(100, 44)
    c.rect(0.5, 0.5, 99.5, 43.5, fill=(26, 26, 30), outline=OUTLINE, width=1.0, r=5)
    c.rect(1.5, 1.5, 98.5, 3, fill=(80, 80, 90), r=2)
    m = c.mask('rect', 4, 5, 96, 40, r=3)
    c.grad(m, [(0, (20, 40, 26)), (1, (8, 20, 12))], 0, 5, 0, 40)
    c.rect(4, 5, 96, 40, outline=(0, 0, 0, 255), width=0.8, r=3)
    c.text(10, 10, 'FARE', 'Bold', 6, (120, 200, 140), anchor='lm')
    return c


def seat(v):
    """v -1: empty seat, 0..5 passenger head (top-down)."""
    c = Cv(15, 13)
    c.rect(0.5, 0.5, 14.5, 12.5, fill=(60, 30, 40), outline=OUTLINE, width=0.6, r=2.5)
    # classic taxi seat fabric pattern
    for k in range(4):
        c.rect(1.5 + k * 3.3, 2, 2.8 + k * 3.3, 11, fill=(110, 50, 70))
    c.rect(1.2, 9.5, 13.8, 12, fill=(40, 22, 30), r=1)
    if v >= 0:
        skin = SKINS[v]
        tops = [(210, 40, 60), (0, 120, 74), (26, 20, 18), (255, 190, 30), (220, 200, 150), (30, 22, 20)]
        shirts = [(255, 184, 28), (0, 140, 86), (220, 60, 50), (40, 100, 210), (245, 245, 240), (130, 70, 170)]
        c.ell(1.2, 6.5, 13.8, 12.6, fill=shirts[v], outline=OUTLINE, width=0.5)
        c.circ(7.5, 5.6, 4.3, fill=skin, outline=OUTLINE, width=0.5)
        c.ell(3.6, 1.2, 11.4, 6.4, fill=tops[v])
    return c


def hooter(pressed):
    c = Cv(56, 36)
    cx, cy = 28, 30
    off = 1.5 if pressed else 0
    c.circ(cx, cy + 1.5, 27, fill=(10, 10, 12))
    m = c.mask('circ', cx, cy + off, 26)
    if pressed:
        c.radial(m, cx, cy - 10, 30, (180, 30, 26), (100, 10, 10))
    else:
        c.radial(m, cx - 4, cy - 14, 34, (255, 80, 60), (150, 20, 16))
    c.circ(cx, cy + off, 26, outline=rgba(GOLD), width=1.6)
    c.circ(cx, cy + off, 23.5, outline=(0, 120, 74, 255), width=1.0)
    # horn icon
    hx, hy = cx, cy - 13 + off
    c.poly([(hx - 9, hy - 2), (hx - 3, hy - 2), (hx + 5, hy - 7), (hx + 5, hy + 7), (hx - 3, hy + 2), (hx - 9, hy + 2)],
           fill=(255, 240, 200), outline=(80, 10, 10, 255), width=0.6)
    for k in range(3):
        c.arc(hx + 3 + k * 2.6, hy - 5 - k * 1.5, hx + 9 + k * 2.6, hy + 5 + k * 1.5, -50, 50, (255, 240, 200), width=0.8)
    c.text(cx, cy + 0.5 + off, 'HOOTER', 'Black', 8, (255, 255, 255), outline=(90, 10, 10), ow=0.7)
    return c


def drop_button(state):
    """0 idle, 1 ready (glowing gold), 2 pressed"""
    c = Cv(64, 54)
    off = 2 if state == 2 else 0
    c.rect(1, 4, 63, 53, fill=(8, 8, 10), r=9)
    if state == 1:
        c.glow(32, 28, 26, GOLD, 120, 6)
    top = {0: ((70, 120, 92), (30, 70, 50)), 1: ((60, 210, 130), (0, 120, 70)), 2: ((0, 110, 64), (0, 70, 40))}[state]
    m = c.mask('rect', 2, 2 + off, 62, 50 + off, r=8)
    c.grad(m, [(0, top[0]), (1, top[1])], 0, 2 + off, 0, 50 + off)
    c.rect(2, 2 + off, 62, 50 + off, outline=rgba(GOLD if state else (150, 140, 100)), width=1.4, r=8)
    c.rect(5, 4.5 + off, 59, 14 + off, fill=(255, 255, 255, 50), r=5)
    tc = (255, 255, 255) if state else (190, 210, 196)
    c.text(32, 17 + off, 'DROP', 'Black', 12, tc, outline=(0, 50, 30), ow=0.8)
    c.text(32, 31 + off, 'OFF', 'Black', 12, tc, outline=(0, 50, 30), ow=0.8)
    c.text(32, 43.5 + off, '( X )', 'Bold', 6.5, rgba(GOLD_L if state else (170, 170, 150)))
    return c


def dice(col, pip):
    c = Cv(14, 14)
    r = random.Random(sum(col))
    for k in range(26):   # fluffy fuzz
        a = 2 * math.pi * k / 26
        c.circ(7 + math.cos(a) * 5.6, 7 + math.sin(a) * 5.6, 1.4 + r.uniform(0, 0.6), fill=rgba(shade(col, 0.8)))
    c.rect(2, 2, 12, 12, fill=rgba(col), r=2.5)
    c.rect(2.6, 2.6, 7, 5, fill=rgba(shade(col, 1.3)), r=1.5)
    for (x, y) in {1: [(7, 7)], 3: [(4.5, 4.5), (7, 7), (9.5, 9.5)], 5: [(4.5, 4.5), (9.5, 4.5), (7, 7), (4.5, 9.5), (9.5, 9.5)]}[pip]:
        c.circ(x, y, 1.0, fill=pip_col(col))
    return c


def pip_col(col):
    return (255, 255, 255) if sum(col) < 400 else (20, 20, 20)


def star(full):
    c = Cv(12, 12)
    pts = []
    for k in range(10):
        a = math.pi * 2 * k / 10 - math.pi / 2
        rr = 5.6 if k % 2 == 0 else 2.4
        pts.append((6 + math.cos(a) * rr, 6.3 + math.sin(a) * rr))
    c.poly(pts, fill=GOLD if full else (60, 60, 66), outline=OUTLINE if full else (90, 90, 96, 255), width=0.6)
    if full:
        c.circ(5, 5, 1, fill=(255, 240, 180))
    return c


def dent_icon(ok):
    """Little spanner icon: gold if ok, red cracked if broken."""
    c = Cv(14, 14)
    col = (120, 210, 150) if ok else (230, 60, 50)
    c.circ(7, 7, 6.4, fill=(20, 20, 22), outline=rgba(col), width=0.9)
    c.line([(4, 10), (9.5, 4.5)], fill=rgba(col), width=1.8)
    c.circ(10, 4, 2.2, fill=rgba(col))
    c.circ(10.8, 3.2, 1.0, fill=(20, 20, 22))
    if not ok:
        c.line([(3, 3), (11, 11)], fill=(255, 255, 255), width=1.0)
    return c


# ------------------------------------------------------------------ title
def title_bg():
    W, H = 256, 192
    c = Cv(W, H)
    m = c.mask('rect', 0, 0, W, H)
    c.grad(m, [(0, (40, 30, 90)), (0.35, (180, 70, 110)), (0.62, (255, 140, 60)), (0.8, (255, 200, 90)), (1, (255, 220, 140))], 0, 0, 0, 150)
    c.glow(178, 118, 40, (255, 240, 180), 160)
    c.circ(178, 118, 15, fill=(255, 236, 170))
    r = random.Random(8)
    for _ in range(8):   # wispy clouds
        x, y = r.uniform(0, W), r.uniform(10, 80)
        for k in range(5):
            c.ell(x + k * 7 - 10, y - 2 + (k % 2), x + k * 7 + 6, y + 3, fill=(255, 170, 150, 110))
    # mine dumps
    for x in (-10, 190):
        c.poly([(x, 142), (x + 14, 116), (x + 70, 114), (x + 90, 142)], fill=(226, 170, 110))
        c.rect(x + 15, 114, x + 69, 116, fill=(240, 196, 130))
    far = (120, 70, 120)
    for x in range(0, W, 9):
        h = r.uniform(16, 40)
        if 40 < x < 66 or 196 < x < 232:
            continue
        c.rect(x, 140 - h, x + r.uniform(8, 12), 142, fill=far)
        for yy in np.arange(140 - h + 3, 138, 4):
            for xx in np.arange(x + 1.5, x + 8, 3):
                if r.random() < 0.4:
                    c.rect(xx, yy, xx + 1.2, yy + 1.4, fill=(255, 210, 120))
    # round tower
    tx = 54
    c.rect(tx - 3.5, 30, tx + 3.5, 142, fill=far)
    c.rect(tx - 3.5, 30, tx - 1.5, 142, fill=shade(far, 1.15))
    c.ell(tx - 11, 34, tx + 11, 44, fill=far)
    c.rect(tx - 10, 38, tx + 10, 50, fill=far)
    c.ell(tx - 10, 45, tx + 10, 54, fill=far)
    c.rect(tx - 10, 41, tx + 10, 43, fill=(255, 200, 120))
    c.rect(tx - 1, 6, tx + 1, 34, fill=far)
    c.rect(tx - 2.5, 16, tx + 2.5, 20, fill=far)
    c.glow(tx, 6, 3, (255, 60, 40), 255, 1.5)
    # cylindrical block
    bx = 214
    m = c.mask('rect', bx - 17, 66, bx + 17, 142)
    c.grad(m, [(0, shade(far, 1.3)), (0.35, far), (1, shade(far, 0.7))], bx - 17, 0, bx + 17, 0, axis='h')
    c.ell(bx - 17, 62, bx + 17, 70, fill=shade(far, 0.85))
    c.rect(bx - 17, 66, bx + 17, 74, fill=(200, 60, 60))
    c.text(bx, 70.4, 'LEKKER FM', 'Black', 5, (255, 230, 150))
    for yy in np.arange(78, 140, 4):
        for xx in np.arange(bx - 15, bx + 15, 3):
            if r.random() < 0.5:
                c.rect(xx, yy, xx + 1.3, yy + 1.6, fill=(255, 214, 120))
    c.rect(0, 141, W, 160, fill=(70, 40, 80))
    return c.img().convert('RGB')


def title_near():
    W, H = 512, 72
    c = Cv(W, H)
    r = random.Random(12)
    # shops row (lower buildings, closer)
    signs = ['SPAZA', 'HAIR', 'BRAAI', 'KOTA', 'TAILOR', 'SHISA', 'AIRTIME', 'FRUIT']
    x = 0
    i = 0
    while x < W - 20:
        w = r.uniform(44, 64)
        h = r.uniform(30, 44)
        col = r.choice([(190, 120, 110), (220, 190, 140), (120, 150, 170), (230, 160, 90), (160, 190, 140)])
        col = mix(col, (120, 60, 90), 0.35)
        c.rect(x, H - h, x + w, H, fill=col, outline=(40, 24, 40, 255), width=0.8)
        c.rect(x, H - h, x + w, H - h + 3, fill=shade(col, 0.8))
        # sign board
        sc = r.choice([(0, 120, 74), (220, 60, 50), (255, 184, 28), (40, 90, 200)])
        c.rect(x + 5, H - h + 5, x + w - 5, H - h + 14, fill=sc, outline=(30, 20, 30, 255), width=0.6, r=1)
        c.text(x + w / 2, H - h + 9.6, signs[i % len(signs)], 'Black', 6.5, (255, 255, 255) if sc != (255, 184, 28) else (40, 30, 20))
        # door + window with warm light
        c.rect(x + 6, H - 20, x + 20, H - 4, fill=(255, 210, 130), outline=(40, 24, 40, 255), width=0.6)
        c.rect(x + w - 16, H - 22, x + w - 6, H, fill=(60, 40, 50))
        x += w + r.uniform(18, 30)
        i += 1
    # jacaranda trees (side view) between shops
    for tx in np.arange(30, W, 64):
        tx += r.uniform(-6, 6)
        c.line([(tx, H), (tx + 1, H - 24), (tx - 4, H - 36)], fill=(70, 46, 40), width=2.2)
        c.line([(tx + 1, H - 24), (tx + 7, H - 38)], fill=(70, 46, 40), width=1.6)
        for k in range(12):
            ox, oy = tx + r.uniform(-15, 15), H - 40 + r.uniform(-10, 8)
            rr = r.uniform(6, 10)
            for shx in (0, -W, W):
                c.circ(ox + shx, oy, rr + 0.8, fill=(70, 40, 100))
        for k in range(14):
            ox, oy = tx + r.uniform(-14, 14), H - 42 + r.uniform(-10, 6)
            for shx in (0, -W, W):
                c.circ(ox + shx, oy, r.uniform(4, 8), fill=r.choice([(160, 110, 220), (180, 130, 235), (140, 90, 200)]))
    # lamp posts
    for lx in np.arange(10, W, 128):
        c.rect(lx, H - 60, lx + 2, H, fill=(40, 34, 44))
        c.rect(lx, H - 60, lx + 12, H - 58, fill=(40, 34, 44))
        c.glow(lx + 11, H - 56, 5, (255, 230, 160), 200, 2.5)
    return c.img()


def title_road():
    W, H = 256, 40
    c = Cv(W, H)
    c.rect(0, 0, W, 6, fill=(190, 170, 160))
    for x in range(0, W, 16):
        c.rect(x, 0, x + 0.6, 6, fill=(150, 130, 124))
    c.rect(0, 6, W, 8, fill=(210, 204, 196))
    c.rect(0, 8, W, H, fill=(70, 62, 76))
    for x in range(0, W, 32):
        c.rect(x + 4, 23, x + 20, 25, fill=(240, 230, 220))
    c.rect(0, 10, W, 11, fill=(240, 190, 40))
    c.rect(0, 37, W, H, fill=(54, 48, 60))
    im = c.img().convert('RGB')
    a = np.asarray(im).astype(float)
    a[8:] += noise(H - 8, W, 3)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def taxi_side_cv(wheel_frame=0, scale=1.0):
    W, H = 150, 66
    c = Cv(W, H)
    body = [(6, 54), (4, 30), (10, 14), (22, 8), (128, 8), (138, 12), (146, 26), (147, 54)]
    m = c.mask('poly', body)
    c.grad(m, [(0, (255, 255, 255)), (0.6, (236, 238, 240)), (1, (190, 194, 200))], 0, 8, 0, 56)
    c.poly(body, outline=OUTLINE, width=1.2)
    # windows
    win = [(14, 15), (25, 11), (126, 11), (134, 14), (138, 28), (14, 28)]
    m = c.mask('poly', win)
    c.grad(m, [(0, (70, 100, 140)), (1, (20, 30, 50))], 0, 11, 0, 28)
    c.poly(win, outline=OUTLINE, width=0.8)
    for x in (36, 58, 80, 102, 120):
        c.rect(x, 11, x + 2.2, 28, fill=(230, 232, 236))
    # passengers silhouettes in windows
    r = random.Random(4)
    for x in (46, 68, 90, 110):
        c.circ(x, 21, 3.5, fill=(40, 30, 30))
        c.ell(x - 5, 23, x + 5, 30, fill=(40, 30, 30))
    c.circ(130, 20, 3.2, fill=(40, 30, 30))   # driver
    c.line([(16, 26), (30, 13)], fill=(160, 190, 220), width=1.0)
    # green & gold stripe with livery
    c.rect(5, 33, 146.5, 42, fill=(0, 132, 80))
    c.rect(5, 42, 146.5, 44.5, fill=(255, 184, 28))
    c.rect(5, 31.5, 146.5, 33, fill=(255, 184, 28))
    c.text(74, 37.8, 'LEKKER LINES', 'Black', 7.2, (255, 255, 255), outline=(0, 60, 36), ow=0.5)
    # sliding door seam & handle
    c.line([(84, 28), (84, 54)], fill=(150, 154, 160), width=0.6)
    c.line([(110, 28), (110, 54)], fill=(150, 154, 160), width=0.6)
    c.rect(88, 46, 94, 48, fill=(120, 124, 130), r=0.8)
    # lights & bumpers
    c.rect(141, 44, 147, 50, fill=(255, 246, 200), outline=OUTLINE, width=0.6, r=1)
    c.rect(4, 36, 7, 44, fill=(220, 40, 30), outline=OUTLINE, width=0.5)
    c.rect(2, 52, 18, 57, fill=(90, 90, 100), r=1.5)
    c.rect(134, 52, 149, 57, fill=(90, 90, 100), r=1.5)
    c.rect(98, 4, 124, 8, fill=(60, 60, 66), r=1)       # roof rack
    # wheels
    for wx in (30, 120):
        c.circ(wx, 54, 11, fill=(20, 20, 22))
        c.circ(wx, 54, 10, fill=(34, 34, 38))
        c.circ(wx, 54, 6, fill=(180, 184, 190), outline=(60, 60, 66, 255), width=0.8)
        for k in range(5):
            a = math.radians(k * 72 + wheel_frame * 36)
            c.line([(wx, 54), (wx + math.cos(a) * 5.5, 54 + math.sin(a) * 5.5)], fill=(90, 90, 96), width=1.0)
        c.circ(wx, 54, 1.8, fill=(220, 220, 225))
    return c


def logo():
    W, H = 240, 86
    c = Cv(W, H)
    # speed lines
    for k, y in enumerate((44, 52, 60, 68)):
        c.rect(4 + k * 6, y, 46 + k * 4, y + 2.4, fill=rgba(GOLD if k % 2 == 0 else (0, 160, 96)), r=1.2)
    big = Cv(W, H)
    big.text(124, 21, 'LEKKER', 'Black', 22, GOLD_L, outline=GREEN_D, ow=2.2)
    big.text(130, 58, 'TAXI RUSH', 'Black', 34, (255, 255, 255), outline=GREEN_D, ow=2.8)
    im = big.im
    # italic skew for speed
    im = im.transform(im.size, Image.AFFINE, (1, 0.22, -0.22 * im.height * 0.5, 0, 1, 0), resample=Image.BICUBIC)
    # gold underline under TAXI RUSH via shadow layer
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    a = im.split()[3].filter(ImageFilter.MaxFilter(9))
    sh.paste(Image.new('RGBA', im.size, (0, 40, 24, 255)), (16, 16), a)
    c.im.alpha_composite(sh)
    c.im.alpha_composite(im)
    return c


def menu_bg():
    W, H = 256, 192
    c = Cv(W, H)
    m = c.mask('rect', 0, 0, W, H)
    c.grad(m, [(0, (0, 96, 60)), (0.6, (0, 60, 38)), (1, (0, 36, 22))], 0, 0, 0, H)
    # diagonal livery band
    c.poly([(0, 120), (W, 40), (W, 64), (0, 144)], fill=(0, 132, 80, 120))
    c.poly([(0, 144), (W, 64), (W, 70), (0, 150)], fill=(255, 184, 28, 140))
    c.poly([(0, 114), (W, 34), (W, 38), (0, 118)], fill=(255, 184, 28, 90))
    # faint hand signs watermark
    for (x, y, k) in ((14, 18, 0), (210, 140, 1), (200, 14, 2), (20, 150, 0)):
        tmp = Cv(W, H)
        hand_icon(tmp, x, y, 30, k)
        tm = tmp.im
        al = tm.split()[3].point(lambda v: v * 0.16)
        tm.putalpha(al)
        c.im.alpha_composite(tm)
    # road-dash border top & bottom
    c.rect(0, 0, W, 5, fill=(20, 20, 24))
    c.rect(0, H - 5, W, H, fill=(20, 20, 24))
    for x in range(0, W, 16):
        c.rect(x + 2, 1.8, x + 10, 3.2, fill=(240, 200, 60))
        c.rect(x + 2, H - 3.2, x + 10, H - 1.8, fill=(240, 200, 60))
    return c.img().convert('RGB')


def cover():
    W, H = 128, 115
    big = Image.new('RGB', (256, 230))
    bg = title_bg().resize((256, 192))
    big.paste(bg.crop((0, 0, 256, 192)), (0, 0))
    near = title_near()
    big.paste(near.crop((60, 0, 316, 72)), (0, 112), near.crop((60, 0, 316, 72)))
    road = title_road()
    big.paste(road, (0, 184))
    big.paste(road.crop((0, 30, 256, 40)).resize((256, 10)), (0, 222))
    tx = finish(taxi_side_cv(0)).resize((170, 75), Image.LANCZOS)
    big.paste(tx, (44, 142), tx)
    lg = finish(logo())
    big.paste(lg, (8, 6), lg)
    im = big.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 184, 28))
    return im


def icon():
    c = Cv(32, 32)
    c.rect(0, 0, 32, 32, fill=(0, 110, 66), r=6)
    c.rect(0, 20, 32, 23, fill=(255, 184, 28))
    tx = finish(taxi_side_cv(0))
    im = c.img()
    t = tx.resize((30, 14), Image.LANCZOS)
    im.alpha_composite(t, (1, 9))
    return im


def main():
    total = 0
    total += save_bin(dashboard(), 'dash')
    im, sh, fw, fh = sheet([(route_board(k).img(), None) for k in range(3)], 1)
    total += save_bin(im, 'boards')
    total += save_bin(fare_meter().img(), 'meter')
    im, sh, fw, fh = sheet([(seat(v).img(), None) for v in range(-1, 6)])
    total += save_bin(im, 'seats')
    im, sh, fw, fh = sheet([(hooter(p).img(), None) for p in (0, 1)])
    total += save_bin(im, 'hooter')
    im, sh, fw, fh = sheet([(drop_button(s).img(), None) for s in (0, 1, 2)])
    total += save_bin(im, 'dropbtn')
    im, sh, fw, fh = sheet([(dice(GOLD, 5).img(), None), (dice((0, 140, 86), 3).img(), None)])
    total += save_bin(im, 'dice')
    im, sh, fw, fh = sheet([(star(1).img(), None), (star(0).img(), None), (dent_icon(1).img(), None), (dent_icon(0).img(), None)])
    total += save_bin(im, 'icons')
    total += save_bin(title_bg(), 'title_bg')
    total += save_bin(title_near(), 'title_near')
    total += save_bin(title_road(), 'title_road')
    im, sh, fw, fh = sheet([add_shadow(finish(taxi_side_cv(f)), 0, 0) for f in (0, 1)], 1)
    total += save_bin(im, 'taxiside')
    total += save_bin(finish(logo()), 'logo')
    total += save_bin(menu_bg(), 'menu_bg')
    cv = cover()
    cv.save(os.path.join(GAME, 'cover.png'))
    ic = icon()
    ic.save(os.path.join(OUT, 'icon_big.png'))
    lkassets.save_icon_bmp(ic, os.path.join(GAME, 'icon.bmp'))
    print('ui art bytes', total)


if __name__ == '__main__':
    main()
