"""Stylised, shaded safari animals. Each species function(frame) -> Sprite (facing right).
frames: 0/1 = walk cycle (or idle variants), 2 = special behaviour pose."""
import math
import random
from rig import Sprite, ik, foot_reach, mul, mix

FAR = 0.68  # far-leg darkening


def leg(sp, A, F, l1, l2, bend, widths, color, far=False, hoof=None, paw=None, shade=0.55):
    F = foot_reach(A[0], A[1], F[0], F[1], l1, l2)
    K = ik(A[0], A[1], F[0], F[1], l1, l2, bend)
    c = mul(color, FAR) if far else color
    sp.part(lambda d: d.limb([A, K, F], widths), c, shade=shade, blur=1.2)
    if hoof:
        hc = mul(hoof, 0.8) if far else hoof
        w = widths[2] * 0.62
        sp.part(lambda d: d.poly([(F[0] - w, F[1] - 1.6), (F[0] + w, F[1] - 1.6), (F[0] + w * 1.15, F[1] + 0.9),
                                  (F[0] - w * 1.05, F[1] + 0.9)]), hc, shade=0.3, blur=0.6)
    if paw:
        pc = mul(color, FAR) if far else color
        w = widths[2] * 0.62
        sp.part(lambda d: d.ell(F[0] + w * 0.35, F[1] - w * 0.3, w * 1.05, w * 0.62), pc, shade=0.4, blur=0.8)
    return K, F


def walk_feet(sx, hx, s, phase, gy, lift=1.6):
    """returns dict of foot targets for nf, ff, nh, fh"""
    if phase == 0:
        return {'nf': (sx + s, gy), 'ff': (sx - s * 0.7, gy - lift), 'nh': (hx - s, gy), 'fh': (hx + s * 0.7, gy - lift)}
    return {'nf': (sx - s * 0.7, gy - lift), 'ff': (sx + s, gy), 'nh': (hx + s * 0.7, gy - lift), 'fh': (hx - s, gy)}


def eye(sp, x, y, r=0.9, col=(20, 14, 10)):
    sp.flat(lambda d: d.circ(x, y, r), col)
    sp.flat(lambda d: d.circ(x + r * 0.35, y - r * 0.35, r * 0.35), (255, 250, 230))
    sp.eye = (x, y)


# ------------------------------------------------------------------ ELEPHANT
def elephant(f):
    W, H, GY = 98, 78, 75
    sp = Sprite(W, H)
    col = (132, 126, 120)
    bob = 0.6 if f == 1 else 0
    sx, hx = 58, 26
    ft = walk_feet(sx, hx, 6, f % 2, GY, 2.0) if f < 2 else walk_feet(sx, hx, 3, 0, GY, 0)
    sh = (sx, 46 + bob)
    hp = (hx, 47 + bob)
    leg(sp, (sh[0] - 3, sh[1]), ft['ff'], 15, 15, 1, (15, 12, 13), col, True, hoof=None)
    leg(sp, (hp[0] + 3, hp[1]), ft['fh'], 15, 14, -1, (16, 12, 13), col, True, hoof=None)
    # tail
    sp.part(lambda d: d.curve([(13, 34 + bob), (10, 42 + bob), (10, 52 + bob)], [2.2, 1.6, 1.2]), mul(col, 0.85), blur=0.6)
    sp.part(lambda d: d.ell(10, 54 + bob, 1.4, 2.6), (40, 34, 30), blur=0.5)

    def torso(d):
        d.ell(38, 38 + bob, 27, 20)
        d.ell(22, 41 + bob, 14, 17)
        d.ell(55, 38 + bob, 15, 19)

    def wrinkles(d):
        for i in range(6):
            x = 20 + i * 7
            d.line([(x, 46 + bob), (x + 2, 56 + bob)], 0.5, (96, 90, 86, 140))
    sp.part(torso, col, wrinkles, shade=0.7, blur=4)
    leg(sp, (sh[0], sh[1] + 2), ft['nf'], 15, 14, 1, (16, 13, 14), col, hoof=None)
    leg(sp, (hp[0], hp[1] + 2), ft['nh'], 15, 14, -1, (17, 13, 14), col, hoof=None)
    for k in ('nf', 'nh'):
        fx, fy = ft[k]
        sp.flat(lambda d, fx=fx, fy=fy: [d.ell(fx - 3 + i * 3, fy - 1, 1.1, 0.8) for i in range(3)], (214, 204, 186))
    # head
    hy = 28 + bob
    sp.part(lambda d: (d.ell(72, hy, 11, 12), d.ell(70, hy - 7, 9, 8)), col, shade=0.7, blur=3)
    # trunk
    if f == 2:
        tr = [(78, hy + 4), (84, hy - 4), (87, hy - 14), (85, hy - 22), (81, hy - 25)]
    else:
        sw = 1.5 if f == 1 else -1
        tr = [(78, hy + 5), (82 + sw * 0.3, hy + 16), (82 + sw, hy + 28), (80 + sw, hy + 37), (83 + sw, hy + 41)]
    sp.part(lambda d: d.curve(tr, [10, 7, 5.5, 4.5, 4]), col, lambda d: [d.line([(tr[i][0] - 2, tr[i][1] + 2), (tr[i][0] + 2, tr[i][1] + 3)], 0.4, (90, 84, 80, 160)) for i in range(1, 4)], shade=0.6, blur=1.6)
    # tusk
    if f == 2:
        tu = [(77, hy + 9), (83, hy + 12), (88, hy + 9)]
    else:
        tu = [(77, hy + 9), (82, hy + 15), (88, hy + 15)]
    sp.part(lambda d: d.curve(tu, [3.6, 2.8, 1.2]), (244, 236, 212), shade=0.5, blur=0.8)
    # ear (big flap)
    ear = [(60, hy - 13), (66, hy - 12), (69, hy - 4), (68, hy + 8), (63, hy + 22), (57, hy + 24), (52, hy + 14), (52, hy - 2), (55, hy - 10)]
    sp.part(lambda d: d.poly(ear), mul(col, 0.95), lambda d: d.poly([(58, hy - 6), (63, hy - 4), (63, hy + 10), (58, hy + 16), (55, hy + 6)], (150, 132, 128, 110)), shade=0.8, blur=2.5)
    eye(sp, 74, hy - 2, 1.0)
    if f == 2:  # trumpeting mouth
        sp.flat(lambda d: d.ell(78, hy + 9, 2.2, 1.6), (120, 50, 50))
    sp.anchor = (44, GY)
    return sp


# ------------------------------------------------------------------ GIRAFFE
def giraffe_patches(d, x0, y0, x1, y1, seed, size=4.2):
    rnd = random.Random(seed)
    y = y0
    row = 0
    while y < y1:
        x = x0 + (size * 0.5 if row % 2 else 0)
        while x < x1:
            cx, cy = x + rnd.uniform(-0.8, 0.8), y + rnd.uniform(-0.8, 0.8)
            pts = []
            n = rnd.randint(5, 7)
            for i in range(n):
                a = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3)
                r = size * 0.5 * rnd.uniform(0.92, 1.12)
                pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.9))
            d.poly(pts, rnd.choice([(164, 84, 32, 255), (150, 76, 30, 255), (172, 96, 40, 255)]))
            x += size * 1.0
        y += size * 0.86
        row += 1


