"""Tiny flat-shaded 3D renderer for Lekker Kart sprites (vehicles, drivers, items).

Models are built from boxes, cylinders and spheres in "sprite pixel" units:
x = right, y = forward, z = up. Rendered orthographically from behind/above at any yaw, supersampled,
then given a cartoon outline. Output: RGBA PIL images.
"""
import math

import numpy as np
from PIL import Image

OUTLINE = (34, 22, 30)


class Mesh:
    def __init__(self, detail=1.0):
        self.v = []      # vertices
        self.f = []      # (i, j, k, color, part, smooth_center or None, primitive_centre)
        self.q = []      # quads (i, j, k, l, color, part, smooth_center or None, primitive_centre)
        self.detail = detail

    def tris(self):
        """all faces as triangles (quads split)"""
        out = list(self.f)
        for (a, b, c, d, col, part, cen, pc) in self.q:
            out.append((a, b, c, col, part, cen, pc))
            out.append((a, c, d, col, part, cen, pc))
        return out

    def _addq(self, verts, quads, color, part, center=None, pc=None):
        base = len(self.v)
        self.v.extend(verts)
        if pc is None:
            pc = tuple(sum(v[k] for v in verts) / len(verts) for k in range(3))
        for f in quads:
            self.q.append((f[0] + base, f[1] + base, f[2] + base, f[3] + base, color, part, center, pc))

    def _add(self, verts, faces, color, part, center=None, pc=None):
        base = len(self.v)
        self.v.extend(verts)
        if pc is None:
            pc = tuple(sum(v[k] for v in verts) / len(verts) for k in range(3))
        for f in faces:
            self.f.append((f[0] + base, f[1] + base, f[2] + base, color, part, center, pc))

    def box(self, c, s, color, part=0, top=(1.0, 1.0), topoff=(0, 0), bot=(1.0, 1.0)):
        """centre c=(x,y,z), size s=(w,l,h); top/bot scale the top/bottom faces (tapers), topoff shifts top."""
        cx, cy, cz = c
        w, l, h = s[0] / 2, s[1] / 2, s[2] / 2
        V = []
        for zz, sc, off in ((-h, bot, (0, 0)), (h, top, topoff)):
            for yy in (-l, l):
                for xx in (-w, w):
                    V.append((cx + xx * sc[0] + off[0], cy + yy * sc[1] + off[1], cz + zz))
        # 0:-x-y-z 1:+x-y-z 2:-x+y-z 3:+x+y-z 4..7 same on top
        Q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        self._addq(V, Q, color, part)

    def cyl(self, c, r, length, color, axis='x', n=14, part=0, r2=None, capcolor=None):
        """cylinder (or frustum when r2 is given) centred at c along axis."""
        cx, cy, cz = c
        r2 = r if r2 is None else r2
        n = max(5, int(round(n * self.detail)))
        V = []
        for end, rr in ((-length / 2, r), (length / 2, r2)):
            for k in range(n):
                a = 2 * math.pi * k / n
                p, q = math.cos(a) * rr, math.sin(a) * rr
                if axis == 'x':
                    V.append((cx + end, cy + p, cz + q))
                elif axis == 'y':
                    V.append((cx + p, cy + end, cz + q))
                else:
                    V.append((cx + p, cy + q, cz + end))
        V.append((cx - length / 2 if axis == 'x' else cx, cy - length / 2 if axis == 'y' else cy,
                  cz - length / 2 if axis == 'z' else cz))
        V.append((cx + length / 2 if axis == 'x' else cx, cy + length / 2 if axis == 'y' else cy,
                  cz + length / 2 if axis == 'z' else cz))
        base = len(self.v)
        self.v.extend(V)
        for k in range(n):
            a, b = k, (k + 1) % n
            self.q.append((a + base, b + base, n + b + base, n + a + base, color, part, None, (cx, cy, cz)))
        cc = capcolor if capcolor is not None else color
        # caps as quad fans (fewer polygons on the DS): (0, i, i+1, i+2)
        for ring, rev in ((0, True), (n, False)):
            i = 1
            while i + 1 < n:
                idx = [ring + 0, ring + i, ring + i + 1, ring + min(i + 2, n - 1)]
                if idx[3] == idx[2]:
                    tri = [idx[0], idx[1], idx[2]]
                    if rev:
                        tri = tri[::-1]
                    self.f.append((tri[0] + base, tri[1] + base, tri[2] + base, cc, part, None, (cx, cy, cz)))
                else:
                    if rev:
                        idx = idx[::-1]
                    self.q.append((idx[0] + base, idx[1] + base, idx[2] + base, idx[3] + base, cc, part, None,
                                   (cx, cy, cz)))
                i += 2

    def sphere(self, c, r, color, part=0, n=10, m=14, scale=(1, 1, 1)):
        cx, cy, cz = c
        n = max(3, int(round(n * self.detail)))
        m = max(5, int(round(m * self.detail)))
        V = []
        for i in range(n + 1):
            th = math.pi * i / n
            for j in range(m):
                ph = 2 * math.pi * j / m
                V.append((cx + r * scale[0] * math.sin(th) * math.cos(ph), cy + r * scale[1] * math.sin(th) * math.sin(ph),
                          cz + r * scale[2] * math.cos(th)))
        F, Q = [], []
        for i in range(n):
            for j in range(m):
                a = i * m + j
                b = i * m + (j + 1) % m
                c2 = (i + 1) * m + j
                d = (i + 1) * m + (j + 1) % m
                if i == 0:
                    F.append((a, c2, d))
                elif i == n - 1:
                    F.append((a, c2, b))
                else:
                    Q.append((a, c2, d, b))
        base = len(self.v)
        self._add(V, F, color, part, center=(cx, cy, cz))
        for f in Q:
            self.q.append((f[0] + base, f[1] + base, f[2] + base, f[3] + base, color, part, (cx, cy, cz), (cx, cy, cz)))

    def wheel(self, x, y, r, w, tyre=(34, 34, 38), hub=(190, 190, 198), z=None, part=9):
        z = r if z is None else z
        self.cyl((x, y, z), r, w, tyre, 'x', 16, part=part)
        side = 1 if x > 0 else -1
        self.cyl((x + side * (w / 2 + 0.3), y, z), r * 0.5, 0.8, hub, 'x', 12, part=part + 1)

    def shadow(self, w, l, z=0.2):
        start = len(self.v)
        self.cyl((0, 0, z), 1, 0.2, (40, 40, 46), 'z', 20, part=99)
        # scale the last cylinder into an ellipse
        for i in range(start, len(self.v)):
            x, y, zz = self.v[i]
            self.v[i] = (x * w / 2, y * l / 2, zz)


