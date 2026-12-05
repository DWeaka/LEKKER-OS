import sys
from PIL import Image
out = sys.argv[1]
ims = [Image.open(f) for f in sys.argv[2:]]
s = Image.new('RGB', (sum(i.width for i in ims) + 4 * (len(ims) - 1), max(i.height for i in ims)), (255, 0, 255))
x = 0
for i in ims:
    s.paste(i, (x, 0)); x += i.width + 4
s.save(out)
