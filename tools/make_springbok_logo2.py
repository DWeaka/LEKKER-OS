"""LEKKER GAMES logo v2: a springbok head in sunglasses popping out of the top of a game controller.
Outputs preview/logo/springbok_logo.png (512x512 transparent), springbok_preview_big.png, home_card_128.png."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import lkassets as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'preview', 'logo')
os.makedirs(OUT, exist_ok=True)

S = 4
W = H = 512
big = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(big)
OL = (22, 16, 10, 255)
LW = 6 * S

TAN = (218, 142, 70, 255)
TAN_D = (168, 94, 42, 255)
WHITE = (252, 248, 240, 255)
HORN = (40, 30, 24, 255)
GREEN = (0, 132, 80, 255)
GREEN_L = (30, 170, 105, 255)
GREEN_D = (0, 84, 50, 255)
GOLD = (255, 188, 30, 255)
GOLD_D = (205, 140, 10, 255)
BLACK = (24, 24, 28, 255)


def P(pts):
    return [(x * S, y * S) for x, y in pts]


def poly(pts, fill, ol=OL, w=LW):
    d.polygon(P(pts), fill=fill)
    if ol:
        d.line(P(pts + [pts[0]]), fill=ol, width=w, joint='curve')


def E(x0, y0, x1, y1, fill, ol=OL, w=LW):
    d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=ol, width=w if ol else 0)


# ---------------- head (centre hx, hy; scale k) ----------------
hx, hy, k = 256, 196, 1.55


def T(pts):
    return [(hx + x * k, hy + y * k) for x, y in pts]


# neck going down into the controller
poly(T([(-34, 40), (34, 40), (44, 140), (-44, 140)]), TAN)
poly(T([(-18, 44), (18, 44), (24, 140), (-24, 140)]), WHITE, ol=None)
# horns: lyre shape with ridges
for sx in (-1, 1):
    pts = []
    for i in range(21):
        t = i / 20
        x = sx * (16 + 30 * math.sin(t * math.pi * 0.9) - 6 * t)
        y = -50 - 100 * t
        pts.append((hx + x * k, hy + y * k))
    d.line(P(pts), fill=OL, width=int(16 * k) * S, joint='curve')
    d.line(P(pts), fill=HORN, width=int(10 * k) * S, joint='curve')
    for i in range(2, 16, 2):
        x, y = pts[i]
        d.line(P([(x - 6 * k, y), (x + 6 * k, y + 2)]), fill=(100, 84, 70, 255), width=2 * S)
# ears
for sx in (-1, 1):
    poly(T([(sx * 34, -40), (sx * 96, -66), (sx * 84, -28), (sx * 40, -16)]), TAN)
    poly(T([(sx * 44, -36), (sx * 86, -56), (sx * 78, -32), (sx * 46, -24)]), (242, 190, 172, 255), ol=None)
# head
poly(T([(-46, -56), (46, -56), (50, -10), (30, 40), (18, 66), (-18, 66), (-30, 40), (-50, -10)]), TAN)
poly(T([(-30, -50), (30, -50), (34, -6), (18, 52), (-18, 52), (-34, -6)]), WHITE, ol=None)
for sx in (-1, 1):
    d.line(P(T([(sx * 40, -16), (sx * 30, 20), (sx * 18, 52)])), fill=TAN_D, width=int(9 * k) * S, joint='curve')
# muzzle, nostrils, cheeky grin
mx0, my0 = hx - 23 * k, hy + 36 * k
E(mx0, my0, hx + 23 * k, hy + 70 * k, (242, 226, 214, 255), w=4 * S)
E(hx - 14 * k, hy + 44 * k, hx - 5 * k, hy + 52 * k, BLACK, ol=None)
E(hx + 5 * k, hy + 44 * k, hx + 14 * k, hy + 52 * k, BLACK, ol=None)
d.arc([(hx - 15 * k) * S, (hy + 48 * k) * S, (hx + 15 * k) * S, (hy + 66 * k) * S], 15, 165, fill=OL, width=4 * S)
# aviator sunglasses (gold frame, green/gold reflections)
for sx in (-1, 1):
    gx = hx + sx * 25 * k
    d.rounded_rectangle([(gx - 24 * k) * S, (hy - 30 * k) * S, (gx + 24 * k) * S, (hy + 2 * k) * S], radius=int(12 * k) * S,
                        fill=(16, 16, 20, 255), outline=GOLD_D, width=5 * S)
    d.polygon(P([(gx - 16 * k, hy - 24 * k), (gx - 4 * k, hy - 24 * k), (gx - 18 * k, hy - 4 * k), (gx - 22 * k, hy - 10 * k)]), fill=(255, 255, 255, 95))
    d.line(P([(gx + 2 * k, hy - 22 * k), (gx + 16 * k, hy - 22 * k)]), fill=GREEN_L, width=4 * S)
d.line(P([(hx - 5 * k, hy - 22 * k), (hx + 5 * k, hy - 22 * k)]), fill=GOLD_D, width=5 * S)
sx0, sy0 = hx + 44 * k, hy - 32 * k
d.polygon(P([(sx0, sy0 - 11), (sx0 + 3, sy0 - 3), (sx0 + 11, sy0), (sx0 + 3, sy0 + 3), (sx0, sy0 + 11), (sx0 - 3, sy0 + 3), (sx0 - 11, sy0), (sx0 - 3, sy0 - 3)]),
          fill=(255, 255, 255, 255))

# ---------------- controller (in front, the head pops out of its top) ----------------
# classic gamepad proportions (~1.75 : 1): rounded body with two round handle grips
cy = 384
GL = (84, cy + 6, 196, cy + 116)     # left grip ellipse
GR = (316, cy + 6, 428, cy + 116)    # right grip ellipse
for g in (GL, GR):                   # outlines first, then fills, so the shape merges cleanly
    d.ellipse([v * S for v in g], fill=OL)
d.rounded_rectangle([96 * S, (cy - 62) * S, 416 * S, (cy + 70) * S], radius=58 * S, fill=OL)
inset = 6
for g in (GL, GR):
    d.ellipse([(g[0] + inset) * S, (g[1] + inset) * S, (g[2] - inset) * S, (g[3] - inset) * S], fill=GREEN)
d.rounded_rectangle([(96 + inset) * S, (cy - 62 + inset) * S, (416 - inset) * S, (cy + 70 - inset) * S], radius=52 * S, fill=GREEN)
# soft top highlight
d.rounded_rectangle([132 * S, (cy - 50) * S, 380 * S, (cy - 40) * S], radius=5 * S, fill=GREEN_L)
# d-pad
for (x0, y0, x1, y1) in ((126, cy - 14, 186, cy + 6), (146, cy - 34, 166, cy + 26)):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=4 * S, fill=BLACK, outline=OL, width=3 * S)
# face buttons in SA colours
for (bx, by, c) in ((356, cy - 30, (224, 60, 49, 255)), (384, cy - 4, GOLD), (328, cy - 4, (30, 70, 200, 255)), (356, cy + 22, WHITE)):
    E(bx - 13, by - 13, bx + 13, by + 13, c, w=4 * S)
# analogue sticks + centre badge
for bx in (212, 300):
    E(bx - 22, cy + 10, bx + 22, cy + 54, (40, 40, 46, 255), w=4 * S)
    E(bx - 13, cy + 19, bx + 13, cy + 45, (70, 70, 78, 255), ol=None)
d.rounded_rectangle([234 * S, (cy - 30) * S, 278 * S, (cy - 12) * S], radius=8 * S, fill=GOLD, outline=OL, width=3 * S)
# shoulder buttons peeking behind
logo = big.resize((W, H), Image.LANCZOS)
logo.save(os.path.join(OUT, 'springbok_logo.png'))

bg = A.vgrad(512, 512, [(0, (20, 88, 56)), (1, (4, 26, 16))]).convert('RGBA')
A.glow(bg, [80, 40, 432, 400], A.SA_GOLD, 90, 40)
bg.alpha_composite(logo)
bg.save(os.path.join(OUT, 'springbok_preview_big.png'))

# 128x115 home-screen card
Wc, Hc = 128, 115
card = A.vgrad(Wc, Hc, [(0, (20, 88, 56)), (1, (4, 26, 16))]).convert('RGBA')
A.glow(card, [20, 0, 108, 70], A.SA_GOLD, 90, 10)
card.alpha_composite(logo.resize((82, 82), Image.LANCZOS), (23, 3))
dd = ImageDraw.Draw(card)
f = A.font('ExtraBold', 14)
t = 'LEKKER GAMES'
A.outline_text(dd, ((Wc - dd.textlength(t, font=f)) / 2, 84), t, f, A.SA_GOLD, (0, 30, 18), 2)
card.paste(A.sa_flag_stripe(Wc - 20, 3), (10, 106))
dd.rounded_rectangle([0, 0, Wc - 1, Hc - 1], radius=6, outline=(255, 214, 110, 120))
c = A.ds_preview(card)
c.save(os.path.join(OUT, 'home_card_128.png'))
sheet = Image.new('RGB', (512 + 20 + 256, 512), (20, 20, 22))
sheet.paste(bg.convert('RGB'), (0, 0))
sheet.paste(c.resize((256, 230), Image.NEAREST).convert('RGB'), (532, 140))
sheet.save(os.path.join(ROOT, 'updates', 'springbok_logo_v2.png'))
print('logo v2 ok')
