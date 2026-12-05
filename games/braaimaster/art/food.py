"""Food sprites: 5 cook stages each (0 raw, 1 half, 2 perfect, 3 overdone, 4 burnt)."""
import math
import numpy as np
from artlib import *  # noqa

STAGES = 5


def grill_marks(H, W, stage, spacing=7.5, width=1.7, angle=35, seed=0):
    """multiplier field (H,W) with diagonal sear marks at 4x."""
    if stage < 2 or stage >= 4:
        return np.ones((H, W))
    yy, xx = np.mgrid[0:H, 0:W]
    a = math.radians(angle)
    u = (xx * math.cos(a) + yy * math.sin(a)) / S
    ph = (u % spacing) / spacing
    d = np.abs(ph - 0.5) * spacing
    m = np.clip((width / 2 - d) / 0.6 + 0.5, 0, 1)
    n = noise(H, W, 10 * S, seed=seed + 5)
    m *= 0.6 + 0.4 * n
    depth = {2: 0.42, 3: 0.32}[stage]
    return 1 - depth * m


def char_tex(H, W, stage, seed):
    """ash flecks / char texture for overdone & burnt"""
    n = noise(H, W, 2.5 * S, seed=seed, octaves=2)
    return n


def finish(rgb, mask, H, W, outline_dark=0.33, r=3.2):
    a = np.zeros((H, W, 4))
    a[..., :3] = np.clip(rgb, 0, 255)
    a[..., 3] = np.clip(mask, 0, 1) * 255
    return outline(a, r, dark=outline_dark)


# ---------------------------------------------------------------- boerewors coil
WORS_COL = [(204, 96, 104), (192, 112, 92), (172, 88, 44), (112, 58, 30), (44, 34, 31)]


def wors(stage, w=44, h=42):
    W, H = w * S, h * S
    cx, cy = w / 2 * S, h / 2 * S
    pts = []
    th = 0.0
    b = 1.13 * S
    while th < 4.35 * math.pi:
        r = 3.0 * S + b * th
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
        th += 0.03
    R = 3.45 * S
    d, idx = tube_dist(pts, W, H)
    mask = np.clip((R - d) / 1.5 + 0.5, 0, 1)
    hgt = np.sqrt(np.clip(1 - (d / R) ** 2, 0, 1))
    col = np.array(WORS_COL[stage], float)
    tex = noise(H, W, 3 * S, seed=11, octaves=2)
    rgb = np.broadcast_to(col, (H, W, 3)) * (0.9 + 0.2 * tex)[..., None]
    # fat flecks & coriander spice (visible mostly raw)
    g = np.random.default_rng(3)
    fl = np.zeros((H, W))
    sp = np.zeros((H, W))
    mm = M(w, h)
    for _ in range(70):
        i = g.integers(len(pts))
        x, y = pts[i]
        mm.circle(x / S + g.uniform(-2, 2), y / S + g.uniform(-2, 2), g.uniform(0.35, 0.6))
    fl = mm.m()
    mm = M(w, h)
    for _ in range(55):
        i = g.integers(len(pts))
        x, y = pts[i]
        mm.circle(x / S + g.uniform(-2, 2), y / S + g.uniform(-2, 2), g.uniform(0.3, 0.5))
    sp = mm.m()
    flc = [(245, 215, 210), (235, 200, 170), (210, 150, 80), (150, 90, 50), (60, 50, 45)][stage]
    spc = [(110, 60, 50), (100, 60, 40), (90, 45, 20), (60, 30, 15), (25, 20, 18)][stage]
    rgb = rgb * (1 - fl[..., None] * 0.8) + np.array(flc) * fl[..., None] * 0.8
    rgb = rgb * (1 - sp[..., None] * 0.7) + np.array(spc) * sp[..., None] * 0.7
    # twist ridges along the casing every few px (sausage links feel)
    tw = 0.94 + 0.06 * np.cos(idx * 0.55)
    rgb *= tw[..., None]
    # cooking: darker on top surfaces for overdone, ash for burnt
    if stage >= 3:
        c = char_tex(H, W, stage, 21)
        k = 0.25 if stage == 3 else 0.5
        rgb *= (1 - k * (c > 0.55))[..., None]
    rgb *= grill_marks(H, W, stage, seed=1)[..., None]
    spec = [0.35, 0.35, 0.55, 0.3, 0.06][stage]
    lit = shade(hgt, np.ones(3), k=R * 0.9, amb=0.55, dif=0.6, spec=0.0)
    s = shade(hgt, np.zeros(3), k=R * 0.9, spec=spec, shin=26)
    rgb = rgb * lit + s
    if stage == 4:
        ash = noise(H, W, 2 * S, seed=33, octaves=2)
        am = np.clip((ash - 0.62) * 6, 0, 1) * hgt
        rgb = rgb * (1 - am[..., None]) + np.array([150, 145, 140]) * am[..., None]
    a = finish(rgb, mask, H, W)
    # two crossed skewers holding the coil
    for ang, off in ((0.38, 0), (0.38 + math.pi / 2, 1)):
        x0, y0 = cx / S - math.cos(ang) * 21, cy / S - math.sin(ang) * 20
        x1, y1 = cx / S + math.cos(ang) * 21, cy / S + math.sin(ang) * 20
        sm = M(w, h).line([(x0, y0), (x1, y1)], 1.5).m()
        wood = [(226, 196, 140), (220, 188, 132), (200, 160, 100), (150, 110, 70), (60, 48, 40)][stage]
        sh = dome(sm, 2)
        srgb = shade(sh, wood, k=4, amb=0.6, dif=0.5, spec=0.2)
        sk = finish(srgb, sm, H, W, r=2.2, outline_dark=0.4)
        over(a, sk)
    return a


