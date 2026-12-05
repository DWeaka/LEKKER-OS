"""Lekker Kart UI art: title logo, trophies, track overview maps."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'tools'))
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import lkassets as A  # noqa: E402
from sheet8 import save_sheet, DATA, PREV  # noqa: E402
import tracks as T  # noqa: E402

S = 4


def harden(im):
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 120 else 0)
    return im


def logo():
    W, H = 244, 86
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # chequered banner behind
    d.rounded_rectangle([6 * S, 50 * S, 238 * S, 82 * S], 10 * S, fill=(12, 12, 12, 255))
    for i in range(0, 232, 8):
        for j in range(2):
            if (i // 8 + j) % 2 == 0:
                d.rectangle([(8 + i) * S, (54 + j * 12) * S, (16 + i) * S, (66 + j * 12) * S], fill=(245, 245, 240, 255))
    d.rounded_rectangle([40 * S, 56 * S, 204 * S, 80 * S], 6 * S, fill=(0, 119, 73, 255))
    f2 = A.font('ExtraBold', 17 * S)
    d.text((122 * S, 68 * S), 'K  A  R  T', font=f2, fill=(255, 255, 255, 255), anchor='mm')
    # big LEKKER with outline + shadow
    f = A.font('Black', 44 * S)
    txt = 'LEKKER'
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.text((124 * S, 30 * S), txt, font=f, fill=(0, 0, 0, 200), anchor='mm', stroke_width=7 * S,
            stroke_fill=(0, 0, 0, 200))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2 * S)), (3 * S, 4 * S))
    d.text((122 * S, 28 * S), txt, font=f, fill=(255, 190, 30, 255), anchor='mm', stroke_width=6 * S,
           stroke_fill=(0, 70, 42, 255))
    # gold gradient overlay on the letters
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).text((122 * S, 28 * S), txt, font=f, fill=255, anchor='mm')
    grad = A.vgrad(W * S, H * S, [(0, (255, 236, 140)), (0.35, (255, 196, 40)), (0.6, (240, 150, 20)),
                                  (1, (200, 110, 10))]).convert('RGBA')
    im.paste(grad, (0, 0), mask)
    # speed streaks
    for k, y in enumerate((14, 24, 34)):
        d.line([(0, y * S), ((18 - k * 4) * S, y * S)], fill=(255, 255, 255, 255), width=3 * S)
    out = im.resize((W, H), Image.LANCZOS)
    return harden(out)


def trophy(col, dark):
    W, H = 40, 52
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([10 * S, 44 * S, 30 * S, 52 * S], fill=(60, 40, 30, 255))
    d.rectangle([14 * S, 38 * S, 26 * S, 44 * S], fill=dark + (255,))
    d.rectangle([18 * S, 28 * S, 22 * S, 38 * S], fill=col + (255,))
    d.pieslice([4 * S, -14 * S, 36 * S, 32 * S], 0, 180, fill=col + (255,))
    for s in (-1, 1):
        cx = 20 + s * 17
        d.arc([(cx - 6) * S, 4 * S, (cx + 6) * S, 18 * S], 0, 360, fill=col + (255,), width=3 * S)
    d.rectangle([4 * S, 0, 36 * S, 9 * S], fill=col + (255,))
    d.ellipse([14 * S, 4 * S, 20 * S, 16 * S], fill=(255, 255, 255, 160))
    out = im.resize((W, H), Image.LANCZOS)
    return harden(out)


def trackmaps():
    frames = []
    for i, t in enumerate(T.TRACKS):
        b = T.build(t, i)
        im = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = b['c']
        hw = t['hw'] + 10
        pts = [(x, y) for x, y in c] + [c[0]]
        d.line(pts, fill=(20, 20, 20, 255), width=int(hw * 2 + 40), joint='curve')
        d.line(pts, fill=(255, 196, 40, 255), width=int(hw * 2 + 16), joint='curve')
        d.line(pts, fill=(250, 250, 245, 255), width=int(hw * 2), joint='curve')
        x0, y0 = c[0]
        nx, ny = b['nm'][0]
        d.line([(x0 - nx * hw, y0 - ny * hw), (x0 + nx * hw, y0 + ny * hw)], fill=(0, 140, 80, 255), width=26)
        frames.append(harden(im.resize((88, 88), Image.LANCZOS)))
    return frames


def main():
    lg = logo()
    A.save_img_bin(lg, os.path.join(DATA, 'logo.bin'))
    trophies = [trophy((255, 196, 40), (200, 140, 20)), trophy((210, 214, 222), (150, 150, 160)),
                trophy((214, 140, 80), (160, 96, 50))]
    save_sheet(trophies, 'trophies', anchor_y=0)
    tm = trackmaps()
    save_sheet(tm, 'trackmaps', anchor_y=0)
    pv = Image.new('RGBA', (260 + 88 * 8, 100), (0, 90, 60, 255))
    pv.alpha_composite(lg, (0, 0))
    for k, f in enumerate(tm):
        pv.alpha_composite(f, (250 + k * 88, 0))
    for k, f in enumerate(trophies):
        pv.alpha_composite(f, (k * 44, 48))
    pv.save(os.path.join(PREV, 'ui.png'))


if __name__ == '__main__':
    main()
