"""Dev helper: put emulator screenshots side by side for review."""
import os
import sys
from PIL import Image
d = sys.argv[1]
names = sys.argv[2:]
ims = [Image.open(os.path.join(d, n + '.png')).convert('RGB') for n in names]
W = sum(i.width for i in ims) + 4 * (len(ims) - 1)
H = max(i.height for i in ims)
s = Image.new('RGB', (W, H), (255, 0, 255))
x = 0
for i in ims:
    s.paste(i, (x, 0))
    x += i.width + 4
s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '_sheet.png'))
