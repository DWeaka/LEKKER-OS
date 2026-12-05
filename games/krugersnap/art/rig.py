"""Tiny 2D 'rig' for drawing shaded, outlined, stylised animals at 4x and downsampling.
Each body part is drawn as its own mask, filled, patterned, bevel-shaded (soft 3D volume lit by a
low golden sun from the upper left) and composited. A dark outline is added around the whole sprite.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4
LIGHT = np.array([-0.55, -0.7, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Drawer:
    """Draw helpers in output-pixel coordinates (floats) onto a 4x ImageDraw."""

    def __init__(self, d, fill=255):
        self.d, self.fill = d, fill

    def _f(self, fill):
        return self.fill if fill is None else fill

    def ell(self, cx, cy, rx, ry, fill=None):
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=self._f(fill))

    def rell(self, cx, cy, rx, ry, ang, fill=None, n=40):
        """rotated ellipse, ang in degrees"""
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        self.poly(pts, fill)

    def poly(self, pts, fill=None):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=self._f(fill))

    def circ(self, cx, cy, r, fill=None):
        self.ell(cx, cy, r, r, fill)

    def limb(self, pts, widths, fill=None):
        """tapered polyline with round joints"""
        f = self._f(fill)
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            w0, w1 = widths[i] / 2, widths[i + 1] / 2
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) or 1e-6
            nx, ny = -dy / L, dx / L
            self.poly([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1),
                       (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)], f)
        for (x, y), w in zip(pts, widths):
            self.circ(x, y, w / 2, f)

    def curve(self, pts, widths, fill=None, steps=10):
        """smooth Catmull-Rom curve through pts with interpolated widths"""
        P = [pts[0]] + list(pts) + [pts[-1]]
        out, ws = [], []
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            for k in range(steps):
                t = k / steps
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                out.append((x, y))
                ws.append(widths[i - 1] + (widths[i] - widths[i - 1]) * t)
        out.append(pts[-1])
        ws.append(widths[-1])
        self.limb(out, ws, fill)

    def line(self, pts, w, fill=None):
        self.d.line([(x * S, y * S) for x, y in pts], fill=self._f(fill), width=max(1, int(w * S)), joint='curve')


def ik(ax, ay, fx, fy, l1, l2, bend):
    """2-bone IK: returns knee point. bend=+1 joint points forward (+x), -1 backward."""
    dx, dy = fx - ax, fy - ay
    d = math.hypot(dx, dy)
    d = max(1e-3, min(d, l1 + l2 - 1e-3))
    a = math.atan2(dy, dx)
    cb = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    B = math.acos(max(-1, min(1, cb)))
    k1 = (ax + l1 * math.cos(a + B), ay + l1 * math.sin(a + B))
    k2 = (ax + l1 * math.cos(a - B), ay + l1 * math.sin(a - B))
    return k1 if (k1[0] - k2[0]) * bend > 0 else k2


def foot_reach(ax, ay, fx, fy, l1, l2):
    dx, dy = fx - ax, fy - ay
    d = math.hypot(dx, dy)
    if d > l1 + l2 - 0.05:
        s = (l1 + l2 - 0.05) / d
        return ax + dx * s, ay + dy * s
    return fx, fy


class Sprite:
    def __init__(self, w, h, outline=(38, 26, 18)):
        self.w, self.h = w, h
        self.img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        self.outline = outline
        self.eye = None
        self.anchor = (w / 2, h - 2)

    def part(self, shape, color, pattern=None, shade=0.6, blur=2.2, rim=(255, 214, 140), rim_amt=0.35,
             grad=0.18, alpha_mask=None):
        size = self.img.size
        m = Image.new('L', size, 0)
        shape(Drawer(ImageDraw.Draw(m)))
        if alpha_mask is not None:
            m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(alpha_mask)).astype(np.uint8))
        bbox = m.getbbox()
        if not bbox:
            return
        layer = Image.new('RGBA', size, tuple(color[:3]) + (255,))
        if pattern:
            pl = Image.new('RGBA', size, (0, 0, 0, 0))
            pattern(Drawer(ImageDraw.Draw(pl), (0, 0, 0, 255)))
            layer.alpha_composite(pl)
        arr = np.asarray(layer).astype(np.float32)
        a = np.asarray(m).astype(np.float32) / 255.0
        b = np.asarray(m.filter(ImageFilter.GaussianBlur(blur * S))).astype(np.float32) / 255.0
        gy, gx = np.gradient(b)
        k = 2.6 * blur * S
        nx, ny, nz = -gx * k, -gy * k, np.ones_like(b)
        nl = np.sqrt(nx * nx + ny * ny + nz * nz)
        dot = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / nl
        f = 1.0 + shade * (dot - LIGHT[2])
        # vertical gradient across the part's own bbox (top lighter, bottom darker)
        y0, y1 = bbox[1], bbox[3]
        ys = (np.arange(size[1], dtype=np.float32) - y0) / max(1, (y1 - y0))
        f = f * (1.0 + grad * (0.5 - np.clip(ys, 0, 1)))[:, None]
        rgb = arr[..., :3] * f[..., None]
        # warm rim light on lit edges
        rimw = np.clip((dot - 0.86) * 6.0, 0, 1) * rim_amt
        rgb = rgb * (1 - rimw[..., None]) + np.array(rim, np.float32) * rimw[..., None]
        out = np.dstack([np.clip(rgb, 0, 255), a * (arr[..., 3] / 255.0) * 255]).astype(np.uint8)
        self.img.alpha_composite(Image.fromarray(out, 'RGBA'))

    def flat(self, shape, color):
        """unshaded detail (eyes, stripes on top, teeth...)"""
        pl = Image.new('RGBA', self.img.size, (0, 0, 0, 0))
        shape(Drawer(ImageDraw.Draw(pl), tuple(color[:3]) + (255,)))
        self.img.alpha_composite(pl)

    def finish(self, scale=1.0, outline_px=1.0):
        im = self.img
        a = im.split()[3]
        k = int(outline_px * S) * 2 + 1
        dil = a.point(lambda v: 255 if v > 100 else 0).filter(ImageFilter.MaxFilter(k))
        base = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ol = Image.new('RGBA', im.size, tuple(self.outline) + (255,))
        base.paste(ol, (0, 0), dil)
        base.alpha_composite(im)
        w, h = max(1, round(self.w * scale)), max(1, round(self.h * scale))
        small = base.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
        # harden alpha
        arr = np.asarray(small).copy()
        arr[..., 3] = np.where(arr[..., 3] >= 120, 255, 0)
        small = Image.fromarray(arr, 'RGBA')
        bb = small.getbbox() or (0, 0, 1, 1)
        crop = small.crop(bb)
        ax = self.anchor[0] * scale - bb[0]
        ay = self.anchor[1] * scale - bb[1]
        eye = None
        if self.eye:
            eye = (self.eye[0] * scale - bb[0], self.eye[1] * scale - bb[1])
        return crop, (ax, ay), eye
