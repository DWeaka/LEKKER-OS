"""Taxi Rush audio: original amapiano game loop, calmer title loop, and all sound effects."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
from sa_audio import *  # noqa: E402,F401,F403
import sa_audio as sa  # noqa: E402

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
rng = np.random.default_rng(112)


def out(x, name, rate=16384, wav=True, gain=1.0):
    n = write_ds(x, os.path.join(DATA, name + '.bin'), rate=rate, gain=gain)
    if wav:
        write_wav(x * gain, os.path.join(PREV, name + '.wav'))
    return n


def chord_notes(name):
    C = {
        'Dm9': ['D3', 'F3', 'A3', 'C4', 'E4'],
        'G13': ['G2', 'F3', 'B3', 'E4', 'A4'],
        'Cmaj9': ['C3', 'E3', 'G3', 'B3', 'D4'],
        'Am9': ['A2', 'G3', 'C4', 'E4', 'B4'],
        'Fmaj7': ['F2', 'A3', 'C4', 'E4', 'G4'],
        'Em7': ['E3', 'G3', 'B3', 'D4'],
    }
    return [note(n) for n in C[name]]


# ============================================================== game loop (amapiano, 112 bpm)
def game_song():
    bars = 16
    s = Song(bpm=112, bars=bars, tail=3.0)
    sx = s.beat / 4   # 16th in seconds
    prog = ['Dm9', 'G13', 'Cmaj9', 'Am9']
    roots = ['D2', 'G1', 'C2', 'A1']
    # log drum patterns (16th step, semitone offset from root, length in 16ths, vel, bend)
    logA = [(0, 0, 3, 1.0, 1.9), (3, 0, 3, 0.8, 1.6), (6, 7, 2, 0.75, 1.5), (10, 12, 2, 0.9, 2.2), (12, 0, 2, 0.8, 1.7),
            (14, 10, 2, 0.7, 1.4)]
    logB = [(0, 0, 3, 1.0, 1.9), (3, 12, 2, 0.8, 2.0), (6, 0, 3, 0.8, 1.6), (9, 7, 2, 0.7, 1.5), (11, 12, 3, 0.95, 2.4),
            (14, 3, 2, 0.7, 1.3)]
    for bar in range(bars):
        ch = bar % 4
        root = midi(roots[ch])
        fill = (bar == 15)
        # ---------------- drums
        for b in range(4):
            s.add(kick(0.3, 0.85 if b in (0, 2) else 0.6, 50), bar, b, gain=0.6)
        if not fill:
            for b in (1, 3):
                s.add(clap(0.3, 0.8), bar, b, gain=0.55)
                s.add(snare(0.2, 0.4), bar, b, gain=0.25)
        for k in range(16):
            acc = 1.0 if k % 4 == 2 else (0.7 if k % 2 else 0.45)
            s.add(shaker(0.07, acc), bar, k / 4, gain=0.85)
            if k % 4 == 2:
                s.add(hat(0.06, 0.8, open_=(k == 14 and bar % 2 == 1)), bar, k / 4, gain=0.5)
        # 3-3-2 rim/woodblock percussion
        for k in (0, 3, 6, 8, 11, 14):
            s.add(woodblock(1250 if k in (0, 8) else 950, 0.08, 0.7), bar, k / 4, gain=0.28)
        if fill:
            for k in range(8, 16):
                s.add(snare(0.15, 0.4 + 0.07 * (k - 8)), bar, k / 4, gain=0.35)
            s.add(clap(0.3, 1.0), bar, 1, gain=0.55)
        # ---------------- log drum bass
        pat = logA if (bar // 2) % 2 == 0 else logB
        if fill:
            pat = [(0, 0, 3, 1.0, 1.9), (4, 0, 2, 0.8, 1.8), (6, 12, 2, 0.8, 2.0), (8, 7, 2, 0.8, 1.6), (10, 5, 2, 0.8, 1.6),
                   (12, 3, 2, 0.85, 1.6), (13, 2, 1, 0.8, 1.6), (14, 0, 2, 1.0, 2.6)]
        for st, semi, ln, vel, bend in pat:
            s.add(logdrum(note(root + semi + 12), ln * sx + 0.12, vel, bend), bar, st / 4, gain=0.6)
            s.add(logdrum(note(root + semi + 24), ln * sx + 0.08, vel * 0.5, bend), bar, st / 4, gain=0.25)
        # ---------------- keys (airy stabs) & pad
        cn = chord_notes(prog[ch])
        stabs = [(0, 0.9, 3), (6, 0.6, 2), (10, 0.75, 4)] if bar % 2 == 0 else [(0, 0.9, 3), (7, 0.6, 2), (11, 0.7, 2), (14, 0.5, 2)]
        for st, vel, ln in stabs:
            for f in cn[1:]:
                s.add(piano(f * 2, ln * sx * 2.5, vel * 0.75), bar, st / 4, bus='keys')
        s.add(pad([f * 2 for f in cn[1:4]], s.beat * 4, 0.55, 1300), bar, 0, bus='pad')
    # ---------------- hook: marimba + pennywhistle
    motifs = [
        [(0, 'A5', 2), (2, 'G5', 2), (4, 'E5', 3), (7, 'D5', 1), (8, 'E5', 2), (10, 'G5', 2), (12, 'A5', 4)],
        [(0, 'C6', 2), (2, 'A5', 2), (4, 'G5', 2), (6, 'E5', 2), (8, 'D5', 4), (12, 'E5', 2), (14, 'D5', 2)],
        [(0, 'E5', 2), (2, 'G5', 2), (4, 'A5', 2), (6, 'C6', 2), (8, 'A5', 3), (11, 'G5', 1), (12, 'E5', 4)],
        [(0, 'D5', 2), (2, 'E5', 2), (4, 'C5', 4), (8, 'A4', 3), (12, 'C5', 1), (13, 'D5', 1), (14, 'E5', 2)],
    ]
    for bar in range(4, 16):
        mot = motifs[bar % 4]
        for st, n, ln in mot:
            f = note(n)
            if bar < 8:
                s.add(marimba(f, 0.5, 0.9), bar, st / 4, bus='hook')
            elif bar < 12:
                s.add(pennywhistle(f, ln * sx * 0.95, 0.95), bar, st / 4, bus='hook')
                s.add(marimba(f / 2, 0.4, 0.5), bar, st / 4, bus='hook')
            else:
                s.add(pennywhistle(f, ln * sx * 0.95, 0.9), bar, st / 4, bus='hook')
                s.add(marimba(f, 0.45, 0.6), bar, st / 4, bus='hook')
                if st in (0, 8):
                    s.add(marimba(f * 1.5, 0.4, 0.35), bar, st / 4, bus='hook')
    # call & response marimba fills in the intro section
    for bar in range(0, 4):
        if bar % 2 == 1:
            for k, n in enumerate(['E5', 'G5', 'A5', 'C6']):
                s.add(marimba(note(n), 0.35, 0.6), bar, 3 + k / 4, bus='hook')
    keys_fx = lambda x: 1.8 * reverb(sidechain(x, s, [0, 1, 2, 3], depth=0.45), wet=0.35, decay=1.8)
    pad_fx = lambda x: reverb(sidechain(x, s, [0, 1, 2, 3], depth=0.6), wet=0.3, decay=2.0)
    hook_fx = lambda x: 1.7 * reverb(delay(x, s.beat * 0.75, 0.3, 0.25), wet=0.22, decay=1.4)
    return s.render(fx={'keys': keys_fx, 'pad': pad_fx, 'hook': hook_fx}, master=0.95)


# ============================================================== title loop (calm, 100 bpm)
def title_song():
    bars = 8
    s = Song(bpm=100, bars=bars, tail=3.0)
    prog = ['Fmaj7', 'Em7', 'Dm9', 'Cmaj9']
    roots = ['F1', 'E1', 'D2', 'C2']
    mel = [
        [(0, 'C5', 3), (3, 'A4', 3), (6, 'G4', 2), (8, 'A4', 4), (12, 'C5', 2), (14, 'D5', 2)],
        [(0, 'E5', 4), (4, 'D5', 2), (6, 'B4', 2), (8, 'G4', 6)],
        [(0, 'F5', 2), (2, 'E5', 2), (4, 'D5', 2), (6, 'C5', 2), (8, 'A4', 4), (12, 'C5', 4)],
        [(0, 'D5', 3), (3, 'E5', 3), (6, 'G5', 2), (8, 'E5', 8)],
    ]
    sx = s.beat / 4
    for bar in range(bars):
        ch = bar % 4
        cn = chord_notes(prog[ch])
        s.add(pad([f * 2 for f in cn[1:]], s.beat * 4, 0.6, 1100), bar, 0, bus='pad')
        for st in (0, 6, 10):
            for f in cn[1:]:
                s.add(piano(f * 2, 0.9, 0.5), bar, st / 4, bus='keys')
        root = midi(roots[ch])
        for st, semi, vel in ((0, 0, 0.8), (6, 12, 0.6), (10, 7, 0.6), (14, 12, 0.5)):
            s.add(logdrum(note(root + semi + 12), 0.35, vel, 1.6), bar, st / 4, gain=0.6)
        for b in range(4):
            s.add(kick(0.3, 0.45, 48), bar, b, gain=0.6)
        for k in range(8):
            s.add(shaker(0.07, 0.5 if k % 2 else 0.3), bar, k / 2 + 0.25, gain=0.4)
        if bar % 2 == 1:
            s.add(clap(0.3, 0.6), bar, 3, gain=0.35)
        if bar >= 0:
            for st, n, ln in mel[ch]:
                inst = kalimba(note(n), 0.9, 0.85) if bar < 4 else marimba(note(n), 0.6, 0.8)
                s.add(inst, bar, st / 4, bus='hook')
                if bar >= 4:
                    s.add(kalimba(note(n) * 2, 0.6, 0.3), bar, st / 4 + 0.5, bus='hook')
    fx = {'pad': lambda x: reverb(x, 0.4, 2.2), 'keys': lambda x: reverb(sidechain(x, s, [0, 2], 0.3), 0.4, 2.0),
          'hook': lambda x: reverb(delay(x, s.beat * 0.75, 0.35, 0.3), 0.3, 1.8)}
    return s.render(fx=fx, master=0.9)


# ============================================================== sfx
def t_(d):
    return np.arange(int(d * SR)) / SR


def formant_voice(f0s, dur, formants, breath=0.0, vib=0.0):
    """Simple formant voice: harmonic sum weighted by formant resonance curves. f0s: (start, end)."""
    t = t_(dur)
    f0 = np.linspace(f0s[0], f0s[1], len(t)) * (1 + vib * np.sin(2 * np.pi * 6.5 * t))
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.zeros(len(t))
    for k in range(1, 40):
        fk = f0 * k
        amp = np.zeros(len(t))
        for (F, B, A) in formants:
            amp += A / (1 + ((fk - F) / B) ** 2)
        amp *= (fk < 7000)
        x += amp * np.sin(k * ph) / k ** 0.3
    if breath:
        x += bandpass(rng.standard_normal(len(t)), 1500, 6000) * breath
    return x / (np.max(np.abs(x)) + 1e-9)


def sfx_sharp():
    sh = highpass(rng.standard_normal(int(0.09 * SR)), 2200) * np.linspace(0.2, 1, int(0.09 * SR)) ** 2 * 0.5
    sh = lowpass(sh, 6500)
    v = formant_voice((210, 290), 0.16, [(750, 120, 1.0), (1250, 150, 0.6), (2500, 250, 0.25)], breath=0.05)
    v *= env_adsr(len(v), 0.01, 0.05, 0.8, 0.04)
    p = np.zeros(int(0.03 * SR))
    p[:60] = rng.standard_normal(60) * 0.3
    return np.concatenate([sh, v * 0.7, p]) * 0.9


def sfx_goat():
    v = formant_voice((420, 380), 0.55, [(500, 100, 1.0), (1900, 200, 0.6), (2600, 300, 0.3)], vib=0.05)
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 14 * t_(0.55))
    return v * trem * env_adsr(len(v), 0.02, 0.1, 0.8, 0.15) * 0.6


def sfx_moo():
    t = t_(0.9)
    v = formant_voice((150, 110), 0.9, [(350, 80, 1.0), (800, 120, 0.4), (2400, 300, 0.1)])
    v = lowpass(v, 1800)
    return v * env_adsr(len(t), 0.1, 0.2, 0.8, 0.25) * 0.7


def sfx_kaching():
    t = t_(0.5)
    click = np.zeros(len(t))
    n = int(0.03 * SR)
    click[:n] = highpass(rng.standard_normal(n), 1500) * np.exp(-np.arange(n) / SR * 120)
    bell = np.zeros(len(t))
    st = int(0.05 * SR)
    tb = t[:len(t) - st]
    for f, a in ((2093, 1.0), (2637, 0.7), (4186, 0.35), (5274, 0.2), (3136, 0.4)):
        bell[st:] += np.sin(2 * np.pi * f * tb) * np.exp(-tb * 7) * a
    coinr = sa.sfx_coin()
    out_ = click * 0.6 + bell * 0.35
    out_[:len(coinr)] += coinr * 0.3
    return out_ * 0.9


def sfx_brake():
    t = t_(0.55)
    f = 2300 + 250 * np.sin(2 * np.pi * 9 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    x += bandpass(rng.standard_normal(len(t)), 1500, 5000) * 0.5
    return x * env_adsr(len(t), 0.02, 0.1, 0.7, 0.2) * 0.25


def engine_loop(rate=16384):
    """Exactly periodic engine rumble: 32 cycles of 128 samples at 16384 Hz (128 Hz base)."""
    per = 128
    n = per * 32
    tt = np.arange(n)
    x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.6), (3, 0.35), (4, 0.25), (6, 0.12), (8, 0.08)):
        x += a * np.sin(2 * np.pi * k * tt / per + k)
    # firing pulses (4-cylinder: 2 pulses per cycle) with per-cycle variation (loop is still seamless)
    pulse = np.zeros(n)
    r = np.random.default_rng(3)
    for c in range(64):
        i = c * per // 2
        L = 20
        pulse[i:i + L] += r.uniform(0.6, 1.0) * np.exp(-np.arange(L) / 5.0)
    x = x * 0.5 + pulse * 0.8
    x = np.tanh(x * 1.2)
    x = x / np.max(np.abs(x)) * 0.8
    y = np.clip(x * 127, -127, 127).astype(np.int8).tobytes()
    with open(os.path.join(DATA, 'engine.bin'), 'wb') as f:
        f.write(y)
    return len(y)


def sfx_rev():
    t = t_(0.6)
    f = 70 + 120 * (1 - np.exp(-t * 6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.4 + np.sin(2 * ph) * 0.5 + np.sin(3 * ph) * 0.3
    x = lowpass(x, 1200)
    return np.tanh(x * 1.5) * env_adsr(len(t), 0.02, 0.1, 0.8, 0.2) * 0.4


def sfx_crash2():
    base = sa.sfx_crash()
    t = t_(0.7)
    glass = np.zeros(len(t))
    for k in range(14):
        st = int(rng.uniform(0.05, 0.4) * SR)
        f = rng.uniform(3000, 7000)
        L = int(0.12 * SR)
        tt = np.arange(L) / SR
        seg = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 40) * rng.uniform(0.3, 0.7)
        glass[st:st + L] += seg[:len(glass) - st]
    out_ = np.zeros(len(t))
    out_[:len(base)] += base
    return out_ + glass * 0.25


def sfx_beep():
    a = np.sin(2 * np.pi * 1320 * t_(0.08)) * env_adsr(int(0.08 * SR), 0.003, 0.02, 0.9, 0.01)
    gap = np.zeros(int(0.05 * SR))
    b = np.sin(2 * np.pi * 990 * t_(0.12)) * env_adsr(int(0.12 * SR), 0.003, 0.02, 0.9, 0.03)
    return np.concatenate([a, gap, b]) * 0.45


def sfx_fine():
    w = sa.sfx_whistle(0.35)
    gap = np.zeros(int(0.05 * SR))
    w2 = sa.sfx_whistle(0.5)
    t = t_(0.4)
    buzz = np.sign(np.sin(2 * np.pi * np.cumsum(220 - 80 * t / 0.4) / SR)) * np.exp(-t * 3) * 0.25
    return np.concatenate([w, gap, w2, buzz * 0.8])


def sfx_door():
    t = t_(0.32)
    sweep = bandpass(rng.standard_normal(len(t)), 400, 2500) * np.sin(np.pi * t / 0.32) * 0.4
    th = np.zeros(int(0.2 * SR))
    k = sa.kick(0.2, 0.8, 90)
    th[:len(k)] += k
    return np.concatenate([sweep, th * 0.8])


def sfx_wrong():
    a = sa.marimba(note('E4'), 0.18, 0.9)
    b = sa.marimba(note('C4'), 0.35, 0.9)
    e = sa.sfx_error()
    x = np.concatenate([a[:int(0.12 * SR)], b])
    x[:len(e)] += e * 0.5
    return x


def sfx_fullbus():
    seq = ['C5', 'E5', 'G5', 'C6', 'E6']
    parts = [sa.marimba(note(n), 0.14 if i < 4 else 0.6) for i, n in enumerate(seq)]
    parts = [p[:int(0.09 * SR)] if i < 4 else p for i, p in enumerate(parts)]
    mel = np.concatenate(parts)
    h = sa.sfx_hooter(2)
    out_ = np.zeros(len(mel) + len(h))
    out_[:len(mel)] += mel * 0.9
    out_[len(mel) - int(0.1 * SR):len(mel) - int(0.1 * SR) + len(h)] += h * 0.8
    return out_


def sfx_stage():
    seq = [('G4', .1), ('C5', .1), ('E5', .1), ('G5', .1), ('E5', .1), ('G5', .5)]
    return np.concatenate([np.pad(sa.marimba(note(n), d + 0.3), (0, 0))[:int(d * SR)] if i < 5 else sa.marimba(note(n), d)
                           for i, (n, d) in enumerate(seq)]) * 0.9


def sfx_gameover():
    seq = [('E5', .18), ('C5', .18), ('A4', .18), ('G4', .18), ('A4', .7)]
    return np.concatenate([sa.kalimba(note(n), d + 0.4)[:int(d * SR)] if i < 4 else sa.kalimba(note(n), d)
                           for i, (n, d) in enumerate(seq)])


def sfx_cheer():
    s = sa.sfx_success()
    c = sa.crowd(1.4, 0.9)
    out_ = np.zeros(max(len(s), len(c)))
    out_[:len(c)] += c * 0.8
    out_[:len(s)] += s
    v = sa.vuvuzela(233, 0.6, 0.6)
    out_[int(0.3 * SR):int(0.3 * SR) + len(v)] += v * 0.5
    return out_


def sfx_newroute():
    a = sa.marimba(note('E5'), 0.12)[:int(0.1 * SR)]
    b = sa.marimba(note('A5'), 0.12)[:int(0.1 * SR)]
    c = sa.marimba(note('E6'), 0.4)
    return np.concatenate([a, b, c])


def sfx_bump():
    k = sa.kick(0.25, 1.0, 70)
    t = t_(0.25)
    rattle = bandpass(rng.standard_normal(len(t)), 600, 3000) * np.exp(-t * 18) * 0.3
    return k * 0.8 + rattle


def sfx_swish():
    t = t_(0.22)
    x = bandpass(rng.standard_normal(len(t)), 500, 2500) * np.sin(np.pi * t / 0.22) ** 2
    return x * 0.25


def sfx_tick():
    return sa.woodblock(1500, 0.08, 1.0) * 0.8


def main():
    tot = 0
    g = game_song()
    tot += out(g, 'mus_game', gain=0.95)
    print('game song secs', len(g) / SR)
    tl = title_song()
    tot += out(tl, 'mus_title', gain=0.95)
    print('title song secs', len(tl) / SR)
    fx = {
        'sfx_hoot': sa.sfx_hooter(2) * 1.4,
        'sfx_sharp': sfx_sharp(),
        'sfx_goat': sfx_goat(),
        'sfx_moo': sfx_moo(),
        'sfx_cash': sfx_kaching(),
        'sfx_brake': sfx_brake(),
        'sfx_rev': sfx_rev(),
        'sfx_crash': sfx_crash2(),
        'sfx_beep': sfx_beep(),
        'sfx_fine': sfx_fine(),
        'sfx_door': sfx_door(),
        'sfx_wrong': sfx_wrong(),
        'sfx_full': sfx_fullbus(),
        'sfx_stage': sfx_stage(),
        'sfx_over': sfx_gameover(),
        'sfx_cheer': sfx_cheer(),
        'sfx_route': sfx_newroute(),
        'sfx_bump': sfx_bump(),
        'sfx_swish': sfx_swish(),
        'sfx_tick': sfx_tick(),
    }
    for k, v in fx.items():
        v = np.asarray(v, float)
        v = v / (np.max(np.abs(v)) + 1e-9) * 0.9
        tot += out(v, k)
    tot += engine_loop()
    print('audio bytes', tot)


if __name__ == '__main__':
    main()
