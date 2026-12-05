"""Lekker Kart menu icon: Jan's bakkie cut out (transparent background), plus a big preview / cover image."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
from PIL import Image  # noqa: E402

import lkassets as A  # noqa: E402
from r3d import render  # noqa: E402
import racers  # noqa: E402


def main():
    m, _ = racers.jan()
    big = render(m, 215, pitch_deg=20, size=(128, 128), anchor=(64, 96), unit=1.9)
    # trim and centre into a square so the 32x32 icon uses all the space
    bb = big.getbbox()
    crop = big.crop(bb)
    s = max(crop.size)
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.paste(crop, ((s - crop.width) // 2, (s - crop.height) // 2))
    A.save_icon_bmp(sq, os.path.join(GAME, 'icon.bmp'))
    sq.resize((128, 128), Image.LANCZOS).save(os.path.join(GAME, 'preview', 'icon_big.png'))
    # cover: logo over a kart line-up
    cover = Image.new('RGBA', (256, 192), (0, 70, 42, 255))
    import ui
    logo = ui.logo()
    for k, (name, fn) in enumerate(racers.RACERS[:4]):
        mm, _ = fn()
        im = render(mm, 200 - k * 6, pitch_deg=18, size=(80, 80), anchor=(40, 62), unit=1.1)
        cover.alpha_composite(im, (k * 60 + 4, 100))
    cover.alpha_composite(logo, (6, 6))
    cover.save(os.path.join(GAME, 'cover.png'))
    print('icon + cover written')


if __name__ == '__main__':
    main()
