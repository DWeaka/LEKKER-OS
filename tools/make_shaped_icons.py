"""Shaped menu icons (no background, transparent around the object) for the Lekker games.
Writes games/<game>/icon.bmp (32x32, 16 colours, index 0 transparent) + updates/shaped_icons.png preview.
Braai Master keeps its boerewors coil (already the shape of the item)."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lkassets as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 256  # draw big, shrink to 32
INK = (16, 20, 18, 255)
GOLD, GOLD_D = (255, 196, 40, 255), (200, 130, 10, 255)
GREEN, GREEN_D = (0, 135, 80, 255), (0, 80, 48, 255)


def finish(big, pad=0.06):
    """trim, fit into 32x32 keeping aspect, centred."""
    bb = big.getbbox()
    big = big.crop(bb)
    side = 32 * (1 - pad * 2)
    k = side / max(big.size)
    w, h = max(1, round(big.width * k)), max(1, round(big.height * k))
    small = big.resize((w, h), Image.LANCZOS)
    out = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    out.alpha_composite(small, ((32 - w) // 2, (32 - h) // 2))
    return out


def outline(img, r=10, col=INK):
    a = img.split()[3].filter(ImageFilter.MaxFilter(r * 2 + 1))
    base = Image.new('RGBA', img.size, col)
    base.putalpha(a)
    base.alpha_composite(img)
    return base


def taxi():
    im = Image.open(os.path.join(ROOT, 'games/taxirush/art/out/taxiside.png')).convert('RGBA')
    im = im.crop((0, 0, im.width, im.height // 2))
    im = im.crop(im.getbbox())
    big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
    return finish(outline(big, 3), pad=0.0)


def rugby_ball():
    big = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ball = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ball)
    d.ellipse([20, 70, 236, 186], fill=GREEN)
    d.ellipse([40, 82, 200, 140], fill=(40, 175, 110, 255))          # shine
    d.rectangle([118, 60, 138, 196], fill=GOLD)                        # gold band
    d.line([(70, 128), (186, 128)], fill=(255, 255, 255, 255), width=8)  # seam
    for x in range(86, 176, 18):
        d.line([(x, 116), (x, 140)], fill=(255, 255, 255, 255), width=6)  # laces
    m = Image.new('L', (S, S), 0)
    ImageDraw.Draw(m).ellipse([20, 70, 236, 186], fill=255)
    ball.putalpha(Image.composite(ball.split()[3], m, m))
    ball = ball.rotate(32, resample=Image.BICUBIC)
    big.alpha_composite(outline(ball, 8))
    return finish(big)


def camera():
    big = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([70, 52, 140, 90], 10, fill=(40, 44, 48, 255))   # viewfinder hump
    d.rounded_rectangle([18, 74, 238, 214], 26, fill=(46, 50, 56, 255))  # body
    d.rounded_rectangle([18, 74, 238, 104], 20, fill=(70, 76, 84, 255))  # top highlight
    d.rectangle([18, 120, 238, 168], fill=GREEN)                          # green & gold grip band
    d.rectangle([18, 166, 238, 174], fill=GOLD)
    d.ellipse([186, 84, 214, 104], fill=(230, 60, 50, 255))               # shutter
    d.ellipse([78, 92, 182, 196], fill=GOLD)                              # lens ring
    d.ellipse([90, 104, 170, 184], fill=(20, 24, 30, 255))
    d.ellipse([104, 118, 156, 170], fill=(40, 70, 120, 255))
    d.ellipse([114, 126, 132, 144], fill=(220, 235, 255, 255))            # glint
    return finish(outline(big, 8))


def bolt():
    big = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    pts = [(150, 10), (52, 140), (118, 140), (92, 246), (204, 98), (134, 98), (176, 10)]
    d.polygon(pts, fill=GOLD)
    d.polygon([(150, 22), (74, 130), (112, 130), (148, 40)], fill=(255, 236, 140, 255))  # highlight
    d.polygon([(120, 150), (106, 222), (188, 110), (170, 110)], fill=GOLD_D)          # shade
    return finish(outline(big, 9))


def wors():
    """a boerewors coil on its own (spiral), with grill marks"""
    big = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    pts = []
    for i in range(0, 1000):
        t = i / 1000 * 2.0 * 2 * math.pi
        r = 14 + 100 * (i / 1000)
        pts.append((128 + r * math.cos(t), 128 + r * math.sin(t)))
    d = ImageDraw.Draw(big)
    W = 32
    for p in pts[::4]:
        d.ellipse([p[0] - W / 2 - 5, p[1] - W / 2 - 5, p[0] + W / 2 + 5, p[1] + W / 2 + 5], fill=INK)
    for p in pts[::4]:
        d.ellipse([p[0] - W / 2, p[1] - W / 2, p[0] + W / 2, p[1] + W / 2], fill=(150, 70, 40, 255))
    for p in pts[::4]:
        d.ellipse([p[0] - W / 4 - 4, p[1] - W / 4 - 4, p[0] + W / 4 - 4, p[1] + W / 4 - 4], fill=(196, 104, 60, 255))
    for k, p in enumerate(pts[40::70]):   # grill marks
        d.line([(p[0] - 12, p[1] - 12), (p[0] + 12, p[1] + 12)], fill=(70, 30, 16, 255), width=7)
    return finish(big)


ICONS = {'taxirush': taxi, 'springbokkick': rugby_ball, 'krugersnap': camera, 'loadshedding': bolt, 'braaimaster': wors}
prev = Image.new('RGBA', (5 * 44, 44), (12, 40, 26, 255))
for i, (g, fn) in enumerate(ICONS.items()):
    ic = fn()
    path = os.path.join(ROOT, 'games', g, 'icon.bmp')
    if not os.path.exists(path + '.round_backup'):
        os.replace(path, path + '.round_backup')
    A.save_icon_bmp(ic, path)
    shown = Image.open(path).convert('RGBA')
    px = shown.load()
    for y in range(32):
        for x in range(32):
            if px[x, y][:3] == (255, 0, 255):
                px[x, y] = (0, 0, 0, 0)
    prev.alpha_composite(shown, (i * 44 + 6, 6))
prev.resize((prev.width * 4, prev.height * 4), Image.NEAREST).save(os.path.join(ROOT, 'updates', 'shaped_icons.png'))
print('icons ok')
