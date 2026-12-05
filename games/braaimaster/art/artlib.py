"""Lekker Braai Master - procedural art helpers (numpy + Pillow).
Everything is drawn at 4x (S) in float RGBA arrays (0..255) and box-downsampled with premultiplied alpha."""
import os
import sys
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(GAME))
TOOLS = os.path.join(ROOT, 'tools')
sys.path.insert(0, TOOLS)
import lkassets as lk  # noqa: E402

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview', 'art')
S = 4
rng = np.random.default_rng(1234)


# ------------------------------------------------------------------ basics
def blank(w, h):
    """4x float RGBA canvas for a w x h (1x) image."""
    return np.zeros((h * S, w * S, 4), float)


def down(a, f=S):
    H, W, _ = a.shape
    al = a[..., 3:4] / 255.0
    rgb = (a[..., :3] * al).reshape(H // f, f, W // f, f, 3).mean((1, 3))
    al2 = al.reshape(H // f, f, W // f, f, 1).mean((1, 3))
    out = np.zeros((H // f, W // f, 4))
    out[..., :3] = np.where(al2 > 1e-4, rgb / np.maximum(al2, 1e-4), 0)
    out[..., 3:4] = al2 * 255
    return out


def to_img(a):
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), 'RGBA')


def from_img(im):
    return np.asarray(im.convert('RGBA'), float).copy()


def save(a, name, preview=True, scale=2, dither=False):
    """a: 1x RGBA float array. Saves data/<name>.bin and preview png."""
    if dither:
        a = a.copy()
        a[..., :3] += rng.uniform(-3.5, 3.5, a[..., :3].shape)
    im = to_img(a)
    lk.save_img_bin(im, os.path.join(DATA, name + '.bin'))
    if preview:
        p = lk.ds_preview(im)
        if scale != 1:
            p = p.resize((p.width * scale, p.height * scale), Image.NEAREST)
        os.makedirs(PREV, exist_ok=True)
        bg = Image.new('RGBA', p.size, (255, 0, 255, 255))
        bg.alpha_composite(p)
        bg.convert('RGB').save(os.path.join(PREV, name + '.png'))
    return im


def over(dst, src):
    """alpha-composite src over dst (both float RGBA, same size). In place on dst."""
    sa = src[..., 3:4] / 255.0
    da = dst[..., 3:4] / 255.0
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[..., :3] = rgb
    dst[..., 3:4] = oa * 255
    return dst


def layer(rgb, mask):
    """build RGBA from rgb (HxWx3 or 3-tuple) and mask 0..1"""
    H, W = mask.shape
    out = np.zeros((H, W, 4))
    out[..., :3] = np.broadcast_to(np.asarray(rgb, float), (H, W, 3))
    out[..., 3] = np.clip(mask, 0, 1) * 255
    return out


def paint(dst, rgb, mask):
    return over(dst, layer(rgb, mask))


def boxblur(a, r):
    r = int(round(r))
    if r < 1:
        return a

    def b1(x, axis):
        pad = [(0, 0)] * x.ndim
        pad[axis] = (r + 1, r)
        xp = np.pad(x, pad, mode='edge')
        c = np.cumsum(xp, axis=axis)
        n = x.shape[axis]
        s1 = [slice(None)] * x.ndim
        s0 = [slice(None)] * x.ndim
        s1[axis] = slice(2 * r + 1, 2 * r + 1 + n)
        s0[axis] = slice(0, n)
        return (c[tuple(s1)] - c[tuple(s0)]) / (2 * r + 1)

    for _ in range(3):
        a = b1(b1(a, 0), 1)
    return a


def shift(a, dx, dy):
    out = np.zeros_like(a)
    H, W = a.shape[:2]
    xs0, xs1 = max(0, -dx), min(W, W - dx)
    ys0, ys1 = max(0, -dy), min(H, H - dy)
    out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = a[ys0:ys1, xs0:xs1]
    return out


def dilate(mask, r):
    m = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), 'L')
    from PIL import ImageFilter
    k = 2 * int(r) + 1
    while k > 1:
        kk = min(k, 9)
        if kk % 2 == 0:
            kk -= 1
        m = m.filter(ImageFilter.MaxFilter(kk))
        k -= kk - 1
    return np.asarray(m, float) / 255.0