def giraffe(f):
    W, H, GY = 74, 104, 101
    sp = Sprite(W, H)
    col = (236, 206, 150)
    sx, hx = 42, 20
    if f == 2:  # drinking: splayed front legs, neck down
        by = 62
        ft = {'nf': (sx + 17, GY), 'ff': (sx - 7, GY), 'nh': (hx - 3, GY), 'fh': (hx + 2, GY)}
    else:
        by = 54 + (0.6 if f == 1 else 0)
        ft = walk_feet(sx, hx, 6, f, GY, 2)
    pat = lambda d: giraffe_patches(d, 0, 0, W, H, 7)
    leg(sp, (sx - 2, by + 4), ft['ff'], 22, 22, 1, (5, 3, 2.6), col, True, hoof=(70, 50, 36))
    leg(sp, (hx + 2, by + 4), ft['fh'], 22, 21, -1, (6, 3, 2.6), col, True, hoof=(70, 50, 36))
    sp.part(lambda d: d.curve([(10, by - 4), (7, by + 6), (7, by + 16)], [1.6, 1.2, 1]), mul(col, 0.8), blur=0.5)
    sp.part(lambda d: d.ell(7, by + 18, 1.5, 3), (40, 28, 20), blur=0.5)

    def torso(d):
        d.rell(30, by, 19, 11, -10 if f != 2 else 4)
        d.ell(43, by - 2, 10, 11)
        d.ell(17, by + 1, 9, 9)
    sp.part(torso, col, pat, shade=0.6, blur=3)
    leg(sp, (sx, by + 6), ft['nf'], 22, 22, 1, (6, 3.4, 2.8), col, hoof=(70, 50, 36))
    leg(sp, (hx, by + 6), ft['nh'], 22, 21, -1, (7, 3.4, 2.8), col, hoof=(70, 50, 36))
    # neck + head
    if f == 2:
        neck = [(44, by - 6), (54, by + 4), (60, by + 18), (63, GY - 9)]
        head = (64, GY - 5)
        hang = 80
    else:
        nb = 1 if f == 1 else 0
        neck = [(44, by - 6), (50, by - 22), (55, by - 38), (58 + nb, by - 46)]
        head = (60 + nb, by - 48)
        hang = 22
    sp.part(lambda d: d.curve(neck, [13, 9, 7, 6]), col, pat, shade=0.6, blur=2)
    # mane
    mane = [(p[0] - 3, p[1] - 1) for p in neck[:-1]] if f != 2 else [(p[0] + 1, p[1] - 3.5) for p in neck[:-1]]
    sp.part(lambda d: d.curve(mane, [2, 1.6, 1.4]), (120, 70, 36), blur=0.6, shade=0.3)
    hx_, hy_ = head
    a = math.radians(hang)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    # ossicones and ears
    o1, o2 = hp(-3, -5), hp(-4, -8)
    sp.part(lambda d: d.limb([o1, o2], [1.6, 1.4]), (120, 80, 40), blur=0.5)
    sp.part(lambda d: d.circ(*o2, 1.3), (50, 36, 26), blur=0.4)
    sp.part(lambda d: d.rell(*hp(-6, -3), 3.2, 1.4, hang - 30), mul(col, 0.9), blur=0.6)
    sp.part(lambda d: (d.rell(*hp(0, 0), 5, 3.6, hang), d.rell(*hp(5, 1), 3.4, 2.6, hang)), col, shade=0.5, blur=1.2)
    sp.flat(lambda d: d.circ(*hp(8, 1.5), 0.8), (60, 40, 30))
    eye(sp, *hp(-0.5, -1), 0.9)
    sp.anchor = (32, GY)
    return sp


# ------------------------------------------------------------------ ZEBRA
def zebra_stripes(d, x0, x1, y0, y1, step=3.0, w=1.4, slant=0.0, wob=0.0):
    x = x0
    i = 0
    while x < x1:
        pts = []
        y = y0
        while y <= y1:
            pts.append((x + (y - y0) * slant + math.sin(y * 0.6 + i) * wob, y))
            y += 1.5
        d.line(pts, w, (24, 22, 26, 255))
        x += step
        i += 1


def zebra(f):
    W, H, GY = 70, 56, 53
    sp = Sprite(W, H)
    col = (246, 242, 232)
    sx, hx = 45, 20
    bob = 0.5 if f == 1 else 0
    ft = walk_feet(sx, hx, 5, f % 2, GY, 1.6) if f < 2 else walk_feet(sx, hx, 2, 0, GY, 0)
    by = 28 + bob

    def legstripes(d):
        y = by
        while y < GY:
            d.line([(0, y), (W, y + 0.8)], 1.1, (26, 24, 28, 255))
            y += 2.6
    for k, A, bend in (('ff', (sx - 2, by + 3), 1), ('fh', (hx + 2, by + 3), -1)):
        F = foot_reach(A[0], A[1], *ft[k], 11, 12)
        K = ik(A[0], A[1], F[0], F[1], 11, 12, bend)
        sp.part(lambda d, A=A, K=K, F=F: d.limb([A, K, F], (6, 3.6, 3)), mul(col, FAR), legstripes, blur=1)
        sp.part(lambda d, F=F: d.ell(F[0], F[1] - 0.6, 1.8, 1.2), (30, 28, 30), blur=0.5)
    sp.part(lambda d: d.curve([(10, by - 4), (7, by + 4), (6, by + 12)], [2, 1.5, 1.2]), col, blur=0.6)
    sp.part(lambda d: d.ell(6, by + 14, 1.5, 3), (30, 28, 30), blur=0.5)

    def torso(d):
        d.ell(32, by, 17, 10)
        d.ell(44, by - 1, 9, 10)
        d.ell(19, by - 1, 10, 10)

    def tstripes(d):
        zebra_stripes(d, 14, 52, by - 12, by + 12, 3.1, 1.5, -0.12, 0.7)
        for k in range(4):  # rump chevrons
            d.line([(8, by - 6 + k * 3), (18, by - 2 + k * 3.4), (14, by + 6 + k * 2)], 1.2, (24, 22, 26, 255))
    sp.part(torso, col, tstripes, shade=0.65, blur=3)
    for k, A, bend in (('nf', (sx, by + 5), 1), ('nh', (hx, by + 5), -1)):
        F = foot_reach(A[0], A[1], *ft[k], 11, 12)
        K = ik(A[0], A[1], F[0], F[1], 11, 12, bend)
        sp.part(lambda d, A=A, K=K, F=F: d.limb([A, K, F], (7, 3.8, 3.2)), col, legstripes, blur=1)
        sp.part(lambda d, F=F: d.ell(F[0], F[1] - 0.6, 1.9, 1.2), (30, 28, 30), blur=0.5)
    # neck & head
    if f == 2:
        neck = [(48, by - 5), (55, by + 2), (60, by + 12)]
        head, hang = (61, GY - 6), 100
    else:
        neck = [(47, by - 6), (52, by - 14), (55, by - 19)]
        head, hang = (59, by - 18), 50
    sp.part(lambda d: d.curve(neck, [12, 9, 7]), col, lambda d: zebra_stripes(d, 40, 66, by - 30, by + 30, 2.8, 1.3, 0.5), shade=0.6, blur=2)
    # mane
    mn = [(p[0] - 2.5, p[1] - 2.5) for p in neck]
    sp.part(lambda d: d.curve(mn, [3, 2.6, 2.2]), (40, 36, 40), lambda d: [d.line([(x, 0), (x, H)], 0.8, (240, 236, 228, 255)) for x in range(30, 70, 2)], blur=0.6)
    hx_, hy_ = head
    a = math.radians(hang)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    sp.part(lambda d: d.rell(*hp(-3, -4.5), 2.6, 1.2, hang - 70), col, blur=0.5)
    sp.part(lambda d: (d.rell(*hp(0, 0), 5, 3.6, hang), d.rell(*hp(5, 0.4), 4, 2.8, hang)), col,
            lambda d: [d.line([hp(x, -4), hp(x - 1, 4)], 1.0, (24, 22, 26, 255)) for x in (-3, -0.5, 2, 4.4)], shade=0.5, blur=1.2)
    sp.part(lambda d: d.rell(*hp(8, 0.6), 2.4, 2.4, hang), (40, 36, 40), blur=0.6)
    eye(sp, *hp(-1.5, -1.6), 0.9)
    sp.anchor = (32, GY)
    return sp


