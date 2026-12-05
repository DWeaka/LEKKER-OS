"""Backgrounds: the backyard (top screen) and the braai seen from above (bottom screen), + coal frames."""
import math
import numpy as np
from artlib import *  # noqa

W1, H1 = 256, 192
W4, H4 = W1 * S, H1 * S

# grill opening on the bottom screen (1x) - keep in sync with game.h
GX, GY, GW, GH = 56, 13, 140, 174


def put(base, rgb, mask):
    m = np.clip(mask, 0, 1)[..., None]
    base[:] = base * (1 - m) + np.asarray(rgb, float) * m
    return base


def soft(mask, r=1.5):
    return np.clip(boxblur(mask, r), 0, 1)


BRICKS = [(182, 94, 58), (168, 82, 50), (192, 108, 64), (150, 72, 46), (176, 100, 70), (160, 88, 60), (196, 118, 78)]


def brick_field(H, W, y0, course=4.6, length=11.5, seed=5, x0=0, vertical=False):
    """returns (rgb, mortar_mask) face-brick pattern at 4x."""
    g = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    if vertical:
        yy, xx = xx, yy
    cy = (yy / S - y0) / course
    ci = np.floor(cy).astype(int)
    xs = xx / S - x0 + (ci % 2) * length / 2
    bi = np.floor(xs / length).astype(int)
    fy = (cy - ci) * course
    fx = xs - bi * length
    mort = ((fy < 0.85) | (fx < 0.9)).astype(float)
    mort = soft(mort, 1)
    tab = g.integers(0, len(BRICKS), size=(400, 400))
    jit = g.uniform(0.88, 1.1, size=(400, 400))
    idx = tab[ci % 400, bi % 400]
    cols = np.array(BRICKS, float)[idx] * jit[ci % 400, bi % 400][..., None]
    tex = noise(H, W, 1.2 * S, seed=seed + 1, octaves=2)
    cols *= (0.86 + 0.24 * tex)[..., None]
    # slight bevel: lighter top edge of each brick, darker bottom
    bev = np.where(fy < 1.6, 1.08, np.where(fy > course - 0.9, 0.9, 1.0))
    cols *= bev[..., None]
    mortar = np.array((198, 188, 168)) * (0.85 + 0.2 * tex)[..., None]
    rgb = cols * (1 - mort[..., None]) + mortar * mort[..., None]
    return rgb, mort