def noise(h, w, cell, seed=None, octaves=1):
    """smooth value noise 0..1 (h,w at final resolution); cell = feature size in px."""
    g = np.random.default_rng(seed) if seed is not None else rng
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(1, cell / (2 ** o))
        gh, gw = int(h / c) + 3, int(w / c) + 3
        small = g.random((gh, gw)).astype(np.float32)
        im = Image.fromarray(small, 'F').resize((int(gw * c), int(gh * c)), Image.BICUBIC)
        arr = np.asarray(im)[:h, :w]
        out += arr * amp
        tot += amp
        amp *= 0.5
    return np.clip(out / tot, 0, 1)


def vgrad(h, w, stops):
    t = np.linspace(0, 1, h)
    cols = np.zeros((h, 3))
    ts = [s[0] for s in stops]
    for c in range(3):
        cols[:, c] = np.interp(t, ts, [s[1][c] for s in stops])
    return np.broadcast_to(cols[:, None, :], (h, w, 3)).copy()


def radial(h, w, cx, cy, r):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    return np.clip(1 - d, 0, 1)


# ------------------------------------------------------------------ mask drawing (coords in 1x units)
class M:
    """Draw grayscale masks at 4x using 1x coordinates."""

    def __init__(self, w, h, ox=0, oy=0):
        self.w, self.h = w, h
        self.im = Image.new('L', (w * S, h * S), 0)
        self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy = ox, oy

    def _p(self, x, y):
        return ((x + self.ox) * S, (y + self.oy) * S)

    def ellipse(self, x0, y0, x1, y1, fill=255):
        a, b = self._p(x0, y0), self._p(x1, y1)
        self.d.ellipse([a, b], fill=fill)
        return self

    def circle(self, cx, cy, r, fill=255):
        return self.ellipse(cx - r, cy - r, cx + r, cy + r, fill)

    def rect(self, x0, y0, x1, y1, fill=255):
        self.d.rectangle([self._p(x0, y0), self._p(x1, y1)], fill=fill)
        return self

    def rrect(self, x0, y0, x1, y1, r, fill=255):
        self.d.rounded_rectangle([self._p(x0, y0), self._p(x1, y1)], radius=r * S, fill=fill)
        return self

    def poly(self, pts, fill=255):
        self.d.polygon([self._p(x, y) for x, y in pts], fill=fill)
        return self

    def line(self, pts, width, fill=255, caps=True):
        pp = [self._p(x, y) for x, y in pts]
        self.d.line(pp, fill=fill, width=max(1, int(width * S)), joint='curve')
        if caps:
            r = width * S / 2
            for (x, y) in (pp[0], pp[-1]):
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
        return self

    def arc(self, x0, y0, x1, y1, a0, a1, width, fill=255):
        self.d.arc([self._p(x0, y0), self._p(x1, y1)], a0, a1, fill=fill, width=max(1, int(width * S)))
        return self

    def text(self, x, y, s, size, weight='Bold', fill=255, anchor='la'):
        f = lk.font(weight, int(size * S))
        self.d.text(self._p(x, y), s, font=f, fill=fill, anchor=anchor)
        return self

    def m(self):
        return np.asarray(self.im, float) / 255.0


# ------------------------------------------------------------------ shading
LIGHT = np.array([-0.45, -0.62, 0.65])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1.0])
HALF = HALF / np.linalg.norm(HALF)