# ------------------------------------------------------------------ LION
def lion(f):
    W, H, GY = 78, 52, 49
    sp = Sprite(W, H)
    col = (204, 156, 86)
    mane = (156, 92, 40)
    belly = (232, 200, 140)
    if f == 2:  # lying sphinx, head up, yawning
        by = 38
        sp.part(lambda d: d.curve([(12, by + 2), (4, by + 7), (2, by + 4), (0.8, by)], [2.6, 2, 1.8, 1.6]), col, blur=0.6)
        sp.part(lambda d: d.ell(1.2, by - 1.2, 2, 2.4), (70, 40, 20), blur=0.5)
        sp.part(lambda d: (d.ell(30, by, 19, 9), d.ell(16, by + 1, 9, 8)), col,
                lambda d: d.ell(30, by + 8, 16, 4, (232, 200, 140, 255)), shade=0.65, blur=3)
        sp.part(lambda d: d.ell(18, by + 5, 8, 6), mul(col, 0.97), shade=0.6, blur=1.5)  # haunch
        sp.part(lambda d: d.limb([(46, by + 4), (56, GY - 2), (64, GY - 2)], (7, 5, 5)), col, blur=1)
        sp.part(lambda d: d.limb([(44, by + 6), (52, GY - 1), (60, GY - 1)], (7, 5, 5)), mul(col, 0.92), blur=1)
        hx_, hy_ = 53, 22
        mpts = []
        for i in range(22):
            a = 2 * math.pi * i / 22
            r = 12.5 if i % 2 else 9.5
            mpts.append((hx_ - 1 + math.cos(a) * r, hy_ + 2 + math.sin(a) * r * 1.05))
        sp.part(lambda d: d.poly(mpts), mane, lambda d: d.ell(hx_ + 2, hy_ - 2, 7, 6, (186, 120, 56, 255)), shade=0.7, blur=2.5)
        sp.part(lambda d: d.ell(hx_ + 3, hy_ - 1, 7, 7), col, shade=0.5, blur=1.5)
        sp.part(lambda d: d.ell(hx_ - 2, hy_ - 7, 2.2, 2), mul(col, 0.85), blur=0.5)
        # yawning open mouth tilted up
        sp.part(lambda d: d.poly([(hx_ + 4, hy_ + 1), (hx_ + 13, hy_ - 4), (hx_ + 12, hy_ + 3), (hx_ + 13, hy_ + 9), (hx_ + 4, hy_ + 6)]), (110, 30, 36), blur=0.6, shade=0.3)
        sp.flat(lambda d: (d.poly([(hx_ + 11, hy_ - 3.5), (hx_ + 11.6, hy_ - 1), (hx_ + 10.4, hy_ - 2.6)]),
                           d.poly([(hx_ + 11, hy_ + 8.5), (hx_ + 11.6, hy_ + 6), (hx_ + 10.4, hy_ + 7.4)])), (250, 246, 230))
        sp.part(lambda d: d.limb([(hx_ + 4, hy_ - 1), (hx_ + 13, hy_ - 5.5)], [4.4, 3]), belly, shade=0.4, blur=0.8)
        sp.flat(lambda d: d.ell(hx_ + 13, hy_ - 6, 1.6, 1.1), (60, 34, 30))
        sp.part(lambda d: d.limb([(hx_ + 4, hy_ + 6), (hx_ + 12, hy_ + 9.5)], [3.4, 2.4]), belly, shade=0.4, blur=0.8)
        sp.flat(lambda d: d.line([(hx_ + 4, hy_ - 3.5), (hx_ + 6, hy_ - 4)], 0.7), (30, 20, 14))  # squinting eye
        sp.eye = (hx_ + 5, hy_ - 3.6)
        sp.anchor = (32, GY)
        return sp
    sx, hx = 47, 19
    by = 27 + (0.5 if f == 1 else 0)
    ft = walk_feet(sx, hx, 5, f, GY, 1.6)
    leg(sp, (sx - 2, by + 3), ft['ff'], 10, 10, 1, (7, 5, 5), col, True, paw=True)
    leg(sp, (hx + 2, by + 3), ft['fh'], 10, 11, -1, (8, 5, 5), col, True, paw=True)
    sp.part(lambda d: d.curve([(10, by - 3), (4, by + 4), (3, by + 12), (7, by + 16)], [2.6, 2, 1.8, 1.5]), col, blur=0.6)
    sp.part(lambda d: d.ell(8, by + 17, 2.2, 2), (70, 40, 20), blur=0.5)

    def torso(d):
        d.ell(32, by, 19, 9)
        d.ell(47, by, 9, 10)
        d.ell(18, by - 1, 9, 9)
    sp.part(torso, col, lambda d: d.ell(33, by + 8, 15, 4, belly + (255,)), shade=0.65, blur=3)
    leg(sp, (sx, by + 5), ft['nf'], 10, 10, 1, (8, 5.5, 5.5), col, paw=True)
    leg(sp, (hx, by + 5), ft['nh'], 10, 11, -1, (9, 5.5, 5.5), col, paw=True)
    hx_, hy_ = 60, 21
    mpts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        r = 12 if i % 2 else 9.2
        mpts.append((hx_ - 2 + math.cos(a) * r, hy_ + 2 + math.sin(a) * r * 1.1))
    sp.part(lambda d: d.poly(mpts), mane, lambda d: d.ell(hx_ + 1, hy_ - 2, 7, 6, (186, 120, 56, 255)), shade=0.7, blur=2.5)
    sp.part(lambda d: d.ell(hx_ + 2, hy_, 6.5, 6.5), col, shade=0.5, blur=1.5)
    sp.part(lambda d: d.ell(hx_ - 3, hy_ - 6, 2.2, 2), mul(col, 0.85), blur=0.5)
    sp.part(lambda d: d.ell(hx_ + 7, hy_ + 3, 4, 3.4), belly, shade=0.4, blur=1)
    sp.flat(lambda d: d.poly([(hx_ + 9, hy_ + 0.5), (hx_ + 11.4, hy_ + 0.8), (hx_ + 10.2, hy_ + 2.6)]), (70, 40, 36))
    sp.flat(lambda d: d.line([(hx_ + 6.5, hy_ + 5.6), (hx_ + 10, hy_ + 5.4)], 0.6), (90, 50, 40))
    eye(sp, hx_ + 4.5, hy_ - 1.8, 0.9, (60, 40, 10))
    sp.anchor = (32, GY)
    return sp


# ------------------------------------------------------------------ LEOPARD / CHEETAH spots
def rosettes(d, x0, y0, x1, y1, seed, size=3.2, solid=False):
    rnd = random.Random(seed)
    for i in range(int((x1 - x0) * (y1 - y0) / (size * size * 1.6))):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if solid:
            d.circ(x, y, size * 0.32, (34, 24, 16, 255))
        else:
            for k in range(4):
                a = k * 1.57 + rnd.uniform(0, 1)
                d.circ(x + math.cos(a) * size * 0.42, y + math.sin(a) * size * 0.42, size * 0.2, (40, 26, 16, 255))


