"""Lekker Studios asset helpers (Python 3 + Pillow).

Image .bin format (read by lk_img() in the engine):
    u16 width, u16 height, then width*height u16 pixels, BGR555 with bit15 = opaque.
    Fully transparent pixels are 0x0000. Alpha is 1-bit (threshold 128).

Font .bin format (read by the engine):
    u8 'LKF1'[4], u8 height, u8 baseline, u16 reserved,
    95 glyph records for ASCII 32..126: {u8 adv, u8 w, u8 h, s8 xoff, s8 yoff, u8 pad, u16 dataOffset}
    then coverage bytes (0..4 per pixel) for all glyphs.
"""
import os
import struct
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')

# ---- South African palette (RGB) ----
SA_GREEN = (0, 119, 73)      # flag green
SA_GOLD = (255, 184, 28)     # flag gold
SA_RED = (224, 60, 49)
SA_BLUE = (0, 20, 137)
SA_BLACK = (12, 12, 12)
SA_WHITE = (250, 250, 247)
SPRINGBOK_GREEN = (0, 97, 55)
SAVANNA = (226, 168, 76)
SUNSET = (255, 120, 40)
SKY_DAY = (90, 180, 240)


def font(weight='Bold', size=16):
    return ImageFont.truetype(os.path.join(FONTS, f'Poppins-{weight}.ttf'), size)