def normals(h, k=1.0):
    gy, gx = np.gradient(h * k)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def shade(h, col, k=1.0, amb=0.5, dif=0.65, spec=0.0, shin=22, light=None):
    n = normals(h, k)
    L = LIGHT if light is None else light
    d = np.clip((n * L).sum(-1), 0, 1)
    s = np.clip((n * HALF).sum(-1), 0, 1) ** shin
    col = np.asarray(col, float)
    c = col * (amb + dif * d)[..., None] + (255 * spec) * s[..., None]
    return c


def dome(mask, r):
    """soft height field from mask (0..1)."""
    b = boxblur(mask, r)
    return np.sqrt(np.clip(b, 0, 1)) * mask


def tube_dist(points, W, H, chunk=64):
    """min distance (4x px) from every pixel to polyline sample points (given in 4x px)."""
    P = np.asarray(points, float)
    yy, xx = np.mgrid[0:H, 0:W]
    best = np.full((H, W), 1e9)
    best_i = np.zeros((H, W), int)
    for i in range(0, len(P), chunk):
        p = P[i:i + chunk]
        d = (xx[..., None] - p[:, 0]) ** 2 + (yy[..., None] - p[:, 1]) ** 2
        j = d.argmin(-1)
        v = d.min(-1)
        upd = v < best
        best = np.where(upd, v, best)
        best_i = np.where(upd, j + i, best_i)
    return np.sqrt(best), best_i


def outline(a, r=3.0, col=None, dark=0.35):
    """add an outline ring under sprite a (4x RGBA). col None => darkened neighbour colour."""
    al = a[..., 3] / 255.0
    ring = np.clip(dilate(al, r) - al, 0, 1)
    if col is None:
        # spread colours outward to get darkened neighbouring colour
        pre = a[..., :3] * al[..., None]
        sp = boxblur(pre, r + 1)
        sa = boxblur(al, r + 1)
        c = sp / np.maximum(sa[..., None], 1e-4) * dark
    else:
        c = np.broadcast_to(np.asarray(col, float), a[..., :3].shape)
    out = layer(c, ring)
    return over(out, a)


def fit(a4, w, h, margin=0):
    """resample a 4x-or-any RGBA array into w x h (1x) keeping aspect, centred. premultiplied."""
    H, W = a4.shape[:2]
    sc = min((w - 2 * margin) / W, (h - 2 * margin) / H)
    nw, nh = max(1, int(round(W * sc))), max(1, int(round(H * sc)))
    al = a4[..., 3:4] / 255.0
    pre = np.concatenate([a4[..., :3] * al, al * 255], -1)
    im = Image.fromarray(np.clip(pre, 0, 255).astype(np.uint8), 'RGBA')
    # use float channels for accuracy
    chans = []
    for c in range(4):
        ch = Image.fromarray(pre[..., c].astype(np.float32), 'F').resize((nw, nh), Image.LANCZOS)
        chans.append(np.asarray(ch))
    pr = np.stack(chans, -1)
    alo = np.clip(pr[..., 3:4] / 255.0, 0, 1)
    rgb = np.where(alo > 1e-3, pr[..., :3] / np.maximum(alo, 1e-3), 0)
    out = np.zeros((h, w, 4))
    ox, oy = (w - nw) // 2, (h - nh) // 2
    out[oy:oy + nh, ox:ox + nw, :3] = np.clip(rgb, 0, 255)
    out[oy:oy + nh, ox:ox + nw, 3] = np.clip(alo[..., 0] * 255, 0, 255)
    del im
    return out


def lerpc(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def text_layer(w, h, x, y, s, size, weight, fill, anchor='la'):
    m = M(w, h).text(x, y, s, size, weight, 255, anchor).m()
    return layer(fill, m)


def sharpen_alpha(a, th=0.5):
    """make alpha crisp (for 1-bit targets) while keeping colour."""
    a = a.copy()
    a[..., 3] = np.where(a[..., 3] >= th * 255, 255, 0)
    return a
