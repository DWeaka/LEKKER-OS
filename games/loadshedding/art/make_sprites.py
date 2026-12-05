"""Runner, obstacles, collectibles, power-ups and FX sprites."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa

OL = (28, 14, 30, 255)
SKIN = (128, 78, 50)
SKIN_SH = (98, 58, 40)
HOOD = (0, 146, 84)
HOOD_SH = (0, 100, 60)
HOOD_FAR = (0, 110, 64)
GOLD = (255, 192, 40)
PANTS = (46, 46, 62)
PANTS_FAR = (32, 32, 44)
SHOE = (244, 244, 240)
HAIR = (22, 18, 22)


def rad(a):
    return math.radians(a)


def endp(p, ang, ln):
    """angle in degrees, 0 = straight down, positive = forward (right)."""
    return (p[0] + math.sin(rad(ang)) * ln, p[1] + math.cos(rad(ang)) * ln)


class Rig:
    def __init__(self, w, h, scale=1.0):
        self.w, self.h, self.k = w, h, scale * S
        self.im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def P(self, p):
        return (p[0] * self.k, p[1] * self.k)

    def cap(self, a, b, w, fill, outline=True, rim=None):
        k = self.k
        A_, B_ = self.P(a), self.P(b)
        if outline:
            self.d.line([A_, B_], fill=OL, width=int((w + 2) * k))
            for p in (A_, B_):
                r = (w + 2) * k / 2
                self.d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=OL)
        self.d.line([A_, B_], fill=fill, width=int(w * k))
        for p in (A_, B_):
            r = w * k / 2
            self.d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)
        if rim:
            off = (w * 0.3) * k
            self.d.line([(A_[0] + off, A_[1] - off * 0.3), (B_[0] + off, B_[1] - off * 0.3)], fill=rim, width=max(1, int(k * 0.8)))

    def circ(self, c, r, fill, outline=True):
        k = self.k
        x, y = self.P(c)
        if outline:
            R = (r + 1) * k
            self.d.ellipse([x - R, y - R, x + R, y + R], fill=OL)
        R = r * k
        self.d.ellipse([x - R, y - R, x + R, y + R], fill=fill)

    def poly(self, pts, fill, outline=True):
        P = [self.P(p) for p in pts]
        if outline:
            self.d.polygon(P, fill=fill, outline=OL, width=int(self.k))
        else:
            self.d.polygon(P, fill=fill)

    def out(self):
        return harden(down(self.im), 100)


def draw_runner(pose, w=44, h=48, scale=1.0, rig=None):
    """pose: hip(x,y), lean, head, legs[(thigh,knee)x2 near/far], arms[(upper,elbow)x2 near/far], phone(bool)"""
    R = rig or Rig(w, h, scale)
    hip = pose['hip']
    lean = pose.get('lean', 12)
    TL, TH = 12.5, 9.6  # torso length, limb segment
    sh = endp(hip, 180 + lean, TL)   # shoulder (pointing up)
    sh = (hip[0] + math.sin(rad(lean)) * TL, hip[1] - math.cos(rad(lean)) * TL)

    def leg(t, k, near):
        knee = endp(hip, t, TH)
        foot = endp(knee, t - k, TH)
        col = PANTS if near else PANTS_FAR
        R.cap(hip, knee, 5.2, col + (255,), rim=(90, 90, 120, 255) if near else None)
        R.cap(knee, foot, 4.4, col + (255,))
        # shoe pointing forward relative to shin
        fa = t - k + 90
        toe = endp(foot, fa, 4.2)
        heel = endp(foot, fa, -1.5)
        R.cap(heel, toe, 3.6, (SHOE if near else (200, 200, 196)) + (255,))
        sole_a = endp(heel, fa - 90, 1.6)
        sole_b = endp(toe, fa - 90, 1.6)
        R.d.line([R.P(sole_a), R.P(sole_b)], fill=GOLD if near else (200, 150, 40, 255), width=int(R.k * 1.0))

    def arm(u, e, near, phone=False):
        elbow = endp(sh, u, 7)
        hand = endp(elbow, u + e, 6.5)
        col = HOOD if near else HOOD_FAR
        R.cap(sh, elbow, 4.4, col + (255,), rim=(80, 210, 130, 255) if near else None)
        R.cap(elbow, hand, 4.0, col + (255,))
        # gold sleeve stripe near cuff
        cuff = endp(elbow, u + e, 4.6)
        R.d.line([R.P(endp(cuff, u + e + 90, 2.0)), R.P(endp(cuff, u + e - 90, 2.0))], fill=GOLD, width=int(R.k * 1.1))
        R.circ(endp(elbow, u + e, 7.3), 1.9, (SKIN if near else SKIN_SH) + (255,))
        if phone:
            hp = endp(elbow, u + e, 7.6)
            ph = pose.get('phone_ang', u + e)
            a = endp(hp, ph + 90, 2.6)
            b = endp(hp, ph - 90, 2.6)
            R.cap(a, b, 3.0, (26, 26, 34, 255))
            R.d.line([R.P(endp(a, ph - 90, 0.6)), R.P(endp(b, ph + 90, 0.6))], fill=(150, 240, 255, 255), width=int(R.k * 1.3))

    legs = pose['legs']
    arms = pose['arms']
    arm(arms[1][0], arms[1][1], False)
    leg(legs[1][0], legs[1][1], False)
    leg(legs[0][0], legs[0][1], True)
    # torso (hoodie) + hood
    R.cap(hip, sh, 9.6, HOOD + (255,))
    back = endp(sh, lean - 90 + 180, 0)  # noqa
    hood_c = (sh[0] - math.cos(rad(lean)) * 3.2, sh[1] - math.sin(rad(lean)) * 3.2 + 1)
    R.circ(hood_c, 3.0, HOOD_SH + (255,))
    # torso shading & details
    k = R.k
    mid = ((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2)
    R.d.line([R.P(endp(hip, 180 + lean, 0.5)), R.P(endp(sh, lean, 1.5))], fill=HOOD_SH + (255,), width=int(k * 3))
    # hem band (gold)
    hp1 = (hip[0] - math.cos(rad(lean)) * 4.6, hip[1] - math.sin(rad(lean)) * 4.6)
    hp2 = (hip[0] + math.cos(rad(lean)) * 4.6, hip[1] + math.sin(rad(lean)) * 4.6)
    R.d.line([R.P(hp1), R.P(hp2)], fill=GOLD, width=int(k * 1.6))
    # front zip/pocket + drawstrings
    fr = (mid[0] + math.cos(rad(lean)) * 3.2, mid[1] + math.sin(rad(lean)) * 3.2)
    R.d.line([R.P(endp(fr, 180 + lean, 3)), R.P(endp(fr, lean, 3))], fill=(0, 112, 64, 255), width=int(k))
    ds = (sh[0] + math.cos(rad(lean)) * 3.4, sh[1] + math.sin(rad(lean)) * 3.4)
    R.d.line([R.P(ds), R.P(endp(ds, lean, 4))], fill=GOLD, width=int(k * 0.9))
    # rim light on front of torso
    R.d.line([R.P((hip[0] + math.cos(rad(lean)) * 4.4, hip[1] + math.sin(rad(lean)) * 4.4)),
              R.P((sh[0] + math.cos(rad(lean)) * 4.4, sh[1] + math.sin(rad(lean)) * 4.4))], fill=(120, 230, 150, 255), width=int(k * 0.9))
    # head
    neck = endp(sh, 180 + lean, 0)
    hl = lean + pose.get('head', 0)
    hc = (sh[0] + math.sin(rad(hl)) * 6.6, sh[1] - math.cos(rad(hl)) * 6.6)
    R.cap(neck, endp(neck, 180 + hl, 2.5), 3.6, SKIN_SH + (255,))
    R.circ(hc, 5.1, SKIN + (255,))
    # hair (short, flat-top fade)
    x, y = R.P(hc)
    r5 = 5.1 * k
    R.d.chord([x - r5, y - r5, x + r5, y + r5], 180 + hl - 15, 360 + hl - 5, fill=HAIR + (255,))
    R.d.rectangle([x - r5 * 0.8, y - r5 * 1.12, x + r5 * 0.65, y - r5 * 0.6], fill=HAIR + (255,))
    # ear
    ec = (hc[0] - math.cos(rad(hl)) * 0.8, hc[1] + 0.6)
    R.circ(ec, 1.3, SKIN_SH + (255,), outline=False)
    # eye + brow + mouth (face to the right)
    fx = lambda dx, dy: (hc[0] + math.cos(rad(hl)) * dx - math.sin(rad(hl)) * dy, hc[1] + math.sin(rad(hl)) * dx + math.cos(rad(hl)) * dy)
    e = fx(3.0, -0.6)
    ex, ey = R.P(e)
    R.d.ellipse([ex - 1.2 * k, ey - 1.3 * k, ex + 1.2 * k, ey + 1.3 * k], fill=(255, 255, 255, 255))
    look = pose.get('look', 0.4)
    R.d.ellipse([ex + (look - 0.6) * k, ey - 0.7 * k, ex + (look + 0.6) * k, ey + 0.7 * k], fill=(20, 10, 10, 255))
    expr = pose.get('mouth', 'smile')
    m = fx(3.6, 2.6)
    mx, my = R.P(m)
    if expr == 'smile':
        R.d.arc([mx - 1.6 * k, my - 1.4 * k, mx + 1.2 * k, my + 1.0 * k], 10, 150, fill=(60, 20, 20, 255), width=int(k * 0.7))
    elif expr == 'o':
        R.d.ellipse([mx - 0.9 * k, my - 0.9 * k, mx + 0.9 * k, my + 1.1 * k], fill=(70, 20, 20, 255))
    else:
        R.d.arc([mx - 1.4 * k, my, mx + 1.2 * k, my + 2.0 * k], 200, 340, fill=(60, 20, 20, 255), width=int(k * 0.7))
    # near arm (holding phone)
    a0 = arms[0]
    arm(a0[0], a0[1], True, phone=pose.get('phone', True))
    return R


def run_pose(i, n=8):
    ph = 2 * math.pi * i / n
    def legp(p):
        t = 46 * math.sin(p)
        k = 12 + 95 * max(0.0, math.cos(p - 0.35)) ** 1.3
        return (t, k)
    bob = -1.6 * abs(math.cos(ph))
    return {
        'hip': (21, 27 + bob), 'lean': 14,
        'legs': [legp(ph), legp(ph + math.pi)],
        'arms': [(30 - 14 * math.sin(ph), 92), (42 * math.sin(ph), 78)],
        'phone_ang': 100, 'look': 0.6,
    }


def runner_frames():
    frames = []
    for i in range(8):
        frames.append(draw_runner(run_pose(i)).out())
    # jump up, apex(tuck), fall
    frames.append(draw_runner({'hip': (21, 25), 'lean': 8, 'legs': [(70, 110), (15, 70)], 'arms': [(70, 70), (160, 20)],
                               'mouth': 'o'}).out())
    frames.append(draw_runner({'hip': (21, 24), 'lean': 16, 'legs': [(80, 130), (55, 120)], 'arms': [(80, 60), (120, 40)],
                               'mouth': 'smile'}).out())
    frames.append(draw_runner({'hip': (21, 26), 'lean': 6, 'legs': [(25, 30), (-15, 40)], 'arms': [(100, 30), (-120, 20)],
                               'mouth': 'o'}).out())
    # double-jump somersault: 4 rotations of a tight tuck
    tuck = draw_runner({'hip': (22, 25), 'lean': 30, 'legs': [(95, 140), (80, 140)], 'arms': [(90, 70), (60, 80)],
                        'mouth': 'smile'}, w=44, h=48)
    big_t = tuck.im
    for r_ in range(4):
        rot = big_t.rotate(-90 * r_ - 20, resample=Image.BICUBIC, center=(22 * S, 24 * S))
        frames.append(harden(down(rot), 100))
    # slide (2 frames)
    for j in range(2):
        frames.append(draw_runner({'hip': (20, 41), 'lean': -60, 'head': 40 + j * 4,
                                   'legs': [(84, 6 + j * 4), (74, 34)], 'arms': [(60 + j * 6, 70), (-40, -10)],
                                   'phone_ang': 120, 'mouth': 'smile'}).out())
    # stumble (2 frames)
    frames.append(draw_runner({'hip': (21, 28), 'lean': 38, 'head': -10, 'legs': [(30, 60), (-50, 80)],
                               'arms': [(150, 20), (-150, 30)], 'mouth': 'o', 'look': 0.9}).out())
    frames.append(draw_runner({'hip': (21, 30), 'lean': 50, 'head': -20, 'legs': [(10, 90), (-70, 50)],
                               'arms': [(-160, 40), (130, 20)], 'mouth': 'o', 'look': 0.9}).out())
    # cheer (2 frames): running with phone raised high
    for j in range(2):
        p = run_pose(j * 4)
        p['arms'] = [(165 - j * 10, 15), (p['arms'][1][0], 70)]
        p['mouth'] = 'o'
        p['phone_ang'] = 180
        frames.append(draw_runner(p).out())
    return frames  # 0-7 run, 8 up, 9 apex, 10 fall, 11-14 flip, 15-16 slide, 17-18 stumble, 19-20 cheer


def sad_runner(scale=2):
    """Sitting on the kerb staring at a dead phone (results screen)."""
    W, H = 48, 44
    pose = {'hip': (14, 30), 'lean': 16, 'head': 26, 'legs': [(82, 84), (74, 70)], 'arms': [(8, 78), (30, 40)],
            'phone_ang': 140, 'mouth': 'sad', 'look': 0.8}
    R = Rig(W, H, scale / 1.0)
    R.im = Image.new('RGBA', (W * S * scale, H * S * scale), (0, 0, 0, 0))
    R.d = ImageDraw.Draw(R.im)
    draw_runner(pose, rig=R)
    return harden(down(R.im), 100)


# ------------------------------------------------------------------ obstacles
def dog_frames():
    frames = []
    for i in range(4):
        ph = 2 * math.pi * i / 4
        b, d = big(36, 24)
        R = Rig(36, 24)
        R.im, R.d = b, d
        fur, fur_d, patch = (150, 96, 54, 255), (110, 66, 38, 255), (236, 220, 196, 255)
        bob = 1.2 * math.sin(2 * ph)
        body_y = 12 + bob
        # far legs
        for k, (hx, base) in enumerate(((10, ph), (25, ph + 0.6))):
            a = 35 * math.sin(base + math.pi)
            kn = endp((hx, body_y + 2), -a, 5)
            R.cap((hx, body_y + 2), kn, 3, fur_d)
            R.cap(kn, endp(kn, -a * 0.3, 5), 2.4, fur_d)
        # tail (wagging up)
        R.cap((28, body_y - 1), (33, body_y - 6 - 2 * math.sin(ph * 2)), 2.2, fur)
        # body
        R.cap((12, body_y), (26, body_y - 0.5), 9, fur)
        R.d.ellipse([R.P((15, body_y - 1))[0], R.P((15, body_y - 1))[1], R.P((22, body_y + 4))[0], R.P((22, body_y + 4))[1]], fill=patch)
        # near legs
        for k, (hx, base) in enumerate(((11, ph + math.pi * 0.2), (24, ph + math.pi * 0.8))):
            a = 38 * math.sin(base)
            kn = endp((hx, body_y + 3), -a, 5)
            R.cap((hx, body_y + 3), kn, 3.2, fur)
            R.cap(kn, endp(kn, -a * 0.3, 5), 2.6, fur)
            pw = endp(kn, -a * 0.3, 5)
            R.circ(pw, 1.2, patch, outline=False)
        # head (facing left)
        hc = (7, body_y - 5 + bob * 0.5)
        R.circ(hc, 4.6, fur)
        R.cap((5, hc[1] + 1), (1, hc[1] + 2), 3.4, fur)            # snout
        R.circ((0.6, hc[1] + 1.2), 1.1, (20, 14, 14, 255), outline=False)  # nose
        R.poly([(8, hc[1] - 3), (12, hc[1] - 8), (11, hc[1] - 1)], fur_d)  # ear
        R.d.ellipse([R.P((4, hc[1] - 2.2))[0], R.P((4, hc[1] - 2.2))[1], R.P((6, hc[1] - 0.2))[0], R.P((6, hc[1] - 0.2))[1]], fill=(20, 10, 10, 255))
        # tongue + open mouth (barking)
        if i % 2 == 0:
            R.poly([(1, hc[1] + 3.5), (4, hc[1] + 3), (3, hc[1] + 6)], (230, 90, 110, 255))
        # collar
        R.cap((7, hc[1] + 4.2), (10, hc[1] + 3.2), 1.4, (224, 60, 49, 255), outline=False)
        frames.append(harden(down(b), 100))
    return frames


def bin_sprite():
    R = Rig(22, 32)
    R.poly([(2, 6), (20, 6), (18, 28), (4, 28)], (30, 90, 60, 255))
    R.poly([(1, 3), (21, 3), (21, 7), (1, 7)], (24, 70, 48, 255))
    R.d.rectangle([R.P((14, 8))[0], R.P((14, 8))[1], R.P((17, 27))[0], R.P((17, 27))[1]], fill=(60, 140, 90, 255))
    R.circ((5, 28.5), 2.4, (20, 20, 24, 255))
    R.circ((17, 28.5), 2.4, (20, 20, 24, 255))
    R.d.text(R.P((11, 15)), '14', font=font('Black', int(6 * S)), fill=(250, 250, 240, 255), anchor='mm')
    # rubbish poking out
    R.poly([(5, 3), (8, -1), (10, 3)], (220, 220, 210, 255))
    R.circ((15, 2), 1.6, (200, 60, 50, 255))
    return R.out()


def braai_sprite(lit=True):
    R = Rig(34, 30)
    # legs
    R.cap((6, 16), (3, 29), 1.6, (40, 40, 44, 255))
    R.cap((28, 16), (31, 29), 1.6, (40, 40, 44, 255))
    R.cap((17, 18), (17, 29), 1.6, (40, 40, 44, 255))
    # half drum
    R.d.chord([R.P((2, 0))[0], R.P((2, 0))[1], R.P((32, 24))[0], R.P((32, 24))[1]], 0, 180, fill=OL)
    R.d.chord([R.P((3, 1))[0], R.P((3, 1))[1], R.P((31, 23))[0], R.P((31, 23))[1]], 0, 180, fill=(60, 64, 76, 255))
    R.d.chord([R.P((4, 2))[0], R.P((4, 2))[1], R.P((30, 22))[0], R.P((30, 22))[1]], 0, 60, fill=(110, 116, 130, 255))
    # coals + grid
    R.d.rectangle([R.P((3, 10))[0], R.P((3, 10))[1], R.P((31, 12.5))[0], R.P((31, 12.5))[1]], fill=(255, 120, 30, 255))
    for x in range(4, 31, 3):
        R.circ((x + 0.5, 11), 1.0, (255, 200, 60, 255), outline=False)
    R.d.line([R.P((1, 10)), R.P((33, 10))], fill=(30, 30, 34, 255), width=int(S * 1.2))
    # boerewors coil + chops
    x, y = R.P((11, 7.5))
    for rr in (4.6, 3.2, 1.8):
        R.d.arc([x - rr * S, y - rr * S * 0.55, x + rr * S, y + rr * S * 0.55], 0, 360, fill=(120, 50, 40, 255), width=int(S * 1.4))
    R.d.ellipse([R.P((18, 6))[0], R.P((18, 6))[1], R.P((26, 10))[0], R.P((26, 10))[1]], fill=(160, 80, 60, 255), outline=OL, width=S // 2)
    R.d.ellipse([R.P((21, 7))[0], R.P((21, 7))[1], R.P((23, 8.5))[0], R.P((23, 8.5))[1]], fill=(240, 220, 200, 255))
    return R.out()


def pothole_sprite():
    R = Rig(42, 10)
    R.d.ellipse([R.P((1, 1))[0], R.P((1, 1))[1], R.P((41, 9))[0], R.P((41, 9))[1]], fill=(70, 58, 50, 255))
    R.d.ellipse([R.P((3, 2))[0], R.P((3, 2))[1], R.P((39, 8.5))[0], R.P((39, 8.5))[1]], fill=(26, 20, 22, 255))
    R.d.ellipse([R.P((8, 4.5))[0], R.P((8, 4.5))[1], R.P((30, 8))[0], R.P((30, 8))[1]], fill=(70, 60, 110, 255))  # puddle
    R.d.line([R.P((12, 6)), R.P((20, 6))], fill=(255, 170, 120, 255), width=S)  # sky reflection
    for x in (4, 16, 30, 38):
        R.poly([(x, 1.5), (x + 3, 0), (x + 5, 2)], (150, 120, 90, 255), outline=False)
    return R.out()


def cable_hole_sprite():
    W, H = 48, 30
    R = Rig(W, H)
    # hole
    R.d.ellipse([R.P((2, 22))[0], R.P((2, 22))[1], R.P((34, 30))[0], R.P((34, 30))[1]], fill=(80, 60, 44, 255))
    R.d.ellipse([R.P((4, 23))[0], R.P((4, 23))[1], R.P((32, 29.5))[0], R.P((32, 29.5))[1]], fill=(20, 14, 16, 255))
    # cut cables sticking out
    for (x, col) in ((10, (224, 60, 49)), (16, (40, 90, 200)), (22, (255, 200, 40)), (27, (40, 40, 40))):
        R.cap((x, 26), (x - 2 + (x % 5), 16 + (x % 4)), 1.4, col + (255,))
        R.circ((x - 2 + (x % 5), 16 + (x % 4)), 0.9, (230, 140, 60, 255), outline=False)  # copper
    # danger tape on a stake
    R.cap((4, 28), (4, 12), 1.2, (180, 140, 90, 255))
    for i in range(8):
        col = (224, 50, 40, 255) if i % 2 == 0 else (250, 250, 247, 255)
        x0 = 4 + i * 4
        R.d.polygon([R.P((x0, 12 + i * 0.2)), R.P((x0 + 4, 12 + (i + 1) * 0.2)), R.P((x0 + 4, 14.5 + (i + 1) * 0.2)), R.P((x0, 14.5 + i * 0.2))], fill=col)
    # cone
    R.poly([(36, 28), (40, 6), (43, 6), (47, 28)], (255, 110, 20, 255))
    R.d.polygon([R.P((38.2, 18)), R.P((44.8, 18)), R.P((45.4, 21.5)), R.P((37.6, 21.5))], fill=(250, 250, 247, 255))
    R.d.polygon([R.P((39.4, 11)), R.P((43.6, 11)), R.P((44.0, 13.5)), R.P((39.0, 13.5))], fill=(250, 250, 247, 255))
    R.poly([(33, 27), (48, 27), (48, 30), (33, 30)], (255, 110, 20, 255))
    return R.out()


def trolley_sprite():
    W, H = 34, 30
    R = Rig(W, H)
    c = (180, 186, 200, 255)
    # basket
    R.d.polygon([R.P((2, 4)), R.P((28, 4)), R.P((25, 19)), R.P((6, 19))], outline=OL, width=int(S * 1.6))
    R.d.polygon([R.P((2, 4)), R.P((28, 4)), R.P((25, 19)), R.P((6, 19))], outline=c, width=int(S * 0.8))
    for x in np.arange(5, 27, 3):
        R.d.line([R.P((x, 4)), R.P((x - (x - 15) * 0.12, 19))], fill=c, width=int(S * 0.6))
    for y in (8, 12, 16):
        R.d.line([R.P((2.8 + (y - 4) * 0.27, y)), R.P((27.4 - (y - 4) * 0.2, y))], fill=c, width=int(S * 0.6))
    # handle (red plastic)
    R.cap((28, 4), (32, 1), 1.6, (210, 40, 40, 255))
    # chassis
    R.cap((6, 21), (27, 21), 1.4, c)
    R.cap((8, 19), (7, 26), 1.2, c)
    R.cap((24, 19), (25, 26), 1.2, c)
    R.circ((7, 27), 2.0, (30, 30, 34, 255))
    R.circ((25, 27), 2.0, (30, 30, 34, 255))
    # a wonky cardboard box inside
    R.poly([(9, 8), (17, 7), (18, 15), (10, 16)], (190, 140, 80, 255))
    return R.out()


def boom_sprite():
    """Security boom gate - post sits back against the wall, boom across head height."""
    W, H = 76, 56
    R = Rig(W, H)
    # post (at the right, standing on the back edge of the pavement: y=H-12)
    R.poly([(62, 12), (72, 12), (72, 44), (62, 44)], (230, 200, 40, 255))
    for y in (16, 24, 32, 40):
        R.d.polygon([R.P((62, y)), R.P((72, y - 3)), R.P((72, y)), R.P((62, y + 3))], fill=(30, 30, 30, 255))
    R.d.rectangle([R.P((60, 43))[0], R.P((60, 43))[1], R.P((74, 46))[0], R.P((74, 46))[1]], fill=(120, 120, 120, 255))
    # boom arm
    R.poly([(0, 18), (66, 17), (66, 22), (0, 23)], (250, 250, 247, 255))
    for i in range(0, 66, 10):
        R.d.polygon([R.P((i, 18.2)), R.P((i + 5, 18.1)), R.P((i + 5, 22.9)), R.P((i, 23))], fill=(224, 50, 40, 255))
    # hanging STOP sign
    R.cap((20, 23), (20, 27), 0.6, (60, 60, 60, 255))
    R.poly([(14, 27), (26, 27), (26, 34), (14, 34)], (224, 50, 40, 255))
    R.d.text(R.P((20, 30.5)), 'STOP', font=font('Black', int(4.5 * S)), fill=(255, 255, 255, 255), anchor='mm')
    return R.out()


def cables_sprite():
    """Cut cables dangling from the overhead line down to head height."""
    W, H = 30, 150
    R = Rig(W, H)
    for (x0, x1, col, ln) in ((10, 6, (30, 30, 34), 146), (16, 18, (224, 60, 49), 140), (21, 25, (40, 90, 200), 143)):
        pts = []
        for i in range(31):
            t = i / 30
            pts.append(R.P((x0 + (x1 - x0) * t * t + 1.5 * math.sin(t * 9), t * ln)))
        R.d.line(pts, fill=OL, width=int(S * 2.6))
        R.d.line(pts, fill=col + (255,), width=int(S * 1.4))
        ex, ey = pts[-1]
        R.d.ellipse([ex - 1.4 * S, ey - 1.4 * S, ex + 1.4 * S, ey + 1.4 * S], fill=(230, 140, 60, 255))
    # warning tag
    R.poly([(14, 118), (26, 118), (26, 126), (14, 126)], (255, 210, 0, 255))
    R.d.text(R.P((20, 122)), '!', font=font('Black', int(6 * S)), fill=(0, 0, 0, 255), anchor='mm')
    return R.out()


def hadeda_frames():
    """The loud hadeda ibis swooping in (faces left)."""
    frames = []
    for i in range(3):
        R = Rig(32, 20)
        body = (110, 104, 96, 255)
        wing = [(-7, -1), (-1, 4), (5, 6)][i]
        # far wing
        R.poly([(16, 10), (24, 10 + wing[0] * 0.8), (28, 10 + wing[0]), (20, 12)], (80, 76, 72, 255))
        R.cap((10, 11), (22, 11), 6, body)
        R.cap((22, 11), (29, 12), 3, body)  # tail
        R.circ((8, 9), 3.2, body)
        # long curved bill
        pts = [R.P((5.5, 9.5)), R.P((2.5, 11)), R.P((0.5, 14))]
        R.d.line(pts, fill=OL, width=int(S * 2.2))
        R.d.line(pts, fill=(60, 50, 48, 255), width=int(S * 1.2))
        R.d.ellipse([R.P((7, 7.6))[0], R.P((7, 7.6))[1], R.P((8.6, 9.2))[0], R.P((8.6, 9.2))[1]], fill=(240, 220, 160, 255))
        # iridescent near wing
        R.poly([(12, 10), (22, 10), (26, 10 + wing[1] * 1.4), (16, 12 + wing[1] * 0.6)], (70, 120, 96, 255))
        R.cap((10, 14), (12, 18), 1, (80, 70, 60, 255), outline=False)
        frames.append(R.out())
    return frames


# ------------------------------------------------------------------ collectibles
def coin_frames():
    frames = []
    for wf in (1.0, 0.7, 0.22, 0.7):
        R = Rig(14, 14)
        rx = 6 * wf
        R.d.ellipse([R.P((7 - rx - 0.8, 0.2))[0], R.P((7 - rx - 0.8, 0.2))[1], R.P((7 + rx + 0.8, 13.8))[0], R.P((7 + rx + 0.8, 13.8))[1]], fill=OL)
        R.d.ellipse([R.P((7 - rx, 1))[0], R.P((7 - rx, 1))[1], R.P((7 + rx, 13))[0], R.P((7 + rx, 13))[1]], fill=(240, 170, 30, 255))
        if wf > 0.5:
            R.d.ellipse([R.P((7 - rx + 1.2, 2.2))[0], R.P((7 - rx + 1.2, 2.2))[1], R.P((7 + rx - 1.2, 11.8))[0], R.P((7 + rx - 1.2, 11.8))[1]], fill=(255, 210, 70, 255))
            R.d.text(R.P((7, 7.2)), '5', font=font('Black', int(8 * S * wf)), fill=(190, 120, 20, 255), anchor='mm')
            R.d.arc([R.P((7 - rx + 1.5, 2.5))[0], R.P((7 - rx + 1.5, 2.5))[1], R.P((7 + rx - 1.5, 11.5))[0], R.P((7 + rx - 1.5, 11.5))[1]], 200, 260, fill=(255, 250, 200, 255), width=S)
        frames.append(R.out())
    return frames


def battery_sprite():
    R = Rig(11, 20)
    R.poly([(1.5, 3), (9.5, 3), (9.5, 19), (1.5, 19)], (0, 140, 80, 255))
    R.d.rectangle([R.P((2, 3.5))[0], R.P((2, 3.5))[1], R.P((9, 8))[0], R.P((9, 8))[1]], fill=(255, 192, 40, 255))
    R.poly([(3.5, 0.6), (7.5, 0.6), (7.5, 3), (3.5, 3)], (200, 200, 210, 255))
    R.d.text(R.P((5.5, 13)), '+', font=font('Black', int(8 * S)), fill=(255, 255, 255, 255), anchor='mm')
    R.d.line([R.P((8, 9)), R.P((8, 18))], fill=(100, 220, 150, 255), width=S)
    return R.out()


def powerbank_sprite():
    R = Rig(20, 13)
    R.d.rounded_rectangle([R.P((0.5, 1))[0], R.P((0.5, 1))[1], R.P((19.5, 12.5))[0], R.P((19.5, 12.5))[1]], radius=3 * S, fill=OL)
    R.d.rounded_rectangle([R.P((1.5, 2))[0], R.P((1.5, 2))[1], R.P((18.5, 11.5))[0], R.P((18.5, 11.5))[1]], radius=2.5 * S, fill=(40, 44, 60, 255))
    R.d.rounded_rectangle([R.P((1.5, 2))[0], R.P((1.5, 2))[1], R.P((18.5, 4))[0], R.P((18.5, 4))[1]], radius=1 * S, fill=(90, 96, 120, 255))
    for k in range(4):
        R.d.ellipse([R.P((4 + k * 3.4, 7))[0], R.P((4 + k * 3.4, 7))[1], R.P((6 + k * 3.4, 9))[0], R.P((6 + k * 3.4, 9))[1]], fill=(80, 255, 120, 255))
    R.d.polygon([R.P((16, 5)), R.P((14, 8)), R.P((16, 8)), R.P((15, 11))], fill=(255, 200, 40, 255))
    return R.out()


def solar_lamp_sprite():
    R = Rig(14, 20)
    R.poly([(0.5, 3), (13.5, 3), (12, 6), (2, 6)], (40, 60, 130, 255))  # panel top
    R.d.line([R.P((4, 3.5)), R.P((4, 5.5))], fill=(150, 170, 230, 255), width=S // 2)
    R.d.line([R.P((7, 3.5)), R.P((7, 5.5))], fill=(150, 170, 230, 255), width=S // 2)
    R.d.line([R.P((10, 3.5)), R.P((10, 5.5))], fill=(150, 170, 230, 255), width=S // 2)
    R.cap((7, 0.5), (7, 3), 0.8, (60, 60, 60, 255))
    R.d.rounded_rectangle([R.P((2.5, 6))[0], R.P((2.5, 6))[1], R.P((11.5, 17))[0], R.P((11.5, 17))[1]], radius=2 * S, fill=OL)
    R.d.rounded_rectangle([R.P((3.5, 7))[0], R.P((3.5, 7))[1], R.P((10.5, 16))[0], R.P((10.5, 16))[1]], radius=2 * S, fill=(255, 236, 160, 255))
    R.circ((7, 11.5), 2.2, (255, 255, 230, 255), outline=False)
    R.poly([(2, 17), (12, 17), (12, 19.5), (2, 19.5)], (60, 60, 70, 255))
    return R.out()


def bubble(icon_fn, col):
    """Power-up: icon in a glowing gold-rimmed bubble (22x22)."""
    R = Rig(22, 22)
    R.d.ellipse([R.P((0.3, 0.3))[0], R.P((0.3, 0.3))[1], R.P((21.7, 21.7))[0], R.P((21.7, 21.7))[1]], fill=OL)
    R.d.ellipse([R.P((1.2, 1.2))[0], R.P((1.2, 1.2))[1], R.P((20.8, 20.8))[0], R.P((20.8, 20.8))[1]], fill=(255, 192, 40, 255))
    R.d.ellipse([R.P((2.6, 2.6))[0], R.P((2.6, 2.6))[1], R.P((19.4, 19.4))[0], R.P((19.4, 19.4))[1]], fill=col + (255,))
    R.d.arc([R.P((4, 4))[0], R.P((4, 4))[1], R.P((18, 18))[0], R.P((18, 18))[1]], 200, 260, fill=(255, 255, 255, 255), width=S)
    icon_fn(R)
    return R.out()


def ic_generator(R, ox=0, oy=0, s=1.0):
    P = lambda x, y: R.P((ox + x * s, oy + y * s))
    R.d.rectangle([*P(5, 7), *P(17, 15)], fill=OL)
    R.d.rectangle([*P(6, 8), *P(16, 14)], fill=(255, 200, 40, 255))
    R.d.rectangle([*P(6, 8), *P(16, 9.5)], fill=(255, 240, 150, 255))
    R.d.rectangle([*P(8, 10), *P(12, 13)], fill=(40, 40, 40, 255))
    R.d.line([P(14, 7), P(14, 4), P(16, 4)], fill=OL, width=int(S * 1.2 * s))
    R.d.ellipse([*P(6, 14), *P(9, 17)], fill=(30, 30, 30, 255))
    R.d.ellipse([*P(13, 14), *P(16, 17)], fill=(30, 30, 30, 255))


def ic_inverter(R, ox=0, oy=0, s=1.0):
    P = lambda x, y: R.P((ox + x * s, oy + y * s))
    R.d.rounded_rectangle([*P(5, 5), *P(17, 17)], radius=int(2 * S * s), fill=OL)
    R.d.rounded_rectangle([*P(6, 6), *P(16, 16)], radius=int(2 * S * s), fill=(235, 235, 240, 255))
    pts = [P(7 + i * 0.5, 11 - 3 * math.sin(i * 0.5 / 8 * 2 * math.pi)) for i in range(17)]
    R.d.line(pts, fill=(0, 140, 80, 255), width=int(S * 1.4 * s))
    R.d.ellipse([*P(13.5, 7), *P(15, 8.5)], fill=(80, 220, 120, 255))


def ic_candle(R, ox=0, oy=0, s=1.0):
    P = lambda x, y: R.P((ox + x * s, oy + y * s))
    R.d.rectangle([*P(8, 9), *P(14, 18)], fill=OL)
    R.d.rectangle([*P(9, 10), *P(13, 17)], fill=(250, 246, 230, 255))
    R.d.polygon([P(11, 3), P(13.2, 7.5), P(11, 9.5), P(8.8, 7.5)], fill=(255, 150, 30, 255))
    R.d.polygon([P(11, 5), P(12.2, 7.6), P(11, 8.8), P(9.8, 7.6)], fill=(255, 240, 150, 255))
    R.d.ellipse([*P(9.5, 9), *P(12.5, 11)], fill=(255, 255, 255, 255))


def ic_solar(R, ox=0, oy=0, s=1.0):
    P = lambda x, y: R.P((ox + x * s, oy + y * s))
    R.d.ellipse([*P(12, 3), *P(18, 9)], fill=(255, 220, 60, 255))
    R.d.polygon([P(4, 10), P(16, 10), P(18, 17), P(2, 17)], fill=OL)
    R.d.polygon([P(5, 11), P(15.4, 11), P(16.8, 16), P(3.4, 16)], fill=(40, 70, 160, 255))
    for x in (7.5, 10.5, 13.3):
        R.d.line([P(x, 11), P(x + (x - 10) * 0.25, 16)], fill=(160, 190, 255, 255), width=max(1, int(S * 0.5 * s)))
    R.d.line([P(4.2, 13.5), P(16.2, 13.5)], fill=(160, 190, 255, 255), width=max(1, int(S * 0.5 * s)))


ICONS = [(ic_generator, (200, 70, 40)), (ic_inverter, (40, 90, 170)), (ic_candle, (120, 50, 130)), (ic_solar, (20, 130, 90))]


def mini_icon(fn, col):
    R = Rig(14, 14)
    R.d.rounded_rectangle([R.P((0, 0))[0], R.P((0, 0))[1], R.P((14, 14))[0], R.P((14, 14))[1]], radius=3 * S, fill=col + (255,))
    fn(R, ox=-1.3, oy=-1.3, s=0.72)
    return harden(down(R.im), 100)


# ------------------------------------------------------------------ FX
def sparkle_frames():
    out = []
    for r_ in (2, 4, 6, 3):
        R = Rig(13, 13)
        c = (6.5, 6.5)
        R.d.polygon([R.P((6.5, 6.5 - r_)), R.P((7.3, 5.7)), R.P((6.5 + r_, 6.5)), R.P((7.3, 7.3)), R.P((6.5, 6.5 + r_)),
                     R.P((5.7, 7.3)), R.P((6.5 - r_, 6.5)), R.P((5.7, 5.7))], fill=(255, 250, 200, 255))
        R.circ(c, 0.9, (255, 255, 255, 255), outline=False)
        out.append(R.out())
    return out


def dust_frames():
    out = []
    for i, r_ in enumerate((2.5, 3.5, 4.2)):
        R = Rig(12, 10)
        a = 255
        col = [(210, 180, 140, a), (190, 160, 124, a), (170, 146, 116, a)][i]
        R.circ((6 - i, 6), r_, col, outline=False)
        R.circ((8 + i * 0.3, 7), r_ * 0.7, col, outline=False)
        out.append(R.out())
    return out


def smoke_frames():
    out = []
    for i, r_ in enumerate((2.5, 3.6, 4.6, 5.4)):
        R = Rig(14, 14)
        v = 120 + i * 18
        R.circ((7, 7), r_, (v, v - 6, v + 8, 255), outline=False)
        R.circ((5.5, 6), r_ * 0.6, (v + 20, v + 14, v + 26, 255), outline=False)
        out.append(R.out())
    return out


def spark_frames():
    out = []
    for i in range(2):
        R = Rig(12, 12)
        for k in range(6):
            a = k * 60 + i * 30
            R.d.line([R.P((6, 6)), R.P(endp((6, 6), a, 5 - (k % 2) * 2))], fill=(255, 240, 120, 255), width=S)
        R.circ((6, 6), 1.2, (255, 255, 255, 255), outline=False)
        out.append(R.out())
    return out


def sheet(frames, name):
    """Pack equal-size frames horizontally into one image."""
    w = max(f.width for f in frames)
    h = max(f.height for f in frames)
    im = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        im.alpha_composite(f, (i * w, h - f.height))
    save(im, name)
    return w, h


def main():
    rf = runner_frames()
    print('runner', sheet(rf, 'runner'), len(rf))
    sad = sad_runner(2)
    save(sad, 'runner_sad')
    print('dog', sheet(dog_frames(), 'dog'))
    save(bin_sprite(), 'ob_bin')
    save(braai_sprite(), 'ob_braai')
    save(pothole_sprite(), 'ob_pothole')
    save(cable_hole_sprite(), 'ob_hole')
    save(trolley_sprite(), 'ob_trolley')
    save(boom_sprite(), 'ob_boom')
    save(cables_sprite(), 'ob_cables')
    print('hadeda', sheet(hadeda_frames(), 'hadeda'))
    print('coin', sheet(coin_frames(), 'coin'))
    save(battery_sprite(), 'it_battery')
    save(powerbank_sprite(), 'it_bank')
    save(solar_lamp_sprite(), 'it_lamp')
    print('pu', sheet([bubble(f, c) for f, c in ICONS], 'powerups'))
    print('mini', sheet([mini_icon(f, c) for f, c in ICONS], 'pu_mini'))
    print('sparkle', sheet(sparkle_frames(), 'fx_sparkle'))
    print('dust', sheet(dust_frames(), 'fx_dust'))
    print('smoke', sheet(smoke_frames(), 'fx_smoke'))
    print('spark', sheet(spark_frames(), 'fx_spark'))
    # big preview of runner frames
    w = rf[0].width
    pv = Image.new('RGBA', (w * len(rf), rf[0].height), (90, 60, 110, 255))
    for i, f in enumerate(rf):
        pv.alpha_composite(f, (i * w, 0))
    pv.resize((pv.width * 3, pv.height * 3), Image.NEAREST).save(os.path.join(PREV, '_runner_sheet.png'))


if __name__ == '__main__':
    main()
