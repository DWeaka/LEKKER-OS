"""Build engine/data/*.bin: fonts, UI sounds, Lekker Studios intro art + jingle."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import lkassets as A
import sa_audio as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'engine', 'data')
PREV = os.path.join(ROOT, 'preview', 'engine')
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

# ---------------- fonts ----------------
A.make_font_bin(os.path.join(DATA, 'font_s.bin'), 'SemiBold', 11)
A.make_font_bin(os.path.join(DATA, 'font_m.bin'), 'Bold', 14)
A.make_font_bin(os.path.join(DATA, 'font_l.bin'), 'ExtraBold', 21)
A.make_font_bin(os.path.join(DATA, 'font_xl.bin'), 'Black', 31)


# ---------------- Ndebele-inspired border ----------------
def ndebele_band(w, h, seed=0):
    im = Image.new('RGB', (w, h), A.SA_WHITE)
    d = ImageDraw.Draw(im)
    cols = [A.SA_GREEN, A.SA_GOLD, A.SA_RED, A.SA_BLUE, A.SA_BLACK]
    d.rectangle([0, 0, w, 1], fill=A.SA_BLACK)
    d.rectangle([0, h - 2, w, h], fill=A.SA_BLACK)
    cw = h - 4
    for i, x in enumerate(range(0, w + cw, cw)):
        c = cols[(i + seed) % len(cols)]
        cy = 2
        d.polygon([(x, cy), (x + cw // 2, cy + cw // 2), (x, cy + cw)], fill=c, outline=A.SA_BLACK)
        d.polygon([(x + cw, cy), (x + cw // 2, cy + cw // 2), (x + cw, cy + cw)], fill=cols[(i + seed + 2) % len(cols)], outline=A.SA_BLACK)
        d.rectangle([x + cw // 2 - 1, cy, x + cw // 2 + 1, cy + cw], fill=A.SA_BLACK)
    return im


# ---------------- intro backgrounds ----------------
def intro_top():
    W, H = 256, 192
    im = A.vgrad(W, H, [(0, (4, 58, 36)), (0.55, (2, 34, 22)), (1, (1, 18, 12))]).convert('RGBA')
    # gold sunburst rays from the logo point
    rays = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(rays)
    cx, cy = 128, 74
    for k in range(24):
        a0 = k * (2 * math.pi / 24)
        a1 = a0 + math.pi / 48
        d.polygon([(cx, cy), (cx + 400 * math.cos(a0), cy + 400 * math.sin(a0)),
                   (cx + 400 * math.cos(a1), cy + 400 * math.sin(a1))], fill=(255, 200, 60, 22))
    im.alpha_composite(rays.filter(ImageFilter.GaussianBlur(1)))
    A.glow(im, [cx - 70, cy - 60, cx + 70, cy + 60], A.SA_GOLD, 70, 30)
    return im


def intro_bot():
    W, H = 256, 192
    im = A.vgrad(W, H, [(0, (6, 44, 28)), (1, (2, 22, 14))]).convert('RGBA')
    d = ImageDraw.Draw(im)
    for y in range(0, H, 12):
        for x in range((y // 12) % 2 * 6, W, 12):
            d.point((x, y), fill=(255, 210, 90, 255))
    im = Image.blend(A.vgrad(W, H, [(0, (6, 44, 28)), (1, (2, 22, 14))]).convert('RGBA'), im, 0.25)
    return im


# ---------------- king protea logo ----------------
def protea(size=104):
    S_ = 4
    W = size * S_
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, W * 0.58

    def petal(angle, length, width, col, outline):
        a = math.radians(angle)
        tipx, tipy = cx + length * math.sin(a), cy - length * math.cos(a)
        px, py = math.cos(a), math.sin(a)
        bx, by = cx + 0.18 * length * math.sin(a), cy - 0.18 * length * math.cos(a)
        pts = [(bx - px * width, by - py * width),
               ((bx + tipx) / 2 - px * width * 1.05, (by + tipy) / 2 - py * width * 1.05),
               (tipx, tipy),
               ((bx + tipx) / 2 + px * width * 1.05, (by + tipy) / 2 + py * width * 1.05),
               (bx + px * width, by + py * width)]
        d.polygon(pts, fill=col, outline=outline)
        d.line([(bx, by), (tipx, tipy)], fill=outline, width=S_)

    # outer bracts (deep pink -> gold tips)
    for ang in range(-110, 111, 22):
        petal(ang, W * 0.46, W * 0.07, (214, 74, 104), (120, 24, 52))
    for ang in range(-99, 100, 22):
        petal(ang, W * 0.38, W * 0.065, (240, 120, 140), (150, 40, 70))
    for ang in range(-66, 67, 22):
        petal(ang, W * 0.30, W * 0.06, (252, 170, 170), (170, 70, 90))
    # central dome
    d.ellipse([cx - W * 0.18, cy - W * 0.2, cx + W * 0.18, cy + W * 0.12], fill=(250, 230, 200), outline=(170, 110, 90), width=S_)
    for k in range(40):
        a = k * 2.399
        r = math.sqrt(k / 40) * W * 0.16
        x, y = cx + r * math.cos(a), cy - W * 0.04 + r * math.sin(a) * 0.8
        d.ellipse([x - S_ * 2, y - S_ * 2, x + S_ * 2, y + S_ * 2], fill=(235, 190, 150))
    # green leaves at the base
    for side in (-1, 1):
        d.polygon([(cx, cy + W * 0.1), (cx + side * W * 0.42, cy + W * 0.32), (cx + side * W * 0.12, cy + W * 0.38)],
                  fill=A.SA_GREEN, outline=(0, 60, 36))
    # gold ring
    d.ellipse([S_ * 2, S_ * 2, W - S_ * 2, W - S_ * 2], outline=A.SA_GOLD, width=S_ * 3)
    return im.resize((size, size), Image.LANCZOS)


def sa_flag(w, h):
    """The South African flag drawn at 3:2 and stretched to w x h."""
    FW, FH = 900, 600
    im = Image.new('RGB', (FW, FH), A.SA_WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, FW, FH // 3], fill=A.SA_RED)
    d.rectangle([0, 2 * FH // 3, FW, FH], fill=A.SA_BLUE)
    u = FH / 15.0                               # official construction: widths in 1/15 of the height
    # white-bordered green pall (Y)
    d.polygon([(0, 0), (FW * 0.4 - 0, FH / 2 - 0), (0, FH)], fill=A.SA_WHITE)
    d.rectangle([0, FH / 2 - 3 * u, FW, FH / 2 + 3 * u], fill=A.SA_WHITE)
    d.polygon([(0, -u * 1.0), (FW * 0.4 + u * 1.2, FH / 2 - 2 * u), (FW, FH / 2 - 2 * u), (FW, FH / 2 + 2 * u),
               (FW * 0.4 + u * 1.2, FH / 2 + 2 * u), (0, FH + u * 1.0), (0, FH - u * 2.6), (FW * 0.4 - u * 1.5, FH / 2), (0, u * 2.6)],
              fill=A.SA_GREEN)
    # gold-bordered black triangle at the hoist
    d.polygon([(0, u * 2.6), (FW * 0.4 - u * 1.5, FH / 2), (0, FH - u * 2.6)], fill=A.SA_GOLD)
    d.polygon([(0, u * 3.8), (FW * 0.4 - u * 3.2, FH / 2), (0, FH - u * 3.8)], fill=A.SA_BLACK)
    return im.resize((w, h), Image.LANCZOS)


flag = sa_flag(72, 48)   # normal 3:2 South African flag
A.save_img_bin(flag, os.path.join(DATA, 'saflag.bin'))
A.ds_preview(flag).resize((480, 52)).save(os.path.join(PREV, 'saflag.png'))
sa_flag(300, 200).save(os.path.join(PREV, 'saflag_3x2.png'))

top = intro_top()
bot = intro_bot()
def mascot(h=112):
    """The LEKKER springbok mascot (user-supplied art), scaled for the intro."""
    m = Image.open(os.path.join(ROOT, 'preview', 'logo', 'springbok_logo.png')).convert('RGBA')
    w = round(m.width * h / m.height)
    return m.resize((w, h), Image.LANCZOS)


logo = mascot()
A.save_img_bin(top, os.path.join(DATA, 'intro_top.bin'))
A.save_img_bin(bot, os.path.join(DATA, 'intro_bot.bin'))
A.save_img_bin(logo, os.path.join(DATA, 'protea.bin'))
prev = top.copy()
prev.alpha_composite(logo, (128 - logo.width // 2, 74 - logo.height // 2))
A.ds_preview(prev).save(os.path.join(PREV, 'intro_top.png'))
A.ds_preview(bot).save(os.path.join(PREV, 'intro_bot.png'))

# ---------------- sounds ----------------
S.write_ds(S.sfx_select(), os.path.join(DATA, 'ui_select.bin'))
S.write_ds(S.sfx_back(), os.path.join(DATA, 'ui_back.bin'))
S.write_ds(S.marimba(S.note('A5'), 0.12) * 0.8, os.path.join(DATA, 'ui_move.bin'))

# Lekker Studios jingle (~3.4 s): marimba run + log drum + shaker + chord bloom
song = S.Song(bpm=120, bars=2, tail=1.5)
run = ['D5', 'F#5', 'A5', 'D6', 'A5', 'B5', 'D6', 'F#6']
for i, n in enumerate(run):
    song.add(S.marimba(S.note(n), 0.7, 0.9), 0, i * 0.25, bus='mar')
song.add(S.logdrum(S.note('D2'), 0.9, 1.0), 0, 2.0)
song.add(S.logdrum(S.note('A1'), 0.9, 0.9), 0, 3.0)
for i in range(16):
    song.add(S.shaker(vel=0.8 if i % 2 else 0.5), 0, i * 0.25)
for n in ('D4', 'F#4', 'A4', 'D5', 'F#5'):
    song.add(S.kalimba(S.note(n), 2.0, 0.8), 1, 0.0, bus='mar')
    song.add(S.pad([S.note(n)], 2.4, 0.6), 1, 0.0, bus='mar')
song.add(S.logdrum(S.note('D2'), 1.4, 1.0), 1, 0.0)
mix = song.render(fx={'mar': lambda x: S.reverb(x, 0.35, 1.8)}, loop=False)
S.write_ds(mix, os.path.join(DATA, 'jingle.bin'))
S.write_wav(mix, os.path.join(PREV, 'jingle.wav'))
print('engine assets ok')

# ---------------- springbok wink frames + TING (intro) ----------------
import glob as _glob
import wave as _wave
_wf = [Image.open(f).convert('RGBA') for f in sorted(_glob.glob(os.path.join(ROOT, 'art_src', 'wink', '0*.png')))]
_bb = None
for _f in _wf:
    b = _f.split()[3].point(lambda v: 255 if v > 20 else 0).getbbox()
    _bb = b if _bb is None else (min(_bb[0], b[0]), min(_bb[1], b[1]), max(_bb[2], b[2]), max(_bb[3], b[3]))
for k, _f in enumerate(_wf):
    c = _f.crop(_bb)
    c = c.resize((round(c.width * 112 / c.height), 112), Image.LANCZOS)
    A.save_img_bin(c, os.path.join(DATA, f'wink{k}.bin'))
with _wave.open(os.path.join(ROOT, 'art_src', 'wink', 'wink.wav')) as w:
    _x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768.0
    _sr = w.getframerate()
_x = np.interp(np.linspace(0, len(_x) - 1, int(len(_x) * S.SR / _sr)), np.arange(len(_x)), _x)
S.write_ds(_x, os.path.join(DATA, 'ting.bin'))
print('wink frames + ting ok')