def cat(f, kind):
    cheetah = kind == 'cheetah'
    W, H, GY = (80, 50, 47) if cheetah else (78, 42, 39)
    sp = Sprite(W, H)
    col = (230, 186, 104) if cheetah else (206, 154, 76)
    belly = (244, 228, 190)
    spots = (lambda d: rosettes(d, 0, 0, W, H, 3, 2.6, True)) if cheetah else (lambda d: rosettes(d, 0, 0, W, H, 5, 3.6))
    ll = 12 if cheetah else 8
    if f == 2 and cheetah:  # sprint: stretched, legs extended
        by = 22
        sp.part(lambda d: d.curve([(12, by - 2), (2, by - 4), (-4, by - 2)], [2.4, 2, 1.6]), col, spots, blur=0.6)
        sp.part(lambda d: d.limb([(16, by + 3), (8, by + 9), (0, by + 13)], (7, 4, 3.6)), mul(col, FAR), blur=1)
        sp.part(lambda d: d.limb([(52, by + 3), (62, by + 10), (72, by + 12)], (6, 3.6, 3.2)), mul(col, FAR), blur=1)
        sp.part(lambda d: (d.rell(34, by, 21, 7, -3), d.ell(50, by + 1, 8, 8), d.ell(18, by, 8, 7)), col,
                lambda d: (d.ell(34, by + 6, 16, 3, belly + (255,)), spots(d)), shade=0.65, blur=2.5)
        sp.part(lambda d: d.limb([(19, by + 4), (12, by + 11), (4, by + 15)], (8, 4.6, 4)), col, spots, blur=1)
        sp.part(lambda d: d.limb([(50, by + 4), (58, by + 12), (68, by + 15)], (7, 4, 3.6)), col, spots, blur=1)
        hx_, hy_ = 63, 18
    elif f == 2:  # leopard sitting upright, looking at you
        by = 24
        sp.part(lambda d: d.curve([(22, GY - 3), (8, GY - 1), (2, GY - 6), (3, GY - 12)], [3, 2.6, 2.2, 2]), col, spots, blur=0.6)
        sp.part(lambda d: (d.rell(32, by + 4, 9, 13, -20), d.ell(28, GY - 6, 10, 7)), col,
                lambda d: (d.ell(37, by + 6, 4, 10, belly + (255,)), spots(d)), shade=0.65, blur=2.5)
        sp.part(lambda d: d.limb([(38, by + 2), (40, GY - 2), (43, GY - 1)], (6, 4, 4)), col, spots, blur=1)
        sp.part(lambda d: d.limb([(34, by + 4), (35, GY - 2), (38, GY - 1)], (6, 4, 4)), mul(col, 0.9), spots, blur=1)
        hx_, hy_ = 40, 12
    else:
        sx, hx = (54, 20) if cheetah else (52, 20)
        by = (24 if cheetah else 25) + (0.5 if f == 1 else 0)
        ft = walk_feet(sx, hx, 5.5, f, GY, 1.6)
        leg(sp, (sx - 2, by + 2), ft['ff'], ll, ll, 1, (5, 3.6, 3.4), col, True, paw=True)
        leg(sp, (hx + 2, by + 2), ft['fh'], ll, ll + 1, -1, (6, 3.8, 3.4), col, True, paw=True)
        if cheetah:
            sp.part(lambda d: d.curve([(10, by - 2), (4, by + 4), (2, by + 12), (5, by + 16)], [2.4, 2, 1.8, 1.6]), col,
                    lambda d: [d.ell(x, by + 4 + (x - 2), 2, 0.9, (34, 24, 16, 255)) for x in (3, 4, 5)], blur=0.6)
            sp.part(lambda d: d.circ(5.4, by + 17, 1.4), (250, 246, 236), blur=0.4)
        else:
            sp.part(lambda d: d.curve([(10, by - 2), (2, by + 4), (0, by + 10), (3, by + 16), (8, by + 15)], [3, 2.6, 2.4, 2.2, 2]), col, spots, blur=0.6)
        sp.part(lambda d: (d.rell(32, by, 20 if cheetah else 21, 6 if cheetah else 8.5, 0), d.ell(sx - 4, by - (0.5 if cheetah else 0), 7 if cheetah else 8.5, 7 if cheetah else 9), d.ell(18, by - 0.5, 7 if cheetah else 8.5, 6.5 if cheetah else 8.5)), col,
                lambda d: (d.ell(32, by + 7, 15, 3.4, belly + (255,)), spots(d)), shade=0.65, blur=2.5)
        leg(sp, (sx, by + 4), ft['nf'], ll, ll, 1, (6, 4, 4), col, paw=True)
        leg(sp, (hx, by + 4), ft['nh'], ll, ll + 1, -1, (7, 4, 4), col, paw=True)
        hx_, hy_ = (sx + 10, by - 7) if cheetah else (sx + 9, by - 5)
    # head
    hr = 4.6 if cheetah else 5.4
    sp.part(lambda d: d.limb([(hx_ - 8, hy_ + 6), (hx_ - 2, hy_ + 2)], [8, 6]), col, spots, blur=1.5)
    sp.part(lambda d: (d.circ(hx_ - 3.5, hy_ - hr + 0.6, 1.8), d.circ(hx_ + 0.5, hy_ - hr + 0.2, 1.7)), mul(col, 0.9), blur=0.5)
    sp.part(lambda d: (d.ell(hx_, hy_, hr, hr * 0.92), d.ell(hx_ + hr * 0.7, hy_ + 1.6, hr * 0.62, hr * 0.5)), col,
            lambda d: (d.ell(hx_ + hr * 0.85, hy_ + 2.4, hr * 0.5, hr * 0.42, belly + (255,)),
                       rosettes(d, hx_ - hr, hy_ - hr, hx_ + hr * 0.4, hy_ + 1, 9, 1.6, True)), shade=0.5, blur=1.2)
    sp.flat(lambda d: d.ell(hx_ + hr * 1.28, hy_ + 0.9, 0.9, 0.7), (60, 36, 30))
    if cheetah:
        sp.flat(lambda d: d.line([(hx_ + 1.2, hy_ - 0.6), (hx_ + 1.8, hy_ + 2), (hx_ + 3.4, hy_ + 3.6)], 0.7), (30, 20, 14))
    eye(sp, hx_ + 1.2, hy_ - 1.2, 0.8, (100, 80, 20))
    sp.anchor = (34, GY)
    return sp


def leopard(f):
    return cat(f, 'leopard')


def cheetah(f):
    return cat(f, 'cheetah')


