"""Taxi Rush art helpers: supersampled canvas, gradients, shadow-aware .bin export."""
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
TOOLS = os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools')
sys.path.insert(0, TOOLS)
import lkassets  # noqa: E402

DATA = os.path.join(GAME, 'data')
OUT = os.path.join(HERE, 'out')
os.makedirs(DATA, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

MAGIC = 0x8000 | 0x7C1F   # shadow marker pixel (pure magenta in BGR555) - darkens what is under it
OUTLINE = (34, 30, 40, 255)

_rng = np.random.default_rng(77)


def font(weight='Bold', size=16):
    return lkassets.font(weight, size)


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


def shade(c, k):
    """k<1 darker, k>1 lighter (towards white)."""
    if k <= 1:
        return tuple(int(v * k) for v in c[:3]) + tuple(c[3:])
    t = k - 1
    return tuple(int(v + (255 - v) * t) for v in c[:3]) + tuple(c[3:])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Cv:
    """Supersampled RGBA canvas. All coordinates in output pixels (floats ok)."""

    def __init__(self, w, h, s=4, bg=(0, 0, 0, 0)):
        self.w, self.h, self.s = w, h, s
        self.im = Image.new('RGBA', (w * s, h * s), bg)
        self.d = ImageDraw.Draw(self.im)

    def _b(self, x0, y0, x1, y1):
        s = self.s
        return [x0 * s, y0 * s, x1 * s - 1, y1 * s - 1]

    def _p(self, pts):
        return [(x * self.s, y * self.s) for x, y in pts]

    # --- primitive drawing (on a given ImageDraw so masks can reuse them) ---
    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1.0, r=0, d=None):
        d = d or self.d
        b = self._b(x0, y0, x1, y1)
        wd = max(1, int(round(width * self.s))) if outline else 0
        if r:
            d.rounded_rectangle(b, radius=r * self.s, fill=fill, outline=outline, width=wd)
        else:
            d.rectangle(b, fill=fill, outline=outline, width=wd)

    def ell(self, x0, y0, x1, y1, fill=None, outline=None, width=1.0, d=None):
        d = d or self.d
        wd = max(1, int(round(width * self.s))) if outline else 0
        d.ellipse(self._b(x0, y0, x1, y1), fill=fill, outline=outline, width=wd)

    def circ(self, cx, cy, r, fill=None, outline=None, width=1.0, d=None):
        self.ell(cx - r, cy - r, cx + r, cy + r, fill, outline, width, d)

    def poly(self, pts, fill=None, outline=None, width=1.0, d=None):
        d = d or self.d
        wd = max(1, int(round(width * self.s))) if outline else 0
        if outline and fill is not None:
            d.polygon(self._p(pts), fill=fill)
            d.line(self._p(pts + [pts[0]]), fill=outline, width=wd, joint='curve')
        else:
            d.polygon(self._p(pts), fill=fill, outline=outline)

    def line(self, pts, fill, width=1.0, d=None):
        d = d or self.d
        d.line(self._p(pts), fill=fill, width=max(1, int(round(width * self.s))), joint='curve')

    def arc(self, x0, y0, x1, y1, a0, a1, fill, width=1.0, d=None):
        d = d or self.d
        d.arc(self._b(x0, y0, x1, y1), a0, a1, fill=fill, width=max(1, int(round(width * self.s))))

    def text(self, x, y, s, fnt_w, size, fill, anchor='mm', outline=None, ow=1.0, d=None):
        d = d or self.d
        f = font(fnt_w, int(size * self.s))
        if outline:
            r = ow * self.s
            n = 16
            for k in range(n):
                a = 2 * np.pi * k / n
                d.text((x * self.s + r * np.cos(a), y * self.s + r * np.sin(a)), s, font=f, fill=outline, anchor=anchor)
        d.text((x * self.s, y * self.s), s, font=f, fill=fill, anchor=anchor)

    # --- masks & gradients ---
    def mask(self, kind, *a, **k):
        m = Image.new('L', self.im.size, 0)
        d = ImageDraw.Draw(m)
        getattr(self, kind)(*a, fill=255, d=d, **k)
        return m

    def grad(self, m, stops, x0, y0, x1, y1, axis='v'):
        """Paint a gradient through mask m. stops [(t,(r,g,b[,a])),...]"""
        W, H = self.im.size
        s = self.s
        if axis == 'v':
            t = (np.arange(H) / s - y0) / max(1e-6, (y1 - y0))
        else:
            t = (np.arange(W) / s - x0) / max(1e-6, (x1 - x0))
        t = np.clip(t, 0, 1)
        cols = np.zeros((len(t), 4))
        ts = [p[0] for p in stops]
        for ch in range(4):
            vals = [(p[1][ch] if len(p[1]) > ch else 255) for p in stops]
            cols[:, ch] = np.interp(t, ts, vals)
        if axis == 'v':
            arr = np.repeat(cols[:, None, :], W, axis=1)
        else:
            arr = np.repeat(cols[None, :, :], H, axis=0)
        g = Image.fromarray(arr.astype(np.uint8), 'RGBA')
        self.im.paste(g, (0, 0), m)

    def radial(self, m, cx, cy, r, c_in, c_out):
        W, H = self.im.size
        s = self.s
        yy, xx = np.mgrid[0:H, 0:W]
        dist = np.sqrt((xx / s - cx) ** 2 + (yy / s - cy) ** 2) / r
        t = np.clip(dist, 0, 1)[..., None]
        a = np.array(rgba(c_in), float)
        b = np.array(rgba(c_out), float)
        arr = a + (b - a) * t
        g = Image.fromarray(arr.astype(np.uint8), 'RGBA')
        self.im.paste(g, (0, 0), m)

    def glow(self, cx, cy, r, color, alpha=140, blur=None):
        L = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
        s = self.s
        ImageDraw.Draw(L).ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=rgba(color, alpha))
        L = L.filter(ImageFilter.GaussianBlur((blur or r * 0.6) * s))
        self.im.alpha_composite(L)

    def img(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


# ------------------------------------------------------------------ export
def to_u16(img, shadow=None):
    a = np.asarray(img.convert('RGBA')).astype(np.int32)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    v = (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) | 0x8000
    v = np.where(v == MAGIC, MAGIC - 1, v)
    v = np.where(al >= 128, v, 0)
    if shadow is not None:
        sh = np.asarray(shadow).astype(np.int32)
        v = np.where((al < 128) & (sh >= 128), MAGIC, v)
    return v.astype('<u2')


def save_bin(img, name, shadow=None):
    v = to_u16(img, shadow)
    h, w = v.shape
    out = struct.pack('<HH', w, h) + v.tobytes()
    out += b'\0' * ((-len(out)) % 4)
    with open(os.path.join(DATA, name + '.bin'), 'wb') as f:
        f.write(out)
    # preview of what the DS shows
    prev = np.zeros((h, w, 4), np.uint8)
    vv = v.astype(np.int32)
    prev[..., 0] = (vv & 31) << 3
    prev[..., 1] = ((vv >> 5) & 31) << 3
    prev[..., 2] = ((vv >> 10) & 31) << 3
    prev[..., 3] = np.where(vv & 0x8000, 255, 0)
    sm = vv == MAGIC
    prev[sm] = (0, 0, 0, 110)
    Image.fromarray(prev, 'RGBA').save(os.path.join(OUT, name + '.png'))
    return len(out)


def add_shadow(img, dx=3, dy=3, blur=0.0, grow=0):
    """Expand canvas by dx,dy and return (img, shadow_mask)."""
    w, h = img.size
    big = Image.new('RGBA', (w + abs(dx), h + abs(dy)), (0, 0, 0, 0))
    ox, oy = (0 if dx >= 0 else -dx), (0 if dy >= 0 else -dy)
    big.paste(img, (ox, oy))
    a = img.split()[3]
    sh = Image.new('L', big.size, 0)
    sh.paste(a, (ox + dx, oy + dy))
    if grow:
        sh = sh.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    if blur:
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
    return big, sh


def sheet(frames, cols=None):
    """Combine equal-size frames (img, shadow) into a sheet left-to-right (cols per row)."""
    fw = max(f[0].width for f in frames)
    fh = max(f[0].height for f in frames)
    cols = cols or len(frames)
    rows = (len(frames) + cols - 1) // cols
    im = Image.new('RGBA', (fw * cols, fh * rows), (0, 0, 0, 0))
    sh = Image.new('L', im.size, 0)
    for i, (f, s) in enumerate(frames):
        x, y = (i % cols) * fw, (i // cols) * fh
        im.paste(f, (x, y))
        if s is not None:
            sh.paste(s, (x, y))
    return im, sh, fw, fh


def noise(h, w, amp):
    return _rng.normal(0, amp, (h, w))
