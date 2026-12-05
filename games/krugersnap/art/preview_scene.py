"""Compose a mock top-screen frame from the scenery layers for art iteration."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import scenery as sc
from animals import SPECIES
fns = dict(SPECIES)
kind = sys.argv[1] if len(sys.argv) > 1 else 'a'
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'preview')
frame = Image.new('RGBA', (256, 192))
frame.paste(sc.sky(kind).convert('RGBA'), (0, 0))
h = sc.hills()
h = sc.tint(h, (1.0, 0.95, 0.9)) if kind == 'a' else sc.tint(h, (0.85, 0.9, 1.0))
frame.alpha_composite(h.crop((40, 0, 296, h.height)), (0, 66))
t = sc.trees()
frame.alpha_composite(t.crop((100, 0, 356, t.height)), (0, 108 - t.height + 2))
g = sc.ground().convert('RGBA')
frame.alpha_composite(g.crop((0, 0, 256, g.height)), (0, 108))
far, anc, _ = fns['zebra'](0).finish(0.6)
frame.alpha_composite(far, (60, int(128 - anc[1])))
far, anc, _ = fns['impala'](1).finish(0.6)
frame.alpha_composite(far, (150, int(128 - anc[1])))
b, cover = sc.bushes()
frame.alpha_composite(b.crop((0, 0, 256, b.height)), (0, 141 - b.height))
w = sc.waterhole()
frame.alpha_composite(w, (120, 160))
for name, x, f in (('elephant', 30, 0), ('giraffe', 150, 2), ('lion', 210, 2)):
    im, anc, _ = fns[name](f).finish(1.0)
    y = 166 if name == 'giraffe' else 172
    frame.alpha_composite(im, (int(x - anc[0]), int(y - anc[1])))
gr = sc.front_grass()
frame.alpha_composite(gr.crop((0, 0, 256, gr.height)), (0, 192 - gr.height))
frame.save(os.path.join(out, 'mock_scene_%s.png' % kind))
frame.resize((768, 576), Image.NEAREST).save(os.path.join(out, 'mock_scene_%s_3x.png' % kind))
print('ok')
