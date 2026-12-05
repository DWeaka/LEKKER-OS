"""LEKKER GAMES home-screen card (128x115): springbok mascot + a styled wordmark.
Wordmark: 'LEKKER' in a gold gradient (Poppins Black, slight italic slant, dark outline, soft glow),
'G A M E S' tracked out in white beneath, flanked by short SA-flag-colour ticks."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
import lkassets as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, 'preview', 'logo')
W, H, SS = 128, 115, 4


def wordmark():
    w, h = W * SS, 34 * SS
    # 'LEKKER' gold gradient
    f1 = A.font('Black', 19 * SS)
    txt = 'LEKKER'
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    tw = tmp.textlength(txt, font=f1) + 3 * SS * (len(txt) - 1)
    mask = Image.new('L', (w, h), 0)
    md = ImageDraw.Draw(mask)
    x = (w - tw) / 2
    for ch in txt:
        md.text((x, -4 * SS), ch, font=f1, fill=255)
        x += tmp.textlength(ch, font=f1) + 3 * SS
    # italic slant
    mask = mask.transform(mask.size, Image.AFFINE, (1, 0.16, -0.16 * h * 0.45, 0, 1, 0), resample=Image.BICUBIC)
    grad = A.vgrad(w, h, [(0, (255, 238, 150)), (0.45, (255, 196, 40)), (0.75, (232, 150, 10)), (1, (190, 110, 0))]).convert('RGBA')
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # glow + outline
    glow = Image.new('RGBA', (w, h), (255, 190, 40, 0))
    glow.putalpha(mask.filter(ImageFilter.GaussianBlur(5 * SS)).point(lambda v: int(v * 0.55)))
    out.alpha_composite(glow)
    ol = Image.new('RGBA', (w, h), (6, 30, 18, 255))
    ol.putalpha(mask.filter(ImageFilter.MaxFilter(2 * SS + 1)))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh.paste(ol, (SS, 2 * SS), ol)
    out.alpha_composite(sh)
    out.alpha_composite(ol)
    g = grad.copy()
    g.putalpha(mask)
    out.alpha_composite(g)
    # glossy top highlight inside the letters
    hi = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    band = Image.new('L', (w, h), 0)
    ImageDraw.Draw(band).rectangle([0, 0, w, int(h * 0.30)], fill=70)
    from PIL import ImageChops
    hi.putalpha(ImageChops.multiply(band, mask))
    out.alpha_composite(hi)
    # 'G A M E S' tracked
    d = ImageDraw.Draw(out)
    f2 = A.font('Bold', 7 * SS)
    sub = 'G  A  M  E  S'
    sw = d.textlength(sub, font=f2)
    sy = 23 * SS
    d.text(((w - sw) / 2, sy), sub, font=f2, fill=(250, 248, 238, 255))
    # green & gold accents either side: a gold diamond and a gold-to-green line fading out
    cy = sy + 4.8 * SS
    for side in (-1, 1):
        x0 = w / 2 + side * (sw / 2 + 5 * SS)
        r = 2.2 * SS
        d.polygon([(x0, cy - r), (x0 + r, cy), (x0, cy + r), (x0 - r, cy)], fill=(255, 196, 40, 255))
        n = int(26 * SS)
        for i in range(n):
            t = i / n
            c = tuple(int(a * (1 - t) + b * t) for a, b in zip((255, 196, 40), (40, 190, 110)))
            xx = x0 + side * (r + 2 * SS + i)
            d.line([(xx, cy - 0.6 * SS), (xx, cy + 0.6 * SS)], fill=c + (int(255 * (1 - t * 0.7)),))
    return out.resize((W, 34), Image.LANCZOS)


src = Image.open(os.path.join(LOGO, 'springbok_logo.png')).convert('RGBA')
card = A.vgrad(W, H, [(0, (20, 88, 56)), (1, (4, 26, 16))]).convert('RGBA')
A.glow(card, [18, 0, 110, 76], A.SA_GOLD, 95, 11)
lh = 76
lw = round(src.width * lh / src.height)
card.alpha_composite(src.resize((lw, lh), Image.LANCZOS), ((W - lw) // 2, 2))
card.alpha_composite(wordmark(), (0, 79))
ImageDraw.Draw(card).rounded_rectangle([0, 0, W - 1, H - 1], radius=6, outline=(255, 214, 110, 120))
c = A.ds_preview(card)
c.save(os.path.join(LOGO, 'home_card_128.png'))
c.resize((256, 230), Image.NEAREST).save(os.path.join(ROOT, 'updates', 'lekker_games_card_new.png'))
print('card ok')
