"""Lekker Kart 3D models -> DS display lists (lit, flat shaded).
data/kart<r>_<lod>.bin (lod 0 near / 1 mid / 2 far), data/m_<name>.bin for props and animals."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'tools'))
DATA = os.path.join(os.path.dirname(HERE), 'data')

import racers  # noqa: E402
import props  # noqa: E402
from gx import mesh_to_gx  # noqa: E402
from r3d import Mesh  # noqa: E402

LODS = [(0.5, (99,)), (0.35, (99, 6, 7, 10)), (0.25, (99, 4, 6, 7, 10))]


def save(g, name):
    with open(os.path.join(DATA, name + '.bin'), 'wb') as f:
        f.write(g.pack())
    return g.polys


def mielie():
    m = Mesh(0.6)
    m.sphere((0, 0, 6), 7, (250, 210, 50), part=1, scale=(0.55, 1.0, 0.55))
    for s in (-1, 1):
        m.box((s * 3, -3, 6), (2, 10, 5), (90, 170, 60), part=2, top=(0.3, 0.6))
    return m


def hadeda(flap):
    m = Mesh(0.6)
    body = (120, 110, 96)
    m.sphere((0, 0, 0), 5, body, part=1, scale=(0.8, 1.3, 0.8))
    m.sphere((0, 6.5, 3), 2.8, (100, 92, 80), part=2)
    m.cyl((0, 11, 2), 0.8, 9, (60, 50, 40), 'y', 6, part=3, r2=0.4)
    m.box((0, -7, 0), (3, 5, 1), body, part=1)
    for s in (-1, 1):
        a = math.radians(flap)
        m.box((s * 7 * math.cos(a), 0, 1 + 7 * math.sin(a) * 1), (12, 7, 1), (96, 120, 100), part=4)
    return m


def main():
    report = []
    for r, (name, fn) in enumerate(racers.RACERS):
        row = []
        for lod, (det, skip) in enumerate(LODS):
            racers.DETAIL = det
            m, _ = fn()
            row.append(save(mesh_to_gx(m, skip_parts=skip), f'kart{r}_{lod}'))
        report.append((name, row))
    racers.DETAIL = 1.0
    e, sp, cw = props.animal_meshes()
    for nm, m in (('elephant', e), ('sheep', sp), ('cow', cw)):
        m.detail = 0.5
    # re-tessellate animals at lower detail by rebuilding with a low-detail Mesh class
    import r3d
    old = r3d.Mesh.__init__

    def low_init(self, detail=0.45):
        old(self, 0.45)
    r3d.Mesh.__init__ = low_init
    props.Mesh = r3d.Mesh
    e, sp, cw = props.animal_meshes()
    r3d.Mesh.__init__ = old
    for nm, m in (('elephant', e), ('sheep', sp), ('cow', cw)):
        report.append((nm, [save(mesh_to_gx(m), 'm_' + nm)]))
    report.append(('mielie', [save(mesh_to_gx(mielie()), 'm_mielie')]))
    for k, f in enumerate((35, 5, -25)):
        report.append((f'hadeda{k}', [save(mesh_to_gx(hadeda(f)), f'm_hadeda{k}')]))
    for n, row in report:
        print(f'{n:12s}', row)


if __name__ == '__main__':
    main()
