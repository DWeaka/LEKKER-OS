"""Contact sheet of all animal frames (for art iteration)."""
import os
import sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animals import SPECIES  # noqa

only = sys.argv[1:] if len(sys.argv) > 1 else None
rows = []
for name, fn in SPECIES:
    if only and name not in only:
        continue
    ims = []
    for f in range(3):
        sp = fn(f)
        im, anc, eye = sp.finish(1.0)
        far, _, _ = fn(f).finish(0.6)
        ims.append((im, anc, far))
    rows.append((name, ims))
Z = 3
cw = 110
H = sum(max(i[0].height for i in r[1]) + 8 for r in rows)
sheet = Image.new('RGBA', (cw * 4, H), (214, 182, 112, 255))
d = ImageDraw.Draw(sheet)
y = 0
for name, ims in rows:
    h = max(i[0].height for i in ims)
    d.text((2, y + 2), name, fill=(0, 0, 0))
    for k, (im, anc, far) in enumerate(ims):
        x = 4 + k * cw
        sheet.alpha_composite(im, (x, y + 10 + h - im.height))
    sheet.alpha_composite(ims[0][2], (4 + 3 * cw, y + 10 + h - ims[0][2].height))
    y += h + 8
sheet = sheet.resize((sheet.width * Z, sheet.height * Z), Image.NEAREST)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'preview', 'animals_sheet.png')
sheet.save(out)
print(out, sheet.size)
