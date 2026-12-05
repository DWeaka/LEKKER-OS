"""Shared helpers for Lekker Load Shedding Dash art scripts."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(GAME))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageChops  # noqa: E402
import lkassets as A  # noqa: E402

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

S = 4  # supersample factor

# ---- layout (must match source/game.h) ----
SKY_H = 120
HILLS_Y, HILLS_W, HILLS_H = 54, 512, 62
HOUSES_Y, HOUSES_W, HOUSES_H = 56, 768, 104
STREET_Y, STREET_W, STREET_H = 108, 512, 84
GROUND_Y = 172  # runner feet

OUTLINE = (30, 16, 34)


def save(img, name, preview=True):
    A.save_img_bin(img, os.path.join(DATA, name + '.bin'))
    if preview:
        A.ds_preview(img).save(os.path.join(PREV, 'art_' + name + '.png'))
    return img


def big(w, h, fill=(0, 0, 0, 0)):
    im = Image.new('RGBA', (w * S, h * S), fill)
    return im, ImageDraw.Draw(im)


def down(im):
    w, h = im.size
    return im.resize((w // S, h // S), Image.LANCZOS)


def harden(im, thr=110):
    """Make alpha 1-bit (for previews / clean sprite edges) keeping colour."""
    im = im.convert('RGBA')
    a = np.array(im)
    a[..., 3] = np.where(a[..., 3] >= thr, 255, 0)
    return Image.fromarray(a, 'RGBA').copy()


def grad_img(w, h, stops):
    return A.vgrad(w, h, stops).convert('RGBA')


def night(im, k=(0.22, 0.25, 0.42), add=(3, 5, 14)):
    """Night grading for 'power off' variants. Keeps alpha."""
    a = np.array(im.convert('RGBA')).astype(np.float32)
    for c in range(3):
        a[..., c] = a[..., c] * k[c] + add[c]
    a = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(a, 'RGBA').copy()


def tint(im, col, amt):
    a = np.array(im.convert('RGBA')).astype(np.float32)
    for c in range(3):
        a[..., c] = a[..., c] * (1 - amt) + col[c] * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').copy()


def blur_layer(size, draw_fn, radius):
    L = Image.new('RGBA', size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(L))
    return L.filter(ImageFilter.GaussianBlur(radius))


def comp(base, layer):
    base.alpha_composite(layer)
    return base


def rnd(seed):
    return random.Random(seed)


def lerpc(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + tuple(c[3:])


def font(weight, size):
    return A.font(weight, size)
