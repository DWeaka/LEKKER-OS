"""Build all image assets for Lekker Kruger Snap -> data/*.bin, source/gen_assets.[ch], icon.bmp, cover.png.
Run: python -I build_assets.py"""
import os
import sys
import struct
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
TOOLS = os.path.join(GAME, '..', '..', 'tools')
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
import lkassets as lk  # noqa
from animals import SPECIES  # noqa
import scenery as sc  # noqa
from rig import S, Drawer  # noqa

DATA = os.path.join(GAME, 'data')
SRC = os.path.join(GAME, 'source')
PREV = os.path.join(GAME, 'preview')
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)


def img_bytes(img):
    img = img.convert('RGBA')
    a = np.asarray(img).astype(np.uint16)
    v = (a[..., 0] >> 3) | ((a[..., 1] >> 3) << 5) | ((a[..., 2] >> 3) << 10) | 0x8000
    v = np.where(a[..., 3] >= 128, v, 0).astype('<u2')
    out = bytearray(struct.pack('<HH', img.width, img.height)) + v.tobytes()
    while len(out) % 4:
        out += b'\0'
    return out


def save(img, name):
    lk.save_img_bin(img, os.path.join(DATA, name + '.bin'))
    lk.ds_preview(img).save(os.path.join(PREV, 'art_' + name + '.png'))


def big(w, h, col=(0, 0, 0, 0)):
    im = Image.new('RGBA', (w * S, h * S), col)
    return im, ImageDraw.Draw(im)


def down(im, w, h, hard=True):
    s = im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    return sc.harden(s) if hard else s


def rr(d, x0, y0, x1, y1, r, fill, outline=None, width=0):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=outline, width=int(width * S))


def F(weight, size):
    return lk.font(weight, size * S)


