"""Phone (bottom screen) backgrounds, touch buttons, logo, icon + cover."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa
import make_sprites as SP

W, H = 256, 192
# phone screen rect (must match source/game.h)
SX0, SY0, SX1, SY1 = 14, 12, 242, 180


def bolt(d, cx, cy, s, fill, outline=None, k=S):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.05, 0.12), (-0.25, 1), (0.6, -0.2), (0.08, -0.2), (0.35, -1)]
    P = [((cx + x * s) * k, (cy + y * s) * k) for x, y in pts]
    if outline:
        d.polygon(P, fill=fill, outline=outline, width=k)
    else:
        d.polygon(P, fill=fill)


def backdrop():
    """What's behind the phone: the runner's hoodie sleeve / wooden table in warm light."""
    im = grad_img(W, H, [(0, (52, 30, 22)), (1, (28, 16, 14))])
    b, d = big(W, H)
    r = rnd(4)
    for y in range(0, H, 3):
        c = (70 + r.randint(-8, 8), 42 + r.randint(-6, 6), 28, 120)
        d.line([(0, y * S), (W * S, (y + r.uniform(-1, 1)) * S)], fill=c, width=S)
    comp(im, down(b))
    comp(im, blur_layer(im.size, lambda dd: dd.ellipse([40, 20, 216, 172], fill=(255, 170, 80, 60)), 30))
    return im


def phone_body(im, case=(0, 120, 74)):
    b, d = big(W, H)
    # drop shadow
    sh = blur_layer(im.size, lambda dd: dd.rounded_rectangle([6, 8, 252, 191], radius=20, fill=(0, 0, 0, 160)), 4)
    comp(im, sh)
    # case (green with gold trim)
    d.rounded_rectangle([3 * S, 2 * S, 253 * S, 190 * S], radius=22 * S, fill=(20, 16, 18, 255))
    d.rounded_rectangle([4 * S, 3 * S, 252 * S, 189 * S], radius=21 * S, fill=case + (255,))
    d.rounded_rectangle([4 * S, 3 * S, 252 * S, 189 * S], radius=21 * S, outline=(255, 192, 40, 255), width=S)
    # case highlight
    d.rounded_rectangle([6 * S, 4 * S, 250 * S, 20 * S], radius=12 * S, fill=lerpc(case, (255, 255, 255), 0.2) + (255,))
    d.rounded_rectangle([6 * S, 7 * S, 250 * S, 187 * S], radius=19 * S, fill=case + (255,))
    # side buttons on top edge
    d.rounded_rectangle([60 * S, 0, 84 * S, 3 * S], radius=S, fill=(30, 30, 30, 255))
    d.rounded_rectangle([180 * S, 0, 196 * S, 3 * S], radius=S, fill=(30, 30, 30, 255))
    # bezel
    d.rounded_rectangle([9 * S, 8 * S, 247 * S, 184 * S], radius=16 * S, fill=(8, 8, 12, 255))
    comp(im, down(b))
    return im


def screen_mask():
    b, d = big(W, H)
    d.rounded_rectangle([SX0 * S, SY0 * S, SX1 * S, SY1 * S], radius=10 * S, fill=(255, 255, 255, 255))
    return down(b).split()[3]


def put_screen(im, scr):
    m = screen_mask()
    im.paste(scr, (0, 0), m)
    # camera punch hole (left bezel, landscape)
    b, d = big(W, H)
    d.ellipse([10 * S, 92 * S, 13 * S, 95 * S], fill=(30, 30, 50, 255))
    d.ellipse([10.8 * S, 92.8 * S, 11.8 * S, 93.8 * S], fill=(90, 90, 140, 255))
    comp(im, down(b))
    return im


def status_icons(d, dark=False):
    c = (255, 255, 255, 255) if dark else (30, 30, 40, 255)
    # signal bars
    x0 = 172
    for i in range(4):
        hh = 2 + i * 1.6
        d.rectangle([(x0 + i * 3) * S, (21 - hh) * S, (x0 + i * 3 + 2) * S, 21 * S], fill=c)
    d.text((189 * S, 16 * S), 'LTE', font=font('Bold', 6 * S), fill=c, anchor='lm')
    # battery outline (fill drawn at runtime)
    d.rounded_rectangle([206 * S, 14 * S, 228 * S, 22 * S], radius=2 * S, outline=c, width=S)
    d.rectangle([228 * S, 16 * S, 230 * S, 20 * S], fill=c)


def shedule_logo(d, x, y, s=1.0, k=S):
    """App logo: calendar page with a lightning bolt."""
    d.rounded_rectangle([x * k, y * k, (x + 16 * s) * k, (y + 16 * s) * k], radius=3 * s * k, fill=(255, 192, 40, 255))
    d.rounded_rectangle([x * k, y * k, (x + 16 * s) * k, (y + 5 * s) * k], radius=3 * s * k, fill=(224, 60, 49, 255))
    d.rectangle([x * k, (y + 3 * s) * k, (x + 16 * s) * k, (y + 5 * s) * k], fill=(224, 60, 49, 255))
    d.ellipse([(x + 3.5 * s) * k, (y - 1 * s) * k, (x + 5.5 * s) * k, (y + 2 * s) * k], fill=(40, 40, 40, 255))
    d.ellipse([(x + 10.5 * s) * k, (y - 1 * s) * k, (x + 12.5 * s) * k, (y + 2 * s) * k], fill=(40, 40, 40, 255))
    bolt(d, x + 8 * s, y + 10.5 * s, 5 * s, (20, 30, 20, 255), k=k)


def app_screen(dark=False):
    if dark:
        scr = grad_img(W, H, [(0, (16, 14, 30)), (1, (8, 8, 18))])
    else:
        scr = grad_img(W, H, [(0, (250, 244, 228)), (0.5, (244, 236, 214)), (1, (232, 220, 196))])
    b, d = big(W, H)
    # subtle pattern of tiny bolts
    for yy in range(52, 176, 18):
        for xx in range(22 + (yy // 18) % 2 * 9, 240, 18):
            bolt(d, xx, yy, 3, (255, 255, 255, 14) if dark else (200, 160, 60, 40))
    # status bar
    d.rectangle([0, SY0 * S, W * S, 25 * S], fill=(0, 0, 0, 140) if dark else (255, 255, 255, 200))
    status_icons(d, dark)
    # app header
    if dark:
        d.rectangle([0, 25 * S, W * S, 45 * S], fill=(170, 20, 30, 255))
        d.rectangle([0, 44 * S, W * S, 45 * S], fill=(255, 90, 80, 255))
    else:
        d.rectangle([0, 25 * S, W * S, 45 * S], fill=(0, 120, 74, 255))
        d.rectangle([0, 44 * S, W * S, 45 * S], fill=(255, 192, 40, 255))
    shedule_logo(d, 20, 27.5)
    d.text((40 * S, 34.5 * S), 'Shedule', font=font('ExtraBold', 12 * S), fill=(255, 255, 255, 255), anchor='lm')
    d.text((96 * S, 31 * S), 'LEKKERVILLE', font=font('Bold', 5 * S), fill=(255, 220, 140, 255), anchor='lm')
    d.text((96 * S, 38 * S), 'AREA 14', font=font('Bold', 5 * S), fill=(255, 220, 140, 255), anchor='lm')
    # pause button
    d.ellipse([219 * S, 27 * S, 236 * S, 43 * S], fill=(255, 255, 255, 60))
    d.rectangle([224.5 * S, 31 * S, 226.5 * S, 39 * S], fill=(255, 255, 255, 255))
    d.rectangle([229 * S, 31 * S, 231 * S, 39 * S], fill=(255, 255, 255, 255))
    comp(scr, down(b))
    im = phone_body(backdrop())
    return put_screen(im, scr)


def home_screen():
    scr = grad_img(W, H, [(0, (34, 18, 64)), (0.45, (150, 50, 100)), (0.75, (236, 110, 70)), (1, (255, 180, 90))])
    b, d = big(W, H)
    # wallpaper: protea-ish starburst + city silhouette
    cx, cy = 128, 150
    for k in range(18):
        a0 = k * 20
        d.pieslice([(cx - 260) * S, (cy - 260) * S, (cx + 260) * S, (cy + 260) * S], a0, a0 + 8, fill=(255, 220, 140, 22))
    r = rnd(8)
    x = 0
    while x < W:
        w_ = r.randint(8, 20)
        h_ = r.randint(8, 26)
        d.rectangle([x * S, (180 - h_) * S, (x + w_) * S, 182 * S], fill=(30, 14, 40, 255))
        for _ in range(3):
            wx = x + r.randint(1, max(2, w_ - 3))
            wy = 180 - r.randint(3, max(4, h_ - 2))
            d.rectangle([wx * S, wy * S, (wx + 1.5) * S, (wy + 1.5) * S], fill=(255, 210, 120, 255))
        x += w_ + r.randint(0, 3)
    d.rectangle([0, SY0 * S, W * S, 25 * S], fill=(0, 0, 0, 90))
    status_icons(d, True)
    comp(scr, down(b))
    im = phone_body(backdrop())
    return put_screen(im, scr)


def touch_button(label, arrow, base, pressed=False, w=104, h=44):
    b, d = big(w, h)
    oy = 2 if pressed else 0
    dark = shade(base, 0.6)
    if not pressed:
        d.rounded_rectangle([0, 3 * S, w * S, h * S], radius=12 * S, fill=dark + (255,))
    d.rounded_rectangle([0, oy * S, w * S, (h - 3 + oy) * S], radius=12 * S, fill=(20, 14, 20, 255))
    d.rounded_rectangle([1 * S, (oy + 1) * S, (w - 1) * S, (h - 4 + oy) * S], radius=11 * S,
                        fill=(lerpc(base, (255, 255, 255), 0.15) if not pressed else shade(base, 0.85)) + (255,))
    d.rounded_rectangle([3 * S, (oy + 2.5) * S, (w - 3) * S, (oy + 14) * S], radius=8 * S, fill=(255, 255, 255, 50 if not pressed else 20))
    # arrow icon in a circle
    cx, cy = 22, (h - 3) / 2 + oy
    d.ellipse([(cx - 13) * S, (cy - 13) * S, (cx + 13) * S, (cy + 13) * S], fill=(255, 255, 255, 235))
    ac = shade(base, 0.7) + (255,)
    if arrow == 'up':
        d.polygon([(cx * S, (cy - 8) * S), ((cx + 8) * S, (cy + 1) * S), ((cx + 3) * S, (cy + 1) * S), ((cx + 3) * S, (cy + 8) * S),
                   ((cx - 3) * S, (cy + 8) * S), ((cx - 3) * S, (cy + 1) * S), ((cx - 8) * S, (cy + 1) * S)], fill=ac)
    else:
        d.polygon([(cx * S, (cy + 8) * S), ((cx + 8) * S, (cy - 1) * S), ((cx + 3) * S, (cy - 1) * S), ((cx + 3) * S, (cy - 8) * S),
                   ((cx - 3) * S, (cy - 8) * S), ((cx - 3) * S, (cy - 1) * S), ((cx - 8) * S, (cy - 1) * S)], fill=ac)
    f = font('Black', 15 * S)
    tx = (w + 38) / 2
    d.text(((tx + 1) * S, (cy + 1) * S), label, font=f, fill=shade(base, 0.45) + (255,), anchor='mm')
    d.text((tx * S, cy * S), label, font=f, fill=(255, 255, 255, 255), anchor='mm')
    return harden(down(b), 100)


def logo():
    w, h = 248, 96
    b, d = big(w, h)
    # "LEKKER" on a green ribbon
    d.polygon([(66 * S, 2 * S), (182 * S, 2 * S), (176 * S, 20 * S), (72 * S, 20 * S)], fill=(20, 12, 20, 255))
    d.polygon([(68 * S, 3 * S), (180 * S, 3 * S), (175 * S, 18.5 * S), (73 * S, 18.5 * S)], fill=(0, 130, 78, 255))
    d.line([(68 * S, 3.5 * S), (180 * S, 3.5 * S)], fill=(255, 192, 40, 255), width=S)
    A.outline_text(d, (124 * S, 11 * S), 'LEKKER', font('Black', 13 * S), (255, 200, 50, 255), (20, 12, 20, 255), width=S, anchor='mm')
    # LOAD SHEDDING
    f = font('Black', 29 * S)
    for dy in range(4, 0, -1):
        d.text((124 * S, (41 + dy) * S), 'LOAD SHEDDING', font=f, fill=(60, 10, 50, 255), anchor='mm')
    A.outline_text(d, (124 * S, 41 * S), 'LOAD SHEDDING', f, (255, 255, 255, 255), (30, 12, 40, 255), width=int(2.2 * S), anchor='mm')
    # gradient sheen on top half of LOAD SHEDDING
    # DASH!
    f2 = font('Black', 34 * S)
    for k, col in enumerate([(224, 60, 49), (255, 120, 40)]):
        pass
    for dx in range(1, 22, 3):  # speed lines
        d.line([((52 - dx * 1.6) * S, (64 + dx * 0.6) * S), ((80 - dx) * S, (64 + dx * 0.6) * S)], fill=(255, 210, 90, 255), width=int(1.2 * S))
    for dy in range(4, 0, -1):
        d.text((132 * S, (73 + dy) * S), 'DASH!', font=f2, fill=(90, 30, 10, 255), anchor='mm')
    A.outline_text(d, (132 * S, 73 * S), 'DASH!', f2, (255, 196, 40, 255), (30, 12, 20, 255), width=int(2.2 * S), anchor='mm')
    # lightning bolt
    bolt(d, 212, 70, 16, (255, 240, 120, 255), outline=(30, 12, 20, 255))
    im = down(b)
    # vertical gradient on LOAD SHEDDING letters: tint white -> pale gold toward bottom
    a = np.array(im).astype(np.float32)
    ys = np.arange(h)[:, None]
    white = (a[..., 0] > 235) & (a[..., 1] > 235) & (a[..., 2] > 235)
    t = np.clip((ys - 30) / 18.0, 0, 1)
    tgt = np.array([255, 214, 130])
    for c in range(3):
        a[..., c] = np.where(white, a[..., c] * (1 - t * 0.7) + tgt[c] * t * 0.7, a[..., c])
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return harden(im, 120)


def icon_and_cover():
    # cover 128x115 : dusk street with runner, lights out half, title
    import make_bg as BG
    sky = BG.sky(True).convert('RGBA').resize((256, 120))
    scene = Image.new('RGBA', (256, 230), (0, 0, 0, 255))
    scene.alpha_composite(sky.crop((0, 0, 256, 120)), (0, 0))
    scene.alpha_composite(BG.hills(True).crop((0, 0, 256, HILLS_H)), (0, HILLS_Y))
    houses = BG.houses(True)
    houses_d = BG.houses(False)
    scene.alpha_composite(houses.crop((300, 0, 556, HOUSES_H)), (0, HOUSES_Y))
    st = BG.street(True)
    scene.alpha_composite(st.crop((0, 0, 256, STREET_H)), (0, STREET_Y))
    scene.alpha_composite(BG.pole(True), (60, 46))
    rf = SP.draw_runner(SP.run_pose(2), w=44, h=48, scale=2.0)
    rim = Image.new('RGBA', (88 * S, 96 * S), (0, 0, 0, 0))
    R = SP.Rig(88, 96, 2.0)
    R.im = rim
    R.d = ImageDraw.Draw(rim)
    SP.draw_runner(SP.run_pose(2), rig=R)
    runner = harden(down(rim), 100)
    scene.alpha_composite(runner, (110, 172 - 92))
    scene = scene.crop((0, 40, 256, 192))
    cover = scene.resize((128, 76), Image.LANCZOS)
    out = Image.new('RGBA', (128, 115), (16, 10, 30, 255))
    out.alpha_composite(cover, (0, 22))
    b, d = big(128, 115)
    d.rectangle([0, 0, 128 * S, 24 * S], fill=(0, 110, 68, 255))
    d.rectangle([0, 23 * S, 128 * S, 24 * S], fill=(255, 192, 40, 255))
    A.outline_text(d, (64 * S, 8 * S), 'LEKKER', font('Black', 8 * S), (255, 200, 50, 255), (10, 30, 20, 255), width=S // 2, anchor='mm')
    A.outline_text(d, (64 * S, 17.5 * S), 'LOAD SHEDDING', font('Black', 11 * S), (255, 255, 255, 255), (10, 30, 20, 255), width=S // 2, anchor='mm')
    d.rectangle([0, 97 * S, 128 * S, 115 * S], fill=(20, 12, 24, 255))
    d.rectangle([0, 97 * S, 128 * S, 98 * S], fill=(255, 192, 40, 255))
    A.outline_text(d, (52 * S, 106.5 * S), 'DASH!', font('Black', 14 * S), (255, 196, 40, 255), (60, 20, 10, 255), width=S // 2, anchor='mm')
    bolt(d, 90, 106, 7, (255, 240, 120, 255), outline=(30, 12, 20, 255))
    d.text((118 * S, 110 * S), 'Lekker Studios', font=font('Bold', 4 * S), fill=(200, 200, 200, 255), anchor='rm')
    comp(out, down(b))
    out.convert('RGB').save(os.path.join(GAME, 'cover.png'))
    # icon: runner head + bolt on green/gold
    b, d = big(32, 32)
    d.rounded_rectangle([0, 0, 32 * S, 32 * S], radius=6 * S, fill=(0, 120, 74, 255))
    d.rounded_rectangle([0, 0, 32 * S, 32 * S], radius=6 * S, outline=(255, 192, 40, 255), width=2 * S)
    bolt(d, 16, 16, 13, (255, 210, 50, 255), outline=(20, 20, 20, 255))
    ic = down(b)
    A.save_icon_bmp(ic, os.path.join(GAME, 'icon.bmp'))
    ic.resize((128, 128), Image.NEAREST).save(os.path.join(PREV, 'icon_preview.png'))


def main():
    save(app_screen(False).convert('RGB'), 'phone_app')
    save(app_screen(True).convert('RGB'), 'phone_dark')
    save(home_screen().convert('RGB'), 'phone_home')
    # labels are drawn by the game (g_button) so they follow the chosen language
    sheet_imgs = [touch_button('', 'up', (0, 150, 86)), touch_button('', 'up', (0, 150, 86), True),
                  touch_button('', 'down', (230, 150, 20)), touch_button('', 'down', (230, 150, 20), True)]
    SP.sheet(sheet_imgs, 'buttons')
    save(logo(), 'logo')
    b, d = big(18, 18)
    shedule_logo(d, 1, 1)
    save(harden(down(b)), 'shedule_icon')
    icon_and_cover()


if __name__ == '__main__':
    main()