def render(mesh, yaw_deg, pitch_deg=28, size=(72, 60), anchor=(36, 46), ss=3, light=(-0.45, -0.35, 0.82),
           outline=True, inner=True, unit=1.0):
    """Render mesh. yaw: vehicle turned clockwise (to the right) seen from behind. anchor = where (0,0,0) lands."""
    W, H = size[0] * ss, size[1] * ss
    V = np.array(mesh.v, dtype=np.float64) * unit
    th = math.radians(yaw_deg)
    ct, st = math.cos(th), math.sin(th)
    x = V[:, 0] * ct + V[:, 1] * st
    y = -V[:, 0] * st + V[:, 1] * ct
    z = V[:, 2]
    ph = math.radians(pitch_deg)
    depth = y * math.cos(ph) - z * math.sin(ph)
    up = z * math.cos(ph) + y * math.sin(ph)
    sx = (anchor[0] + x) * ss
    sy = (anchor[1] - up) * ss
    L = np.array(light, dtype=np.float64)
    L /= np.linalg.norm(L)
    col = np.zeros((H, W, 3), np.float32)
    zb = np.full((H, W), 1e9, np.float32)
    idb = np.full((H, W), -1, np.int32)
    P = np.stack([x, y, z], 1)
    for (a, b, c, color, part, center, _pc) in mesh.tris():
        A, B, C = P[a], P[b], P[c]
        nrm = np.cross(B - A, C - A)
        nl = np.linalg.norm(nrm)
        if nl < 1e-9:
            continue
        nrm /= nl
        if center is not None:   # sphere: use radial normal for smoother look
            cc = np.array(center, dtype=np.float64) * unit
            cc = np.array([cc[0] * ct + cc[1] * st, -cc[0] * st + cc[1] * ct, cc[2]])
            rn = (A + B + C) / 3 - cc
            rl = np.linalg.norm(rn)
            if rl > 1e-9:
                nrm = rn / rl
        # view vector in model space: camera looks along +y rotated by pitch
        view = np.array([0, math.cos(ph), -math.sin(ph)])
        if np.dot(nrm, view) > 0 and part != 99:
            nrm = -nrm  # two-sided
        x0, y0 = sx[[a, b, c]], sy[[a, b, c]]
        d0 = depth[[a, b, c]]
        minx, maxx = int(max(0, np.floor(x0.min()))), int(min(W - 1, np.ceil(x0.max())))
        miny, maxy = int(max(0, np.floor(y0.min()))), int(min(H - 1, np.ceil(y0.max())))
        if minx > maxx or miny > maxy:
            continue
        gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
        den = (y0[1] - y0[2]) * (x0[0] - x0[2]) + (x0[2] - x0[1]) * (y0[0] - y0[2])
        if abs(den) < 1e-9:
            continue
        w0 = ((y0[1] - y0[2]) * (gx - x0[2]) + (x0[2] - x0[1]) * (gy - y0[2])) / den
        w1 = ((y0[2] - y0[0]) * (gx - x0[2]) + (x0[0] - x0[2]) * (gy - y0[2])) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        dd = w0 * d0[0] + w1 * d0[1] + w2 * d0[2]
        if part == 99:
            dd = dd + 1e5   # shadow always behind everything
        sub_z = zb[miny:maxy + 1, minx:maxx + 1]
        upd = m & (dd < sub_z)
        if not upd.any():
            continue
        lam = max(0.0, float(np.dot(nrm, L)))
        k = 0.62 + 0.48 * lam
        if part == 99:
            k = 1.0
        rgb = np.clip(np.array(color, dtype=np.float32) * k, 0, 255)
        sub_z[upd] = dd[upd]
        col[miny:maxy + 1, minx:maxx + 1][upd] = rgb
        idb[miny:maxy + 1, minx:maxx + 1][upd] = part
    # inner lines: id change with depth jump
    alpha = (idb >= 0).astype(np.float32)
    edge = np.zeros((H, W), np.float32)
    if inner:
        for dy, dx in ((0, 1), (1, 0)):
            a1 = idb[:H - dy, :W - dx]
            a2 = idb[dy:, dx:]
            z1 = zb[:H - dy, :W - dx]
            z2 = zb[dy:, dx:]
            e = (a1 >= 0) & (a2 >= 0) & (a1 != a2) & (np.abs(z1 - z2) > 1.5) & (a1 != 99) & (a2 != 99)
            edge[:H - dy, :W - dx] = np.maximum(edge[:H - dy, :W - dx], e)
    # downsample
    def ds(a):
        return a.reshape(size[1], ss, size[0], ss, *a.shape[2:]).mean(axis=(1, 3))
    A = ds(alpha)
    Cs = ds(col * alpha[..., None]) / np.maximum(A[..., None], 1e-6)
    E = ds(edge)
    Cs = Cs * (1 - 0.45 * np.clip(E * 2.2, 0, 1))[..., None]
    out = np.zeros((size[1], size[0], 4), np.uint8)
    solid = A >= 0.45
    out[..., :3] = np.clip(Cs, 0, 255).astype(np.uint8)
    out[..., 3] = np.where(solid, 255, 0)
    if outline:
        s = solid
        nb = np.zeros_like(s)
        nb[1:, :] |= s[:-1, :]
        nb[:-1, :] |= s[1:, :]
        nb[:, 1:] |= s[:, :-1]
        nb[:, :-1] |= s[:, 1:]
        ol = nb & ~s
        out[ol] = (*OUTLINE, 255)
    return Image.fromarray(out, 'RGBA')