# ------------------------------------------------------------------ BUFFALO
def buffalo(f):
    W, H, GY = 74, 52, 49
    sp = Sprite(W, H)
    col = (70, 62, 58)
    sx, hx = 48, 20
    by = 27 + (0.5 if f == 1 else 0)
    ft = walk_feet(sx, hx, 5, f % 2, GY, 1.6) if f < 2 else walk_feet(sx, hx, 2, 0, GY, 0)
    leg(sp, (sx - 2, by + 4), ft['ff'], 10, 10, 1, (8, 5, 4.6), col, True, hoof=(30, 26, 24))
    leg(sp, (hx + 2, by + 4), ft['fh'], 10, 10, -1, (9, 5, 4.6), col, True, hoof=(30, 26, 24))
    sp.part(lambda d: d.curve([(9, by - 4), (6, by + 4), (6, by + 12)], [2, 1.4, 1.2]), col, blur=0.5)
    sp.part(lambda d: d.ell(6, by + 14, 1.4, 2.6), (30, 26, 24), blur=0.5)
    sp.part(lambda d: (d.ell(32, by, 20, 11), d.ell(46, by - 3, 10, 13), d.ell(18, by, 9, 10)), col, shade=0.75, blur=3.5,
            rim=(255, 200, 140), rim_amt=0.45)
    leg(sp, (sx, by + 6), ft['nf'], 10, 10, 1, (9, 5.4, 5), col, hoof=(30, 26, 24))
    leg(sp, (hx, by + 6), ft['nh'], 10, 10, -1, (10, 5.4, 5), col, hoof=(30, 26, 24))
    if f == 2:
        hx_, hy_ = 60, GY - 9
    else:
        hx_, hy_ = 61, by + 1
    sp.part(lambda d: d.limb([(50, by - 4), (hx_ - 3, hy_ - 1)], [14, 9]), col, shade=0.7, blur=2)
    sp.part(lambda d: (d.rell(hx_, hy_ + 1, 5.5, 6.5, 20), d.ell(hx_ + 4, hy_ + 5, 3.6, 3.4)), col, shade=0.6, blur=1.4)
    sp.part(lambda d: d.ell(hx_ + 5.2, hy_ + 6, 2.4, 2.2), (44, 40, 40), blur=0.6)
    # drooping ears
    sp.part(lambda d: d.rell(hx_ - 8, hy_ + 1, 4, 2.2, 25), mul(col, 1.1), blur=0.6)
    # boss + horns
    horn = (52, 46, 44)
    sp.part(lambda d: d.curve([(hx_ - 3, hy_ - 4), (hx_ - 9, hy_ - 3), (hx_ - 11, hy_ + 3), (hx_ - 8, hy_ + 5), (hx_ - 6, hy_ + 1)], [4.6, 3.6, 2.6, 1.8, 1.2]), horn, shade=0.9, blur=1, rim=(255, 230, 190), rim_amt=0.6)
    sp.part(lambda d: d.rell(hx_ - 1, hy_ - 4.6, 4.6, 2.6, 0), (82, 74, 68), shade=0.9, blur=0.8, rim=(255, 230, 190), rim_amt=0.6)
    sp.part(lambda d: d.curve([(hx_ + 1, hy_ - 4), (hx_ + 6, hy_ - 4), (hx_ + 8, hy_ - 9), (hx_ + 6, hy_ - 12)], [3.4, 2.6, 1.8, 1.1]), horn, shade=0.9, blur=1, rim=(255, 230, 190), rim_amt=0.6)
    eye(sp, hx_ + 1.2, hy_ - 0.5, 0.8, (10, 8, 8))
    sp.anchor = (32, GY)
    return sp


# ------------------------------------------------------------------ RHINO
def rhino(f):
    W, H, GY = 86, 54, 51
    sp = Sprite(W, H)
    col = (150, 142, 132)
    sx, hx = 54, 22
    by = 28 + (0.5 if f == 1 else 0)
    ft = walk_feet(sx, hx, 4.5, f % 2, GY, 1.6) if f < 2 else walk_feet(sx, hx, 2, 0, GY, 0)
    leg(sp, (sx - 2, by + 5), ft['ff'], 10, 9, 1, (10, 7, 7), col, True, hoof=(110, 102, 92))
    leg(sp, (hx + 2, by + 5), ft['fh'], 10, 9, -1, (11, 7, 7), col, True, hoof=(110, 102, 92))
    sp.part(lambda d: d.curve([(9, by - 4), (6, by + 2), (6, by + 10)], [2, 1.5, 1.2]), col, blur=0.5)
    sp.part(lambda d: d.ell(6, by + 11, 1.2, 2), (60, 56, 52), blur=0.5)

    def folds(d):
        d.line([(44, by - 10), (42, by + 10)], 0.7, (116, 108, 100, 200))
        d.line([(24, by - 9), (27, by + 10)], 0.7, (116, 108, 100, 200))
    sp.part(lambda d: (d.ell(36, by, 22, 13), d.ell(52, by + 1, 10, 12), d.ell(20, by - 1, 11, 11), d.ell(48, by - 8, 7, 5)), col, folds, shade=0.75, blur=3.5)
    leg(sp, (sx, by + 7), ft['nf'], 10, 9, 1, (11, 7.4, 7.4), col, hoof=(110, 102, 92))
    leg(sp, (hx, by + 7), ft['nh'], 10, 9, -1, (12, 7.4, 7.4), col, hoof=(110, 102, 92))
    if f == 2:
        hx_, hy_ = 70, GY - 10
        ha = 30
    else:
        hx_, hy_ = 70, by + 4
        ha = 18
    a = math.radians(ha)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    sp.part(lambda d: d.limb([(58, by - 4), hp(-6, -1)], [16, 11]), col, shade=0.7, blur=2)
    sp.part(lambda d: d.limb([hp(-3, -5), hp(-6, -9), hp(-5, -11)], [3, 2.6, 2]), mul(col, 0.95), blur=0.6)  # ear
    sp.part(lambda d: (d.rell(*hp(0, 0), 8, 5.6, ha), d.rell(*hp(7, 1.6), 4.4, 4.4, ha)), col, shade=0.65, blur=1.6)
    horn = (196, 182, 160)
    sp.part(lambda d: d.poly([hp(6, -3), hp(11, -3), hp(13, -14)]), horn, shade=0.6, blur=0.8)
    sp.part(lambda d: d.poly([hp(1.5, -4), hp(5, -4), hp(5, -9)]), horn, shade=0.6, blur=0.8)
    eye(sp, *hp(-1, -1), 0.7, (16, 12, 10))
    sp.anchor = (36, GY)
    return sp


# ------------------------------------------------------------------ HIPPO (in water: head only)
def hippo(f):
    W, H = 56, 40
    sp = Sprite(W, H)
    col = (118, 98, 104)
    pink = (206, 140, 140)
    WL = 34  # waterline
    if f == 1:  # submerged: eyes, ears, nostrils
        sp.part(lambda d: (d.ell(20, WL - 1, 5, 3.4), d.ell(36, WL - 0.5, 5, 2.4)), col, shade=0.6, blur=1)
        sp.part(lambda d: (d.ell(17, WL - 4, 1.6, 2), d.ell(23, WL - 4, 1.6, 2)), mul(col, 0.9), blur=0.4)
        eye(sp, 21, WL - 2.2, 0.8)
    elif f == 2:  # yawn
        sp.part(lambda d: d.ell(18, WL - 4, 11, 7), col, shade=0.6, blur=2)
        sp.part(lambda d: d.poly([(25, WL - 5), (41, WL - 27), (49, WL - 3)]), (150, 50, 66), shade=0.3, blur=1.2)
        sp.part(lambda d: d.poly([(30, WL - 9), (40, WL - 22), (44, WL - 6)]), (196, 96, 106), shade=0.2, blur=1)
        sp.part(lambda d: d.limb([(24, WL - 8), (34, WL - 22), (41, WL - 29)], [9, 7, 6]), col, shade=0.6, blur=1.4)
        sp.part(lambda d: d.limb([(25, WL - 1), (40, WL - 1.5), (49, WL - 2.5)], [5, 4.4, 4]), col, shade=0.6, blur=1.2)
        sp.flat(lambda d: (d.poly([(40, WL - 4), (41.5, WL - 12), (43, WL - 4)]), d.poly([(45, WL - 4), (46.5, WL - 10), (47.6, WL - 4)]),
                           d.poly([(36.4, WL - 21), (39.6, WL - 15), (39, WL - 23)])), (250, 244, 224))
        sp.part(lambda d: (d.ell(12, WL - 11, 2, 2.4), d.ell(19, WL - 11.6, 2, 2.4)), mul(col, 0.9), blur=0.4)
        eye(sp, 18, WL - 8, 0.9)
    else:
        bob = 0.6 if f == 0 else 0
        sp.part(lambda d: (d.ell(18, WL - 5 + bob, 11, 7), d.ell(34, WL - 3 + bob, 11, 6.5)), col,
                lambda d: d.ell(34, WL + 1, 12, 3, pink + (255,)), shade=0.65, blur=2.2)
        sp.part(lambda d: (d.ell(29, WL - 8 + bob, 3, 2.4), d.ell(38, WL - 7.6 + bob, 3, 2.4)), col, shade=0.6, blur=0.8)
        sp.flat(lambda d: (d.ell(38.5, WL - 7.4 + bob, 1, 0.6), d.ell(42, WL - 7 + bob, 1, 0.6)), (40, 26, 30))
        sp.part(lambda d: (d.ell(13, WL - 11 + bob, 2, 2.4), d.ell(20, WL - 11.6 + bob, 2, 2.4)), mul(col, 0.9), blur=0.4)
        eye(sp, 19, WL - 7.6 + bob, 0.9)
    # water ripples
    sp.flat(lambda d: d.ell(28, WL + 1.6, 22, 2.4), (96, 150, 176))
    sp.flat(lambda d: (d.line([(8, WL + 0.6), (22, WL)], 0.7), d.line([(30, WL + 2.2), (46, WL + 1.4)], 0.7)), (210, 236, 240))
    sp.anchor = (28, WL + 2)
    return sp