# ---------------------------------------------------------------- lamb chop
def chop(stage, w=40, h=34):
    W, H = w * S, h * S
    a = np.zeros((H, W, 4))
    meat_c = [(198, 66, 78), (188, 92, 84), (156, 82, 44), (104, 56, 32), (42, 32, 29)][stage]
    fat_c = [(246, 232, 222), (240, 214, 190), (228, 172, 92), (160, 100, 52), (52, 42, 36)][stage]
    bone_c = [(240, 232, 214), (236, 224, 200), (232, 206, 156), (190, 160, 118), (84, 74, 64)][stage]
    # frenched rib bone sticking out to the right
    bm = M(w, h).line([(16, 19), (35, 9)], 3.6).circle(36, 8.5, 2.6).m()
    bh = dome(bm, 6)
    brgb = np.array(bone_c) * shade(bh, np.ones(3), k=8, amb=0.6, dif=0.5) + shade(bh, np.zeros(3), k=8, spec=0.3)
    if stage >= 2:
        tip = M(w, h).circle(36, 8.5, 3.2).m()
        brgb *= (1 - [0, 0, 0.25, 0.4, 0.6][stage] * tip)[..., None]
    over(a, finish(brgb, bm, H, W, r=2.6))
    whole = M(w, h).ellipse(2, 6, 28, 32).ellipse(8, 4, 30, 27).m()
    mw = (boxblur(whole, 2) > 0.5).astype(float)
    eye = M(w, h).ellipse(2, 9, 26, 32).m()
    inner = np.clip(eye, 0, 1) * mw
    fat = np.clip(mw - inner, 0, 1)
    tex = noise(H, W, 2.5 * S, seed=4, octaves=2)
    rgb = np.zeros((H, W, 3))
    rgb += np.array(meat_c) * (0.85 + 0.3 * tex)[..., None] * inner[..., None]
    marb = noise(H, W, 1.8 * S, seed=8)
    mb = np.clip((marb - 0.7) * 5, 0, 1) * inner * (1 if stage < 3 else 0.4)
    rgb = rgb * (1 - mb[..., None] * 0.5) + np.array(fat_c) * mb[..., None] * 0.5
    rgb += np.array(fat_c) * (0.9 + 0.2 * tex)[..., None] * fat[..., None]
    # crispy fat rim is darker at the very edge when cooked
    if stage >= 2:
        edge = np.clip(mw - boxblur(mw, 5), 0, 1) * 2
        rgb *= (1 - 0.3 * np.clip(edge, 0, 1))[..., None]
    if stage >= 3:
        c = char_tex(H, W, stage, 31)
        k = 0.22 if stage == 3 else 0.45
        rgb *= (1 - k * (c > 0.55))[..., None]
    rgb *= grill_marks(H, W, stage, seed=2)[..., None]
    hgt = dome(mw, 5 * S)
    spec = [0.3, 0.3, 0.45, 0.25, 0.05][stage]
    rgb = rgb * shade(hgt, np.ones(3), k=6 * S, amb=0.55, dif=0.6) + shade(hgt, np.zeros(3), k=6 * S, spec=spec, shin=18)
    if stage == 4:
        ash = noise(H, W, 2 * S, seed=37, octaves=2)
        am = np.clip((ash - 0.62) * 6, 0, 1) * mw
        rgb = rgb * (1 - am[..., None]) + np.array([150, 145, 140]) * am[..., None]
    over(a, finish(rgb, mw, H, W))
    return a


