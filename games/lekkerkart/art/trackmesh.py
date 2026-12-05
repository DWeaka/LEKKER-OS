"""Lekker Kart: 3D track geometry -> chunked DS display lists (data/trk<t>.bin) + texture table (source_en/textab.c).

trk<t>.bin:
  u32 'LKT3', u16 nChunks, u16 nLists
  nChunks x {s32 ox, s32 oz, s32 radius (GL 20.12), u16 firstList, u16 nLists}
  nLists  x {u16 tex (global texture id, 0xFFFF none), u16 flags, u32 offset}
  list data (u32 count + packed words)
1 GL unit = 32 texels. Heights in texels too.
"""
import math
import os
import random
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GAME = os.path.dirname(HERE)
DATA = os.path.join(GAME, 'data')

import tracks as T  # noqa: E402
from gx import GX, QUADS, TRIS, QUAD_STRIP  # noqa: E402
from scenery_sizes import SIZES  # noqa: E402

U = 1 / 32.0          # texels -> GL units
MS = 2                # mesh sample stride (x 4 texels = 8 texels)
CH = 16               # mesh samples per chunk
F_ALPHA = 1

# ---------------------------------------------------------------- global texture table
TEXNAMES = []
for t in range(8):
    for n in ('road', 'kerb', 'verge', 'wall', 'ground', 'patch', 'hill', 'water'):
        TEXNAMES.append(f't{t}_{n}')
COMMON = ['start', 'boost', 'pothole', 'office0', 'office1', 'shop', 'house0', 'house1', 'house2', 'spaza', 'roof',
          'thatch', 'mud', 'itembox']
TEXNAMES += ['c_' + n for n in COMMON]
TEXNAMES += [f'sc{i}' for i in range(20)]
TEXNAMES += [f'pano{t}' for t in range(8)]
TEXNAMES += ['fx_' + n for n in ('spark_b', 'spark_o', 'spark_p', 'flame', 'dust', 'star', 'ring')]
TID = {n: i for i, n in enumerate(TEXNAMES)}


def tt(theme, n):
    return TID[f't{theme}_{n}']


# ---------------------------------------------------------------- chunk builder
class Rec:
    """records geometry; turned into a GX list once the chunk origin is known"""
    def __init__(self):
        self.ops = []

    def begin(self, prim):
        self.ops.append(('b', prim))


class Chunk:
    def __init__(self, ox, oz):
        self.ox, self.oz = ox, oz          # provisional (texels); finalize() centres it on the geometry
        self.recs = {}
        self.lists = {}
        self.rad = 0.0
        self.bb = [1e9, 1e9, -1e9, -1e9]

    def g(self, tex, flags=0, prim=QUADS):
        key = (tex, flags, prim)
        if key not in self.recs:
            r = Rec()
            if prim != QUAD_STRIP:
                r.begin(prim)
            self.recs[key] = r
        return self.recs[key]

    def strip(self, tex, flags=0):
        r = self.g(tex, flags, QUAD_STRIP)
        r.begin(QUAD_STRIP)
        return r

    def v(self, g, x, y, z, s=None, t=None, col=(255, 255, 255)):
        """x,z = world texels, y = height texels"""
        g.ops.append(('v', x, y, z, s, t, col))
        bb = self.bb
        bb[0], bb[1], bb[2], bb[3] = min(bb[0], x), min(bb[1], z), max(bb[2], x), max(bb[3], z)

    def finalize(self):
        if self.bb[0] > self.bb[2]:
            return
        self.ox, self.oz = (self.bb[0] + self.bb[2]) / 2, (self.bb[1] + self.bb[3]) / 2
        for key, r in self.recs.items():
            g = GX(v10=True)
            for op in r.ops:
                if op[0] == 'b':
                    g.begin(op[1])
                    continue
                _, x, y, z, s, t, col = op
                g.color(col)
                if s is not None:
                    g.tex(s, t)
                dx, dz = x - self.ox, z - self.oz
                self.rad = max(self.rad, math.sqrt(dx * dx + dz * dz + y * y))
                g.vtx(dx * U, y * U, dz * U)
            self.lists[key] = g


def shade(col, k):
    return tuple(max(0, min(255, int(c * k))) for c in col)