# ------------------------------------------------------------------ WILD DOG
def wilddog(f):
    W, H, GY = 56, 38, 35
    sp = Sprite(W, H)
    col = (178, 140, 86)

    def blot(d):
        rnd = random.Random(11)
        for i in range(140):
            c = rnd.choice([(34, 28, 24, 255), (34, 28, 24, 255), (238, 226, 196, 255), (120, 88, 50, 255)])
            d.ell(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(1.0, 2.2), rnd.uniform(0.8, 1.8), c)
    if f == 2:  # running
        by = 16
        sp.part(lambda d: d.limb([(13, by + 2), (7, by + 9), (1, by + 12)], (4.4, 2.6, 2.4)), mul(col, FAR), blur=0.8)
        sp.part(lambda d: d.limb([(32, by + 2), (40, by + 8), (47, by + 9)], (4, 2.4, 2.2)), mul(col, FAR), blur=0.8)
        sp.part(lambda d: d.curve([(9, by - 2), (2, by - 4), (-1, by - 3)], [2.4, 2.2, 2]), col, blur=0.5)
        sp.part(lambda d: d.circ(0, by - 3, 1.6), (250, 248, 240), blur=0.4)
        sp.part(lambda d: (d.rell(22, by, 13, 5.5, -3), d.ell(31, by, 5.5, 6)), col, blot, shade=0.6, blur=2)
        sp.part(lambda d: d.limb([(15, by + 3), (9, by + 10), (3, by + 13)], (5, 2.8, 2.6)), col, blot, blur=0.8)
        sp.part(lambda d: d.limb([(31, by + 3), (38, by + 10), (45, by + 11)], (4.6, 2.6, 2.4)), col, blot, blur=0.8)
        hx_, hy_ = 41, by - 3
    else:
        sx, hx = 32, 13
        by = 18 + (0.5 if f == 1 else 0)
        ft = walk_feet(sx, hx, 4, f, GY, 1.4)
        leg(sp, (sx - 1.5, by + 2), ft['ff'], 8, 8.5, 1, (3.8, 2.4, 2.2), col, True, paw=True)
        leg(sp, (hx + 1.5, by + 2), ft['fh'], 8, 9, -1, (4.4, 2.4, 2.2), col, True, paw=True)
        sp.part(lambda d: d.curve([(7, by - 2), (3, by + 3), (2, by + 9)], [2.6, 2.4, 2.2]), col, blur=0.5)
        sp.part(lambda d: d.circ(2, by + 10, 1.6), (250, 248, 240), blur=0.4)
        sp.part(lambda d: (d.rell(22, by, 12, 5.5, 0), d.ell(31, by, 5.5, 6)), col, blot, shade=0.6, blur=2)
        leg(sp, (sx, by + 3), ft['nf'], 8, 8.5, 1, (4.4, 2.6, 2.4), col, paw=True)
        leg(sp, (hx, by + 3), ft['nh'], 8, 9, -1, (5, 2.6, 2.4), col, paw=True)
        hx_, hy_ = sx + 7, by - 6
    sp.part(lambda d: d.limb([(hx_ - 6, hy_ + 5), (hx_ - 1, hy_ + 1)], [6, 4.4]), col, blot, blur=1)
    sp.part(lambda d: (d.ell(hx_ - 2.6, hy_ - 4.2, 2.1, 3), d.ell(hx_ + 0.6, hy_ - 4.4, 2, 2.9)), (56, 46, 38),
            lambda d: (d.ell(hx_ - 2.4, hy_ - 4, 1, 1.8, (150, 120, 90, 255)), d.ell(hx_ + 0.8, hy_ - 4.2, 0.9, 1.7, (150, 120, 90, 255))), blur=0.6)
    sp.part(lambda d: (d.ell(hx_, hy_, 3.6, 3.2), d.ell(hx_ + 3.2, hy_ + 1.2, 2.6, 1.8)), (176, 138, 84),
            lambda d: d.ell(hx_ + 3, hy_ + 1.2, 2.6, 2, (40, 32, 28, 255)), shade=0.5, blur=1)
    sp.part(lambda d: d.ell(hx_ + 3.8, hy_ + 1.4, 2, 1.4), (34, 28, 24), blur=0.5)
    eye(sp, hx_ + 0.6, hy_ - 0.8, 0.6)
    sp.anchor = (24, GY)
    return sp


# ------------------------------------------------------------------ KUDU
def kudu(f):
    W, H, GY = 66, 74, 71
    sp = Sprite(W, H)
    col = (156, 134, 108)
    sx, hx = 41, 18
    by = 40 + (0.5 if f == 1 else 0)
    ft = walk_feet(sx, hx, 5, f % 2, GY, 1.6) if f < 2 else walk_feet(sx, hx, 2, 0, GY, 0)
    leg(sp, (sx - 2, by + 4), ft['ff'], 13, 14, 1, (5, 3, 2.6), col, True, hoof=(40, 32, 28))
    leg(sp, (hx + 2, by + 4), ft['fh'], 13, 14, -1, (6, 3, 2.6), col, True, hoof=(40, 32, 28))
    sp.part(lambda d: d.curve([(8, by - 4), (5, by + 2), (5, by + 8)], [2.2, 2, 1.8]), col, blur=0.5)
    sp.part(lambda d: d.ell(5, by + 9, 1.6, 1.4), (250, 248, 240), blur=0.4)

    def stripes(d):
        for x in range(14, 44, 4):
            d.line([(x, by - 9), (x - 1, by + 7)], 0.8, (248, 244, 232, 255))
    sp.part(lambda d: (d.ell(29, by, 16, 9), d.ell(41, by - 1, 8, 9), d.ell(17, by, 8, 8)), col, stripes, shade=0.6, blur=2.6)
    leg(sp, (sx, by + 5), ft['nf'], 13, 14, 1, (5.6, 3.2, 2.8), col, hoof=(40, 32, 28))
    leg(sp, (hx, by + 5), ft['nh'], 13, 14, -1, (6.6, 3.2, 2.8), col, hoof=(40, 32, 28))
    if f == 2:  # alert: head high, turned
        neck = [(44, by - 4), (48, by - 14), (49, by - 22)]
        hx_, hy_, ha = 50, by - 25, 60
    else:
        neck = [(44, by - 4), (50, by - 11), (53, by - 15)]
        hx_, hy_, ha = 56, by - 16, 40
    sp.part(lambda d: d.curve(neck, [10, 7, 6]), col, shade=0.6, blur=1.6)
    sp.part(lambda d: d.curve([(neck[0][0] - 1, neck[0][1] + 5), (neck[1][0] - 1, neck[1][1] + 5)], [2.4, 1.6]), (110, 94, 76), blur=0.5)  # fringe
    a = math.radians(ha)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    # spiral horns
    hb = hp(-2, -3)
    pts = [hb]
    for i in range(1, 18):
        t = i / 17
        pts.append((hb[0] - 10 * t + math.sin(t * 2.5 * math.pi * 2) * 2.6, hb[1] - 24 * t))
    sp.part(lambda d: d.limb(pts, [2.4 - 1.4 * i / 17 for i in range(18)]), (96, 80, 66), shade=0.7, blur=0.6, rim=(255, 236, 200), rim_amt=0.6)
    sp.part(lambda d: d.rell(*hp(-4, -3), 4.6, 2.2, ha - 50), mul(col, 1.05), blur=0.6)  # big ear
    sp.part(lambda d: (d.rell(*hp(0, 0), 4.6, 3.2, ha), d.rell(*hp(5, 0.6), 3.4, 2.4, ha)), col,
            lambda d: d.line([hp(-1, -2.6), hp(4, -1)], 0.8, (250, 248, 240, 255)), shade=0.5, blur=1)
    sp.flat(lambda d: d.circ(*hp(8, 0.8), 0.9), (40, 32, 28))
    eye(sp, *hp(-0.8, -1), 0.8)
    sp.anchor = (30, GY)
    return sp