# ---------------------------------------------------------------- sosatie
SOS_COLS = {
    'meat': [(196, 82, 84), (186, 100, 84), (156, 80, 42), (102, 54, 30), (40, 31, 28)],
    'onion': [(238, 230, 218), (230, 214, 186), (210, 168, 100), (140, 96, 56), (46, 38, 33)],
    'apri': [(250, 162, 58), (244, 150, 54), (222, 118, 40), (150, 76, 30), (46, 36, 29)],
    'pep': [(72, 164, 62), (72, 152, 56), (84, 122, 42), (62, 76, 32), (36, 36, 29)],
}


def sosatie(stage, w=46, h=26):
    W, H = w * S, h * S
    x0, y0, x1, y1 = 1, 20, 45, 6
    a = np.zeros((H, W, 4))
    stick = M(w, h).line([(x0, y0), (x1, y1)], 1.4).m()
    wood = [(226, 196, 140), (220, 188, 132), (196, 156, 96), (140, 100, 62), (55, 45, 38)][stage]
    st = finish(shade(dome(stick, 2), wood, k=4, amb=0.6, dif=0.5, spec=0.2), stick, H, W, r=2.2, outline_dark=0.4)
    over(a, st)
    seq = ['meat', 'onion', 'meat', 'apri', 'meat', 'pep', 'meat']
    ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(ang), math.sin(ang)
    for i, kind in enumerate(seq):
        t = 0.15 + i * 0.118
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        hw, hh = 3.7, 5.3 if kind != 'onion' else 5.6
        if kind == 'onion':
            hw = 2.2
        pts = []
        for (u, v) in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
            pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
        m = M(w, h).poly(pts).m()
        m = np.clip(boxblur(m, 3) * 1.6 - 0.3, 0, 1)
        col = SOS_COLS[kind][stage]
        g = np.random.default_rng(50 + i)
        tex = noise(H, W, 2 * S, seed=60 + i)
        rgb = np.array(col) * (0.85 + 0.3 * tex)[..., None]
        if kind == 'onion':
            # onion layers stripes
            yy, xx = np.mgrid[0:H, 0:W]
            u = ((xx / S - cx) * ca + (yy / S - cy) * sa)
            rgb *= (0.9 + 0.1 * np.cos(u * 4.5))[..., None]
        if stage >= 3:
            c = char_tex(H, W, stage, 70 + i)
            k = 0.25 if stage == 3 else 0.4
            rgb *= (1 - k * (c > 0.55))[..., None]
        if stage in (2, 3):
            ch = noise(H, W, 1.6 * S, seed=80 + i)
            rgb *= (1 - 0.35 * (ch > 0.68))[..., None]
        hgt = dome(m, 7)
        spec = [0.35, 0.4, 0.6, 0.3, 0.05][stage]
        rgb = rgb * shade(hgt, np.ones(3), k=3.5 * S, amb=0.55, dif=0.6) + shade(hgt, np.zeros(3), k=3.5 * S, spec=spec, shin=20)
        over(a, finish(rgb, m, H, W, r=2.6))
    return a


