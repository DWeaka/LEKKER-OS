"""Lekker Kart title screen art (256x192): the racers coming down a jacaranda road, logo on top."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
from PIL import Image, ImageDraw  # noqa: E402

import lkassets as A  # noqa: E402
import pano  # noqa: E402
import racers  # noqa: E402
import ui  # noqa: E402
from r3d import render  # noqa: E402

W, H, S = 256, 192, 3
rnd = random.Random(11)


def main():
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 255))
    sky = A.vgrad(W * S, 110 * S, [(0, (50, 130, 230)), (1, (196, 228, 255))]).convert('RGBA')
    im.paste(sky, (0, 0))
    p = pano.make(0).crop((180, 0, 180 + 256, 60)).resize((W * S, 60 * S), Image.LANCZOS)
    im.alpha_composite(p, (0, 52 * S))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 110 * S, W * S, H * S], fill=(92, 156, 66))
    vx, vy = 128, 108
    d.polygon([((vx - 4) * S, vy * S), ((vx + 4) * S, vy * S), (300 * S, H * S), (-44 * S, H * S)], fill=(82, 84, 92))
    for side in (-1, 1):
        for k in range(16):
            t0, t1 = k / 16, (k + 1) / 16
            y0, y1 = vy + (H - vy) * t0 ** 1.5, vy + (H - vy) * t1 ** 1.5

            def xat(t, off):
                return vx + side * (4 + (168 - 4) * t ** 1.5) + side * off * t ** 1.5
            col = (0, 140, 80) if k % 2 else (255, 190, 36)
            d.polygon([(xat(t0, 0) * S, y0 * S), (xat(t0, 16) * S, y0 * S), (xat(t1, 16) * S, y1 * S),
                       (xat(t1, 0) * S, y1 * S)], fill=col)
    for k in range(7):
        t0, t1 = (k * 2 + 1) / 14, (k * 2 + 1.7) / 14
        y0, y1 = vy + (H - vy) * t0 ** 1.5, vy + (H - vy) * t1 ** 1.5
        w0, w1 = 0.6 + 3 * t0, 0.6 + 3 * t1
        d.polygon([((vx - w0) * S, y0 * S), ((vx + w0) * S, y0 * S), ((vx + w1) * S, y1 * S), ((vx - w1) * S, y1 * S)],
                  fill=(246, 246, 240))
    # jacarandas
    for side in (-1, 1):
        for k in range(6):
            t = 0.1 + k * 0.17
            x = vx + side * (26 + 140 * t ** 1.5)
            y = vy + (H - vy) * t ** 1.5 - 2
            r = 6 + 34 * t
            d.rectangle([(x - r * 0.1) * S, (y - r) * S, (x + r * 0.1) * S, y * S], fill=(90, 64, 50))
            for j in range(12):
                a = rnd.uniform(0, 6.28)
                dx, dy = math.cos(a) * r * 0.6, math.sin(a) * r * 0.35
                rr = r * rnd.uniform(0.32, 0.5)
                c = rnd.choice([(150, 100, 200), (172, 122, 222), (196, 152, 236)])
                d.ellipse([(x + dx - rr) * S, (y - r * 1.25 + dy - rr) * S, (x + dx + rr) * S, (y - r * 1.25 + dy + rr) * S],
                          fill=c)
    # racers
    lineup = [(racers.vusi, 198, 0.7, 92, 140), (racers.thandi, 166, 0.7, 168, 142), (racers.sipho, 190, 0.85, 54, 168),
              (racers.koos, 172, 0.85, 206, 170), (racers.jan, 184, 1.15, 128, 192)]
    for fn, yaw, unit, x, y in lineup:
        m, _ = fn()
        k = render(m, yaw, pitch_deg=14, size=(120, 110), anchor=(60, 86), unit=unit * S / 1.2)
        k = k.resize((int(k.width * 1.2), int(k.height * 1.2)), Image.NEAREST)
        im.alpha_composite(k, (int(x * S - k.width / 2), int(y * S - k.height * 0.86)))
    out = im.resize((W, H), Image.LANCZOS).convert('RGBA')
    lg = ui.logo()
    out.alpha_composite(lg, ((W - lg.width) // 2, 4))
    A.save_img_bin(out, os.path.join(GAME, 'data', 'title.bin'))
    out.save(os.path.join(GAME, 'preview', 'title.png'))
    print('title ok')


if __name__ == '__main__':
    main()