# ------------------------------------------------------------------ IMPALA
def impala(f):
    W, H, GY = 54, 58, 55
    sp = Sprite(W, H)
    col = (186, 112, 62)
    flank = (214, 156, 106)
    white = (246, 240, 230)
    if f == 2:  # leap, airborne
        by = 22
        sp.part(lambda d: d.limb([(14, by + 3), (8, by + 9), (2, by + 10)], (5, 2.4, 2)), mul(col, FAR), blur=0.8)
        sp.part(lambda d: d.limb([(33, by + 3), (40, by + 9), (34, by + 14)], (4, 2.2, 1.8)), mul(col, FAR), blur=0.8)
        tilt = -14
    else:
        sx, hx = 33, 15
        by = 32 + (0.5 if f == 1 else 0)
        ft = walk_feet(sx, hx, 4.5, f, GY, 1.6)
        leg(sp, (sx - 1.5, by + 3), ft['ff'], 10, 11, 1, (4, 2.2, 1.8), col, True, hoof=(30, 24, 20))
        leg(sp, (hx + 1.5, by + 3), ft['fh'], 10, 11, -1, (5, 2.2, 1.8), col, True, hoof=(30, 24, 20))
        tilt = 0
    sp.part(lambda d: d.curve([(8, by - 3), (5, by + 1)], [2.2, 2]), white, blur=0.5)
    sp.part(lambda d: (d.rell(23, by, 13, 7.5, tilt), d.ell(32, by - 1 + tilt * 0.3, 7, 7.5), d.ell(13, by + 1 - tilt * 0.3, 7, 7)), col,
            lambda d: (d.rell(23, by + 2, 14, 3.4, tilt, flank + (255,)), d.rell(23, by + 6.4, 13, 2.6, tilt, white + (255,)),
                       d.line([(9, by - 5), (10, by + 4)], 0.8, (30, 24, 20, 255))), shade=0.6, blur=2)
    if f == 2:
        sp.part(lambda d: d.limb([(16, by + 4), (9, by + 11), (3, by + 13)], (5.6, 2.6, 2.2)), col, blur=0.8)
        sp.part(lambda d: d.limb([(31, by + 3), (38, by + 10), (32, by + 15)], (4.6, 2.4, 2)), col, blur=0.8)
        neck = [(33, by - 3), (38, by - 12), (40, by - 16)]
        hx_, hy_, ha = 43, by - 18, 30
    else:
        leg(sp, (sx, by + 4), ft['nf'], 10, 11, 1, (4.6, 2.4, 2), col, hoof=(30, 24, 20))
        leg(sp, (hx, by + 4), ft['nh'], 10, 11, -1, (5.6, 2.4, 2), col, hoof=(30, 24, 20))
        neck = [(34, by - 3), (39, by - 11), (41, by - 15)]
        hx_, hy_, ha = 44, by - 16, 40
    sp.part(lambda d: d.curve(neck, [8, 5.6, 5]), col, shade=0.6, blur=1.4)
    a = math.radians(ha)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    # lyre horns
    hb = hp(-1.5, -2.6)
    horn = [hb, (hb[0] - 3, hb[1] - 5), (hb[0] - 2, hb[1] - 10), (hb[0] + 1, hb[1] - 13)]
    sp.part(lambda d: d.curve(horn, [2, 1.6, 1.2, 0.8]), (60, 46, 36), shade=0.6, blur=0.5, rim=(255, 236, 200), rim_amt=0.5)
    sp.part(lambda d: d.rell(*hp(-3, -2.6), 3.2, 1.5, ha - 40), col, blur=0.5)
    sp.part(lambda d: (d.rell(*hp(0, 0), 3.8, 2.8, ha), d.rell(*hp(4, 0.5), 3, 2, ha)), col,
            lambda d: d.circ(*hp(5, 1.4), 1.2, white + (255,)), shade=0.5, blur=0.9)
    sp.flat(lambda d: d.circ(*hp(6.6, 0.6), 0.7), (30, 24, 20))
    eye(sp, *hp(-0.4, -0.9), 0.75)
    sp.anchor = (24, GY)
    return sp


# ------------------------------------------------------------------ WARTHOG
def warthog(f):
    W, H, GY = 50, 38, 35
    sp = Sprite(W, H)
    col = (118, 104, 98)
    sx, hx = 31, 13
    if f == 2:  # kneeling to graze
        by = 24
        sp.part(lambda d: d.limb([(12, by + 3), (11, by + 8), (12, GY)], (6, 3, 2.6)), mul(col, FAR), blur=0.8)
        sp.part(lambda d: d.limb([(32, by + 6), (36, GY - 2), (41, GY - 1)], (4, 3, 2.6)), mul(col, FAR), blur=0.8)
        tail = [(6, by - 3), (3, by + 3), (3, by + 8)]
        tilt = 12
    else:
        by = 21 + (0.6 if f == 1 else 0)
        ft = walk_feet(sx, hx, 3.6, f, GY, 1.6)
        leg(sp, (sx - 1.5, by + 3), ft['ff'], 6, 6.5, 1, (4, 2.4, 2.2), col, True, hoof=(40, 34, 30))
        leg(sp, (hx + 1.5, by + 3), ft['fh'], 6, 6.5, -1, (5, 2.4, 2.2), col, True, hoof=(40, 34, 30))
        tail = [(6, by - 4), (3, by - 11), (2.4, by - 17)]
        tilt = 0
    sp.part(lambda d: d.limb(tail, [1.4, 1.1, 1]), mul(col, 0.8), blur=0.4)
    sp.part(lambda d: d.ell(*tail[-1], 1.4, 2.2), (40, 32, 28), blur=0.4)

    def mane(d):
        for i in range(12):
            x = 8 + i * 2.2
            d.line([(x, by - 7.4 + abs(x - 20) * 0.05), (x - 1.4, by - 11)], 1.1, (64, 52, 44, 255))
    sp.part(lambda d: (d.rell(21, by, 13, 8, tilt), d.ell(30, by - 1 + tilt * 0.4, 7, 8)), col, shade=0.6, blur=2.2)
    sp.part(lambda d: d.curve([(8, by - 7), (20, by - 9), (31, by - 8 + tilt * 0.4)], [2.4, 2.8, 2.4]), (70, 58, 50), mane, blur=0.6)
    if f == 2:
        sp.part(lambda d: d.limb([(14, by + 4), (13, by + 8), (14, GY)], (6.4, 3.2, 2.8)), col, blur=0.8)
        sp.part(lambda d: d.limb([(30, by + 7), (34, GY - 1), (39, GY)], (4.6, 3.2, 2.8)), col, blur=0.8)
        hx_, hy_, ha = 39, GY - 7, 40
    else:
        leg(sp, (sx, by + 4), ft['nf'], 6, 6.5, 1, (4.4, 2.6, 2.4), col, hoof=(40, 34, 30))
        leg(sp, (hx, by + 4), ft['nh'], 6, 6.5, -1, (5.6, 2.6, 2.4), col, hoof=(40, 34, 30))
        hx_, hy_, ha = 38, by + 1, 14
    a = math.radians(ha)
    ca, sa = math.cos(a), math.sin(a)

    def hp(x, y):
        return (hx_ + x * ca - y * sa, hy_ + x * sa + y * ca)
    sp.part(lambda d: d.rell(*hp(-3, -5), 2.6, 1.6, ha - 60), mul(col, 0.9), blur=0.5)
    sp.part(lambda d: (d.rell(*hp(0, 0), 6, 5, ha), d.rell(*hp(6, 1.6), 3.4, 3.4, ha)), col,
            lambda d: (d.circ(*hp(1.6, 2.6), 1.4, (100, 88, 82, 255)), d.circ(*hp(4.6, -0.8), 1.1, (100, 88, 82, 255))), shade=0.6, blur=1.2)
    sp.part(lambda d: d.ell(*hp(9, 1.6), 1.6, 2.4), (90, 74, 72), blur=0.5)
    sp.part(lambda d: d.curve([hp(6, 3), hp(8, 0), hp(7, -4)], [1.8, 1.4, 0.9]), (246, 236, 212), blur=0.5)
    eye(sp, *hp(1, -2), 0.7)
    sp.anchor = (22, GY)
    return sp