def canopy(H, W, blobs, seed, cell=1.6):
    m = M(W // S, H // S)
    for b in blobs:
        m.ellipse(*b)
    base = m.m()
    n = noise(H, W, 3 * S, seed=seed, octaves=3)
    edge = boxblur(base, 6 * S / 4) + (n - 0.5) * 0.55
    mask = soft((edge > 0.42).astype(float), 1)
    clusters = noise(H, W, cell * S, seed=seed + 2, octaves=2)
    return mask, clusters, base


# ---------------------------------------------------------------- the yard (top)
def yard_layers():
    H, W = H4, W4
    rgb = vgrad(H, W, [(0, (64, 142, 228)), (0.22, (120, 186, 240)), (0.32, (186, 222, 246)), (1, (186, 222, 246))])
    sky_mask = np.ones((H, W))
    # sun glow
    sun = radial(H, W, 236 * S, 6 * S, 70 * S)
    rgb += np.array((255, 240, 190)) [None, None, :] * (sun ** 2)[..., None] * 0.5
    # clouds
    cl = M(W1, H1)
    for (x, y, rx, ry) in [(130, 22, 22, 6), (146, 18, 14, 7), (118, 24, 12, 5), (200, 34, 18, 5), (214, 30, 10, 5), (60, 12, 16, 4)]:
        cl.ellipse(x - rx, y - ry, x + rx, y + ry)
    cm = boxblur(cl.m(), 3 * S)
    put(rgb, (250, 252, 255), cm * 0.9)
    # flat-topped mountain far away
    mt = M(W1, H1).poly([(52, 62), (78, 37), (84, 34), (150, 34), (158, 38), (186, 62)]).m()
    mtn = vgrad(H, W, [(0, (120, 150, 190)), (0.3, (140, 170, 205)), (1, (150, 180, 210))])
    put(rgb, mtn, soft(mt, 1.5))
    # neighbour houses with windows
    win = np.zeros((H, W))
    roofs = [((100, 44, 186, 44), (143, 28)), ((176, 46, 250, 46), (213, 33))]
    for (x0, y0, x1, _), (px, py) in roofs:
        wall = M(W1, H1).rect(x0 + 5, y0 - 1, x1 - 5, 60).m()
        put(rgb, (232, 220, 196), wall)
        r = M(W1, H1).poly([(x0, y0), (px, py), (x1, y0)]).m()
        roofc = (150, 66, 52) if x0 < 150 else (96, 104, 110)
        rr = np.array(roofc) * (0.9 + 0.1 * np.cos(np.mgrid[0:H, 0:W][1] / S * 1.6))[..., None]
        put(rgb, rr, soft(r, 1))
        put(rgb, darker3(roofc, 0.6), soft(M(W1, H1).line([(x0, y0), (px, py), (x1, y0)], 1.2).m(), 0.5))
    for (x, y) in [(112, 47), (128, 47), (158, 47), (172, 47), (190, 49), (204, 49), (232, 49)]:
        wm = M(W1, H1).rect(x, y, x + 8, y + 7).m()
        put(rgb, (60, 70, 90), wm)
        put(rgb, (150, 190, 220), M(W1, H1).rect(x + 1, y + 1, x + 7, y + 6).m())
        put(rgb, (220, 235, 245), M(W1, H1).poly([(x + 1, y + 1), (x + 4, y + 1), (x + 1, y + 4)]).m() * 0.7)
        win += M(W1, H1).rect(x + 1, y + 1, x + 7, y + 6).m()
        put(rgb, (240, 240, 236), M(W1, H1).rect(x + 3.6, y, x + 4.4, y + 7).m())
    # ---- face-brick boundary wall
    wtop, wbot = 56, 104
    brick, _ = brick_field(H, W, wtop)
    wm = M(W1, H1).rect(0, wtop, 256, wbot).m()
    shade_w = vgrad(H, W, [(0, (1.05, 1.05, 1.05)), (wbot / 192 - 0.05, (1.0, 1.0, 1.0)), (wbot / 192, (0.7, 0.7, 0.72)), (1, (0.7, 0.7, 0.7))])
    put(rgb, brick * shade_w, wm)
    cop = M(W1, H1).rect(-2, wtop - 3.5, 258, wtop + 0.5).m()
    put(rgb, vgrad(H, W, [(0, (226, 222, 214)), (wtop / 192, (200, 196, 188)), (1, (180, 176, 170))]), cop)
    put(rgb, (140, 136, 130), M(W1, H1).rect(-2, wtop + 0.2, 258, wtop + 1.2).m())
    # gate (right)
    gate = M(W1, H1).rect(236, wtop - 8, 258, wbot).m()
    gw = np.array((150, 98, 56)) * (0.9 + 0.12 * np.cos(np.mgrid[0:H, 0:W][1] / S * 1.9 + 1))[..., None]
    put(rgb, gw, gate)
    for y in (wtop - 2, wbot - 10):
        put(rgb, (100, 64, 36), M(W1, H1).rect(236, y, 258, y + 2).m())
    put(rgb, (90, 90, 96), M(W1, H1).rect(234, wtop - 9, 237, wbot).m())
    # ---- lawn
    lawn = M(W1, H1).rect(0, wbot, 256, 192).m()
    lg = vgrad(H, W, [(0, (120, 182, 74)), (wbot / 192, (120, 182, 74)), (1, (66, 136, 44))])
    yy, xx = np.mgrid[0:H, 0:W]
    stripes = 0.95 + 0.06 * np.sign(np.sin((xx / S + yy / S * 0.6) / 14))
    gn = noise(H, W, 0.7 * S, seed=21, octaves=2)
    lg = lg * stripes[..., None] * (0.9 + 0.2 * gn)[..., None]
    put(rgb, lg, lawn)
    # tree shadows on the lawn
    tsh = M(W1, H1).ellipse(-20, 106, 96, 126).ellipse(176, 104, 240, 118).m()
    put(rgb, rgb * 0.72, boxblur(tsh, 4 * S) * lawn)
    # ---- washing line
    for px in (104, 182):
        pole = M(W1, H1).rect(px - 1.2, 58, px + 1.2, 116).m()
        put(rgb, (150, 150, 158), pole)
        put(rgb, (205, 205, 212), M(W1, H1).rect(px - 1.2, 58, px - 0.4, 116).m())
        put(rgb, (150, 150, 158), M(W1, H1).rect(px - 8, 58, px + 8, 60).m())
    line_pts = [(104 + i * 78 / 20, 60 + 4 * math.sin(math.pi * i / 20)) for i in range(21)]
    put(rgb, (230, 230, 230), M(W1, H1).line(line_pts, 0.6).m())
    clothes = [(110, 12, 16, (0, 122, 74), 'shirt'), (125, 10, 20, (255, 190, 40), 'towel'), (137, 16, 22, (245, 245, 240), 'sheet'),
               (155, 9, 14, (210, 60, 50), 'shirt'), (166, 10, 18, (40, 90, 180), 'towel')]
    for (x, cw, ch, col, kind) in clothes:
        y = 60 + 4 * math.sin(math.pi * (x + cw / 2 - 104) / 78)
        cm = M(W1, H1)
        if kind == 'shirt':
            cm.poly([(x, y), (x + cw, y), (x + cw + 3, y + 5), (x + cw, y + 6), (x + cw - 1, y + ch), (x + 1, y + ch), (x, y + 6), (x - 3, y + 5)])
        else:
            cm.rect(x, y, x + cw, y + ch)
        mm = cm.m()
        fold = 0.9 + 0.12 * np.cos((xx / S - x) * 1.3)
        cc = np.array(col) * fold[..., None]
        put(rgb, cc, mm)
        put(rgb, darker3(col, 0.55), np.clip(dilate(mm, 3) - mm, 0, 1))
        put(rgb, (120, 90, 60), M(W1, H1).rect(x + 1, y - 1, x + 2.2, y + 1.5).m())
        put(rgb, (120, 90, 60), M(W1, H1).rect(x + cw - 2.2, y - 1, x + cw - 1, y + 1.5).m())
    # ---- camping chairs (green & gold)
    for (x, col) in ((140, (0, 128, 78)), (164, (240, 176, 30))):
        y = 96
        put(rgb, (70, 70, 74), M(W1, H1).line([(x, y + 22), (x + 16, y + 8)], 1.0).line([(x + 16, y + 22), (x, y + 8)], 1.0).m())
        seat = M(W1, H1).rrect(x - 1, y - 2, x + 17, y + 11, 2).m()
        put(rgb, darker3(col, 0.55), np.clip(dilate(seat, 3) - seat, 0, 1))
        put(rgb, np.array(col) * (0.9 + 0.1 * np.cos(yy / S * 2.5))[..., None], seat)
        put(rgb, darker3(col, 0.75), M(W1, H1).rect(x - 1, y + 7, x + 17, y + 11).m())
        put(rgb, (70, 70, 74), M(W1, H1).rect(x - 2, y - 2, x - 0.8, y + 14).m())
        put(rgb, (70, 70, 74), M(W1, H1).rect(x + 16.8, y - 2, x + 18, y + 14).m())
    # ---- jacaranda tree (left)
    trunk = M(W1, H1).poly([(26, 112), (36, 112), (34, 70), (44, 46), (40, 44), (31, 62), (22, 40), (18, 42), (28, 72)]).m()
    tk = np.array((96, 74, 60)) * (0.85 + 0.25 * noise(H, W, 1.2 * S, seed=3))[..., None]
    put(rgb, tk, soft(trunk, 1))
    put(rgb, (70, 52, 42), soft(np.clip(dilate(trunk, 3) - trunk, 0, 1), 0.5))
    cmask, cl2, cbase = canopy(H, W, [(-30, -10, 60, 40), (10, -14, 100, 36), (-10, 20, 70, 58), (40, 10, 98, 50)], seed=40)
    hgt = boxblur(cmask, 8 * S)
    lit = shade(hgt + cl2 * 0.08, np.ones(3), k=60, amb=0.55, dif=0.6)
    purple = np.array((150, 112, 206))
    pc = purple * (0.75 + 0.5 * cl2)[..., None]
    pc = pc * lit
    holes = np.clip((noise(H, W, 2.2 * S, seed=44) - 0.74) * 5, 0, 1) * cbase
    pc = pc * (1 - 0.5 * holes[..., None])
    put(rgb, pc, cmask)
    put(rgb, (98, 70, 140), np.clip(dilate(cmask, 3) - cmask, 0, 1) * 0.8)
    # blossoms on lawn
    g = np.random.default_rng(12)
    bl = M(W1, H1)
    for _ in range(160):
        x = g.uniform(-4, 104)
        y = g.uniform(106, 150) if g.random() < 0.8 else g.uniform(150, 190)
        bl.circle(x, y, g.uniform(0.5, 1.1))
    put(rgb, (176, 140, 226), bl.m())
    # ---- lemon tree (right, in front of wall)
    trunk2 = M(W1, H1).poly([(205, 112), (211, 112), (210, 90), (215, 80), (212, 79), (207, 86), (203, 78), (200, 80), (205, 92)]).m()
    put(rgb, (100, 76, 58), soft(trunk2, 1))
    lm, lcl, lb = canopy(H, W, [(184, 36, 238, 86), (176, 52, 220, 92), (200, 46, 240, 90)], seed=50, cell=1.3)
    hgt = boxblur(lm, 7 * S)
    lit = shade(hgt + lcl * 0.08, np.ones(3), k=60, amb=0.55, dif=0.6)
    gc = np.array((54, 124, 52)) * (0.7 + 0.55 * lcl)[..., None] * lit
    put(rgb, gc, lm)
    put(rgb, (30, 70, 32), np.clip(dilate(lm, 3) - lm, 0, 1) * 0.8)
    lem = M(W1, H1)
    hl = M(W1, H1)
    for (x, y) in [(192, 52), (206, 44), (222, 50), (232, 64), (214, 66), (196, 72), (226, 80), (206, 82), (186, 64), (218, 58), (200, 60)]:
        lem.ellipse(x - 2.4, y - 2, x + 2.4, y + 2)
        hl.circle(x - 0.8, y - 0.8, 0.8)
    put(rgb, (250, 214, 40), lem.m())
    put(rgb, (255, 250, 190), hl.m())
    # ---- cooler box (front left under the tree)
    cb = M(W1, H1).rrect(4, 116, 34, 136, 2).m()
    put(rgb, (40, 40, 40), np.clip(dilate(cb, 3) - cb, 0, 1))
    put(rgb, (214, 56, 46), cb)
    put(rgb, (246, 246, 242), M(W1, H1).rrect(3, 112, 35, 119, 2).m())
    put(rgb, (180, 40, 34), M(W1, H1).rect(4, 130, 34, 136).m())
    put(rgb, (60, 60, 64), M(W1, H1).rrect(14, 110, 24, 113, 1).m())
    # ---- picnic blanket for the dog (front left)
    bm = M(W1, H1).poly([(0, 162), (52, 158), (58, 192), (0, 192)]).m()
    chk = (np.floor(xx / S / 6) + np.floor(yy / S / 6)) % 2
    blc = np.where(chk[..., None] > 0, np.array((0, 120, 72)), np.array((240, 180, 30))).astype(float)
    blc *= (0.9 + 0.1 * noise(H, W, 1 * S, seed=9))[..., None]
    put(rgb, blc, bm)
    put(rgb, (40, 60, 30), np.clip(dilate(bm, 3) - bm, 0, 1) * 0.7)
    # fairy-light string positions (wall top) for night
    bulbs = []
    for seg in range(6):
        xa, xb = 4 + seg * 40, 44 + seg * 40
        for k in range(1, 8):
            u = k / 8
            x = xa + (xb - xa) * u
            y = 53 + 7 * math.sin(math.pi * u)
            bulbs.append((x, y))
    wire = []
    for seg in range(6):
        xa, xb = 4 + seg * 40, 44 + seg * 40
        wire += [(xa + (xb - xa) * k / 16, 53 + 7 * math.sin(math.pi * k / 16)) for k in range(17)]
    return rgb, win, bulbs, wire


def darker3(c, k):
    return tuple(v * k for v in c[:3])


BULB_COLS = [(255, 210, 90), (255, 140, 60), (120, 220, 120), (255, 120, 120), (130, 180, 255)]


def yard_variants():
    rgb, win, bulbs, wire = yard_layers()
    H, W = rgb.shape[:2]
    out = {}
    # ---- day: fairy lights string visible but off
    day = rgb.copy()
    put(day, (60, 60, 60), M(W1, H1).line(wire, 0.5).m())
    bm = M(W1, H1)
    for (x, y) in bulbs:
        bm.ellipse(x - 0.9, y, x + 0.9, y + 2.2)
    put(day, (230, 226, 210), bm.m())
    out['day'] = day
    # ---- night variants
    yy, xx = np.mgrid[0:H, 0:W]
    for name, grade, lights in (('night', (0.30, 0.34, 0.56), True), ('dark', (0.11, 0.12, 0.21), False)):
        n = rgb * np.array(grade)
        # night sky (only where the sky is still visible: approximate with original sky colour test)
        sky = ((rgb[..., 2] > 200) & (yy < 60 * S)).astype(float)
        sky = soft(sky, 1)
        nsky = vgrad(H, W, [(0, (8, 14, 40)), (0.3, (26, 36, 80)), (1, (40, 52, 100))])
        if name == 'dark':
            nsky *= 0.85
        put(n, nsky, sky)
        g = np.random.default_rng(3)
        st = M(W1, H1)
        for _ in range(90):
            st.circle(g.uniform(0, 256), g.uniform(0, 58), g.uniform(0.25, 0.55))
        put(n, (235, 235, 255), st.m() * sky)
        # moon
        mx, my = 104, 24
        put(n, (250, 246, 220), M(W1, H1).circle(mx, my, 6).m())
        put(n, nsky, M(W1, H1).circle(mx + 3, my - 2, 5.2).m() * 0.0)
        n += np.array((180, 190, 230)) * (radial(H, W, mx * S, my * S, 40 * S) ** 2 * 0.25)[..., None]
        # braai glow from the bottom of the screen (the fire is just below)
        bg = radial(H, W, 128 * S, 210 * S, 170 * S) ** 1.6
        n += np.array((255, 130, 50)) * (bg * (0.32 if lights else 0.42))[..., None]
        # fairy lights wire
        put(n, (20, 20, 22), M(W1, H1).line(wire, 0.5).m())
        bm = [M(W1, H1) for _ in BULB_COLS]
        for i, (x, y) in enumerate(bulbs):
            bm[i % len(BULB_COLS)].ellipse(x - 1.0, y, x + 1.0, y + 2.4)
        glow = np.zeros((H, W, 3))
        for i, c in enumerate(BULB_COLS):
            m = bm[i].m()
            if lights:
                put(n, (255, 250, 230), m)
                glow += np.array(c) * boxblur(m, 3 * S)[..., None] * 3.2
                glow += np.array(c) * boxblur(m, 9 * S)[..., None] * 3.0
            else:
                put(n, darker3(c, 0.25), m)
        if lights:
            # warm windows
            put(n, (255, 214, 120), win)
            glow += np.array((255, 190, 90)) * boxblur(win, 5 * S)[..., None] * 0.6
        else:
            put(n, (14, 16, 26), win)
        n += glow
        out[name] = n
    return out


# ---------------------------------------------------------------- the braai (bottom)
def wood_planks(H, W, plank=10, seed=2, base=(150, 100, 62), horizontal=True):
    g = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    a, b = (yy, xx) if horizontal else (xx, yy)
    pi = np.floor(a / S / plank).astype(int)
    tint = g.uniform(0.82, 1.12, size=200)[pi % 200]
    off = g.uniform(0, 500, size=200)[pi % 200]
    grain = noise(H, W, 1.0 * S, seed=seed + 1, octaves=2)
    gs = noise(H, W, 3 * S, seed=seed + 3)
    lines = 0.92 + 0.08 * np.sin((b / S + off) * 0.25 + gs * 9)
    rgb = np.array(base) * (tint * lines * (0.92 + 0.12 * grain))[..., None]
    fa = a / S / plank - pi
    gap = soft(((fa < 0.07) | (fa > 0.97)).astype(float), 1)
    rgb = rgb * (1 - 0.55 * gap[..., None])
    return rgb


def braai_base():
    H, W = H4, W4
    rgb = wood_planks(H, W, plank=11, seed=4, base=(146, 98, 60))
    # ---- left: stainless meat tray with 5 compartments
    tray = M(W1, H1).rrect(1, 1, 46, 173, 4).m()
    brushed = noise(H, W, 0.6 * S, seed=8)
    steel = np.array((178, 184, 194)) * (0.92 + 0.12 * brushed)[..., None]
    put(rgb, rgb * 0.55, shift(boxblur(tray, 6), 6, 8))   # drop shadow
    put(rgb, steel, tray)
    put(rgb, (232, 236, 242), np.clip(tray - shift(tray, 4, 4), 0, 1))
    put(rgb, (96, 100, 110), np.clip(tray - shift(tray, -4, -4), 0, 1))
    for i in range(5):
        y0 = 4 + i * 34
        c = M(W1, H1).rrect(4, y0, 43, y0 + 30, 3).m()
        inner = np.array((150, 156, 166)) * (0.92 + 0.12 * brushed)[..., None]
        put(rgb, inner, c)
        put(rgb, (100, 104, 114), np.clip(c - shift(c, 5, 5), 0, 1))
        put(rgb, (214, 218, 226), np.clip(c - shift(c, -4, -4), 0, 1))
    # dog bowl
    bowl = M(W1, H1).ellipse(5, 175, 43, 191).m()
    put(rgb, rgb * 0.6, shift(boxblur(bowl, 5), 4, 6))
    put(rgb, (206, 52, 44), bowl)
    put(rgb, (150, 32, 28), M(W1, H1).ellipse(9, 177.5, 39, 189).m())
    put(rgb, (236, 110, 96), np.clip(bowl - shift(bowl, 3, 3), 0, 1))
    bone = M(W1, H1).line([(18, 183), (30, 183)], 1.6).circle(17.5, 182, 1.4).circle(17.5, 184.2, 1.4).circle(30.5, 182, 1.4).circle(30.5, 184.2, 1.4).m()
    put(rgb, (246, 236, 220), bone)
    # ---- braai brick surround
    surround = M(W1, H1).rect(48, -1, 203, 193).m()
    put(rgb, rgb * 0.5, shift(boxblur(surround, 8), 6, 0))
    br, _ = brick_field(H, W, 0, course=5.2, length=12.5, seed=17)
    put(rgb, br * 0.98, surround)
    # bricks on edge around the opening slightly raised: lighter rim
    op = M(W1, H1).rect(GX, GY, GX + GW, GY + GH).m()
    rim = np.clip(dilate(op, 4 * S) - op, 0, 1)
    put(rgb, rgb * 1.08, rim)
    # soot near the opening
    soot = np.clip(boxblur(op, 3 * S) * 1.6 - op, 0, 1)
    put(rgb, (30, 24, 22), soot * 0.85)
    put(rgb, (20, 16, 14), op)
    # heat bar track on top border
    track = M(W1, H1).rrect(68, 3, 192, 10, 3).m()
    put(rgb, (24, 18, 16), np.clip(dilate(track, 4) , 0, 1) * 0.6)
    put(rgb, (34, 26, 24), track)
    # ---- right: pot spot, serving board, log stand
    put(rgb, rgb * 0.55, boxblur(M(W1, H1).circle(231, 31, 25).m(), 10))
    board = M(W1, H1).rrect(206, 60, 253, 143, 6).m()
    put(rgb, rgb * 0.5, shift(boxblur(board, 6), 5, 7))
    bw = wood_planks(H, W, plank=6.5, seed=31, base=(214, 166, 108), horizontal=False)
    put(rgb, bw, board)
    put(rgb, (240, 200, 150), np.clip(board - shift(board, 3, 3), 0, 1))
    put(rgb, (130, 84, 48), np.clip(board - shift(board, -4, -4), 0, 1))
    hole = M(W1, H1).ellipse(223, 133, 236, 139).m()
    put(rgb, (90, 60, 36), hole)
    t = M(W1, H1).text(229.5, 64, 'SERVE', 7.5, 'ExtraBold', anchor='mt').m()
    put(rgb, (120, 70, 36), t * 0.9)
    # pap spot label
    # log stand: a bed of bark & sand
    ls = M(W1, H1).rrect(206, 147, 253, 190, 4).m()
    sand = np.array((120, 96, 70)) * (0.85 + 0.25 * noise(H, W, 0.8 * S, seed=77, octaves=2))[..., None]
    put(rgb, rgb * 0.6, shift(boxblur(ls, 5), 3, 5))
    put(rgb, sand, ls)
    put(rgb, (80, 62, 46), np.clip(ls - shift(ls, -3, -3), 0, 1))
    return rgb


def braai_variants():
    base = braai_base()
    H, W = base.shape[:2]
    out = {'day': base.copy()}
    op = M(W1, H1).rect(GX, GY, GX + GW, GY + GH).m()
    halo = boxblur(op, 18 * S)
    halo2 = boxblur(op, 40 * S)
    night = base * np.array((0.52, 0.54, 0.7))
    night += np.array((255, 120, 40)) * (halo * 0.35 + halo2 * 0.18)[..., None]
    night += np.array((255, 220, 160)) * (radial(H, W, 20 * S, 10 * S, 120 * S) ** 2 * 0.25)[..., None]
    out['night'] = night
    dark = base * np.array((0.2, 0.2, 0.28))
    dark += base * np.array((1.0, 0.55, 0.3)) * (halo * 0.85 + halo2 * 0.45)[..., None]
    out['dark'] = dark
    return out


# ---------------------------------------------------------------- coals
def temp_col(T):
    """black-body-ish ramp, T 0..1 (array)"""
    stops = [(0.0, (0, 0, 0)), (0.18, (80, 8, 2)), (0.38, (190, 40, 8)), (0.6, (250, 110, 20)), (0.8, (255, 190, 70)), (1.0, (255, 240, 190))]
    T = np.clip(T, 0, 1)
    out = np.zeros(T.shape + (3,))
    ts = [s[0] for s in stops]
    for c in range(3):
        out[..., c] = np.interp(T, ts, [s[1][c] for s in stops])
    return out


def coal_frames():
    w, h = GW, GH
    H, W = h * S, w * S
    g = np.random.default_rng(99)
    lab = Image.new('I', (W, H), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(lab)
    n = 0
    cell = 11.0
    centers = []
    for gy in np.arange(-3, h + 5, cell * 0.8):
        row = int(round(gy / (cell * 0.8)))
        for gx in np.arange(-3, w + 5, cell):
            x = gx + g.uniform(-2.5, 2.5) + (cell / 2 if row % 2 else 0)
            y = gy + g.uniform(-2.5, 2.5)
            r = g.uniform(6.2, 8.4)
            k = g.integers(6, 10)
            pts = []
            a0 = g.uniform(0, 6.28)
            for i in range(k):
                a = a0 + i * 2 * math.pi / k
                rr = r * g.uniform(0.72, 1.08)
                pts.append(((x + rr * math.cos(a)) * S, (y + rr * math.sin(a) * 0.85) * S))
            n += 1
            d.polygon(pts, fill=n)
            centers.append((x, y))
    L = np.asarray(lab, dtype=np.int64)
    lump = (L > 0).astype(float)
    edge = np.zeros_like(lump)
    edge[1:, :] += (L[1:, :] != L[:-1, :])
    edge[:, 1:] += (L[:, 1:] != L[:, :-1])
    edge = np.clip(dilate(np.clip(edge, 0, 1), 1), 0, 1)
    body = lump * (1 - edge)
    hgt = np.sqrt(np.clip(boxblur(body, 6), 0, 1)) * body
    nrm_lit = shade(hgt, np.ones(3), k=16, amb=0.3, dif=0.9)
    lump_r = g.uniform(0, 1, size=n + 1)
    cracks_n = noise(H, W, 2.6 * S, seed=5, octaves=2)
    crack = np.clip(1 - np.abs(cracks_n - 0.5) * 16, 0, 1)
    ash_n = noise(H, W, 1.3 * S, seed=6, octaves=2)
    spot_n = noise(H, W, 1.8 * S, seed=8, octaves=2)
    deep_n = noise(H, W, 6 * S, seed=7, octaves=2)
    frames = []
    for level, (base_T, hot_frac) in enumerate(((0.34, 0.06), (0.55, 0.16), (0.76, 0.3))):
        for f in range(2):
            gf = np.random.default_rng(1000 + f * 7 + level)
            flick = gf.uniform(-0.12, 0.12, size=n + 1)
            hot = (lump_r < hot_frac).astype(float)
            # a few lumps change state between the two frames (flicker)
            hot = np.clip(hot + (gf.uniform(0, 1, size=n + 1) < 0.05), 0, 1)
            hotm = hot[L] * body
            lh = np.clip(0.75 + flick + lump_r * 0.3, 0, 1.2)[L]
            fn = noise(H, W, 5 * S, seed=200 + f + level * 3, octaves=2)
            T_gap = base_T * (0.8 + 0.4 * deep_n) * (0.88 + 0.24 * fn)
            gap_col = temp_col(T_gap * 0.9) * 0.85
            # cold-ish charcoal lumps with ash and glowing cracks
            charcoal = np.array((40, 37, 36)) * nrm_lit
            ashy = np.clip((ash_n - 0.5) * 4, 0, 1) * np.clip(hgt * 1.6, 0, 1)
            ash_amt = 0.9 - base_T * 0.5
            lumpc = charcoal * (1 - ashy[..., None] * ash_amt) + np.array((150, 144, 138)) * nrm_lit * (ashy * ash_amt)[..., None]
            T_l = base_T * lh
            em = temp_col(np.clip(T_l * 1.1, 0, 1)) * (crack * np.clip(1 - ashy, 0, 1))[..., None] * 0.9
            rim = np.clip(1 - hgt * 5.5, 0, 1) * body
            em += temp_col(np.clip(T_l * 0.95, 0, 1)) * rim[..., None] * 0.6
            cold = lumpc + em
            # hot glowing lumps: bright surface with dark spots & a thin white ash veil
            spots = np.clip((spot_n - 0.58) * 5, 0, 1)
            hotc = temp_col(np.clip(T_l * (0.85 + 0.25 * hgt), 0, 1)) * nrm_lit.clip(0.5, 1.3)
            hotc = hotc * (1 - 0.75 * spots[..., None]) + np.array((210, 200, 190)) * (np.clip((ash_n - 0.7) * 5, 0, 1) * 0.35)[..., None]
            col = cold * (1 - hotm[..., None]) + hotc * hotm[..., None]
            col = col * body[..., None] + gap_col * (1 - body)[..., None]
            bloom = boxblur(np.clip(col - 150, 0, 255), 4 * S)
            col = col + bloom * 0.35
            frames.append(col)
    # grill bars overlay
    bar = np.zeros((H, W))
    bars_x = np.arange(4.5, w, 8.5)
    mm = M(w, h)
    for x in bars_x:
        mm.rect(x - 1.0, 0, x + 1.0, h)
    bar = mm.m()
    cross = M(w, h).rect(0, 42.2, w, 44.4).rect(0, 128.2, w, 130.4).m()
    frame = M(w, h).rect(0, 0, w, h).m() - M(w, h).rect(2.2, 2.2, w - 2.2, h - 2.2).m()
    frame = np.clip(frame, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    out = []
    for i, col in enumerate(frames):
        level = i // 2
        glowc = np.array([(150, 50, 14), (220, 90, 24), (255, 140, 40)][level])
        c = col.copy()
        # bar shadows on coals
        shadow = boxblur(shift(np.clip(bar + cross, 0, 1), 6, 8), 4)
        c = c * (1 - 0.45 * np.clip(shadow, 0, 1))[..., None]
        for m, base_c in ((cross, (46, 44, 46)), (bar, (58, 58, 64))):
            bh = np.sqrt(np.clip(boxblur(m, 3), 0, 1)) * m
            lit = shade(bh, np.ones(3), k=6, amb=0.5, dif=0.7)
            sp = shade(bh, np.zeros(3), k=6, spec=0.4, shin=14)
            bc = np.array(base_c) * lit + sp
            # warm underglow from the coals on the lower edge of bars
            under = np.clip(m - shift(m, -3, -3), 0, 1)
            bc = bc + glowc * under[..., None] * 0.55
            c = c * (1 - m[..., None]) + bc * m[..., None]
        fb = np.sqrt(np.clip(boxblur(frame, 3), 0, 1)) * frame
        fc = np.array((70, 70, 76)) * shade(fb, np.ones(3), k=8, amb=0.5, dif=0.7) + shade(fb, np.zeros(3), k=8, spec=0.6, shin=10)
        c = c * (1 - frame[..., None]) + fc * frame[..., None]
        a = np.zeros((H, W, 4))
        a[..., :3] = np.clip(c, 0, 255)
        a[..., 3] = 255
        out.append(down(a))
    return out