def to555(r, g, b):
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def save_img_bin(img, path, alpha_threshold=128):
    """Save a PIL image (any mode) as engine .bin (BGR555 + 1-bit alpha)."""
    img = img.convert('RGBA')
    w, h = img.size
    out = bytearray(struct.pack('<HH', w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            v = (to555(r, g, b) | 0x8000) if a >= alpha_threshold else 0
            out += struct.pack('<H', v)
    # pad to 4 bytes (bin2s alignment friendliness)
    while len(out) % 4:
        out += b'\0'
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(out)
    return path


def ds_preview(img):
    """Return what the DS will actually show (15-bit colour, 1-bit alpha)."""
    img = img.convert('RGBA')
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r & 0xF8, g & 0xF8, b & 0xF8, 255 if a >= 128 else 0)
    return img


# extra letters after ASCII - must match LK_EXTRA in engine/lekker.c
# Afrikaans accents, s-caron (Sepedi / Setswana / Sesotho) and the Tshivenda letters (built from base + mark)
FONT_EXTRA = ('ÁÄÈÉÊËÎÏÓÔÖÚÛÜ'
              'áäèéêëíîïóôöúûü'
              'ŠšḒḓḼḽṄṅṊṋṰṱ')
# letters Poppins lacks: (base letter, mark) - 'cb' = circumflex below, 'da' = dot above
COMPOSED = {0x1e12: ('D', 'cb'), 0x1e13: ('d', 'cb'), 0x1e3c: ('L', 'cb'), 0x1e3d: ('l', 'cb'),
            0x1e44: ('N', 'da'), 0x1e45: ('n', 'da'), 0x1e4a: ('N', 'cb'), 0x1e4b: ('n', 'cb'),
            0x1e70: ('T', 'cb'), 0x1e71: ('t', 'cb')}


def _glyph_big(fbig, c, size, S):
    """L image of glyph c at S x scale, plus its top-left in text coordinates (relative to the draw origin)."""
    base, mark = COMPOSED.get(c, (chr(c), None))
    pad = size * S
    bb = fbig.getbbox(base)
    if bb is None or bb[2] <= bb[0]:
        return None, 0, 0
    W, H = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    ox, oy = pad - bb[0], pad - bb[1]
    d.text((ox, oy), base, font=fbig, fill=255)
    if mark:
        asc = fbig.getmetrics()[0]
        cx = ox + (bb[0] + bb[2]) / 2
        u = size * S / 11.0
        if mark == 'cb':      # circumflex below the baseline
            y = oy + asc + 1.2 * u
            d.line([(cx - 2.4 * u, y + 2.2 * u), (cx, y), (cx + 2.4 * u, y + 2.2 * u)], fill=255, width=max(1, int(1.3 * u)))
        else:                 # dot above
            y = oy + bb[1] - 3.2 * u
            d.ellipse([cx - 1.3 * u, y - 1.3 * u, cx + 1.3 * u, y + 1.3 * u], fill=255)
    tb = im.getbbox()
    if tb is None:
        return None, 0, 0
    return im.crop(tb), tb[0] - ox, tb[1] - oy


def make_font_bin(path, weight, size, chars=tuple(range(32, 127)) + tuple(ord(c) for c in FONT_EXTRA)):
    """ASCII 32..126 then FONT_EXTRA. 4-bit coverage, 2 px per byte, 24-bit offsets (LKF2)."""
    f = font(weight, size)
    ascent, descent = f.getmetrics()
    height = ascent + descent
    recs, data = [], bytearray()
    S = 4  # supersample for 5-level coverage
    fbig = font(weight, size * S)
    for c in chars:
        base = COMPOSED.get(c, (chr(c),))[0]
        adv = int(round(f.getlength(base)))
        g, bx, by = _glyph_big(fbig, c, size, S)
        if g is None:
            recs.append((adv, 0, 0, 0, 0, len(data)))
            continue
        # snap to the output pixel grid
        gx0, gy0 = bx // S, by // S
        gx1, gy1 = -(-(bx + g.width) // S), -(-(by + g.height) // S)
        w, h = gx1 - gx0, gy1 - gy0
        im = Image.new('L', (w * S, h * S), 0)
        im.paste(g, (bx - gx0 * S, by - gy0 * S))
        small = im.resize((w, h), Image.BOX)
        off = len(data)
        cov = [min(4, (v * 4 + 127) // 255) for v in small.getdata()]
        cov += [0] * (len(cov) & 1)
        for k in range(0, len(cov), 2):   # 2 pixels per byte (low nibble first)
            data.append(cov[k] | (cov[k + 1] << 4))
        recs.append((adv, w, h, gx0, gy0, off))
    out = bytearray(b'LKF2' + struct.pack('<BBH', height, ascent, len(recs)))
    for adv, w, h, xo, yo, off in recs:
        out += struct.pack('<BBBbbBH', adv, w, h, xo, yo, off >> 16, off & 0xFFFF)
    out += data
    while len(out) % 4:
        out += b'\0'
    with open(path, 'wb') as fh:
        fh.write(out)
    return path


def save_icon_bmp(img, path):
    """Save a 32x32 menu icon as a 4bpp (16-colour) BMP for ndstool. Index 0 = transparent (magenta)."""
    img = img.convert('RGBA').resize((32, 32), Image.LANCZOS)
    alpha = img.split()[3]
    q = img.convert('RGB').quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[:45]
    colors = [(255, 0, 255)] + [tuple(pal[i * 3:i * 3 + 3]) for i in range(15)]
    qp, ap = q.load(), alpha.load()
    idx = [[0 if ap[x, y] < 128 else qp[x, y] + 1 for x in range(32)] for y in range(32)]
    rowbytes = 16
    pixdata = bytearray()
    for y in range(31, -1, -1):
        for x in range(0, 32, 2):
            pixdata.append((idx[y][x] << 4) | idx[y][x + 1])
    paldata = bytearray()
    for r, g, b in colors:
        paldata += bytes([b, g, r, 0])
    off = 14 + 40 + len(paldata)
    hdr = b'BM' + struct.pack('<IHHI', off + len(pixdata), 0, 0, off)
    info = struct.pack('<IiiHHIIiiII', 40, 32, 32, 1, 4, 0, len(pixdata), 2835, 2835, 16, 16)
    with open(path, 'wb') as f:
        f.write(hdr + info + paldata + pixdata)
    return path


# ---------- drawing helpers for procedural art ----------
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def vgrad(w, h, stops):
    """Vertical gradient. stops = [(t, (r,g,b)), ...] t in 0..1"""
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                c = lerp(c0, c1, (t - t0) / max(1e-6, t1 - t0))
                break
        else:
            c = stops[-1][1]
        d.line([(0, y), (w, y)], fill=c)
    return im


def glow(base, box, color, alpha=120, blur=12):
    L = Image.new('RGBA', base.size, (0, 0, 0, 0))
    ImageDraw.Draw(L).ellipse(box, fill=tuple(color) + (alpha,))
    base.alpha_composite(L.filter(ImageFilter.GaussianBlur(blur)))
    return base


def supersample(w, h, draw_fn, scale=4, mode='RGBA'):
    """Draw with draw_fn(draw, s) at s x resolution, return antialiased w x h image."""
    big = Image.new(mode, (w * scale, h * scale), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(big), scale)
    return big.resize((w, h), Image.LANCZOS)


def outline_text(d, xy, text, fnt, fill, outline=(0, 0, 0), width=2, anchor='la'):
    x, y = xy
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if dx * dx + dy * dy <= width * width:
                d.text((x + dx, y + dy), text, font=fnt, fill=outline, anchor=anchor)
    d.text((x, y), text, font=fnt, fill=fill, anchor=anchor)


def sa_flag_stripe(w, h):
    """Horizontal band in SA flag colours (a stylised nod, not the flag itself)."""
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    bands = [SA_RED, SA_WHITE, SA_GREEN, SA_GOLD, SA_BLACK, SA_GOLD, SA_GREEN, SA_WHITE, SA_BLUE]
    weights = [3, 1, 4, 1, 2, 1, 4, 1, 3]
    tot = sum(weights)
    y = 0
    for c, wgt in zip(bands, weights):
        hh = round(h * wgt / tot)
        d.rectangle([0, y, w, y + hh], fill=c)
        y += hh
    return im
