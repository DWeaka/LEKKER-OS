"""8-bit sprite sheets for Lekker Kart (read by sheet_load() in source/render.c).

.bin layout (little endian):
  u16 n, cw, ch, ncol, ay, pad     (ay = pixels from canvas bottom up to the ground anchor)
  u16 pal[ncol]                    (BGR555 | 0x8000; index 0 = transparent)
  pad to 4 bytes
  n x {u8 x, y, w, h; u32 off}     trimmed frame rectangles inside the canvas, offset into pixel data
  u8 pixels[]
Panorama .bin: u16 w, h; u16 pal[256]; RLE rows of (u8 count, u8 index) pairs
"""
import os
import struct

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)


def c555(r, g, b):
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) | 0x8000


def quantize(frames, ncol=255):
    """Quantize a list of RGBA frames to one shared palette. Returns (palette list, index arrays)."""
    ws = [f.width for f in frames]
    H = max(f.height for f in frames)
    big = Image.new('RGBA', (sum(ws), H), (0, 0, 0, 0))
    x = 0
    for f in frames:
        big.paste(f, (x, 0))
        x += f.width
    a = np.array(big)
    opaque = a[..., 3] >= 128
    rgb = Image.fromarray(a[..., :3])
    # quantize only the opaque pixels (put them on one row)
    pix = a[..., :3][opaque]
    if len(pix) == 0:
        return [(0, 0, 0)], [np.zeros((f.height, f.width), np.uint8) for f in frames]
    strip = Image.fromarray(pix.reshape(1, -1, 3).astype(np.uint8))
    n = min(ncol, len(np.unique(pix.reshape(-1, 3), axis=0)))
    q = strip.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[:n * 3]
    pal = [tuple(pal[i * 3:i * 3 + 3]) for i in range(n)]
    qi = np.array(q).reshape(-1) + 1
    idx = np.zeros(a.shape[:2], np.uint8)
    idx[opaque] = qi
    out = []
    x = 0
    for f in frames:
        sub = np.zeros((f.height, f.width), np.uint8)
        sub[:, :] = idx[:f.height, x:x + f.width]
        out.append(sub)
        x += f.width
    return pal, out
    _ = rgb


def save_sheet(frames, name, anchor_y=0, ncol=255):
    cw, ch = frames[0].size
    pal, idxs = quantize(frames, ncol)
    out = bytearray(struct.pack('<HHHHHH', len(frames), cw, ch, len(pal) + 1, anchor_y, 0))
    out += struct.pack('<H', 0)
    for r, g, b in pal:
        out += struct.pack('<H', c555(r, g, b))
    while len(out) % 4:
        out += b'\0'
    recs = bytearray()
    px = bytearray()
    for ix in idxs:
        ys, xs = np.nonzero(ix)
        if len(xs) == 0:
            recs += struct.pack('<BBBBI', 0, 0, 0, 0, len(px))
            continue
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        recs += struct.pack('<BBBBI', x0, y0, x1 - x0, y1 - y0, len(px))
        px += ix[y0:y1, x0:x1].astype(np.uint8).tobytes()
    out += recs + px
    while len(out) % 4:
        out += b'\0'
    with open(os.path.join(DATA, name + '.bin'), 'wb') as f:
        f.write(out)
    return len(out)


def save_pano(img, name):
    """Panorama: RGBA (alpha 0 = sky shows through), any width; 255 colours."""
    pal, (ix,) = quantize([img], 255)
    w, h = img.size
    out = bytearray(struct.pack('<HH', w, h))
    full = [(0, 0, 0)] + pal + [(0, 0, 0)] * (255 - len(pal))
    for i, (r, g, b) in enumerate(full[:256]):
        out += struct.pack('<H', c555(r, g, b) if i else 0)
    # run-length rows: (count 1..255, index) pairs; runs never cross rows
    for y in range(h):
        row = ix[y]
        x = 0
        while x < w:
            v = row[x]
            n = 1
            while x + n < w and row[x + n] == v and n < 255:
                n += 1
            out += bytes([n, int(v)])
            x += n
    while len(out) % 4:
        out += b'\0'
    with open(os.path.join(DATA, name + '.bin'), 'wb') as f:
        f.write(out)
    return len(out)
