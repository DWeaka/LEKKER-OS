"""LEKKER GAMES logo: a cool springbok in sunglasses, holding a game controller, sitting in a gaming chair.
Draws at 4x and downsamples. Outputs preview/logo/springbok_logo.png (transparent, 512x512)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
import lkassets as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'preview', 'logo')
os.makedirs(OUT, exist_ok=True)

S = 4
W = H = 512
big = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(big)
OL = (22, 16, 10, 255)        # outline
LW = 5 * S


def P(*pts):
    return [(x * S, y * S) for x, y in pts]


def E(x0, y0, x1, y1, fill, ol=OL, w=LW):
    d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=ol, width=w)


def R(x0, y0, x1, y1, r, fill, ol=OL, w=LW):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=ol, width=w)


def poly(pts, fill, ol=OL, w=LW):
    d.polygon(P(*pts), fill=fill, outline=ol)
    if ol and w:
        d.line(P(*pts, pts[0]), fill=ol, width=w, joint='curve')


TAN = (214, 140, 70, 255)
TAN_D = (170, 96, 44, 255)
STRIPE = (92, 46, 22, 255)
WHITE = (252, 248, 240, 255)
HORN = (40, 30, 24, 255)
GREEN = (0, 132, 80, 255)
GREEN_D = (0, 84, 50, 255)
GOLD = (255, 188, 30, 255)
GOLD_D = (205, 140, 10, 255)
BLACK = (26, 26, 30, 255)

# ---------------- gaming chair ----------------
# base + wheels
R(206, 452, 306, 468, 6, (50, 50, 56, 255))
for x in (196, 256, 316):
    E(x - 12, 462, x + 12, 486, (30, 30, 34, 255))
R(248, 400, 264, 456, 4, (70, 70, 76, 255))
# backrest (tall, green with gold racing stripes)
R(142, 70, 370, 330, 70, GREEN)
R(168, 92, 344, 312, 56, GREEN_D, ol=None, w=0)
R(196, 78, 214, 322, 8, GOLD, ol=None, w=0)
R(298, 78, 316, 322, 8, GOLD, ol=None, w=0)
# headrest pillow
R(208, 96, 304, 132, 16, GOLD, w=4 * S)
# seat
R(150, 352, 362, 410, 28, GREEN)
R(170, 360, 342, 380, 10, (40, 160, 100, 255), ol=None, w=0)

# ---------------- springbok body ----------------
# legs (hind legs bent, dangling down front of seat)
for sx in (-1, 1):
    cx = 256 + sx * 46
    poly([(cx - 22, 360), (cx + 22, 360), (cx + 18, 430), (cx - 14, 430)], TAN)
    poly([(cx - 14, 428), (cx + 18, 428), (cx + 16, 452), (cx - 12, 452)], WHITE)
    R(cx - 16, 448, cx + 20, 470, 6, BLACK)       # hooves
    d.line(P((cx + 2, 450), (cx + 2, 470)), fill=(80, 80, 80, 255), width=2 * S)
# torso
E(190, 236, 322, 390, TAN)
# white belly / chest
E(214, 268, 298, 392, WHITE, ol=None, w=0)
# dark side stripes (springbok signature)
for sx in (-1, 1):
    x = 256 + sx * 58
    d.line(P((x, 280), (x - sx * 4, 330), (x - sx * 12, 372)), fill=STRIPE, width=9 * S, joint='curve')
# arms (front legs) reaching to the controller
for sx in (-1, 1):
    poly([(256 + sx * 52, 270), (256 + sx * 70, 286), (256 + sx * 52, 340), (256 + sx * 30, 336)], TAN)

# ---------------- game controller ----------------
cx, cy = 256, 340
d.rounded_rectangle([(cx - 62) * S, (cy - 22) * S, (cx + 62) * S, (cy + 18) * S], radius=20 * S, fill=(36, 36, 42, 255), outline=OL, width=LW)
E(cx - 72, cy - 14, cx - 30, cy + 34, (36, 36, 42, 255))
E(cx + 30, cy - 14, cx + 72, cy + 34, (36, 36, 42, 255))
R(cx - 60, cy - 18, cx + 60, cy + 12, 16, (36, 36, 42, 255), ol=None, w=0)
# d-pad
d.rectangle([(cx - 50) * S, (cy - 4) * S, (cx - 28) * S, (cy + 4) * S], fill=(200, 200, 205, 255))
d.rectangle([(cx - 43) * S, (cy - 11) * S, (cx - 35) * S, (cy + 11) * S], fill=(200, 200, 205, 255))
# buttons (SA colours)
for (bx, by, c) in ((cx + 40, cy - 10, (224, 60, 49, 255)), (cx + 52, cy, GOLD), (cx + 28, cy, (40, 190, 110, 255)), (cx + 40, cy + 10, (30, 70, 200, 255))):
    E(bx - 5, by - 5, bx + 5, by + 5, c, w=2 * S)
E(cx - 10, cy - 6, cx + 10, cy + 6, (255, 255, 255, 60), ol=None, w=0)
# hooves gripping the controller
for sx in (-1, 1):
    E(cx + sx * 56 - 13, cy - 8, cx + sx * 56 + 13, cy + 16, TAN_D)

# ---------------- head ----------------
hx, hy = 256, 180
# neck
poly([(226, 212), (286, 212), (296, 262), (216, 262)], TAN)
poly([(238, 214), (274, 214), (280, 262), (232, 262)], WHITE, ol=None, w=0)
# horns: lyre shape with ridges
for sx in (-1, 1):
    pts = []
    for k in range(0, 21):
        t = k / 20
        x = hx + sx * (18 + 30 * math.sin(t * math.pi * 0.9) - 6 * t)
        y = hy - 50 - 110 * t
        pts.append((x, y))
    d.line(P(*pts), fill=OL, width=17 * S, joint='curve')
    d.line(P(*pts), fill=HORN, width=11 * S, joint='curve')
    for k in range(2, 15, 2):
        x, y = pts[k]
        d.line(P((x - 7, y), (x + 7, y + 2)), fill=(95, 80, 66, 255), width=2 * S)
# ears
for sx in (-1, 1):
    poly([(hx + sx * 34, hy - 40), (hx + sx * 96, hy - 66), (hx + sx * 84, hy - 30), (hx + sx * 40, hy - 18)], TAN)
    poly([(hx + sx * 44, hy - 36), (hx + sx * 86, hy - 56), (hx + sx * 78, hy - 34), (hx + sx * 46, hy - 26)], (240, 190, 170, 255), ol=None, w=0)
# head shape (long face)
poly([(hx - 46, hy - 56), (hx + 46, hy - 56), (hx + 50, hy - 10), (hx + 30, hy + 40), (hx + 18, hy + 64), (hx - 18, hy + 64), (hx - 30, hy + 40), (hx - 50, hy - 10)], TAN)
# white face blaze
poly([(hx - 30, hy - 50), (hx + 30, hy - 50), (hx + 34, hy - 6), (hx + 18, hy + 50), (hx - 18, hy + 50), (hx - 34, hy - 6)], WHITE, ol=None, w=0)
# brown cheek stripes (eye to mouth)
for sx in (-1, 1):
    d.line(P((hx + sx * 40, hy - 18), (hx + sx * 30, hy + 20), (hx + sx * 18, hy + 52)), fill=TAN_D, width=9 * S, joint='curve')
# muzzle / nose
E(hx - 22, hy + 36, hx + 22, hy + 70, (240, 225, 215, 255), w=4 * S)
E(hx - 14, hy + 44, hx - 4, hy + 52, BLACK, w=0)
E(hx + 4, hy + 44, hx + 14, hy + 52, BLACK, w=0)
# smile
d.arc([(hx - 16) * S, (hx - 256 + hy + 46) * S, (hx + 16) * S, (hy + 66) * S], 20, 160, fill=OL, width=3 * S)

# sunglasses (aviators with gold frame + green/gold reflections)
for sx in (-1, 1):
    gx = hx + sx * 25
    d.rounded_rectangle([(gx - 24) * S, (hy - 30) * S, (gx + 24) * S, (hy + 2) * S], radius=12 * S, fill=(18, 18, 22, 255), outline=GOLD_D, width=4 * S)
    d.polygon(P((gx - 16, hy - 24), (gx - 4, hy - 24), (gx - 18, hy - 4), (gx - 22, hy - 10)), fill=(255, 255, 255, 90))
    d.line(P((gx + 2, hy - 22), (gx + 16, hy - 22)), fill=(40, 190, 110, 200), width=3 * S)
d.line(P((hx - 4, hy - 22), (hx + 4, hy - 22)), fill=GOLD_D, width=4 * S)
for sx in (-1, 1):
    d.line(P((hx + sx * 48, hy - 20), (hx + sx * 56, hy - 26)), fill=GOLD_D, width=4 * S)

# little sparkle on the glasses
sx0, sy0 = hx + 40, hy - 32
d.polygon(P((sx0, sy0 - 10), (sx0 + 3, sy0 - 3), (sx0 + 10, sy0), (sx0 + 3, sy0 + 3), (sx0, sy0 + 10), (sx0 - 3, sy0 + 3), (sx0 - 10, sy0), (sx0 - 3, sy0 - 3)), fill=(255, 255, 255, 255))

logo = big.resize((W, H), Image.LANCZOS)
logo.save(os.path.join(OUT, 'springbok_logo.png'))

# ---------- preview cards: big logo on a green & gold background + the 128x115 home-screen card ----------
def card(w, h, logo_h):
    bg = A.vgrad(w, h, [(0, (20, 88, 56)), (1, (4, 26, 16))]).convert('RGBA')
    A.glow(bg, [w * 0.15, h * 0.05, w * 0.85, h * 0.75], A.SA_GOLD, 90, max(4, w // 12))
    lg = logo.resize((logo_h, logo_h), Image.LANCZOS)
    bg.alpha_composite(lg, ((w - logo_h) // 2, max(0, int(h * 0.02))))
    return bg

c1 = card(512, 460, 430)
c1.save(os.path.join(OUT, 'springbok_preview_big.png'))
print('logo ok')