# ---------------------------------------------------------------- offset curves without folds
def offset_curve(c, nm, idx, lat):
    pts = []
    last = None
    for i in idx:
        p = (c[i][0] + nm[i][0] * lat, c[i][1] + nm[i][1] * lat)
        if last is not None:
            j = idx[(idx.index(i) - 1)]
            tx, ty = c[(i + 1) % len(c)][0] - c[i - 1][0], c[(i + 1) % len(c)][1] - c[i - 1][1]
            if (p[0] - last[0]) * tx + (p[1] - last[1]) * ty <= 0.0:
                p = last
        pts.append(p)
        last = p
    return pts


def build_track(ti):
    t = T.TRACKS[ti]
    th = t['theme']
    b = T.build(t, ti)
    c, nm, N = b['c'], b['nm'], b['N']
    hw, kerb, wall = t['hw'], t['kerb'], t['wall']
    rnd = random.Random(900 + ti)
    idx = list(range(0, N, MS))
    M = len(idx)
    # arc length per mesh sample
    arc = [0.0]
    for k in range(1, M + 1):
        a, bb = c[idx[k - 1]], c[idx[k % M]]
        arc.append(arc[-1] + math.hypot(bb[0] - a[0], bb[1] - a[1]))
    total = arc[-1]

    edges = {}

    def edge(lat):
        if lat not in edges:
            edges[lat] = offset_curve(c, nm, idx, lat)
        return edges[lat]

    chunks = []
    nch = (M + CH - 1) // CH
    walled = wall > 0
    wlat = hw + kerb + 5
    verge_w = 4 if walled else 10
    for k in range(nch):
        s0, s1 = k * CH, min(M, (k + 1) * CH)
        mid = idx[(s0 + s1) // 2 % M]
        ch = Chunk(c[mid][0], c[mid][1])
        segs = range(s0, s1)

        def strip(lat0, lat1, tex, su0, su1, vscale, ycol=(255, 255, 255), y=0.6, flags=0):
            g = ch.strip(tex, flags)
            e0, e1 = edge(lat0), edge(lat1)
            base = math.floor(arc[s0] * vscale / 64) * 64
            for s in list(segs) + [segs[-1] + 1]:
                a = s % M
                va = arc[s] * vscale - base
                ch.v(g, e0[a][0], y, e0[a][1], su0, va, ycol)
                ch.v(g, e1[a][0], y, e1[a][1], su1, va, ycol)

        # road
        strip(-hw, hw, tt(th, 'road'), 0, 64, 64 / 96.0)
        # kerbs + verges on both sides
        for sgn in (-1, 1):
            if kerb:
                strip(sgn * hw, sgn * (hw + kerb), tt(th, 'kerb'), 0, 16, 32 / 24.0)
            v0 = hw + kerb
            strip(sgn * v0, sgn * (v0 + verge_w), tt(th, 'verge'), 0, verge_w * 2, 1.0, y=0.4)
        # walls (barriers): inner face, top, outer face
        if walled:
            H = 7
            for sgn in (-1, 1):
                e0, e1 = edge(sgn * wlat), edge(sgn * (wlat + 3))
                ub = math.floor(arc[s0] / 32) * 32
                for e, shadek in ((e0, 1.0), (e1, 0.8)):
                    g = ch.strip(tt(th, 'wall'))
                    for s in list(segs) + [segs[-1] + 1]:
                        a = s % M
                        u = arc[s] - ub
                        ch.v(g, e[a][0], 0, e[a][1], u, 31.9, shade((255, 255, 255), shadek * 0.85))
                        ch.v(g, e[a][0], H, e[a][1], u, 0, shade((255, 255, 255), shadek))
                g = ch.strip(tt(th, 'wall'))
                for s in list(segs) + [segs[-1] + 1]:
                    a = s % M
                    u = arc[s] - ub
                    ch.v(g, e0[a][0], H, e0[a][1], u, 0)
                    ch.v(g, e1[a][0], H, e1[a][1], u, 4)
        chunks.append(ch)

    def chunk_for(x, y):
        best, bd = 0, 1e18
        for k, ch in enumerate(chunks):
            d = (ch.ox - x) ** 2 + (ch.oz - y) ** 2
            if d < bd:
                best, bd = k, d
        return chunks[best]

    def tangent(i):
        a, bq = c[(i - 2) % N], c[(i + 2) % N]
        L = math.hypot(bq[0] - a[0], bq[1] - a[1]) or 1
        return (bq[0] - a[0]) / L, (bq[1] - a[1]) / L

    def decal(ch, tex, x, y, tx, ty, half_w, half_l, h=1.0, flags=0, s1=32, t1=32):
        g = ch.g(tex, flags)
        nx, ny = -ty, tx
        for (u, v, sv, tv) in ((-1, 1, 0, t1), (1, 1, s1, t1), (1, -1, s1, 0), (-1, -1, 0, 0)):
            px = x + nx * half_w * u + tx * half_l * v
            py = y + ny * half_w * u + ty * half_l * v
            ch.v(g, px, h, py, sv, tv)

    # start line
    tx, ty = tangent(0)
    decal(chunk_for(*c[0]), TID['c_start'], c[0][0], c[0][1], tx, ty, hw, 6, h=0.9, s1=hw * 2 / 8 * 8, t1=16)
    # boost pads
    for i, lat in b['boosts']:
        tx, ty = tangent(i)
        x, y = c[i][0] + nm[i][0] * lat * hw, c[i][1] + nm[i][1] * lat * hw
        decal(chunk_for(x, y), TID['c_boost'], x, y, tx, ty, 10, 16, h=0.9, s1=32, t1=64)
    # potholes (also kept in the C collision data)
    for (x, y) in b['pots']:
        k = min(range(N), key=lambda i: (c[i][0] - x) ** 2 + (c[i][1] - y) ** 2)
        tx, ty = tangent(k)
        decal(chunk_for(x, y), TID['c_pothole'], x, y, tx, ty, 9, 8, h=1.0, flags=F_ALPHA)

    # ---------------------------------------------------------------- ground tiles + patches + sea + hills
    ground = []
    TS = 256
    for gz in range(-1024, 2048, TS):
        for gx_ in range(-1024, 2048, TS):
            near = -256 <= gx_ < 1280 and -256 <= gz < 1280
            ch = Chunk(gx_ + TS / 2, gz + TS / 2)
            g = ch.g(tt(th, 'ground'))
            sub = 2 if near else 1
            st = TS / sub
            for j in range(sub):
                for i in range(sub):
                    x0, z0 = gx_ + i * st, gz + j * st
                    pts = ((x0, z0), (x0 + st, z0), (x0 + st, z0 + st), (x0, z0 + st))
                    for (px, pz) in pts:
                        k = 0.86 + 0.14 * math.sin(px * 0.013 + 1.7) * math.cos(pz * 0.011 + 0.4)
                        ch.v(g, px, 0, pz, (px - gx_) * 2, (pz - gz) * 2, shade((255, 255, 255), k))
            ground.append(ch)
    def scen_chunk(x, y):
        best = min(chunks, key=lambda g: (g.ox - x) ** 2 + (g.oz - y) ** 2)
        if (best.ox - x) ** 2 + (best.oz - y) ** 2 < 170 ** 2:
            return best
        return min(ground, key=lambda g: (g.ox - x) ** 2 + (g.oz - y) ** 2)

    # ---------------------------------------------------------------- scenery
    for (sid, x, y) in b['scen']:
        ch = scen_chunk(x, y)
        if sid in (T.SC['building'], T.SC['building2'], T.SC['spaza'], T.SC['house']):
            kind = sid
            if kind == T.SC['building']:
                w, d, h = 24, 24, rnd.choice((40, 52, 64, 78))
                fac = TID[rnd.choice(('c_office0', 'c_office1'))]
                vrep = 128 / 48.0
            elif kind == T.SC['building2']:
                w, d, h, fac, vrep = 26, 20, 20, TID['c_shop'], 64 / 20.0
            elif kind == T.SC['spaza']:
                w, d, h, fac, vrep = 20, 14, 12, TID['c_spaza'], 64 / 12.0
            else:
                w, d, h, fac, vrep = 22, 16, 11, TID[rnd.choice(('c_house0', 'c_house1', 'c_house2'))], 32 / 11.0
            # face the road: rotate the box so its front points at the nearest centre line point
            k = min(range(0, N, 4), key=lambda i: (c[i][0] - x) ** 2 + (c[i][1] - y) ** 2)
            ang = math.atan2(c[k][1] - y, c[k][0] - x)
            ca, sa = math.cos(ang), math.sin(ang)

            def P(px, py):
                return (x + px * ca - py * sa, y + px * sa + py * ca)
            corners = [P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2), P(-w / 2, -d / 2)]
            g = ch.g(fac)
            for e in range(4):
                p0, p1 = corners[e], corners[(e + 1) % 4]
                L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                lit = 0.72 + 0.28 * abs(math.cos(ang + e * math.pi / 2 + 0.6))
                col = shade((255, 255, 255), lit)
                umax = 64 * L / max(w, d)
                ch.v(g, p0[0], 0, p0[1], 0, h * vrep, col)
                ch.v(g, p1[0], 0, p1[1], umax, h * vrep, col)
                ch.v(g, p1[0], h, p1[1], umax, 0, col)
                ch.v(g, p0[0], h, p0[1], 0, 0, col)
            g = ch.g(TID['c_roof'])
            if kind == T.SC['house']:
                # pitched roof
                rh = 7
                m0, m1 = P(0, -d / 2 - 1), P(0, d / 2 + 1)
                e0, e1, e2, e3 = P(w / 2 + 1, -d / 2 - 1), P(w / 2 + 1, d / 2 + 1), P(-w / 2 - 1, d / 2 + 1), P(-w / 2 - 1, -d / 2 - 1)
                for (a, bq, mm0, mm1, k2) in ((e0, e1, m1, m0, 1.0), (e2, e3, m0, m1, 0.8)):
                    ch.v(g, a[0], h, a[1], 0, 32, shade((255, 255, 255), k2))
                    ch.v(g, bq[0], h, bq[1], 32, 32, shade((255, 255, 255), k2))
                    ch.v(g, mm0[0], h + rh, mm0[1], 32, 0, shade((255, 255, 255), k2))
                    ch.v(g, mm1[0], h + rh, mm1[1], 0, 0, shade((255, 255, 255), k2))
                gt = ch.g(fac, 0, TRIS)
                for (a, bq, mm) in ((corners[0], corners[3], m0), (corners[1], corners[2], m1)):
                    ch.v(gt, a[0], h, a[1], 0, 0)
                    ch.v(gt, bq[0], h, bq[1], 64, 0)
                    ch.v(gt, mm[0], h + rh, mm[1], 32, 0)
            else:
                for (cx, cy), (s, tv) in zip(corners, ((0, 0), (32, 0), (32, 32), (0, 32))):
                    ch.v(g, cx, h, cy, s, tv, (210, 210, 210))
        elif sid == T.SC['hut']:
            r, h, rh = 7, 8, 9
            n = 8
            g = ch.g(TID['c_mud'])
            for e in range(n):
                a0, a1 = 2 * math.pi * e / n, 2 * math.pi * (e + 1) / n
                p0 = (x + math.cos(a0) * r, y + math.sin(a0) * r)
                p1 = (x + math.cos(a1) * r, y + math.sin(a1) * r)
                col = shade((255, 255, 255), 0.75 + 0.25 * math.cos(a0 - 2.4))
                ch.v(g, p0[0], 0, p0[1], e * 8, 32, col)
                ch.v(g, p1[0], 0, p1[1], e * 8 + 8, 32, col)
                ch.v(g, p1[0], h, p1[1], e * 8 + 8, 0, col)
                ch.v(g, p0[0], h, p0[1], e * 8, 0, col)
            gt = ch.g(TID['c_thatch'], 0, TRIS)
            for e in range(n):
                a0, a1 = 2 * math.pi * e / n, 2 * math.pi * (e + 1) / n
                col = shade((255, 255, 255), 0.75 + 0.25 * math.cos(a0 - 2.4))
                ch.v(gt, x + math.cos(a0) * (r + 3), h - 1, y + math.sin(a0) * (r + 3), e * 8, 32, col)
                ch.v(gt, x + math.cos(a1) * (r + 3), h - 1, y + math.sin(a1) * (r + 3), e * 8 + 8, 32, col)
                ch.v(gt, x, h + rh, y, e * 8 + 4, 0, col)
        else:
            # crossed-quad billboard
            w, h = SIZES[sid]
            tex = TID[f'sc{sid}']
            g = ch.g(tex, F_ALPHA)
            tsz = (128 if w / 0.3 > 64 * 1.0 else 64)
            a0 = rnd.uniform(0, math.pi)
            for a in (a0, a0 + math.pi / 2):
                dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
                tw = 128 if w / 0.3 * 1.0 > 0 else 64
                _ = tsz, tw
                ch.v(g, x - dx, 0, y - dy, 0, 127.9)
                ch.v(g, x + dx, 0, y + dy, 127.9, 127.9)
                ch.v(g, x + dx, h, y + dy, 127.9, 0)
                ch.v(g, x - dx, h, y - dy, 0, 0)

    # ground patches (petals, scrub, sand...)
    for _ in range(70):
        for _try in range(30):
            x, y = rnd.uniform(-100, 1124), rnd.uniform(-100, 1124)
            d = min(math.hypot(x - p[0], y - p[1]) for p in c[::3])
            if d > hw + kerb + 20 + 30 and not (t.get('sea') and x > 840):
                break
        else:
            continue
        ch = min(ground, key=lambda g: (g.ox - x) ** 2 + (g.oz - y) ** 2)
        a = rnd.uniform(0, math.pi)
        s = rnd.uniform(28, 60)
        g = ch.g(tt(th, 'patch'), F_ALPHA)
        for (u, v, sv, tv) in ((-1, -1, 0, 0), (1, -1, 63.9, 0), (1, 1, 63.9, 63.9), (-1, 1, 0, 63.9)):
            px = x + (math.cos(a) * u - math.sin(a) * v) * s / 2
            pz = y + (math.sin(a) * u + math.cos(a) * v) * s / 2
            ch.v(g, px, 0.3, pz, sv, tv)
    # the sea (Durban): water tiles east of the shore
    if t.get('sea'):
        for gz in range(-1024, 2048, TS):
            for gx_ in (872,) + tuple(range(1024, 2048, TS)):
                w = (1024 - 872) if gx_ == 872 else TS
                ch = Chunk(gx_ + w / 2, gz + TS / 2)
                g = ch.g(tt(th, 'water'))
                for (px, pz) in ((gx_, gz), (gx_ + w, gz), (gx_ + w, gz + TS), (gx_, gz + TS)):
                    ch.v(g, px, 0.5, pz, (px - 872) * 1.0, (pz - gz) * 1.0)
                ground.append(ch)
    # hills ring around the track
    xs = [p[0] for p in c]
    ys = [p[1] for p in c]
    margin = hw + kerb + 120
    x0, x1, y0, y1 = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
    ring = []
    per = 2 * ((x1 - x0) + (y1 - y0))
    nseg = int(per / 40)
    for k in range(nseg):
        s = k / nseg * per
        if s < x1 - x0:
            px, py, ox, oy = x0 + s, y0, 0, -1
        elif s < (x1 - x0) + (y1 - y0):
            px, py, ox, oy = x1, y0 + s - (x1 - x0), 1, 0
        elif s < 2 * (x1 - x0) + (y1 - y0):
            px, py, ox, oy = x1 - (s - (x1 - x0) - (y1 - y0)), y1, 0, 1
        else:
            px, py, ox, oy = x0, y1 - (s - 2 * (x1 - x0) - (y1 - y0)), -1, 0
        ring.append((px, py, ox, oy))
    prof = {0: (40, 80), 1: (30, 60), 2: (40, 70), 3: (24, 44), 4: (70, 140), 5: (30, 60), 6: (20, 90), 7: (110, 230)}[th]
    hills = []
    rh = random.Random(77 + ti)
    phase = [rh.uniform(0, 6.28) for _ in range(4)]
    heights = []
    for k, (px, py, ox, oy) in enumerate(ring):
        u = k / len(ring) * 2 * math.pi
        n = (0.5 + 0.25 * math.sin(3 * u + phase[0]) + 0.15 * math.sin(7 * u + phase[1]) + 0.1 * math.sin(17 * u + phase[2]))
        hgt = prof[0] + (prof[1] - prof[0]) * n
        if th == 6 and math.sin(5 * u + phase[3]) > 0.55:   # Karoo koppies: flat-topped mesas
            hgt = prof[1]
        if t.get('sea') and px > 820:
            hgt = 0
        heights.append(hgt)
    HSEG = 5
    for k0 in range(0, len(ring), HSEG):
        segs = list(range(k0, min(len(ring), k0 + HSEG)))
        mid = ring[segs[len(segs) // 2]]
        ch = Chunk(mid[0] + mid[2] * 110, mid[1] + mid[3] * 110)
        g = ch.g(tt(th, 'hill'))
        for k in segs:
            k2 = (k + 1) % len(ring)
            if heights[k] <= 0 and heights[k2] <= 0:
                continue
            for (k_, kk) in ((k, k2),):
                pa, pb = ring[k_], ring[kk]
                ha, hb = heights[k_], heights[kk]
                # inner slope: foot (on the ground) -> ridge (pushed outwards)
                fa = (pa[0], pa[1])
                fb = (pb[0], pb[1])
                ra = (pa[0] + pa[2] * ha * 0.9, pa[1] + pa[3] * ha * 0.9)
                rb = (pb[0] + pb[2] * hb * 0.9, pb[1] + pb[3] * hb * 0.9)
                ua, ub = k_ * 40 % 256, k_ * 40 % 256 + 40
                ch.v(g, fa[0], 0, fa[1], ua * 2 % 512, 128, (190, 190, 190))
                ch.v(g, fb[0], 0, fb[1], ua * 2 % 512 + 80, 128, (190, 190, 190))
                ch.v(g, rb[0], hb, rb[1], ua * 2 % 512 + 80, 0, (255, 255, 255))
                ch.v(g, ra[0], ha, ra[1], ua * 2 % 512, 0, (255, 255, 255))
                oa = (ra[0] + pa[2] * 90, ra[1] + pa[3] * 90)
                ob = (rb[0] + pb[2] * 90, rb[1] + pb[3] * 90)
                ch.v(g, ra[0], ha, ra[1], 0, 0, (230, 230, 230))
                ch.v(g, rb[0], hb, rb[1], 80, 0, (230, 230, 230))
                ch.v(g, ob[0], 0, ob[1], 80, 128, (150, 150, 150))
                ch.v(g, oa[0], 0, oa[1], 0, 128, (150, 150, 150))
        hills.append(ch)
    return chunks + ground + hills, b


def write_track(ti):
    chunks, b = build_track(ti)
    for ch in chunks:
        ch.finalize()
    lists = []
    table = []
    for ch in chunks:
        first = len(lists)
        for (tex, flags, prim), g in ch.lists.items():
            if g.polys == 0:
                continue
            lists.append((tex, flags, g.pack(), g.polys))
        table.append((ch, first, len(lists) - first))
    hdr = bytearray(b'LKT3' + struct.pack('<HH', len(table), len(lists)))
    ctab = bytearray()
    for ch, first, n in table:
        ctab += struct.pack('<iiiHH', int(ch.ox * U * 4096), int(ch.oz * U * 4096), int((ch.rad * U + 0.1) * 4096),
                            first, n)
    off = len(hdr) + len(ctab) + 8 * len(lists)
    ltab = bytearray()
    data = bytearray()
    for tex, flags, blob, polys in lists:
        ltab += struct.pack('<HHI', tex, flags, off + len(data))
        data += blob
    out = hdr + ctab + ltab + data
    while len(out) % 4:
        out += b'\0'
    from lz10 import compress
    comp = compress(bytes(out))
    with open(os.path.join(DATA, f'trk{ti}.bin'), 'wb') as f:
        f.write(comp)
    return len(table), len(lists), sum(p for *_, p in lists), (len(out), len(comp))


def write_textab():
    L = ['// generated by art/trackmesh.py - global 3D texture table', '#include "kart.h"']
    for n in TEXNAMES:
        L.append(f'#include "{n}_bin.h"')
    L.append('const u8 *const TEX3D[TEX3D_COUNT] = {')
    for n in TEXNAMES:
        L.append(f'    {n}_bin,')
    L.append('};')
    with open(os.path.join(GAME, 'source_en', 'textab.c'), 'w', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    H = ['// generated by art/trackmesh.py', '#ifndef TEXIDS_H', '#define TEXIDS_H', f'#define TEX3D_COUNT {len(TEXNAMES)}']
    for n in TEXNAMES:
        H.append(f'#define TX_{n.upper()} {TID[n]}')
    H.append('#define TX_THEME(t, k) ((t) * 8 + (k))   // k: 0 road 1 kerb 2 verge 3 wall 4 ground 5 patch 6 hill 7 water')
    H.append('#endif')
    with open(os.path.join(GAME, 'source_en', 'texids.h'), 'w', newline='\n') as f:
        f.write('\n'.join(H) + '\n')


if __name__ == '__main__':
    write_textab()
    tot = 0
    for ti in range(8):
        n, nl, polys, size = write_track(ti)
        tot += size[1]
        print(f'track {ti}: chunks {n} lists {nl} polys {polys} bytes {size}')
    print('total', tot)
