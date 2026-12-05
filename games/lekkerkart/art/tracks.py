"""Lekker Kart - track designer.

Each track is a closed loop through control points (world = 1024x1024 texels).
This script builds the centre line, checks it (no road overlaps, no too-tight bends), places item boxes,
potholes, boost pads, scenery and crossing hazards, writes source/tracks_data.c and a preview image.
The DS paints the actual floor texture at load time from this data (source/trackgen.c).
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
OUT_C = os.path.join(GAME, 'source_en', 'tracks_data.c')
PREV = os.path.join(GAME, 'preview')
os.makedirs(PREV, exist_ok=True)

STEP = 4          # centre-line sample spacing (texels)
WAYSTEP = 4       # every Nth sample is an AI waypoint (16 texels)

# theme ids (must match kart.h)
TH_PTA, TH_JHB, TH_DBN, TH_SOW, TH_CPT, TH_KNP, TH_KAR, TH_DRK = range(8)

# scenery ids (must match kart.h SC_*)
SC = dict(jacaranda=0, palm=1, acacia=2, building=3, building2=4, lamp=5, windmill=6, rock=7, spaza=8, house=9,
          billboard=10, cone=11, aloe=12, protea=13, pine=14, hut=15, tyre=16, flag=17, bush=18, baobab=19)

# hazards (crossers) ids
HZ_NONE, HZ_TAXI, HZ_ELEPHANT, HZ_SHEEP, HZ_COW = range(5)

TRACKS = [
    dict(key='pretoria', theme=TH_PTA, hw=44, kerb=6, wall=0,
         pts=[(170, 210), (420, 140), (700, 150), (870, 230), (880, 400), (760, 470), (580, 470), (490, 520), (490, 600),
              (580, 650), (820, 680), (880, 820), (760, 910), (420, 910), (190, 860), (130, 640), (150, 400)],
         scen=[('jacaranda', 150), ('bush', 30), ('lamp', 0)], potholes=4, hazard=HZ_NONE, boosts=1),
    dict(key='joburg', theme=TH_JHB, hw=42, kerb=5, wall=14,
         pts=[(150, 160), (460, 140), (540, 220), (540, 380), (620, 440), (840, 430), (910, 500), (900, 850),
              (840, 910), (580, 910), (520, 850), (520, 700), (440, 630), (220, 640), (140, 560), (130, 300)],
         scen=[('building', 70), ('building2', 50), ('lamp', 30), ('billboard', 8), ('cone', 16)], potholes=10,
         hazard=HZ_TAXI, boosts=2),
    dict(key='durban', theme=TH_DBN, hw=44, kerb=6, wall=0,
         pts=[(780, 110), (800, 480), (790, 860), (690, 930), (560, 880), (520, 720), (390, 650), (220, 700),
              (130, 580), (180, 430), (360, 390), (480, 300), (520, 160), (640, 90)],
         scen=[('palm', 110), ('bush', 20), ('lamp', 16), ('flag', 6)], potholes=5, hazard=HZ_NONE, boosts=2,
         sea=True),
    dict(key='soweto', theme=TH_SOW, hw=42, kerb=5, wall=0,
         pts=[(200, 140), (430, 180), (565, 265), (700, 180), (880, 220), (900, 420), (740, 520), (880, 660),
              (860, 880), (610, 900), (480, 740), (340, 890), (150, 850), (130, 620), (240, 490), (130, 330)],
         scen=[('house', 90), ('spaza', 20), ('lamp', 40), ('tyre', 14)], potholes=12, hazard=HZ_COW, boosts=2,
         night=True),
    dict(key='capetown', theme=TH_CPT, hw=42, kerb=6, wall=12,
         pts=[(140, 170), (420, 120), (620, 230), (860, 140), (930, 390), (700, 470), (860, 650), (900, 880),
              (650, 930), (520, 730), (370, 900), (130, 870), (210, 640), (100, 430)],
         scen=[('protea', 60), ('pine', 60), ('rock', 30), ('aloe', 20)], potholes=6, hazard=HZ_NONE, boosts=2),
    dict(key='kruger', theme=TH_KNP, hw=44, kerb=0, wall=0,
         pts=[(160, 210), (500, 110), (850, 190), (910, 520), (720, 610), (560, 490), (380, 560), (400, 740),
              (640, 760), (870, 760), (900, 890), (700, 945), (400, 950), (150, 870), (100, 560)],
         scen=[('acacia', 90), ('bush', 70), ('baobab', 6), ('rock', 30), ('hut', 6)], potholes=8,
         hazard=HZ_ELEPHANT, boosts=2),
    dict(key='karoo', theme=TH_KAR, hw=42, kerb=0, wall=0,
         pts=[(130, 110), (860, 110), (930, 190), (870, 300), (330, 310), (250, 390), (330, 470), (860, 470),
              (930, 560), (870, 650), (330, 660), (250, 740), (330, 820), (840, 820), (930, 870), (880, 945),
              (130, 945), (70, 540)],
         scen=[('windmill', 10), ('bush', 120), ('aloe', 30), ('rock', 30)], potholes=10, hazard=HZ_SHEEP,
         boosts=3),
    dict(key='drakensberg', theme=TH_DRK, hw=40, kerb=6, wall=10,
         pts=[(120, 870), (110, 600), (250, 520), (400, 590), (420, 760), (560, 800), (700, 700), (660, 520),
              (520, 420), (470, 270), (600, 140), (830, 130), (930, 300), (860, 560), (920, 790), (820, 925),
              (500, 935), (250, 935)],
         scen=[('pine', 60), ('rock', 80), ('aloe', 30), ('hut', 8)], potholes=8, hazard=HZ_SHEEP, boosts=3),
]


# ------------------------------------------------------------------ geometry
def catmull(pts, n=24):
    """Centripetal Catmull-Rom closed loop -> dense polyline."""
    out = []
    N = len(pts)
    for i in range(N):
        p0, p1, p2, p3 = pts[(i - 1) % N], pts[i], pts[(i + 1) % N], pts[(i + 2) % N]

        def tj(ti, a, b):
            return ti + math.hypot(b[0] - a[0], b[1] - a[1]) ** 0.5

        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        for k in range(n):
            t = t1 + (t2 - t1) * k / n

            def L(a, b, ta, tb):
                if tb == ta:
                    return a
                return ((tb - t) / (tb - ta) * a[0] + (t - ta) / (tb - ta) * b[0],
                        (tb - t) / (tb - ta) * a[1] + (t - ta) / (tb - ta) * b[1])

            A1, A2, A3 = L(p0, p1, t0, t1), L(p1, p2, t1, t2), L(p2, p3, t2, t3)
            B1, B2 = L(A1, A2, t0, t2), L(A2, A3, t1, t3)
            out.append(L(B1, B2, t1, t2))
    return out


def resample(poly, step):
    seg = []
    total = 0
    N = len(poly)
    for i in range(N):
        a, b = poly[i], poly[(i + 1) % N]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        seg.append(d)
        total += d
    n = int(round(total / step))
    step = total / n
    out = []
    i, acc = 0, 0.0
    for k in range(n):
        s = k * step
        while acc + seg[i] < s:
            acc += seg[i]
            i += 1
        t = (s - acc) / seg[i] if seg[i] else 0
        a, b = poly[i], poly[(i + 1) % N]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out, total


def normals(c):
    N = len(c)
    out = []
    for i in range(N):
        a, b = c[(i - 1) % N], c[(i + 1) % N]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        out.append((-dy / L, dx / L))   # points to the left-hand side of travel (screen coords y down: right)
    return out


def curvature_radius(c, i, k=3):
    N = len(c)
    a, b, d = c[(i - k) % N], c[i], c[(i + k) % N]
    ab = math.hypot(b[0] - a[0], b[1] - a[1])
    bd = math.hypot(d[0] - b[0], d[1] - b[1])
    ad = math.hypot(d[0] - a[0], d[1] - a[1])
    cross = abs((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]))
    if cross < 1e-6:
        return 1e9
    return ab * bd * ad / (2 * cross)


def check(t, c):
    N = len(c)
    hw = t['hw'] + t['kerb'] + t['wall']
    probs = []
    rmin = min(curvature_radius(c, i) for i in range(N))
    if rmin < t['hw'] * 0.45:
        probs.append(f"tight bend r={rmin:.0f}")
    clear = 2 * hw + 12
    worst = 1e9
    gap = int(3 * hw / STEP) + 20
    for i in range(0, N, 2):
        for j in range(i + gap, N, 2):
            if (i - j) % N < gap or (j - i) % N < gap:
                continue
            d = math.hypot(c[i][0] - c[j][0], c[i][1] - c[j][1])
            worst = min(worst, d)
    if worst < clear:
        probs.append(f"road too close to itself: {worst:.0f} < {clear}")
    for x, y in c:
        if x - hw < 24 or y - hw < 24 or x + hw > 1000 or y + hw > 1000:
            probs.append("near map edge")
            break
    return probs, rmin, worst


def dist_to_track(c, x, y):
    return min(math.hypot(x - a, y - b) for a, b in c[::2])


# ------------------------------------------------------------------ placement
def build(t, idx):
    rnd = random.Random(1000 + idx)
    poly = catmull(t['pts'])
    # fit inside the map (keep a margin for kerbs, walls and scenery)
    m = t['hw'] + t['kerb'] + t['wall'] + 30
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    k = min(1.0, (1024 - 2 * m) / (max(xs) - min(xs)), (1024 - 2 * m) / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    poly = [(512 + (x - cx) * k, 512 + (y - cy) * k) for x, y in poly]
    c, length = resample(poly, STEP)
    nm = normals(c)
    N = len(c)
    probs, rmin, worst = check(t, c)
    hw = t['hw']
    # item box rows: 3 per lap, 4 boxes across
    items = []
    for f in (0.2, 0.52, 0.8):
        i = int(N * f)
        for k in range(4):
            lat = (-0.6 + 0.4 * k) * hw
            items.append((c[i][0] + nm[i][0] * lat, c[i][1] + nm[i][1] * lat))
    # potholes: random spots, avoid start straight and item rows
    pots = []
    tries = 0
    while len(pots) < t['potholes'] and tries < 500:
        tries += 1
        i = rnd.randrange(N)
        if i < N * 0.06 or i > N * 0.88:
            continue
        if any(abs(i - int(N * f)) < 12 for f in (0.2, 0.52, 0.8)):
            continue
        lat = rnd.uniform(-0.65, 0.65) * hw
        x, y = c[i][0] + nm[i][0] * lat, c[i][1] + nm[i][1] * lat
        if any(math.hypot(x - a, y - b) < 60 for a, b in pots):
            continue
        pots.append((x, y))
    # boost pads on the straightest stretches (lowest curvature), away from start
    cand = sorted(range(int(N * 0.1), int(N * 0.95)), key=lambda i: -curvature_radius(c, i, 12))
    boosts = []
    for i in cand:
        if len(boosts) >= t['boosts']:
            break
        if any(min(abs(i - j), N - abs(i - j)) < N // 6 for j, _ in boosts):
            continue
        if any(abs(i - int(N * f)) < 20 for f in (0.2, 0.52, 0.8)):
            continue
        boosts.append((i, rnd.choice((-0.45, 0.45))))
    # scenery
    edge = hw + t['kerb'] + t['wall']
    scen = []
    for name, count in t['scen']:
        sid = SC[name]
        placed = 0
        tries = 0
        while placed < count and tries < count * 40:
            tries += 1
            if name in ('lamp', 'cone', 'flag', 'tyre', 'billboard'):
                # along the roadside
                i = rnd.randrange(N)
                side = rnd.choice((-1, 1))
                off = edge + (6 if name in ('cone', 'tyre') else 12) + (20 if name == 'billboard' else 0)
                x, y = c[i][0] + nm[i][0] * off * side, c[i][1] + nm[i][1] * off * side
            elif name in ('building', 'building2', 'house', 'spaza') and t['wall']:
                i = rnd.randrange(N)
                side = rnd.choice((-1, 1))
                off = edge + rnd.uniform(26, 60)
                x, y = c[i][0] + nm[i][0] * off * side, c[i][1] + nm[i][1] * off * side
            elif name in ('jacaranda', 'palm', 'house') and rnd.random() < 0.7:
                i = rnd.randrange(N)
                side = rnd.choice((-1, 1))
                off = edge + rnd.uniform(18, 40)
                x, y = c[i][0] + nm[i][0] * off * side, c[i][1] + nm[i][1] * off * side
            else:
                x, y = rnd.uniform(30, 994), rnd.uniform(30, 994)
            if not (16 < x < 1008 and 16 < y < 1008):
                continue
            d = dist_to_track(c, x, y)
            need = edge + (4 if name in ('cone', 'tyre', 'lamp', 'flag') else 14)
            if name in ('building', 'building2', 'house', 'spaza', 'windmill', 'baobab'):
                need = edge + 24
            if d < need:
                continue
            if t.get('sea') and x > 880:
                continue
            if any(math.hypot(x - a, y - b) < (10 if name in ('cone', 'tyre') else 16) for _, a, b in scen):
                continue
            scen.append((sid, x, y))
            placed += 1
    # crossing hazard spots (on straights): two crossings per lap
    haz = []
    if t['hazard']:
        for f in (0.37, 0.68):
            i = int(N * f)
            haz.append(i)
    # racing line: lateral offset towards the inside of bends, started early (smoothed curvature)
    kap = []
    for i in range(N):
        a0, a1, a2 = c[(i - 2) % N], c[i], c[(i + 2) % N]
        t0 = (a1[0] - a0[0], a1[1] - a0[1])
        t1 = (a2[0] - a1[0], a2[1] - a1[1])
        l0 = math.hypot(*t0) or 1
        l1 = math.hypot(*t1) or 1
        kap.append((t0[0] * t1[1] - t0[1] * t1[0]) / (l0 * l1))
    W = 22
    sm = [sum(kap[(i + k) % N] for k in range(-W, W + 1)) / (2 * W + 1) for i in range(N)]
    line = [max(-62, min(62, int(round(v * 900)))) for v in sm]
    return dict(c=c, nm=nm, N=N, length=length, items=items, pots=pots, boosts=boosts, scen=scen, haz=haz,
                probs=probs, rmin=rmin, worst=worst, line=line)


# ------------------------------------------------------------------ output
def preview(builds):
    W = 256
    sheet = Image.new('RGB', (W * 4 + 50, W * 2 + 30), (30, 30, 30))
    cols = {TH_PTA: (90, 150, 70), TH_JHB: (120, 115, 105), TH_DBN: (220, 200, 140), TH_SOW: (70, 70, 80),
            TH_CPT: (100, 140, 80), TH_KNP: (190, 160, 90), TH_KAR: (200, 160, 110), TH_DRK: (80, 130, 70)}
    for k, (t, b) in enumerate(zip(TRACKS, builds)):
        im = Image.new('RGB', (1024, 1024), cols[t['theme']])
        d = ImageDraw.Draw(im)
        if t.get('sea'):
            d.rectangle([900, 0, 1024, 1024], fill=(40, 110, 190))
        c, nm = b['c'], b['nm']
        hw = t['hw']
        for i in range(b['N']):
            r = hw + t['kerb'] + t['wall']
            x, y = c[i]
            if t['wall']:
                d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 60, 60))
        for i in range(b['N']):
            x, y = c[i]
            r = hw + t['kerb']
            if t['kerb']:
                d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 240, 240))
        for i in range(b['N']):
            x, y = c[i]
            d.ellipse([x - hw, y - hw, x + hw, y + hw], fill=(70, 70, 75) if t['theme'] not in (TH_KNP, TH_KAR) else (170, 120, 80))
        x0, y0 = c[0]
        d.line([x0 - nm[0][0] * hw, y0 - nm[0][1] * hw, x0 + nm[0][0] * hw, y0 + nm[0][1] * hw], fill=(255, 255, 255), width=8)
        x1, y1 = c[10]
        d.line([x0, y0, x1, y1], fill=(255, 200, 0), width=6)
        for x, y in b['items']:
            d.rectangle([x - 5, y - 5, x + 5, y + 5], fill=(255, 190, 0))
        for x, y in b['pots']:
            d.ellipse([x - 8, y - 6, x + 8, y + 6], fill=(20, 20, 20))
        for i, lat in b['boosts']:
            x, y = c[i][0] + nm[i][0] * lat * hw, c[i][1] + nm[i][1] * lat * hw
            d.rectangle([x - 8, y - 8, x + 8, y + 8], fill=(0, 220, 255))
        for sid, x, y in b['scen']:
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 90, 30) if sid not in (3, 4, 8, 9) else (160, 90, 60))
        for i in b['haz']:
            x, y = c[i]
            d.ellipse([x - 10, y - 10, x + 10, y + 10], outline=(255, 0, 255), width=4)
        im = im.resize((W, W), Image.LANCZOS)
        X, Y = 10 + (k % 4) * (W + 10), 20 + (k // 4) * (W + 10) - 10
        sheet.paste(im, (X, Y))
        sd = ImageDraw.Draw(sheet)
        sd.text((X + 4, Y + 4), f"{k + 1} {t['key']}  {b['length']:.0f}t", fill=(255, 255, 255))
        if b['probs']:
            sd.text((X + 4, Y + 16), '; '.join(b['probs']), fill=(255, 80, 80))
    sheet.save(os.path.join(PREV, 'tracks.png'))


def write_c(builds):
    L = ['// generated by art/tracks.py - do not edit', '#include "kart.h"', '']
    for k, (t, b) in enumerate(zip(TRACKS, builds)):
        n = t['key']
        L.append(f'static const s16 {n}_c[{b["N"]}][2] = {{')
        row = []
        for x, y in b['c']:
            row.append(f'{{{int(round(x * 4))},{int(round(y * 4))}}}')   # quarter-texel units
        for i in range(0, len(row), 12):
            L.append('    ' + ','.join(row[i:i + 12]) + ',')
        L.append('};')
        L.append(f'static const s16 {n}_items[][2] = {{' + ','.join(f'{{{int(x)},{int(y)}}}' for x, y in b['items']) + '};')
        L.append(f'static const s16 {n}_pots[][2] = {{' + (','.join(f'{{{int(x)},{int(y)}}}' for x, y in b['pots']) or '{0,0}') + '};')
        L.append(f'static const s16 {n}_boosts[][2] = {{' + (','.join(f'{{{i},{int(lat * 100)}}}' for i, lat in b['boosts']) or '{0,0}') + '};')
        L.append(f'static const s16 {n}_haz[] = {{' + (','.join(str(i) for i in b['haz']) or '0') + '};')
        L.append(f'static const s8 {n}_line[{b["N"]}] = {{')
        for i in range(0, b['N'], 32):
            L.append('    ' + ','.join(str(v) for v in b['line'][i:i + 32]) + ',')
        L.append('};')
        L.append(f'static const u16 {n}_scen[][3] = {{')
        row = [f'{{{s},{int(x)},{int(y)}}}' for s, x, y in b['scen']]
        for i in range(0, len(row), 10):
            L.append('    ' + ','.join(row[i:i + 10]) + ',')
        L.append('};')
        L.append('')
    L.append('const TrackDef TRACKS[NTRACKS] = {')
    for t, b in zip(TRACKS, builds):
        n = t['key']
        L.append(f'    {{{t["theme"]}, {b["N"]}, {n}_c, {t["hw"]}, {t["kerb"]}, {t["wall"]}, '
                 f'{len(b["items"])}, {n}_items, {len(b["pots"])}, {n}_pots, {len(b["boosts"])}, {n}_boosts, '
                 f'{len(b["haz"])}, {n}_haz, {t["hazard"]}, {len(b["scen"])}, {n}_scen, {1 if t.get("sea") else 0}, '
                 f'{1 if t.get("night") else 0}, {n}_line}},')
    L.append('};')
    os.makedirs(os.path.dirname(OUT_C), exist_ok=True)
    with open(OUT_C, 'w', newline='\n') as f:
        f.write('\n'.join(L) + '\n')


def main():
    builds = [build(t, i) for i, t in enumerate(TRACKS)]
    for t, b in zip(TRACKS, builds):
        print(f"{t['key']:12s} len={b['length']:5.0f} N={b['N']:4d} rmin={b['rmin']:5.0f} clear={b['worst']:5.0f} "
              f"scen={len(b['scen']):3d} pots={len(b['pots'])} {b['probs']}")
    preview(builds)
    if '--c' in sys.argv:
        write_c(builds)


if __name__ == '__main__':
    main()
