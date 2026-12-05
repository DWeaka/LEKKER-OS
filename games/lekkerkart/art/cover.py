"""Lekker Kart box art (128x115, TWiLight Menu top screen) in the same style as the other Lekker games:
a scene poster with a gold frame - racers on a jacaranda-lined road, LEKKER / KART title."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import lkassets as A  # noqa: E402
from r3d import render  # noqa: E402
import racers  # noqa: E402

W, H, S = 128, 115, 4
rnd = random.Random(5)


def main():
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    # sky
    sky = A.vgrad(W * S, 60 * S, [(0, (60, 140, 230)), (1, (200, 230, 255))]).convert('RGBA')
    im.paste(sky, (0, 0))
    # distant hills + Union Buildings silhouette
    d.polygon([(0, 52 * S), (30 * S, 42 * S), (64 * S, 46 * S), (100 * S, 40 * S), (128 * S, 48 * S), (128 * S, 62 * S),
               (0, 62 * S)], fill=(120, 160, 110))
    for x in range(70, 106, 3):
        d.rectangle([x * S, 38 * S, (x + 1.5) * S, 44 * S], fill=(214, 186, 140))
    d.rectangle([68 * S, 37 * S, 108 * S, 39 * S], fill=(200, 170, 124))
    for tx in (72, 104):
        d.rectangle([(tx - 2) * S, 31 * S, (tx + 2) * S, 38 * S], fill=(214, 186, 140))
        d.ellipse([(tx - 2) * S, 29 * S, (tx + 2) * S, 33 * S], fill=(190, 150, 90))
    # grass
    d.rectangle([0, 58 * S, W * S, H * S], fill=(96, 160, 70))
    # road in perspective towards a vanishing point
    vx, vy = 64, 56
    d.polygon([(vx - 4) * S, vy * S, (vx + 4) * S, vy * S, 128 * S, 115 * S, 0, 115 * S] if False else
              [((vx - 3) * S, vy * S), ((vx + 3) * S, vy * S), (150 * S, H * S), (-22 * S, H * S)], fill=(84, 86, 94))
    # green & gold kerbs
    for side in (-1, 1):
        for k in range(14):
            t0, t1 = k / 14, (k + 1) / 14
            y0, y1 = vy + (H - vy) * t0 ** 1.6, vy + (H - vy) * t1 ** 1.6
            def xat(t, off):
                return vx + side * (3 + (86 - 3) * t ** 1.6) + side * off * t ** 1.6
            col = (0, 140, 80) if k % 2 else (255, 190, 36)
            d.polygon([(xat(t0, 0) * S, y0 * S), (xat(t0, 8) * S, y0 * S), (xat(t1, 8) * S, y1 * S),
                       (xat(t1, 0) * S, y1 * S)], fill=col)
    # centre dashes
    for k in range(6):
        t0, t1 = (k * 2 + 1) / 12, (k * 2 + 1.6) / 12
        y0, y1 = vy + (H - vy) * t0 ** 1.6, vy + (H - vy) * t1 ** 1.6
        w0, w1 = 0.4 + 2 * t0, 0.4 + 2 * t1
        d.polygon([((vx - w0) * S, y0 * S), ((vx + w0) * S, y0 * S), ((vx + w1) * S, y1 * S), ((vx - w1) * S, y1 * S)],
                  fill=(246, 246, 240))
    # jacaranda trees on both sides
    for side in (-1, 1):
        for k in range(5):
            t = 0.15 + k * 0.2
            x = vx + side * (14 + 70 * t ** 1.5)
            y = vy + (H - vy) * t ** 1.6 - 2
            r = 4 + 16 * t
            d.rectangle([(x - r * 0.12) * S, (y - r * 0.9) * S, (x + r * 0.12) * S, y * S], fill=(90, 64, 50))
            for j in range(9):
                a = rnd.uniform(0, 6.28)
                dx, dy = math.cos(a) * r * 0.55, math.sin(a) * r * 0.35
                rr = r * rnd.uniform(0.35, 0.55)
                c = rnd.choice([(150, 100, 200), (170, 120, 220), (190, 150, 235)])
                d.ellipse([(x + dx - rr) * S, (y - r * 1.15 + dy - rr) * S, (x + dx + rr) * S, (y - r * 1.15 + dy + rr) * S],
                          fill=c)
    # racers (rendered from the game's 3D models)
    karts = [(racers.sipho, 196, 0.75, 44, 84), (racers.thandi, 168, 0.75, 86, 86), (racers.jan, 182, 1.05, 64, 112)]
    for fn, yaw, unit, x, y in karts:
        m, _ = fn()
        k = render(m, yaw, pitch_deg=16, size=(96, 96), anchor=(48, 76), unit=unit * S / 2)
        k = k.resize((k.width * 2, k.height * 2), Image.NEAREST)
        im.alpha_composite(k, (int(x * S - k.width / 2), int(y * S - 76 * 2 * unit * 0 - k.height * 0.8)))
    # title: small "LEKKER" + big "KART"
    f1 = A.font('ExtraBold', 11 * S)
    f2 = A.font('Black', 26 * S)
    d = ImageDraw.Draw(im)
    d.text((64 * S, 9 * S), 'LEKKER', font=f1, fill=(255, 255, 255), anchor='mm', stroke_width=2 * S,
           stroke_fill=(0, 70, 42))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((65 * S, 28 * S), 'KART', font=f2, fill=(0, 0, 0, 170), anchor='mm', stroke_width=5 * S,
                            stroke_fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.5 * S)), (S, 2 * S))
    d.text((64 * S, 27 * S), 'KART', font=f2, fill=(255, 190, 30), anchor='mm', stroke_width=4 * S,
           stroke_fill=(0, 70, 42))
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).text((64 * S, 27 * S), 'KART', font=f2, fill=255, anchor='mm')
    grad = A.vgrad(W * S, H * S, [(0, (255, 240, 150)), (0.18, (255, 196, 40)), (0.32, (230, 130, 10)),
                                  (1, (200, 110, 10))]).convert('RGBA')
    im.paste(grad, (0, 0), mask)
    # chequered strips either side of LEKKER
    for side in (-1, 1):
        for i in range(4):
            for j in range(2):
                if (i + j) % 2 == 0:
                    x0 = 64 + side * (24 + i * 4) - (4 if side < 0 else 0)
                    d.rectangle([x0 * S, (6 + j * 3) * S, (x0 + 3.5) * S, (8.8 + j * 3) * S], fill=(250, 250, 245))
                else:
                    x0 = 64 + side * (24 + i * 4) - (4 if side < 0 else 0)
                    d.rectangle([x0 * S, (6 + j * 3) * S, (x0 + 3.5) * S, (8.8 + j * 3) * S], fill=(20, 20, 20))
    out = im.resize((W, H), Image.LANCZOS).convert('RGB')
    # gold frame like the other covers
    d2 = ImageDraw.Draw(out)
    d2.rectangle([0, 0, W - 1, H - 1], outline=(255, 190, 36))
    out.save(os.path.join(GAME, 'cover.png'))
    out.resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(GAME, 'preview', 'cover_big.png'))
    print('cover.png', out.size)


if __name__ == '__main__':
    main()
