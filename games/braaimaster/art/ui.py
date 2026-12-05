"""UI sprites: logo, hud strip, pot, logs, flames, sparkles, hearts, stars, arrow, lock."""
import math
import numpy as np
from PIL import Image, ImageDraw
from artlib import *  # noqa
from chars import Toon, OL


def text_mask(w, h, x, y, s, size, weight='Black', anchor='mm'):
    return M(w, h).text(x, y, s, size, weight, 255, anchor).m()


def fancy_text(w, h, x, y, s, size, grad, ol=(60, 22, 10), ol_r=2.2, ol2=None, ol2_r=0, weight='Black', shine=True):
    """gradient-filled outlined text as a 4x RGBA layer"""
    m = text_mask(w, h, x, y, s, size, weight)
    H, W = m.shape
    ys = np.where(m.max(1) > 0.5)[0]
    y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, H)
    t = np.clip((np.arange(H) - y0) / max(1, y1 - y0), 0, 1)
    cols = np.zeros((H, 3))
    ts = [g[0] for g in grad]
    for c in range(3):
        cols[:, c] = np.interp(t, ts, [g[1][c] for g in grad])
    fill = np.broadcast_to(cols[:, None, :], (H, W, 3)).copy()
    out = np.zeros((H, W, 4))
    if ol2 is not None:
        r2 = dilate(m, (ol_r + ol2_r) * S)
        over(out, layer(ol2, r2))
    r1 = dilate(m, ol_r * S)
    over(out, layer(ol, r1))
    # drop shadow inside outline
    over(out, layer(fill, m))
    if shine:
        hl = np.clip(m - shift(m, 0, 3 * S // 2), 0, 1) * 0
        top = np.clip(m * (np.arange(H)[:, None] < (y0 + (y1 - y0) * 0.42)), 0, 1)
        over(out, layer((255, 255, 255), top * 0.28))
    return out


def flame_shape(w, h, seed, k=1.0):
    g = np.random.default_rng(seed)
    H, W = h * S, w * S
    out = np.zeros((H, W, 4))
    layers = [((200, 40, 10), 1.0), ((250, 120, 20), 0.78), ((255, 200, 60), 0.55), ((255, 245, 200), 0.3)]
    for col, sc in layers:
        m = M(w, h)
        cx = w / 2 + g.uniform(-1, 1)
        bw = w * 0.42 * sc
        top = h - h * 0.95 * sc * k
        tipx = cx + g.uniform(-3, 3) * sc
        m.ellipse(cx - bw, h - bw * 2.1, cx + bw, h - 0.5)
        m.poly([(cx - bw, h - bw * 1.05), (tipx, top), (cx + bw, h - bw * 1.05)])
        mm = boxblur(m.m(), 3)
        mm = np.clip((mm - 0.35) * 3, 0, 1)
        over(out, layer(col, mm))
    return out


def sparkle(size, frame):
    w = h = size
    H, W = h * S, w * S
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H / 2
    dx, dy = np.abs(xx - cx) / S, np.abs(yy - cy) / S
    r = size / 2 * (1.0 if frame == 0 else 0.7)
    star = np.clip(1 - (np.sqrt(dx) + np.sqrt(dy)) / math.sqrt(r) * 1.0, 0, 1)
    m = np.clip(star * 3, 0, 1)
    core = np.clip(1 - np.sqrt(dx * dx + dy * dy) / (r * 0.35), 0, 1)
    out = layer((255, 236, 140), m)
    over(out, layer((255, 255, 255), np.clip(core * 2 + m * 0.3, 0, 1)))
    return out


def heart(full=True, w=11, h=10):
    t = Toon(w, h)
    c = (226, 50, 52, 255) if full else (70, 60, 60, 255)
    t.circle(3.2, 3.4, 2.7, c, ol=OL, w=0.9)
    t.circle(7.8, 3.4, 2.7, c, ol=OL, w=0.9)
    t.poly([(0.7, 4.4), (10.3, 4.4), (5.5, 9.2)], c, ol=None)
    t.line([(0.6, 4.6), (5.5, 9.3), (10.4, 4.6)], 0.9, OL)
    t.circle(3.2, 3.4, 1.8, c, ol=None)
    t.circle(7.8, 3.4, 1.8, c, ol=None)
    if full:
        t.circle(3, 2.8, 0.9, (255, 200, 200, 255), ol=None)
    return t.arr()


def star(size, full=True):
    w = h = size
    t = Toon(w, h)
    cx, cy = w / 2, h / 2 + size * 0.04
    R, r = size * 0.47, size * 0.2
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c = (255, 196, 30, 255) if full else (60, 52, 44, 255)
    t.poly(pts, c, ol=(90, 50, 10, 255) if full else (30, 26, 24, 255), w=max(0.8, size / 22))
    a = t.arr()
    if full:
        al = a[..., 3] / 255
        hgt = boxblur(al, size / 5 * 4)
        a[..., :3] = a[..., :3] * shade(hgt, np.ones(3), k=size * 0.8, amb=0.75, dif=0.4) + shade(hgt, np.zeros(3), k=size * 0.8, spec=0.5, shin=14) * al[..., None]
    return a


def arrow(w=16, h=20):
    t = Toon(w, h)
    t.poly([(4.5, 1), (11.5, 1), (11.5, 9), (15, 9), (8, 19), (1, 9), (4.5, 9)], (255, 196, 30, 255), ol=(60, 30, 10, 255), w=1.2)
    t.poly([(5.6, 2), (7.2, 2), (7.2, 10), (5.6, 10)], (255, 240, 170, 255), ol=None)
    return t.arr()


def lock(w=12, h=14):
    t = Toon(w, h)
    t.arc(2.5, 0.8, 9.5, 9, 180, 360, 1.6, (150, 150, 160, 255))
    t.rrect(1, 6, 11, 13.5, 1.5, (240, 180, 30, 255), ol=(60, 40, 10, 255), w=0.8)
    t.circle(6, 9.3, 1.2, (60, 40, 10, 255), ol=None)
    return t.arr()


def log_sprite(burning=False, w=30, h=11):
    H, W = h * S, w * S
    body = M(w, h).rrect(2, 1.5, 29, 9.5, 4).m()
    yy, xx = np.mgrid[0:H, 0:W]
    bark_n = noise(H, W, 1.0 * S, seed=3, octaves=2)
    ridges = 0.85 + 0.15 * np.sin(yy / S * 3.2 + bark_n * 4)
    col = np.array((104, 70, 44)) if not burning else np.array((40, 34, 32))
    rgb = col * (ridges * (0.85 + 0.3 * bark_n))[..., None]
    if burning:
        cr = noise(H, W, 1.6 * S, seed=9, octaves=2)
        crack = np.clip(1 - np.abs(cr - 0.5) * 9, 0, 1)
        rgb = rgb + np.array((255, 130, 30)) * crack[..., None] * 0.9
        ash = np.clip((bark_n - 0.65) * 5, 0, 1)
        rgb = rgb * (1 - ash[..., None] * 0.5) + np.array((170, 160, 150)) * ash[..., None] * 0.5
    hgt = np.sqrt(np.clip(boxblur(body, 8), 0, 1)) * body
    rgb = rgb * shade(hgt, np.ones(3), k=10, amb=0.55, dif=0.6)
    a = np.zeros((H, W, 4))
    a[..., :3] = rgb
    a[..., 3] = body * 255
    # cut end with rings
    end = M(w, h).ellipse(1, 1.5, 7, 9.5).m()
    d = np.sqrt(((xx / S - 4) / 3) ** 2 + ((yy / S - 5.5) / 4) ** 2)
    if burning:
        ec = np.array((60, 40, 34)) + np.array((240, 110, 30)) * (np.cos(d * 9) > 0.4)[..., None] * 0.7
    else:
        ec = np.array((214, 170, 112)) * (0.88 + 0.12 * np.cos(d * 10))[..., None]
    over(a, layer(ec, end))
    return outline(a, 2.5, dark=0.45)


def pot(state, w=52, h=52):
    """potjie seen from above. state 0 empty, 1 watery, 2 thickening, 3 ready"""
    H, W = h * S, w * S
    a = np.zeros((H, W, 4))
    cx, cy = w / 2, h / 2
    lugs = M(w, h).rrect(0.5, cy - 4, 8, cy + 4, 2).rrect(w - 8, cy - 4, w - 0.5, cy + 4, 2).m()
    over(a, layer((36, 34, 34), lugs))
    outer = M(w, h).circle(cx, cy, 22.5).m()
    hgt = np.sqrt(np.clip(boxblur(outer, 10), 0, 1)) * outer
    iron = np.array((46, 44, 46)) * shade(hgt, np.ones(3), k=30, amb=0.5, dif=0.8) + shade(hgt, np.zeros(3), k=30, spec=0.35, shin=12)
    over(a, layer(iron, outer))
    rimhl = np.clip(M(w, h).circle(cx, cy, 21.5).m() - M(w, h).circle(cx + 0.6, cy + 0.6, 20.5).m(), 0, 1)
    over(a, layer((120, 118, 124), rimhl * 0.8))
    inner = M(w, h).circle(cx, cy, 18).m()
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt((xx / S - cx) ** 2 + (yy / S - cy) ** 2)
    n = noise(H, W, 2 * S, seed=10 + state, octaves=2)
    if state == 0:
        col = np.array((24, 22, 22)) * (0.9 + 0.2 * n)[..., None]
        spots = np.clip((n - 0.7) * 5, 0, 1)
        col = col * (1 - spots[..., None]) + np.array((200, 196, 184)) * spots[..., None] * 0.6
    elif state == 1:
        swirl = 0.92 + 0.08 * np.sin(np.arctan2(yy / S - cy, xx / S - cx) * 3 + r * 0.6)
        col = np.array((206, 196, 168)) * swirl[..., None]
        ih = 1 - (r / 18) ** 2
        col = col * (0.85 + 0.2 * np.clip(ih, 0, 1))[..., None]
    elif state == 2:
        col = np.array((236, 228, 204)) * (0.92 + 0.1 * n)[..., None]
        bub = M(w, h)
        g = np.random.default_rng(4)
        for _ in range(9):
            ang, rr = g.uniform(0, 6.28), g.uniform(2, 14)
            bub.circle(cx + rr * math.cos(ang), cy + rr * math.sin(ang), g.uniform(1.2, 2.4))
        bm = bub.m()
        bh = boxblur(bm, 3)
        col = col * shade(bh, np.ones(3), k=6, amb=0.8, dif=0.3) + shade(bh, np.zeros(3), k=6, spec=0.5) * bm[..., None]
    else:
        bump = noise(H, W, 3 * S, seed=21, octaves=3)
        mound = np.clip(1 - (r / 18) ** 2, 0, 1) ** 0.6 + bump * 0.25
        col = np.array((250, 248, 240)) * shade(mound, np.ones(3), k=40, amb=0.6, dif=0.5)
    # inner shadow from the rim
    shadow = np.clip(1 - boxblur(M(w, h).circle(cx + 1.5, cy + 1.5, 16.5).m(), 8), 0, 1)
    col = col * (1 - 0.55 * shadow[..., None])
    over(a, layer(col, inner))
    return a


def hud_strip(w=256, h=18):
    H, W = h * S, w * S
    rgb = vgrad(H, W, [(0, (0, 96, 58)), (0.55, (0, 70, 42)), (1, (0, 44, 26))])
    yy, xx = np.mgrid[0:H, 0:W]
    pat = 0.96 + 0.04 * np.sign(np.sin((xx + yy) / S * 0.9))
    rgb = rgb * pat[..., None]
    a = np.zeros((H, W, 4))
    a[..., :3] = rgb
    a[..., 3] = 255
    over(a, layer((255, 196, 40), M(w, h).rect(0, h - 1.6, w, h).m()))
    over(a, layer((255, 240, 180), M(w, h).rect(0, 0, w, 0.6).m() * 0.4))
    return a


def logo(w=208, h=96):
    H, W = h * S, w * S
    a = np.zeros((H, W, 4))
    # flames behind BRAAI
    fl = np.zeros((H, W, 4))
    for i, (x, sc) in enumerate([(40, 0.8), (62, 1.0), (86, 0.9), (110, 1.05), (134, 0.92), (158, 1.0), (176, 0.75)]):
        f = flame_shape(26, 40, seed=i * 3 + 1, k=sc)
        fw, fh = 26 * S, 40 * S
        x0, y0 = int((x - 13) * S), int((34 - 40 * sc + 10) * S)
        y0 = max(0, y0)
        sub = fl[y0:y0 + fh, x0:x0 + fw]
        over(sub, f[:sub.shape[0], :sub.shape[1]])
    glow = boxblur(fl[..., 3] / 255, 6 * S)
    over(a, layer((255, 120, 30), np.clip(glow * 0.9, 0, 1)))
    over(a, fl)
    # tongs crossing behind
    tg = M(w, h).line([(20, 88), (60, 58)], 2.6).line([(188, 88), (148, 58)], 2.6).m()
    over(a, layer((60, 60, 66), np.clip(dilate(tg, 3), 0, 1)))
    over(a, layer((196, 200, 210), tg))
    over(a, fancy_text(w, h, w / 2, 14, 'LEKKER', 17, [(0, (255, 236, 150)), (1, (255, 176, 20))], ol=(70, 30, 6), ol_r=2.0,
                       ol2=(0, 90, 54), ol2_r=1.4))
    over(a, fancy_text(w, h, w / 2, 47, 'BRAAI', 40, [(0, (255, 246, 160)), (0.45, (255, 170, 30)), (1, (214, 50, 24))],
                       ol=(56, 18, 6), ol_r=2.6, ol2=(255, 220, 120), ol2_r=1.0))
    over(a, fancy_text(w, h, w / 2, 80, 'MASTER', 24, [(0, (255, 255, 255)), (1, (226, 232, 214))], ol=(0, 80, 48), ol_r=2.4,
                       ol2=(255, 196, 40), ol2_r=1.2))
    return a
