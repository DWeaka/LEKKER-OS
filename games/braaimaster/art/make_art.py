"""Build every image asset for Lekker Braai Master.
run:  python -I art/make_art.py [only-these-groups...]   groups: scenes coals food chars ui cover"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artlib import *  # noqa
import food
import chars
import scenes
import ui

groups = set(sys.argv[1:]) or {'scenes', 'coals', 'food', 'chars', 'ui', 'cover'}
os.makedirs(DATA, exist_ok=True)
os.makedirs(PREV, exist_ok=True)


def full(rgb):
    a = np.zeros(rgb.shape[:2] + (4,))
    a[..., :3] = np.clip(rgb, 0, 255)
    a[..., 3] = 255
    return down(a)


def sheet(frames, cw, ch, cols):
    rows = (len(frames) + cols - 1) // cols
    out = np.zeros((rows * ch, cols * cw, 4))
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        fh, fw = f.shape[:2]
        assert fw <= cw and fh <= ch, (fw, fh, cw, ch)
        ox, oy = c * cw + (cw - fw) // 2, r * ch + (ch - fh) // 2
        out[oy:oy + fh, ox:ox + fw] = f
    return out


cache = {}

if 'scenes' in groups or 'cover' in groups:
    yv = scenes.yard_variants()
    for k, v in yv.items():
        cache['top_' + k] = full(v)
    bv = scenes.braai_variants()
    for k, v in bv.items():
        cache['bot_' + k] = full(v)
    if 'scenes' in groups:
        for k in ('top_day', 'top_night', 'top_dark', 'bot_day', 'bot_night', 'bot_dark'):
            save(cache[k], k, scale=1, dither=True)

if 'coals' in groups or 'cover' in groups:
    cf = scenes.coal_frames()
    cache['coals'] = cf
    if 'coals' in groups:
        save(sheet(cf, scenes.GW, scenes.GH, 1), 'coals', scale=1, dither=True)

if 'food' in groups or 'cover' in groups:
    frames, icons, tray = [], [], []
    big = {}
    for name, fn, w, h in food.FOODS:
        for st in range(5):
            a4 = fn(st, w, h)
            if st == 2:
                big[name] = a4
            frames.append(down(a4))
        icons.append(fit(big[name], 22, 22))
        tray.append(fit(fn(0, w, h), 44, 30))
    pap = food.pap_bowl()
    icons.append(fit(pap, 22, 22))
    cache['food'] = frames
    cache['big'] = big
    if 'food' in groups:
        save(sheet(frames, 46, 42, 5), 'food', scale=2)
        save(sheet(icons, 22, 22, 6), 'icons', scale=3)
        save(sheet(tray, 44, 30, 5), 'tray', scale=2)

if 'chars' in groups or 'cover' in groups:
    gs = []
    for k in chars.GUESTS:
        for e, wk in (('neutral', False), ('happy', False), ('angry', False), ('neutral', True)):
            gs.append(down(chars.guest(k, e, wk)))
    cache['guests'] = gs
    if 'chars' in groups:
        save(sheet(gs, 36, 62, 4), 'guests', scale=2)
        dg = [down(chars.dog(p)) for p in ('lie', 'sit1', 'sit2', 'run1', 'run2')]
        save(sheet(dg, 48, 34, 1), 'dog', scale=2)
        save(sheet([down(chars.dog_peek(False)), down(chars.dog_peek(True))], 48, 40, 2), 'dogpeek', scale=2)

if 'ui' in groups or 'cover' in groups:
    lg = down(ui.logo())
    cache['logo'] = lg
    if 'ui' in groups:
        save(lg, 'logo', scale=2)
        save(down(ui.hud_strip()), 'hud', scale=1)
        save(sheet([down(ui.pot(s)) for s in range(4)], 52, 52, 4), 'pot', scale=2)
        save(sheet([down(ui.log_sprite(False)), down(ui.log_sprite(True))], 30, 11, 1), 'logs', scale=3)
        save(sheet([down(ui.flame_shape(20, 28, seed=s)) for s in (1, 2, 3)], 20, 28, 3), 'flames', scale=3)
        save(sheet([down(ui.sparkle(11, f)) for f in (0, 1)], 11, 11, 2), 'sparkle', scale=4)
        save(sheet([down(ui.heart(True)), down(ui.heart(False))], 11, 10, 2), 'hearts', scale=4)
        save(sheet([down(ui.star(30, True)), down(ui.star(30, False))], 30, 30, 2), 'starbig', scale=2)
        save(sheet([down(ui.star(11, True)), down(ui.star(11, False))], 11, 11, 2), 'starsmall', scale=4)
        save(down(ui.arrow()), 'arrow', scale=3)
        save(down(ui.lock()), 'lock', scale=3)

if 'cover' in groups:
    # ---- box art cover 128x115
    from PIL import Image
    W, H = 128, 115
    coal = cache['coals'][5]
    cov = np.zeros((H, W, 4))
    cov[..., 3] = 255
    # grill fills the cover
    cov[:, :, :3] = coal[20:20 + H, 6:6 + W, :3]
    items = cache['food']
    for (idx, x, y) in ((2, 6, 60), (7, 56, 70), (12, 78, 50), (17, 8, 44), (22, 92, 82)):
        f = items[idx]
        fh, fw = f.shape[:2]
        sub = cov[y:y + fh, x:x + fw]
        over(sub, f[:sub.shape[0], :sub.shape[1]])
    # dark gradient at top for the logo
    g = np.linspace(1, 0, 60) ** 1.2
    cov[:60, :, :3] *= (1 - 0.75 * g)[:, None, None]
    lg = cache['logo']
    lgs = fit(np.repeat(np.repeat(lg, 1, 0), 1, 1), 120, 56)
    over(cov[0:56, 4:124], lgs)
    # green & gold band with studio
    band = np.zeros((13, W, 4))
    band[..., :3] = (0, 100, 60)
    band[..., 3] = 255
    band[0, :, :3] = (255, 190, 40)
    cov[H - 13:, :] = band
    im = to_img(cov)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    f = lk.font('Bold', 9)
    d.text((W // 2, H - 6), 'Lekker Studios', font=f, fill=(255, 220, 120), anchor='mm')
    im.convert('RGB').save(os.path.join(GAME, 'cover.png'))
    im.resize((256, 230), Image.NEAREST).save(os.path.join(PREV, 'cover_2x.png'))
    # ---- 32x32 launcher icon: braai grill with a wors coil
    ic = np.zeros((32 * S, 32 * S, 4))
    gm = M(32, 32).circle(16, 16, 15.5).m()
    yy, xx = np.mgrid[0:32 * S, 0:32 * S]
    rr = np.sqrt((xx / S - 16) ** 2 + (yy / S - 16) ** 2)
    glow = scenes.temp_col(np.clip(0.85 - rr / 30, 0, 1))
    over(ic, layer(glow, gm))
    bars = np.zeros_like(gm)
    for x in range(3, 32, 5):
        bars += M(32, 32).rect(x - 0.7, 0, x + 0.7, 32).m()
    over(ic, layer((70, 70, 76), np.clip(bars, 0, 1) * gm))
    over(ic, layer((255, 196, 40), np.clip(gm - M(32, 32).circle(16, 16, 14).m(), 0, 1)))
    wb = fit(cache['big']['wors'], 26 * S, 26 * S)
    sub = ic[3 * S:29 * S, 3 * S:29 * S]
    over(sub, wb)
    icon = to_img(down(ic))
    lk.save_icon_bmp(icon, os.path.join(GAME, 'icon.bmp'))
    icon.resize((128, 128), Image.NEAREST).save(os.path.join(PREV, 'icon_4x.png'))
print('art done:', sorted(groups))
