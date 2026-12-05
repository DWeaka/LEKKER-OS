"""Quick composite mock-up of the top screen from the exported previews (for art iteration only)."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(HERE, 'out')


def L(n):
    return Image.open(os.path.join(O, n + '.png')).convert('RGBA')


def main(st='midday', name='mock_top.png'):
    top = Image.new('RGBA', (256, 192))
    road = L('road')
    for y in range(28, 192, 128):
        top.paste(road, (0, y - 40))
    top.paste(L('inter'), (0, 40))
    top.paste(L('sky_' + st), (0, 0))
    far = L('far_' + st).crop((40, 0, 296, 28))
    top.alpha_composite(far, (0, 0))
    near = L('near_' + st).crop((10, 0, 266, 28))
    top.alpha_composite(near, (0, 0))
    taxi = L('taxi').crop((43, 0, 86, 65))
    top.alpha_composite(taxi, (76 - 20, 128))
    top.alpha_composite(L('car0'), (118, 70))
    top.alpha_composite(L('car5'), (168, 140))
    top.alpha_composite(L('car7'), (166, 20 + 30))
    top.alpha_composite(L('tree0'), (18, 100))
    top.alpha_composite(L('tree2'), (210, 150))
    top.alpha_composite(L('stall'), (215, 100))
    ppl = L('people')
    top.alpha_composite(ppl.crop((16, 0, 32, 26)), (30, 60 + 70))
    top.alpha_composite(ppl.crop((16, 26, 32, 52)), (26, 60 + 70 - 10))
    top.alpha_composite(L('bubbles').crop((0, 0, 26, 28)), (34, 60 + 40))
    top.alpha_composite(L('robot').crop((0, 0, 12, 34)), (38, 88))
    top.alpha_composite(L('hole0'), (130, 150))
    top.alpha_composite(L('works'), (106, 110 - 80))
    top.alpha_composite(L('goat').crop((0, 0, 24, 18)), (150, 120))
    top.alpha_composite(L('cow').crop((0, 0, 36, 26)), (60, 100))
    top = top.resize((512, 384), Image.NEAREST)
    top.save(os.path.join(O, name))


if __name__ == '__main__':
    for st in ('morning', 'midday', 'evening'):
        main(st, 'mock_' + st + '.png')
