"""DS 3D geometry-engine display lists (packed GXFIFO commands) for glCallList().

Coordinates: GL units. World: 1 GL unit = 32 track texels. Models (racers.py etc.) are in sprite pixels:
1 px = 1/4 texel = 1/128 GL unit. Model axes x right, y forward, z up  ->  GL X = x, Y = z, Z = -y.
"""
import math
import struct

CMD_NOP, CMD_COLOR, CMD_NORMAL, CMD_TEXCOORD, CMD_VTX16, CMD_VTX10 = 0x00, 0x20, 0x21, 0x22, 0x23, 0x24
CMD_POLYFMT, CMD_DIFAMB, CMD_BEGIN = 0x29, 0x30, 0x40
NPARAMS = {CMD_VTX10: 1, CMD_NOP: 0, CMD_COLOR: 1, CMD_NORMAL: 1, CMD_TEXCOORD: 1, CMD_VTX16: 2, CMD_POLYFMT: 1, CMD_DIFAMB: 1,
           CMD_BEGIN: 1}
TRIS, QUADS, TRI_STRIP, QUAD_STRIP = 0, 1, 2, 3


def rgb15(c):
    r, g, b = [max(0, min(255, int(v))) for v in c[:3]]
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def f412(v):
    i = int(round(v * 4096))
    if not -32768 <= i <= 32767:
        raise ValueError(f'vertex coordinate {v} out of v16 range')
    return i & 0xFFFF


def n10(v):
    i = int(round(max(-1.0, min(0.998, v)) * 512))
    return i & 0x3FF


def f46(v):
    i = int(round(v * 64))
    if not -512 <= i <= 511:
        raise ValueError(f'vertex coordinate {v} out of v10 range')
    return i & 0x3FF


class GX:
    def __init__(self, v10=False):
        self.v10 = v10
        self.cmds = []
        self.polys = 0
        self._col = None
        self._mat = None
        self._prim = None
        self._nv = 0

    def begin(self, prim):
        self.cmds.append((CMD_BEGIN, [prim]))
        self._prim = prim
        self._nv = 0

    def color(self, c):
        v = rgb15(c)
        if v != self._col:
            self.cmds.append((CMD_COLOR, [v]))
            self._col = v

    def material(self, dif, amb):
        v = rgb15(dif) | 0x8000 | (rgb15(amb) << 16)
        if v != self._mat:
            self.cmds.append((CMD_DIFAMB, [v]))
            self._mat = v

    def normal(self, n):
        self.cmds.append((CMD_NORMAL, [n10(n[0]) | (n10(n[1]) << 10) | (n10(n[2]) << 20)]))

    def tex(self, s, t):
        """texel coordinates"""
        si = int(round(s * 16)) & 0xFFFF
        ti = int(round(t * 16)) & 0xFFFF
        self.cmds.append((CMD_TEXCOORD, [si | (ti << 16)]))

    def vtx(self, x, y, z):
        if self.v10:
            self.cmds.append((CMD_VTX10, [f46(x) | (f46(y) << 10) | (f46(z) << 20)]))
        else:
            self.cmds.append((CMD_VTX16, [f412(x) | (f412(y) << 16), f412(z)]))
        self._nv += 1
        p = self._prim
        if p == TRIS and self._nv % 3 == 0:
            self.polys += 1
        elif p == QUADS and self._nv % 4 == 0:
            self.polys += 1
        elif p == TRI_STRIP and self._nv >= 3:
            self.polys += 1
        elif p == QUAD_STRIP and self._nv >= 4 and self._nv % 2 == 0:
            self.polys += 1

    def pack(self):
        """-> bytes: u32 count, then packed words (glCallList format)."""
        words = []
        cmds = self.cmds
        for g in range(0, len(cmds), 4):
            grp = cmds[g:g + 4]
            ids = [c[0] for c in grp] + [CMD_NOP] * (4 - len(grp))
            words.append(ids[0] | (ids[1] << 8) | (ids[2] << 16) | (ids[3] << 24))
            nparam = 0
            for c in grp:
                words.extend(c[1])
                nparam += len(c[1])
            if nparam == 0:
                words.append(0)
        if not words:
            words = [0, 0]
        return struct.pack('<I', len(words)) + struct.pack('<%dI' % len(words), *words)


# ------------------------------------------------------------------ r3d meshes -> lit display lists
def _face_normal(V, idx, center, pc):
    A, B, C = V[idx[0]], V[idx[1]], V[idx[2]]
    ux, uy, uz = B[0] - A[0], B[1] - A[1], B[2] - A[2]
    vx, vy, vz = C[0] - A[0], C[1] - A[1], C[2] - A[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    if len(idx) == 4 and nx * nx + ny * ny + nz * nz < 1e-12:     # degenerate first triangle of a quad
        D = V[idx[3]]
        vx, vy, vz = D[0] - A[0], D[1] - A[1], D[2] - A[2]
        ux, uy, uz = C[0] - A[0], C[1] - A[1], C[2] - A[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    L = math.sqrt(nx * nx + ny * ny + nz * nz)
    if L < 1e-9:
        return None, False
    nx, ny, nz = nx / L, ny / L, nz / L
    P = [V[i] for i in idx]
    cx, cy, cz = [sum(p[k] for p in P) / len(P) for k in range(3)]
    flip = False
    if (cx - pc[0]) * nx + (cy - pc[1]) * ny + (cz - pc[2]) * nz < 0:
        nx, ny, nz = -nx, -ny, -nz
        flip = True
    if center is not None:
        rx, ry, rz = cx - center[0], cy - center[1], cz - center[2]
        rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1
        nx, ny, nz = rx / rl, ry / rl, rz / rl
    return (nx, ny, nz), flip


def mesh_to_gx(mesh, scale=1 / 128.0, skip_parts=(99,), amb=0.45, yoff=0.0, cull_down=True):
    """Flat-shaded, lit quads + triangles (wound counter-clockwise from outside). Returns GX object."""
    g = GX()
    V = mesh.v
    for prim, faces in ((QUADS, [(f[:4], f[4], f[5], f[6], f[7]) for f in mesh.q]),
                        (TRIS, [(f[:3], f[3], f[4], f[5], f[6]) for f in mesh.f])):
        if not faces:
            continue
        g.begin(prim)
        g._mat = None
        for idx, color, part, center, pc in faces:
            if part in skip_parts:
                continue
            n, flip = _face_normal(V, idx, center, pc)
            if n is None:
                continue
            if cull_down and n[2] < -0.85:      # faces pointing at the ground are never seen
                continue
            order = list(idx)
            if flip:
                order = order[::-1]
            g.material(color, tuple(v * amb for v in color))
            g.normal((n[0], n[2], -n[1]))
            for i in order:
                P = V[i]
                g.vtx(P[0] * scale, P[2] * scale + yoff, -P[1] * scale)
    return g