# ------------------------------------------------------------------ HORNBILL (yellow-billed)
def hornbill(f):
    W, H, GY = 32, 28, 25
    sp = Sprite(W, H, outline=(30, 24, 20))
    body = (238, 234, 226)
    dark = (60, 52, 46)
    if f == 2:  # flying
        by = 12
        sp.part(lambda d: d.poly([(10, by), (20, by - 1), (12, by - 10), (4, by - 9)]), dark,
                lambda d: [d.circ(x, y, 0.7, (250, 248, 240, 255)) for x, y in ((9, by - 4), (12, by - 6), (14, by - 3), (8, by - 7))], blur=1)
        sp.part(lambda d: d.limb([(4, by + 1), (-1, by + 1)], [3, 2]), dark, blur=0.5)
        sp.part(lambda d: d.rell(13, by + 1, 8, 3.4, -4), body, shade=0.5, blur=1.2)
        hx_, hy_ = 21, by - 1
    else:
        hop = -2 if f == 1 else 0
        by = 14 + hop
        sp.part(lambda d: (d.line([(13, by + 4), (13, GY + hop)], 0.9), d.line([(15, by + 4), (16, GY + hop)], 0.9)), (70, 60, 50), blur=0.3)
        sp.part(lambda d: d.limb([(9, by), (2, by + 7)], [4, 2.4]), dark, blur=0.5)
        sp.part(lambda d: d.rell(13, by, 6.6, 4.6, -20), body, shade=0.5, blur=1.2)
        sp.part(lambda d: d.rell(11, by - 1, 5.4, 3.4, -18), dark,
                lambda d: [d.circ(x, y, 0.7, (250, 248, 240, 255)) for x, y in ((9, by - 1), (12, by - 2), (11, by + 1), (14, by))], blur=0.8)
        hx_, hy_ = 18, by - 5
    sp.part(lambda d: d.circ(hx_, hy_, 3), body, shade=0.4, blur=0.8)
    sp.part(lambda d: d.poly([(hx_ + 1.5, hy_ - 2.2), (hx_ + 10, hy_ + 2.6), (hx_ + 1.6, hy_ + 1.6)]), (244, 196, 40), shade=0.5, blur=0.6)
    eye(sp, hx_ + 0.6, hy_ - 0.8, 0.6)
    sp.anchor = (14, GY)
    return sp


# ------------------------------------------------------------------ FISH EAGLE
def fisheagle(f):
    W, H = 56, 40
    sp = Sprite(W, H, outline=(24, 18, 14))
    white = (248, 246, 240)
    chest = (140, 64, 36)
    wing = (44, 36, 32)
    if f == 0:  # perched upright
        GY = 36
        sp.part(lambda d: d.poly([(22, 16), (30, 18), (30, 32), (26, 38), (20, 34)]), wing, blur=1)
        sp.part(lambda d: d.poly([(24, 32), (28, 32), (27, 39), (23, 39)]), white, blur=0.5)
        sp.part(lambda d: d.rell(27, 24, 6, 9, 8), chest, shade=0.6, blur=1.4)
        sp.part(lambda d: (d.circ(29, 12, 4.4), d.ell(28, 17, 5.6, 4)), white, shade=0.45, blur=1)
        sp.part(lambda d: d.poly([(32, 10.5), (36, 12), (34.6, 15), (32, 14)]), (244, 196, 40), blur=0.5)
        sp.flat(lambda d: d.poly([(34.6, 13.6), (35.6, 12.4), (35, 15)]), (40, 30, 20))
        sp.part(lambda d: (d.limb([(26, 32), (25, 36)], [1.6, 1.4]), d.limb([(29, 32), (30, 36)], [1.6, 1.4])), (230, 190, 60), blur=0.3)
        eye(sp, 30.5, 11.2, 0.7, (60, 40, 10))
        sp.anchor = (27, GY)
        return sp
    by = 22
    up = f == 1
    if up:
        wpts_far = [(26, by - 2), (20, by - 14), (12, by - 20), (16, by - 11)]
        wpts = [(28, by - 1), (24, by - 14), (16, by - 22), (6, by - 22), (16, by - 10), (22, by + 2)]
    else:
        wpts_far = [(26, by), (20, by + 8), (12, by + 12), (18, by + 4)]
        wpts = [(28, by), (20, by + 10), (8, by + 15), (2, by + 14), (12, by + 6), (22, by + 1)]
    sp.part(lambda d: d.poly(wpts_far), mul(wing, 0.8), blur=1)
    sp.part(lambda d: d.poly([(14, by - 1), (6, by - 2), (6, by + 3), (14, by + 2)]), white, blur=0.6)
    sp.part(lambda d: d.rell(24, by, 11, 4.2, 0), chest, shade=0.5, blur=1.2)
    sp.part(lambda d: d.poly(wpts), wing, lambda d: [d.line([(wpts[2][0] + k * 3, wpts[2][1] + k), (wpts[1][0] + k * 2, wpts[1][1] + k * 2)], 0.6, (70, 60, 54, 255)) for k in range(3)], blur=1.2)
    sp.part(lambda d: (d.circ(37, by - 2, 3.8), d.ell(33, by, 4, 3.4)), white, shade=0.45, blur=0.9)
    sp.part(lambda d: d.poly([(40, by - 3.4), (44, by - 1.6), (42.4, by + 0.8), (40, by)]), (244, 196, 40), blur=0.5)
    eye(sp, 38.4, by - 2.8, 0.6, (60, 40, 10))
    sp.anchor = (26, 36)
    return sp


SPECIES = [
    # name, function
    ('lion', lion), ('leopard', leopard), ('elephant', elephant), ('buffalo', buffalo), ('rhino', rhino),
    ('giraffe', giraffe), ('zebra', zebra), ('hippo', hippo), ('cheetah', cheetah), ('wilddog', wilddog),
    ('kudu', kudu), ('impala', impala), ('warthog', warthog), ('hornbill', hornbill), ('fisheagle', fisheagle),
]
