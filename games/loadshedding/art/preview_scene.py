"""Compose a mock top-screen frame from the exported layers (for quick visual checks)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa


def L(name):
    return Image.open(os.path.join(PREV, 'art_' + name + '.png')).convert('RGBA')


def tile(dst, img, scroll, y):
    w = img.width
    x = -(scroll % w)
    while x < 256:
        dst.alpha_composite(img, (x, y)) if x >= 0 else dst.alpha_composite(img.crop((-x, 0, w, img.height)), (0, y))
        x += w


def frame(scroll, dark=False, scale=2):
    sfx = '_d' if dark else ''
    out = Image.new('RGBA', (256, 192), (0, 0, 0, 255))
    out.alpha_composite(L('sky' + sfx).crop((0, 0, 256, SKY_H)), (0, 0))
    tile(out, L('hills' + sfx), scroll // 6, HILLS_Y)
    tile(out, L('houses' + sfx), scroll * 45 // 100, HOUSES_Y)
    tile(out, L('street' + sfx), scroll, STREET_Y)
    pole = L('pole' + sfx)
    for k in range(-1, 3):
        x = k * 256 + 128 - (scroll % 256)
        if -40 < x < 256:
            out.alpha_composite(pole.crop((max(0, -x), 0, pole.width, pole.height)), (max(0, x), 162 - pole.height + 2))
    extra = []
    for name, x, y in extra:
        out.alpha_composite(L(name), (x, y))
    return out.resize((256 * scale, 192 * scale), Image.NEAREST)


if __name__ == '__main__':
    import sys as _s
    sc = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    a = frame(sc)
    b = frame(sc, True)
    c = Image.new('RGBA', (a.width, a.height * 2))
    c.paste(a, (0, 0))
    c.paste(b, (0, a.height))
    c.save(os.path.join(PREV, '_scene_mock.png'))