# ---------------------------------------------------------------- mielie
def mielie(stage, w=46, h=22):
    W, H = w * S, h * S
    cob = M(w, h).ellipse(9, 3, 45, 19).m()
    # taper to right
    cob = np.clip(cob, 0, 1)
    a = np.zeros((H, W, 4))
    # husk leaves (behind, left end)
    husk_c = [(150, 186, 80), (156, 180, 78), (170, 165, 70), (120, 105, 50), (50, 44, 34)][stage]
    hk = M(w, h)
    hk.poly([(12, 11), (1, 2), (4, 9)])
    hk.poly([(12, 11), (0, 12), (3, 16)])
    hk.poly([(12, 12), (3, 21), (8, 18)])
    hk.poly([(12, 10), (6, 1), (10, 5)])
    hm = boxblur(hk.m(), 2)
    hm = np.clip(hm * 1.4, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    veins = 0.9 + 0.1 * np.cos((yy / S) * 5 + (xx / S) * 1.2)
    hrgb = np.array(husk_c) * veins[..., None]
    hrgb = hrgb * shade(dome(hm, 6), np.ones(3), k=6, amb=0.6, dif=0.5)
    over(a, finish(hrgb, hm, H, W, r=2.5))
    # kernels
    km = M(w, h)
    rows = 6
    g = np.random.default_rng(9)
    kern = []
    for i in range(14):
        x = 12 + i * 2.45
        for j in range(rows):
            # spread over visible width of cob, compress near edges
            t = (j + 0.5) / rows
            y = 11 + math.sin((t - 0.5) * math.pi * 0.92) * 7.2
            rx = 1.15
            ry = 1.35 * math.cos((t - 0.5) * math.pi * 0.85) + 0.25
            if x > 41:
                ry *= 0.8
            km.ellipse(x - rx, y - ry, x + rx, y + ry)
            kern.append((x, y))
    kmask = km.m() * cob
    base_h = np.sqrt(np.clip(boxblur(cob, 10), 0, 1)) * cob
    kh = boxblur(kmask, 2)
    hgt = base_h * 0.8 + kh * 0.25
    # kernel colour with toasting per kernel
    rgb = np.zeros((H, W, 3))
    kcol = np.array([(246, 222, 110), (250, 212, 80), (248, 200, 70), (230, 180, 60), (200, 150, 50)][stage], float)
    rgb[:] = kcol
    thr = [0.0, 0.1, 0.38, 0.72, 0.96][stage]
    tc = [(0, 0, 0), (200, 140, 60), (188, 116, 38), (108, 64, 26), (36, 30, 26)][stage]
    gg = np.random.default_rng(77)
    tm = M(w, h)
    for (x, y) in kern:
        if gg.random() < thr:
            tm.circle(x, y, 1.3)
    tmask = tm.m() * kmask
    rgb = rgb * (1 - tmask[..., None]) + np.array(tc) * tmask[..., None]
    if stage == 4:
        rgb = rgb * 0.45 + np.array((34, 28, 24)) * 0.55
    # gaps between kernels darker
    gap = np.clip(1 - kmask * 1.2, 0, 1) * cob
    rgb *= (1 - 0.35 * gap)[..., None]
    spec = [0.3, 0.45, 0.6, 0.3, 0.05][stage]
    rgb = rgb * shade(hgt, np.ones(3), k=6 * S, amb=0.55, dif=0.6) + shade(hgt, np.zeros(3), k=6 * S, spec=spec, shin=30)
    over(a, finish(rgb, cob, H, W, r=3))
    return a


# ---------------------------------------------------------------- braaibroodjie
def broodjie(stage, w=38, h=36):
    W, H = w * S, h * S
    a = np.zeros((H, W, 4))
    # cheese drips & tomato peeking (under the bread)
    ch = M(w, h)
    ch.ellipse(0, 9, 9, 19).ellipse(1, 16, 6, 23).ellipse(27, 21, 37, 29).ellipse(12, 27, 23, 35).ellipse(18, 30, 22, 36).ellipse(18, 0, 27, 7)
    cm = ch.m()
    cheese_c = [(252, 214, 84), (252, 196, 52), (246, 176, 40), (190, 120, 36), (56, 44, 32)][stage]
    crgb = np.array(cheese_c) * shade(dome(cm, 6), np.ones(3), k=8, amb=0.6, dif=0.5)[..., :] + shade(dome(cm, 6), np.zeros(3), k=8, spec=0.5)
    over(a, finish(crgb, cm, H, W, r=2.5))
    tom = M(w, h).ellipse(29, 5, 37, 16).m()
    tcol = [(214, 52, 44), (206, 54, 42), (190, 50, 36), (120, 40, 30), (46, 34, 30)][stage]
    trgb = np.array(tcol) * shade(dome(tom, 6), np.ones(3), k=8, amb=0.6, dif=0.5) + shade(dome(tom, 6), np.zeros(3), k=8, spec=0.5)
    over(a, finish(trgb, tom, H, W, r=2.5))
    bm = M(w, h).rrect(4, 3, 33, 32, 5).m()
    bread = [(242, 230, 204), (240, 214, 166), (222, 166, 78), (150, 96, 42), (44, 35, 30)][stage]
    crust = [(214, 176, 120), (206, 150, 90), (180, 112, 50), (110, 66, 30), (30, 25, 22)][stage]
    inner = M(w, h).rrect(6, 5, 31, 30, 4).m()
    inner = boxblur(inner, 4)
    tex = noise(H, W, 1.2 * S, seed=90, octaves=2)
    rgb = np.array(bread) * (0.9 + 0.2 * tex)[..., None]
    rgb = rgb * inner[..., None] + np.array(crust) * (1 - inner)[..., None]
    # toasting is uneven: lighter centre for half/perfect
    if stage in (1, 2, 3):
        rr = radial(H, W, W / 2, H / 2, W * 0.55)
        rgb *= (0.93 + 0.12 * rr)[..., None]
    if stage >= 3:
        c = char_tex(H, W, stage, 95)
        k = 0.2 if stage == 3 else 0.4
        rgb *= (1 - k * (c > 0.55))[..., None]
    rgb *= grill_marks(H, W, stage, spacing=6.5, width=1.8, angle=45, seed=3)[..., None]
    hgt = dome(bm, 6 * S) + tex * 0.04
    spec = [0.1, 0.12, 0.25, 0.15, 0.04][stage]
    rgb = rgb * shade(hgt, np.ones(3), k=5 * S, amb=0.6, dif=0.55) + shade(hgt, np.zeros(3), k=5 * S, spec=spec, shin=12)
    over(a, finish(rgb, bm, H, W, r=3))
    return a


# ---------------------------------------------------------------- pap (icon only)
def pap_bowl(w=26, h=24):
    W, H = w * S, h * S
    a = np.zeros((H, W, 4))
    plate = M(w, h).ellipse(1, 3, 25, 23).m()
    prgb = np.array((236, 240, 244)) * shade(dome(plate, 10), np.ones(3), k=4, amb=0.7, dif=0.4)
    rim = plate - M(w, h).ellipse(4, 6, 22, 20).m()
    prgb = prgb * (1 - 0.15 * np.clip(rim, 0, 1))[..., None]
    pr = finish(prgb, plate, H, W, r=2.5)
    # blue rim band (enamel plate)
    band = np.clip(plate - M(w, h).ellipse(2, 4, 24, 22).m(), 0, 1)
    paint(pr, (40, 90, 170), band)
    over(a, pr)
    mound = M(w, h).ellipse(5, 5, 19, 18).ellipse(8, 3, 17, 13).m()
    mound = np.clip(mound, 0, 1)
    bump = noise(H, W, 2 * S, seed=5, octaves=2)
    hgt = dome(mound, 5 * S) + 0.08 * bump
    mrgb = np.array((248, 246, 236)) * shade(hgt, np.ones(3), k=6 * S, amb=0.62, dif=0.45) + shade(hgt, np.zeros(3), k=6 * S, spec=0.2)
    over(a, finish(mrgb, mound, H, W, r=2, outline_dark=0.7))
    sauce = M(w, h).ellipse(13, 12, 23, 20).m()
    sn = noise(H, W, 1.5 * S, seed=7)
    srgb = np.array((206, 62, 40)) * (0.85 + 0.3 * sn)[..., None]
    bits = np.clip((sn - 0.72) * 6, 0, 1)
    srgb = srgb * (1 - bits[..., None]) + np.array((240, 200, 160)) * bits[..., None]
    sh = dome(sauce, 6)
    srgb = srgb * shade(sh, np.ones(3), k=10, amb=0.6, dif=0.5) + shade(sh, np.zeros(3), k=10, spec=0.6, shin=30)
    over(a, finish(srgb, sauce, H, W, r=2))
    return a


FOODS = [('wors', wors, 44, 42), ('chop', chop, 40, 34), ('sosatie', sosatie, 46, 26),
         ('mielie', mielie, 46, 22), ('broodjie', broodjie, 38, 36)]