def text_ol(d, xy, s, font, fill, ol, w=2, anchor='mm', shadow=None):
    x, y = xy[0] * S, xy[1] * S
    if shadow:
        for dx in range(-w * S, w * S + 1, S):
            for dy in range(-w * S, w * S + 1, S):
                d.text((x + dx + 2 * S, y + dy + 2 * S), s, font=font, fill=shadow, anchor=anchor)
    rad = w * S
    for dx in range(-rad, rad + 1, max(1, S // 2)):
        for dy in range(-rad, rad + 1, max(1, S // 2)):
            if dx * dx + dy * dy <= rad * rad:
                d.text((x + dx, y + dy), s, font=font, fill=ol, anchor=anchor)
    d.text((x, y), s, font=font, fill=fill, anchor=anchor)


# ------------------------------------------------------------------ animals pack
def build_animals():
    blob = bytearray()
    ofs, meta = [], []
    sheet_items = []
    for si, (name, fn) in enumerate(SPECIES):
        for f in range(3):
            for z, scale in enumerate((1.0, 0.6)):
                im, anc, eye = fn(f).finish(scale)
                ofs.append(len(blob))
                blob += img_bytes(im)
                meta.append((int(round(anc[0])), int(round(anc[1])),
                             int(round(eye[0])) if eye else -1, int(round(eye[1])) if eye else -1))
                if z == 0:
                    sheet_items.append(im)
    with open(os.path.join(DATA, 'animals.bin'), 'wb') as fh:
        fh.write(blob)
    print('animals.bin', len(blob))
    return ofs, meta


# ------------------------------------------------------------------ UI art
def camera_body():
    W, H = 256, 192
    arr = sc.vgrad_arr(W, H, [(0, (62, 62, 66)), (1, (30, 30, 34))])
    n = sc.noise2(W, H, 3, 9, 2)
    arr *= (0.9 + 0.2 * n)[..., None]
    base = sc.to_img(arr).convert('RGBA')
    im, d = big(W, H)
    # viewfinder bezel
    rr(d, 0.5, 0.5, 199.5, 167.5, 7, (255, 184, 28, 255))
    rr(d, 1.5, 1.5, 198.5, 166.5, 6, (14, 14, 16, 255))
    rr(d, 3, 3, 197, 165, 4, (6, 6, 8, 255))
    # speed selector groove
    rr(d, 1.5, 169.5, 198.5, 190.5, 6, (90, 90, 96, 255))
    rr(d, 2.5, 170.5, 197.5, 189.5, 5, (16, 16, 18, 255))
    # right panel seam
    d.rectangle([200.5 * S, 0, 201.5 * S, H * S], fill=(20, 20, 22, 255))
    d.rectangle([201.5 * S, 0, 202 * S, H * S], fill=(86, 86, 92, 255))
    # film LCD
    rr(d, 203, 3, 253, 47, 5, (14, 14, 16, 255))
    lcd = sc.vgrad_arr(48 * S, 40 * S, [(0, (178, 196, 128)), (1, (136, 158, 96))])
    lcdim = sc.to_img(lcd).convert('RGBA')
    m, md = big(W, H)
    rr(md, 205, 5, 251, 45, 3, (255, 255, 255, 255))
    im.paste(lcdim, (205 * S, 5 * S), m.crop((205 * S, 5 * S, 253 * S, 45 * S)))
    d.text((228 * S, 11 * S), 'FILM', font=F('Bold', 8), fill=(60, 80, 40, 255), anchor='mm')
    # zoom button
    rr(d, 203, 50, 253, 76, 7, (14, 14, 16, 255))
    zb = sc.vgrad_arr(48 * S, 24 * S, [(0, (150, 150, 156)), (0.5, (104, 104, 110)), (1, (74, 74, 80))])
    m, md = big(W, H)
    rr(md, 204, 51, 252, 75, 6, (255, 255, 255, 255))
    im.paste(sc.to_img(zb).convert('RGBA'), (204 * S, 51 * S), m.crop((204 * S, 51 * S, 252 * S, 75 * S)))
    # shutter: chrome ring + red button
    cx, cy = 228, 118
    for r, col in ((27.5, (12, 12, 14)), (26.5, (210, 210, 214)), (25, (130, 130, 136)), (23.5, (40, 40, 44))):
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=col + (255,))
    sh = Image.new('RGBA', (46 * S, 46 * S), (0, 0, 0, 0))
    sa = sc.vgrad_arr(46 * S, 46 * S, [(0, (236, 84, 70)), (0.6, (196, 40, 38)), (1, (130, 20, 24))])
    m = Image.new('L', (46 * S, 46 * S), 0)
    ImageDraw.Draw(m).ellipse([1 * S, 1 * S, 45 * S, 45 * S], fill=255)
    im.paste(sc.to_img(sa).convert('RGBA'), ((cx - 23) * S, (cy - 23) * S), m)
    d.ellipse([(cx - 15) * S, (cy - 20) * S, (cx + 12) * S, (cy - 8) * S], fill=(255, 220, 210, 70))
    # pause button
    rr(d, 203, 164, 253, 190, 7, (14, 14, 16, 255))
    rr(d, 204, 165, 252, 189, 6, (0, 96, 58, 255))
    rr(d, 205, 166, 251, 176, 5, (40, 140, 96, 255))
    # tiny gold brand plate
    rr(d, 206, 148, 250, 158, 3, (40, 34, 20, 255), (255, 184, 28, 255), 0.6)
    d.text((228 * S, 153.3 * S), 'LK-24 SAFARI', font=F('Bold', 6), fill=(255, 214, 110, 255), anchor='mm')
    base.alpha_composite(down(im, W, H, hard=False))
    return base.convert('RGB')


def menu_bg():
    W, H = 256, 192
    rng = np.random.default_rng(4)
    arr = sc.vgrad_arr(W, H, [(0, (204, 184, 136)), (1, (178, 156, 108))])
    weave = ((np.indices((H, W)).sum(0) % 2) * 6 - 3).astype(np.float32)
    arr += weave[..., None] + rng.normal(0, 4, (H, W, 1))
    base = sc.to_img(arr).convert('RGBA')
    im, d = big(W, H)
    # leather border + gold stitching
    d.rectangle([0, 0, W * S, H * S], outline=(84, 60, 36, 255), width=7 * S)
    d.rectangle([7 * S, 7 * S, (W - 7) * S, (H - 7) * S], outline=(60, 42, 24, 255), width=S)
    for x in range(10, W - 10, 6):
        d.line([(x * S, 3.5 * S), ((x + 3) * S, 3.5 * S)], fill=(255, 196, 70, 255), width=S)
        d.line([(x * S, (H - 3.5) * S), ((x + 3) * S, (H - 3.5) * S)], fill=(255, 196, 70, 255), width=S)
    for y in range(10, H - 10, 6):
        d.line([(3.5 * S, y * S), (3.5 * S, (y + 3) * S)], fill=(255, 196, 70, 255), width=S)
        d.line([((W - 3.5) * S, y * S), ((W - 3.5) * S, (y + 3) * S)], fill=(255, 196, 70, 255), width=S)
    # faint paw prints trail
    for i, (x, y) in enumerate(((22, 170), (36, 160), (52, 168), (66, 158), (226, 26), (238, 16))):
        c = (150, 126, 84, 120)
        d.ellipse([(x - 3) * S, (y - 2.4) * S, (x + 3) * S, (y + 2.6) * S], fill=c)
        for k in range(4):
            a = math.radians(-60 + k * 40)
            d.ellipse([(x + math.sin(a) * 4.6 - 1.2) * S, (y - math.cos(a) * 4.2 - 1.2) * S,
                       (x + math.sin(a) * 4.6 + 1.2) * S, (y - math.cos(a) * 4.2 + 1.2) * S], fill=c)
    base.alpha_composite(down(im, W, H, hard=False))
    return base.convert('RGB')


def journal():
    W, H = 256, 192
    arr = sc.vgrad_arr(W, H, [(0, (70, 58, 40)), (1, (48, 38, 26))])
    n = sc.noise2(W, H, 30, 2)
    arr *= (0.85 + 0.3 * n)[..., None]
    # wood grain
    yy = np.arange(H)[:, None]
    arr *= (0.94 + 0.06 * np.sin(yy * 0.9 + sc.noise2(W, H, 20, 8) * 8))[..., None]
    base = sc.to_img(arr).convert('RGBA')
    im, d = big(W, H)
    rr(d, 9, 9, 251, 189, 3, (0, 0, 0, 90))
    rr(d, 6, 6, 248, 186, 3, (242, 230, 200, 255))
    for y in range(30, 184, 12):
        d.line([(10 * S, y * S), (244 * S, y * S)], fill=(176, 190, 200, 160), width=S // 2)
    d.line([(24 * S, 8 * S), (24 * S, 184 * S)], fill=(220, 120, 110, 160), width=S // 2)
    # tape
    for x, y, a in ((30, 8, -12), (226, 8, 10)):
        t = Image.new('RGBA', (34 * S, 10 * S), (236, 220, 170, 170))
        t = t.rotate(a, expand=True)
        im.alpha_composite(t, ((x - 17) * S, (y - 6) * S))
    # pencil acacia sketch, bottom right
    c = (150, 130, 100, 150)
    d.line([(214 * S, 182 * S), (216 * S, 160 * S)], fill=c, width=S)
    for k in (-1, 0, 1):
        d.line([(216 * S, 162 * S), ((216 + k * 12) * S, 150 * S)], fill=c, width=S // 2)
    d.ellipse([196 * S, 144 * S, 238 * S, 152 * S], outline=c, width=S // 2)
    # coffee ring
    d.ellipse([16 * S, 150 * S, 44 * S, 178 * S], outline=(160, 120, 70, 60), width=S)
    base.alpha_composite(down(im, W, H, hard=False))
    return base.convert('RGB')


def logo():
    W, H = 244, 86
    im, d = big(W, H)
    text_ol(d, (122, 15), 'LEKKER', F('Black', 19), (255, 196, 40, 255), (0, 70, 42, 255), 2)
    for x0, x1 in ((40, 76), (168, 204)):
        d.line([(x0 * S, 15 * S), (x1 * S, 15 * S)], fill=(255, 196, 40, 255), width=2 * S)
        d.line([(x0 * S, 18 * S), (x1 * S, 18 * S)], fill=(0, 119, 73, 255), width=S)
    text_ol(d, (122, 44), 'KRUGER', F('Black', 34), (255, 246, 222, 255), (60, 34, 16, 255), 3, shadow=(30, 16, 8, 200))
    text_ol(d, (122, 72), 'SNAP', F('Black', 25), (255, 184, 28, 255), (60, 34, 16, 255), 3, shadow=(30, 16, 8, 200))
    # camera aperture icon either side of SNAP
    for cx in (72, 172):
        d.ellipse([(cx - 9) * S, (72 - 9) * S, (cx + 9) * S, (72 + 9) * S], fill=(60, 34, 16, 255))
        d.ellipse([(cx - 7) * S, (72 - 7) * S, (cx + 7) * S, (72 + 7) * S], fill=(30, 30, 34, 255))
        for k in range(6):
            a = math.radians(k * 60 + 15)
            d.polygon([(cx * S, 72 * S), ((cx + math.cos(a) * 6.4) * S, (72 + math.sin(a) * 6.4) * S),
                       ((cx + math.cos(a + 1.05) * 6.4) * S, (72 + math.sin(a + 1.05) * 6.4) * S)],
                      fill=(70 + k * 12, 110 + k * 10, 160, 255))
        d.ellipse([(cx - 2.4) * S, (72 - 2.4) * S, (cx + 2.4) * S, (72 + 2.4) * S], fill=(10, 10, 14, 255))
        d.ellipse([(cx - 4.5) * S, (72 - 5) * S, (cx - 1.5) * S, (72 - 2.5) * S], fill=(255, 255, 255, 200))
    return down(im, W, H)


def icons():
    out = {}
    # stars
    for name, fill, ol in (('star_on', (255, 196, 40), (110, 60, 10)), ('star_off', (90, 84, 76), (40, 36, 30))):
        im, d = big(13, 13)
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            r = 6.2 if k % 2 == 0 else 2.7
            pts.append(((6.5 + math.cos(a) * r) * S, (6.8 + math.sin(a) * r) * S))
        d.polygon(pts, fill=ol + (255,))
        pts2 = [((p[0] - 6.5 * S) * 0.72 + 6.5 * S, (p[1] - 6.8 * S) * 0.72 + 6.8 * S) for p in pts]
        d.polygon(pts2, fill=fill + (255,))
        if name == 'star_on':
            d.ellipse([4.6 * S, 4 * S, 6.6 * S, 6 * S], fill=(255, 246, 200, 255))
        out[name] = down(im, 13, 13)
    # tick
    im, d = big(14, 14)
    d.ellipse([0, 0, 14 * S, 14 * S], fill=(0, 70, 42, 255))
    d.ellipse([1 * S, 1 * S, 13 * S, 13 * S], fill=(0, 140, 84, 255))
    d.line([(3.6 * S, 7.4 * S), (6 * S, 10 * S), (10.6 * S, 4 * S)], fill=(255, 255, 255, 255), width=int(2 * S), joint='curve')
    out['tick'] = down(im, 14, 14)
    # drive icons 20x20
    im, d = big(20, 20)  # morning sun
    for k in range(8):
        a = k * math.pi / 4
        d.line([((10 + math.cos(a) * 6) * S, (10 + math.sin(a) * 6) * S), ((10 + math.cos(a) * 9.4) * S, (10 + math.sin(a) * 9.4) * S)], fill=(255, 200, 60, 255), width=int(1.6 * S))
    d.ellipse([4.6 * S, 4.6 * S, 15.4 * S, 15.4 * S], fill=(120, 70, 10, 255))
    d.ellipse([5.4 * S, 5.4 * S, 14.6 * S, 14.6 * S], fill=(255, 216, 80, 255))
    out['ic_morning'] = down(im, 20, 20)
    im, d = big(20, 20)  # sunset
    d.pieslice([2 * S, 4 * S, 18 * S, 20 * S], 180, 360, fill=(255, 140, 40, 255), outline=(120, 50, 10, 255), width=S)
    for k in range(5):
        a = math.pi + (k + 0.5) * math.pi / 5
        d.line([((10 + math.cos(a) * 9.6) * S, (12 + math.sin(a) * 9.6) * S), ((10 + math.cos(a) * 11.6) * S, (12 + math.sin(a) * 11.6) * S)], fill=(255, 180, 60, 255), width=int(1.4 * S))
    d.rectangle([1 * S, 12 * S, 19 * S, 13.6 * S], fill=(120, 50, 10, 255))
    d.rectangle([3 * S, 15 * S, 17 * S, 16 * S], fill=(200, 110, 40, 255))
    out['ic_afternoon'] = down(im, 20, 20)
    im, d = big(20, 20)  # moon
    d.ellipse([2 * S, 2 * S, 18 * S, 18 * S], fill=(40, 40, 70, 255))
    d.ellipse([3 * S, 3 * S, 17 * S, 17 * S], fill=(236, 236, 214, 255))
    d.ellipse([7 * S, 1 * S, 21 * S, 15 * S], fill=(0, 0, 0, 0))
    for x, y in ((15, 4), (17, 12), (12, 16)):
        d.ellipse([(x - 0.8) * S, (y - 0.8) * S, (x + 0.8) * S, (y + 0.8) * S], fill=(255, 255, 230, 255))
    out['ic_night'] = down(im, 20, 20)
    # Big Five badge 44x44
    im, d = big(44, 44)
    for k in range(16):
        a = k * math.pi / 8
        d.polygon([(22 * S, 22 * S), ((22 + math.cos(a - 0.2) * 21) * S, (22 + math.sin(a - 0.2) * 21) * S),
                   ((22 + math.cos(a + 0.2) * 21) * S, (22 + math.sin(a + 0.2) * 21) * S)], fill=(0, 119, 73, 255))
    d.ellipse([4 * S, 4 * S, 40 * S, 40 * S], fill=(110, 70, 10, 255))
    d.ellipse([5 * S, 5 * S, 39 * S, 39 * S], fill=(255, 196, 40, 255))
    d.ellipse([9 * S, 9 * S, 35 * S, 35 * S], outline=(200, 130, 20, 255), width=S)
    d.text((22 * S, 17 * S), 'BIG', font=F('Black', 9), fill=(0, 80, 48, 255), anchor='mm')
    d.text((22 * S, 28 * S), '5', font=F('Black', 14), fill=(0, 80, 48, 255), anchor='mm')
    out['badge'] = down(im, 44, 44)
    # ranger avatar 30x30
    im, d = big(30, 30)
    d.ellipse([3 * S, 3 * S, 27 * S, 27 * S], fill=(0, 70, 42, 255))
    d.ellipse([4 * S, 4 * S, 26 * S, 26 * S], fill=(0, 119, 73, 255))
    d.rectangle([9 * S, 20 * S, 21 * S, 27 * S], fill=(196, 176, 120, 255))   # khaki shirt
    d.ellipse([9.5 * S, 9 * S, 20.5 * S, 22 * S], fill=(150, 96, 60, 255))     # face
    d.ellipse([5 * S, 9 * S, 25 * S, 13 * S], fill=(150, 126, 76, 255))        # hat brim
    d.rounded_rectangle([9 * S, 4 * S, 21 * S, 11 * S], radius=3 * S, fill=(176, 150, 92, 255))
    d.rectangle([9 * S, 9 * S, 21 * S, 10.4 * S], fill=(90, 60, 30, 255))     # hat band
    d.ellipse([12 * S, 14 * S, 13.6 * S, 15.6 * S], fill=(30, 20, 14, 255))
    d.ellipse([16.4 * S, 14 * S, 18 * S, 15.6 * S], fill=(30, 20, 14, 255))
    d.arc([12 * S, 15 * S, 18 * S, 20 * S], 20, 160, fill=(250, 240, 230, 255), width=S)
    out['ranger'] = down(im, 30, 30)
    # pointer arrow 12x16 (rare sighting)
    im, d = big(14, 16)
    d.polygon([(1 * S, 2 * S), (13 * S, 8 * S), (1 * S, 14 * S), (4 * S, 8 * S)], fill=(60, 30, 0, 255))
    d.polygon([(2.6 * S, 4 * S), (10.6 * S, 8 * S), (2.6 * S, 12 * S), (4.8 * S, 8 * S)], fill=(255, 196, 40, 255))
    out['arrow'] = down(im, 14, 16)
    # paw/lock silhouette for unknown species '?'
    return out


def cover(trees, ground, sky_a, hills):
    W, H = 128, 115
    # compose at 256x230 then downsample for crispness
    BW, BH = 256, 230
    frame = Image.new('RGBA', (BW, BH))
    sk = sky_a.resize((256, 150)).convert('RGBA')
    frame.paste(sk, (0, 0))
    frame.alpha_composite(hills.crop((300, 0, 556 if 556 <= hills.width else hills.width, hills.height)), (0, 104))
    frame.alpha_composite(trees.crop((180, 0, 436, trees.height)), (0, 150 - trees.height + 2))
    g = ground.convert('RGBA').crop((0, 0, 256, 84))
    frame.alpha_composite(g, (0, 148))
    fns = dict(SPECIES)
    for name, x, y, f in (('giraffe', 196, 214, 0), ('elephant', 70, 222, 0), ('lion', 170, 226, 2)):
        im, anc, _ = fns[name](f).finish(1.0)
        frame.alpha_composite(im, (int(x - anc[0]), int(y - anc[1])))
    im, d = big(BW, BH)
    text_ol(d, (128, 22), 'LEKKER', F('Black', 26), (255, 196, 40, 255), (0, 70, 42, 255), 3)
    text_ol(d, (128, 58), 'KRUGER SNAP', F('Black', 34), (255, 246, 222, 255), (60, 34, 16, 255), 4, shadow=(20, 10, 4, 220))
    frame.alpha_composite(im.resize((BW, BH), Image.LANCZOS))
    # green & gold strip
    d2 = ImageDraw.Draw(frame)
    d2.rectangle([0, BH - 10, BW, BH], fill=(0, 119, 73))
    d2.rectangle([0, BH - 12, BW, BH - 10], fill=(255, 184, 28))
    return frame.resize((W, H), Image.LANCZOS).convert('RGB')


def app_icon():
    im, d = big(32, 32)
    d.ellipse([0, 0, 32 * S, 32 * S], fill=(20, 20, 24, 255))
    d.ellipse([2 * S, 2 * S, 30 * S, 30 * S], fill=(255, 184, 28, 255))
    sky = sc.vgrad_arr(26 * S, 26 * S, [(0, (240, 120, 40)), (0.65, (255, 200, 90)), (0.66, (150, 100, 40)), (1, (110, 70, 30))])
    m = Image.new('L', (26 * S, 26 * S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 26 * S, 26 * S], fill=255)
    im.paste(sc.to_img(sky).convert('RGBA'), (3 * S, 3 * S), m)
    d.ellipse([12 * S, 9 * S, 20 * S, 17 * S], fill=(255, 240, 200, 255))
    # acacia silhouette
    c = (30, 20, 14, 255)
    d.line([(16 * S, 22 * S), (16 * S, 15 * S)], fill=c, width=int(1.5 * S))
    d.line([(16 * S, 17 * S), (11 * S, 13 * S)], fill=c, width=S)
    d.line([(16 * S, 17 * S), (21 * S, 13 * S)], fill=c, width=S)
    d.ellipse([7 * S, 11 * S, 25 * S, 14.4 * S], fill=c)
    return im.resize((32, 32), Image.LANCZOS)


def main():
    ofs, meta = build_animals()
    # scenery
    for k in ('m', 'a', 'n'):
        save(sc.sky(k), 'sky_' + k)
    hl = sc.hills()
    save(sc.tint(hl, (0.86, 0.9, 1.02)), 'hills_m')
    save(sc.tint(hl, (1.04, 0.86, 0.84)), 'hills_a')
    tr = sc.trees()
    save(tr, 'trees')
    gr = sc.ground()
    save(gr, 'ground')
    bu, cover_cols = sc.bushes()
    save(bu, 'bushes')
    save(sc.front_grass(), 'grass')
    save(sc.waterhole(), 'water')
    dt, perch = sc.deadtree()
    save(dt, 'deadtree')
    # UI
    save(camera_body(), 'camera')
    save(menu_bg(), 'menubg')
    save(journal(), 'journal')
    save(logo(), 'logo')
    ic = icons()
    for k, v in ic.items():
        save(v, k)
    cv = cover(tr, gr, sc.sky('a'), sc.tint(hl, (1.04, 0.86, 0.84)))
    cv.save(os.path.join(GAME, 'cover.png'))
    lk.save_icon_bmp(app_icon(), os.path.join(GAME, 'icon.bmp'))
    app_icon().resize((96, 96), Image.NEAREST).save(os.path.join(PREV, 'icon_3x.png'))
    # generated C
    n = len(ofs)
    with open(os.path.join(SRC, 'gen_assets.c'), 'w') as f:
        f.write('// generated by art/build_assets.py - do not edit\n#include "gen_assets.h"\n')
        f.write('const u32 SPR_OFS[%d] = {%s};\n' % (n, ','.join(str(o) for o in ofs)))
        f.write('const s16 SPR_META[%d][4] = {%s};\n' % (n, ','.join('{%d,%d,%d,%d}' % m for m in meta)))
        f.write('const u8 BUSH_COVER[%d] = {%s};\n' % (len(cover_cols), ','.join(str(c) for c in cover_cols)))
    with open(os.path.join(SRC, 'gen_assets.h'), 'w') as f:
        f.write('// generated by art/build_assets.py - do not edit\n#ifndef GEN_ASSETS_H\n#define GEN_ASSETS_H\n#include <nds.h>\n')
        f.write('#define NSPR %d\n' % n)
        f.write('#define PERCH_X %d\n#define PERCH_Y %d\n#define DEADTREE_H %d\n#define DEADTREE_W %d\n' % (perch[0], perch[1], dt.height, dt.width))
        f.write('#define BUSH_W %d\n#define BUSH_H %d\n' % (sc.BUSH_W, sc.BUSH_H))
        f.write('extern const u32 SPR_OFS[%d];\nextern const s16 SPR_META[%d][4];\nextern const u8 BUSH_COVER[%d];\n' % (n, n, len(cover_cols)))
        f.write('#endif\n')
    print('done')


if __name__ == '__main__':
    main()
