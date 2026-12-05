"""Lekker Braai Master - original kwela music + sound effects (all synthesised).
run: python -I art/make_audio.py [music] [sfx]"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
import numpy as np  # noqa: E402
from sa_audio import *  # noqa: E402,F401
import sa_audio as sa  # noqa: E402

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview', 'audio')
os.makedirs(PREV, exist_ok=True)
RATE = 16384
R = np.random.default_rng(77)
groups = set(sys.argv[1:]) or {'music', 'sfx'}

# ------------------------------------------------------------------ theory helpers
G_MAJOR = [7, 9, 11, 0, 2, 4, 6]   # pitch classes G A B C D E F#


def third_below(n):
    m = midi(n)
    pc = m % 12
    if pc not in G_MAJOR:
        return m - 4
    i = G_MAJOR.index(pc)
    j = (i - 2) % 7
    d = (pc - G_MAJOR[j]) % 12
    return m - d


CHORDS = {
    'G': ['G2', 'B2', 'D3'], 'C': ['C3', 'E3', 'G3'], 'D': ['D3', 'F#3', 'A3'], 'A7': ['A2', 'C#3', 'E3'],
    'Em': ['E2', 'G2', 'B2'],
}
VOICE = {   # guitar skank voicings
    'G': ['G3', 'B3', 'D4', 'G4'], 'C': ['G3', 'C4', 'E4', 'G4'], 'D': ['F#3', 'A3', 'D4', 'F#4'],
    'A7': ['G3', 'A3', 'C#4', 'E4'], 'Em': ['G3', 'B3', 'E4', 'G4'],
}

MEL_A = [
    [(0, 'D5', .5), (.5, 'G5', .5), (1, 'B5', .75), (1.75, 'A5', .25), (2, 'G5', .5), (2.5, 'B5', .5), (3, 'D6', 1)],
    [(0, 'E6', .5), (.5, 'D6', .5), (1, 'C6', .5), (1.5, 'E6', .5), (2, 'G5', 1), (3, 'E5', .5), (3.5, 'G5', .5)],
    [(0, 'B5', .75), (.75, 'A5', .25), (1, 'G5', .5), (1.5, 'B5', .5), (2, 'D6', .5), (2.5, 'B5', .5), (3, 'G5', 1)],
    [(0, 'A5', .5), (.5, 'F#5', .5), (1, 'A5', .5), (1.5, 'D6', .5), (2, 'C6', .5), (2.5, 'A5', .5), (3, 'F#5', .5), (3.5, 'A5', .5)],
    [(0, 'D5', .5), (.5, 'G5', .5), (1, 'B5', .75), (1.75, 'A5', .25), (2, 'G5', .5), (2.5, 'D6', .5), (3, 'G6', 1)],
    [(0, 'E6', .5), (.5, 'G6', .5), (1, 'E6', .5), (1.5, 'C6', .5), (2, 'E6', .75), (2.75, 'D6', .25), (3, 'C6', 1)],
    [(0, 'A5', .5), (.5, 'B5', .5), (1, 'C6', .5), (1.5, 'A5', .5), (2, 'F#5', .5), (2.5, 'A5', .5), (3, 'D6', .5), (3.5, 'C6', .5)],
    [(0, 'B5', 1.5), (1.5, 'A5', .5), (2, 'G5', 1.5), (3.5, 'D5', .5)],
]
MEL_B = [
    [(0, 'G6', .5), (.5, 'E6', .5), (1, 'G6', .5), (1.5, 'E6', .5), (2, 'C6', .5), (2.5, 'D6', .5), (3, 'E6', 1)],
    [(0, 'D6', .5), (.5, 'B5', .5), (1, 'D6', .5), (1.5, 'B5', .5), (2, 'G5', .5), (2.5, 'A5', .5), (3, 'B5', 1)],
    [(0, 'A5', .25), (.25, 'B5', .25), (.5, 'A5', .5), (1, 'F#5', .5), (1.5, 'A5', .5), (2, 'D6', .5), (2.5, 'E6', .5), (3, 'F#6', 1)],
    [(0, 'G6', 1.5), (1.5, 'D6', .5), (2, 'B5', .5), (2.5, 'D6', .5), (3, 'G6', .5), (3.5, 'F#6', .5)],
    [(0, 'E6', .5), (.5, 'C6', .5), (1, 'E6', .5), (1.5, 'G6', .5), (2, 'E6', .5), (2.5, 'D6', .5), (3, 'C6', 1)],
    [(0, 'B5', .5), (.5, 'D6', .5), (1, 'G6', .5), (1.5, 'D6', .5), (2, 'B5', .5), (2.5, 'A5', .5), (3, 'G5', 1)],
    [(0, 'E6', .5), (.5, 'C#6', .5), (1, 'A5', .5), (1.5, 'C#6', .5), (2, 'E6', .5), (2.5, 'G6', .5), (3, 'E6', .5), (3.5, 'C#6', .5)],
    [(0, 'D6', .5), (.5, 'A5', .5), (1, 'F#5', .5), (1.5, 'A5', .5), (2, 'D6', 1), (3, 'C6', .5), (3.5, 'A5', .5)],
]
CH_A = ['G', 'C', 'G', 'D', 'G', 'C', 'D', 'G']
CH_B = ['C', 'G', 'D', 'G', 'C', 'G', 'A7', 'D']


def swing(b, amt=0.08):
    f = b - int(b)
    if abs(f - 0.5) < 1e-6:
        return int(b) + 0.5 + amt
    if abs(f - 0.25) < 1e-6:
        return int(b) + 0.25 + amt * 0.5
    if abs(f - 0.75) < 1e-6:
        return int(b) + 0.75 + amt
    return b


_gcache = {}


def gtr(n, dur, bright):
    k = (n, round(dur, 3), bright)
    if k not in _gcache:
        _gcache[k] = guitar(note(n), dur, 1.0, bright)
    return _gcache[k]


def strum(chord, dur, vel, bright=0.75, down=True, gap=0.007):
    notes = VOICE[chord] if down else VOICE[chord][::-1]
    n = int((dur + gap * 4) * sa.SR)
    out = np.zeros(n)
    for i, nn in enumerate(notes):
        s = gtr(nn, dur, bright)
        o = int(i * gap * sa.SR)
        out[o:o + len(s)] += s[:n - o]
    env = np.ones(n)
    rel = int(0.03 * sa.SR)
    cut = int(dur * sa.SR)
    env[cut:] = 0
    env[max(0, cut - rel):cut] *= np.linspace(1, 0, min(rel, cut))
    return out * env * vel * 0.45


def walk_bass(song, bars, chords, vel=1.0, beats=(0, 1, 2, 3), bus=None):
    roots = {'G': 'G2', 'C': 'C3', 'D': 'D3', 'A7': 'A2', 'Em': 'E2'}
    for b, ch in enumerate(chords):
        tones = CHORDS[ch]
        nxt = chords[(b + 1) % len(chords)]
        tgt = midi(roots[nxt])
        seq = [midi(tones[0]), midi(tones[1]), midi(tones[2]), tgt - 1 if (b % 2) else tgt + 2]
        for i in beats:
            song.add(bass(note(seq[i]), 0.42 if len(beats) == 4 else 0.8, vel * (1.0 if i == 0 else 0.85)), bars + b, swing(i), bus=bus)


def kwela_game():
    bpm = 128
    song = Song(bpm=bpm, bars=16, tail=3.0)
    chords = CH_A + CH_B
    mel = MEL_A + MEL_B
    for bar in range(16):
        ch = chords[bar]
        # guitar: 8th-note chops, offbeat skank accented
        for e in range(8):
            b = e * 0.5
            off = e % 2 == 1
            song.add(strum(ch, 0.16 if off else 0.11, 0.95 if off else 0.42, bright=0.8, down=not off), bar, swing(b), bus='gtr')
        # melody (pennywhistle)
        for (b, n, d) in mel[bar]:
            song.add(pennywhistle(note(n), d * 60 / bpm * 0.95, 0.95), bar, swing(b), bus='mel')
            if bar >= 8:
                song.add(pennywhistle(note(third_below(n)), d * 60 / bpm * 0.95, 0.42), bar, swing(b), bus='mel')
        # drums
        song.add(kick(0.3, 0.9), bar, 0)
        song.add(kick(0.3, 0.75), bar, 2)
        if bar % 2 == 1:
            song.add(kick(0.25, 0.5), bar, swing(2.5))
        song.add(snare(0.18, 0.38), bar, 1)
        song.add(snare(0.18, 0.38), bar, 3)
        song.add(woodblock(1150, 0.1, 0.35), bar, 1)
        song.add(woodblock(1150, 0.1, 0.35), bar, 3)
        for e in range(8):
            song.add(shaker(0.08, 0.75 if e % 2 else 0.45), bar, swing(e * 0.5))
        if bar in (7, 15):
            for k, b in enumerate((3.0, 3.25, 3.5, 3.75)):
                song.add(snare(0.12, 0.3 + 0.12 * k), bar, b)
            song.add(hat(0.06, 0.8, open_=True), bar, swing(3.5))
    walk_bass(song, 0, chords, 1.0, bus='bass')
    mix = song.render(fx={'mel': lambda x: reverb(x * 1.0, 0.22, 1.3), 'gtr': lambda x: reverb(x * 0.75, 0.12, 0.9),
                          'bass': lambda x: x * 1.05}, master=0.92)
    return mix


def kwela_mellow():
    bpm = 100
    bars = 12
    song = Song(bpm=bpm, bars=bars, tail=3.0)
    mel = MEL_A[0:4] + MEL_B[0:4] + MEL_A[4:8]
    chords = CH_A[0:4] + CH_B[0:4] + CH_A[4:8]
    for bar in range(bars):
        ch = chords[bar]
        tones = VOICE[ch]
        pat = [0, 2, 1, 3, 2, 1, 3, 2]
        for e in range(8):
            n = tones[pat[e]]
            song.add(gtr(n, 0.5, 0.45) * 0.42, bar, swing(e * 0.5, 0.06), bus='gtr')
        for (b, n, d) in mel[bar]:
            mm = midi(n) - 12
            song.add(marimba(note(mm), max(0.35, d * 60 / bpm), 0.9), bar, swing(b, 0.06), bus='mel')
            song.add(kalimba(note(mm + 12), 0.5, 0.18), bar, swing(b, 0.06), bus='mel')
        song.add(pad([note(x) for x in CHORDS[ch]], 4 * 60 / bpm, 0.45, bright=1100), bar, 0, bus='pad')
        for e in range(8):
            song.add(shaker(0.07, 0.4 if e % 2 else 0.22), bar, swing(e * 0.5, 0.06))
        song.add(kick(0.3, 0.45, 50), bar, 0)
        song.add(woodblock(900, 0.1, 0.22), bar, 3)
    walk_bass(song, 0, chords, 0.75, beats=(0, 2), bus='bass')
    mix = song.render(fx={'mel': lambda x: reverb(x, 0.3, 1.8), 'gtr': lambda x: reverb(x, 0.25, 1.5),
                          'pad': lambda x: x * 0.8}, master=0.86)
    return mix


# ------------------------------------------------------------------ sfx
def T(d):
    return np.arange(int(d * sa.SR)) / sa.SR


def nz(n):
    return R.standard_normal(n)


def env(n, a, d):
    t = np.arange(n) / sa.SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def s_sizzle_loop():
    d = 1.5
    t = T(d)
    x = highpass(nz(len(t)), 2600) * 0.22
    x = lowpass(x, 9000)
    pops = np.zeros(len(t))
    for _ in range(70):
        i = R.integers(0, len(t) - 400)
        k = R.integers(60, 300)
        pops[i:i + k] += nz(k) * np.exp(-np.arange(k) / k * 5) * R.uniform(0.4, 1.0)
    pops = highpass(pops, 1500)
    x = x * (0.8 + 0.2 * np.sin(2 * np.pi * 2 * t)) + pops * 0.55
    # seamless loop: crossfade tail into head
    f = int(0.25 * sa.SR)
    x[:f] = x[:f] * np.linspace(0, 1, f) + x[-f:] * np.linspace(1, 0, f)
    return x[:-f] * 0.9


def s_sizzle_burst(d=0.55):
    t = T(d)
    x = highpass(nz(len(t)), 2500) * env(len(t), 0.005, 0.25)
    pops = np.zeros(len(t))
    for _ in range(20):
        i = R.integers(0, len(t) - 300)
        pops[i:i + 200] += nz(200) * np.exp(-np.arange(200) / 40)
    return (x * 0.5 + highpass(pops, 1500) * 0.35)


def s_flip():
    t = T(0.22)
    whoosh = bandpass(nz(len(t)), 500, 3000) * np.sin(np.pi * np.minimum(1, t / 0.12)) ** 2 * (t < 0.12) * 0.6
    slap = np.zeros(len(t))
    i = int(0.1 * sa.SR)
    tt = t[:len(t) - i]
    slap[i:] = (lowpass(nz(len(tt)), 2500) * np.exp(-tt * 40) * 0.8 + np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 30) * 0.5)
    out = whoosh + slap
    out = np.concatenate([out, np.zeros(int(0.3 * sa.SR))])
    sz = s_sizzle_burst(0.4) * 0.6
    j = int(0.11 * sa.SR)
    out[j:j + len(sz)] += sz[:len(out) - j]
    return out


def s_place():
    t = T(0.12)
    slap = lowpass(nz(len(t)), 2000) * np.exp(-t * 45) + np.sin(2 * np.pi * 130 * t) * np.exp(-t * 35) * 0.6
    sz = s_sizzle_burst(0.7) * 0.9
    out = np.zeros(len(sz) + 400)
    out[:len(slap)] += slap
    out[300:300 + len(sz)] += sz
    return out


def s_kaching():
    t = T(0.7)
    bell = (np.sin(2 * np.pi * 2093 * t) + 0.6 * np.sin(2 * np.pi * 2637 * t) + 0.35 * np.sin(2 * np.pi * 4186 * t)) * np.exp(-t * 6)
    rattle = np.zeros(len(t))
    for k in range(5):
        i = int((0.0 + k * 0.018) * sa.SR)
        n = int(0.02 * sa.SR)
        rattle[i:i + n] += bandpass(nz(n), 2000, 7000) * np.exp(-np.arange(n) / n * 4) * 0.6
    bell[: int(0.06 * sa.SR)] *= 0
    return rattle * 0.8 + np.roll(bell, 0) * 0.42


def s_coin():
    return sfx_coin() * 0.8


def s_happy():
    seq = ['G5', 'B5', 'D6', 'G6']
    out = np.concatenate([marimba(note(n), 0.09)[:int(0.07 * sa.SR)] for n in seq[:3]] + [marimba(note(seq[3]), 0.4)])
    w = pennywhistle(note('D6'), 0.35, 0.7)
    t = T(0.35)
    glide = np.sin(2 * np.pi * np.cumsum(note('D6') * (1 + 0.5 * t / 0.35)) / sa.SR) * np.sin(np.pi * t / 0.35) * 0.25
    res = np.zeros(len(out) + len(w))
    res[:len(out)] += out
    res[int(0.12 * sa.SR):int(0.12 * sa.SR) + len(glide)] += glide
    return res


def s_eish():
    """grumpy descending 'eish' - brass wah plus a vocal-ish formant groan"""
    t = T(0.65)
    f = 260 * np.exp(-t * 1.0) * (1 + 0.03 * np.sin(2 * np.pi * 7 * t))
    ph = 2 * np.pi * np.cumsum(f) / sa.SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 18))
    form = bandpass(saw, 300, 1600) + 0.5 * bandpass(saw, 2000, 3200)
    hiss = bandpass(nz(len(t)), 3000, 7000) * (np.clip((t - 0.38) / 0.1, 0, 1)) * np.exp(-np.clip(t - 0.45, 0, 1) * 10) * 0.6
    e = env_adsr(len(t), 0.03, 0.2, 0.7, 0.15)
    return (form * 0.5 * e + hiss) * 0.9


def s_refuse():
    t = T(0.32)
    x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 116 * t)) * 0.5
    x = lowpass(x, 1800)
    e = ((t < 0.12) | ((t > 0.16) & (t < 0.3))).astype(float)
    return x * e * 0.4


def s_whoosh():
    t = T(0.9)
    x = nz(len(t))
    # sweeping band
    out = np.zeros(len(t))
    seg = 8
    L = len(t) // seg
    for k in range(seg):
        lo = 200 + 120 * k
        out[k * L:(k + 1) * L] = bandpass(x[k * L:(k + 1) * L + 0], lo, lo * 5)[:L]
    out = lowpass(out, 6000)
    e = np.minimum(1, t / 0.15) * np.exp(-t * 3)
    rumble = lowpass(nz(len(t)), 200) * e * 2.0
    crack = np.zeros(len(t))
    for _ in range(12):
        i = R.integers(0, len(t) - 200)
        crack[i:i + 120] += nz(120) * np.exp(-np.arange(120) / 25)
    return (out * e * 0.7 + rumble * 0.4 + highpass(crack, 2000) * 0.3)


def woof(f0=420, d=0.16):
    t = T(d)
    f = f0 * (1 + 0.5 * np.exp(-t * 30)) * np.exp(-t * 2)
    ph = 2 * np.pi * np.cumsum(f) / sa.SR
    v = sum(np.sin(k * ph) / k ** 0.8 for k in range(1, 12))
    v = bandpass(v, 300, 2500) + bandpass(nz(len(t)), 600, 3000) * 0.25
    return np.tanh(2 * v) * env_adsr(len(t), 0.005, 0.05, 0.7, 0.06) * 0.6


def s_bark():
    a = woof(440, 0.15)
    b = woof(400, 0.17)
    return np.concatenate([a, np.zeros(int(0.08 * sa.SR)), b])


def s_yelp():
    t = T(0.28)
    f = 900 * (1 + 0.6 * np.sin(np.pi * t / 0.28)) * np.exp(-t * 1.5)
    ph = 2 * np.pi * np.cumsum(f) / sa.SR
    v = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    return v * env_adsr(len(t), 0.01, 0.1, 0.6, 0.08) * 0.45


def s_chomp():
    out = []
    for k in range(3):
        t = T(0.09)
        out.append(lowpass(nz(len(t)), 1800) * np.exp(-t * 50) * 0.8 + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 60) * 0.4)
        out.append(np.zeros(int(0.06 * sa.SR)))
    return np.concatenate(out)


def s_clunk():
    t = T(1.1)
    thunk = lowpass(nz(len(t)), 600) * np.exp(-t * 25) * 1.4 + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14)
    clack = highpass(nz(len(t)), 2000) * np.exp(-t * 120) * 0.6
    hum = (np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t) + 0.3 * np.sin(2 * np.pi * 150 * t))
    f = 50 * np.exp(-t * 2.2)
    hum = np.sin(2 * np.pi * np.cumsum(f * 2) / sa.SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 4) / sa.SR)
    hum = hum * np.exp(-t * 3) * 0.35
    return np.tanh(1.5 * (thunk + clack + hum)) * 0.8


def s_poweron():
    t = T(0.8)
    buzz = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t)) * np.exp(-t * 8) * 0.3
    chime = np.zeros(len(t))
    for k, n in enumerate(['C6', 'E6', 'G6']):
        s = marimba(note(n), 0.4)
        i = int((0.12 + 0.08 * k) * sa.SR)
        chime[i:i + len(s)] += s[:len(t) - i]
    return buzz + chime * 0.8


def s_stir():
    t = T(0.22)
    f = 180 + 500 * (t / 0.22) ** 1.5
    b = np.sin(2 * np.pi * np.cumsum(f) / sa.SR) * np.sin(np.pi * t / 0.22) * 0.5
    sq = bandpass(nz(len(t)), 300, 1500) * np.exp(-t * 12) * 0.25
    return b + sq


def s_log():
    t = T(0.35)
    knock = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 22) + 0.5 * np.sin(2 * np.pi * 410 * t) * np.exp(-t * 30)
    n = lowpass(nz(len(t)), 3000) * np.exp(-t * 35) * 0.6
    sparks = np.zeros(len(t))
    for _ in range(8):
        i = R.integers(int(0.05 * sa.SR), len(t) - 200)
        sparks[i:i + 100] += highpass(nz(100), 3000) * np.exp(-np.arange(100) / 20)
    return knock * 0.7 + n + sparks * 0.4


def s_tick():
    return woodblock(1800, 0.07, 0.9) * 0.9


def s_star():
    a = marimba(note('E6'), 0.5) + 0.5 * marimba(note('B6'), 0.5)
    t = T(0.5)
    shimmer = np.sin(2 * np.pi * 3520 * t) * np.exp(-t * 9) * 0.15
    return (a + shimmer) * 0.85


def s_fanfare():
    seq = [('G4', 0.12), ('B4', 0.12), ('D5', 0.12), ('G5', 0.5)]
    out = np.zeros(int(1.3 * sa.SR))
    pos = 0
    for n, d in seq:
        s = brass(note(n), d + 0.08) + brass(note(n) * 1.5, d + 0.08) * 0.4
        i = int(pos * sa.SR)
        out[i:i + len(s)] += s[:len(out) - i]
        pw = pennywhistle(note(n) * 2, d + 0.05, 0.6)
        out[i:i + len(pw)] += pw[:len(out) - i] * 0.6
        pos += d
    return out * 1.2


def s_whistle():
    """day-start pennywhistle flourish"""
    seq = [('D6', .07), ('E6', .07), ('D6', .07), ('B5', .07), ('G5', .1), ('D6', .3)]
    out = []
    for n, d in seq:
        out.append(pennywhistle(note(n), d, 1.0))
    return np.concatenate(out) * 1.1


def s_timeup():
    t = T(0.9)
    f = 2600 * (1 + 0.06 * np.sign(np.sin(2 * np.pi * 28 * t)))
    w = np.sin(2 * np.pi * np.cumsum(f) / sa.SR) * env_adsr(len(t), 0.01, 0.05, 0.85, 0.1) * 0.35
    return w


def s_rain():
    t = T(1.6)
    x = bandpass(nz(len(t)), 800, 8000) * 0.25
    drops = np.zeros(len(t))
    for _ in range(90):
        i = R.integers(0, len(t) - 300)
        k = 160
        drops[i:i + k] += np.sin(2 * np.pi * R.uniform(1800, 4000) * np.arange(k) / sa.SR) * np.exp(-np.arange(k) / 30)
    e = np.minimum(1, t / 0.3) * np.minimum(1, (1.6 - t) / 0.4)
    return (x + drops * 0.25) * e


def s_tss():
    t = T(0.45)
    return highpass(nz(len(t)), 3500) * env(len(t), 0.01, 0.12) * 0.6


def s_burn():
    t = T(0.6)
    poof = lowpass(nz(len(t)), 900) * env(len(t), 0.01, 0.12) * 1.2
    crackle = np.zeros(len(t))
    for _ in range(18):
        i = R.integers(0, len(t) - 200)
        crackle[i:i + 100] += nz(100) * np.exp(-np.arange(100) / 18)
    f = 500 * np.exp(-t * 3)
    sad = np.sign(np.sin(2 * np.pi * np.cumsum(f) / sa.SR)) * np.exp(-t * 4) * 0.12
    return poof + highpass(crackle, 1800) * 0.4 + lowpass(sad, 1500)


def s_arrive():
    a = marimba(note('C6'), 0.25) * 0.7
    b = marimba(note('G6'), 0.4) * 0.6
    out = np.zeros(len(a) + len(b))
    out[:len(a)] += a
    out[int(0.09 * sa.SR):int(0.09 * sa.SR) + len(b)] += b
    return out


def s_lose():
    seq = [('G4', .18), ('F#4', .18), ('F4', .18), ('E4', .6)]
    out = [brass(note(n), d) for n, d in seq]
    return np.concatenate(out) * 0.9


SFX = {
    'sizzle': s_sizzle_loop, 'flip': s_flip, 'place': s_place, 'kaching': s_kaching, 'coin': s_coin,
    'happy': s_happy, 'eish': s_eish, 'refuse': s_refuse, 'whoosh': s_whoosh, 'bark': s_bark, 'yelp': s_yelp,
    'chomp': s_chomp, 'clunk': s_clunk, 'poweron': s_poweron, 'stir': s_stir, 'logthud': s_log, 'tick': s_tick,
    'star': s_star, 'fanfare': s_fanfare, 'whistle': s_whistle, 'timeup': s_timeup, 'rain': s_rain, 'tss': s_tss,
    'burn': s_burn, 'arrive': s_arrive, 'lose': s_lose,
}


def norm(x, peak=0.95):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


if __name__ == '__main__':
    total = 0
    if 'music' in groups:
        g = kwela_game()
        total += write_ds(g, os.path.join(DATA, 'mus_game.bin'), RATE)
        write_wav(g, os.path.join(PREV, 'music_game_kwela.wav'))
        m = kwela_mellow()
        total += write_ds(m, os.path.join(DATA, 'mus_title.bin'), RATE)
        write_wav(m, os.path.join(PREV, 'music_title_mellow.wav'))
        print('music', len(g) / sa.SR, len(m) / sa.SR)
    if 'sfx' in groups:
        for name, fn in SFX.items():
            x = norm(fn(), 0.95 if name != 'sizzle' else 0.8)
            total += write_ds(x, os.path.join(DATA, 'sfx_' + name + '.bin'), RATE)
            write_wav(x, os.path.join(PREV, 'sfx_' + name + '.wav'))
    print('audio bytes', total)
