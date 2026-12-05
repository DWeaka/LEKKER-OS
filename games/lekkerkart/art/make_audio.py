"""Lekker Kart audio - original music (kwela title, amapiano & maskandi race loops) and all sound effects."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(GAME)), 'tools'))
from sa_audio import *  # noqa: E402,F401,F403

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
rng = np.random.default_rng(77)
SFX_RATE = 16384
MUS_RATE = 8192


def out(x, name, rate=SFX_RATE, gain=1.0):
    n = write_ds(x, os.path.join(DATA, name + '.bin'), rate=rate, gain=gain)
    write_wav(x * gain, os.path.join(PREV, name + '.wav'))
    return n


def chord(root, kind='maj'):
    r = midi(root)
    iv = {'maj': (0, 4, 7), 'min': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11)}[kind]
    return [note(r + i) for i in iv]


# ================================================================== music
def title_song():
    """kwela: pennywhistle tune over a bouncy guitar I-IV-I-V shuffle (original melody)."""
    s = Song(bpm=108, bars=8, tail=2.5)
    prog = [('C3', 'maj'), ('F3', 'maj'), ('C3', 'maj'), ('G3', '7')]
    for bar in range(8):
        root, kind = prog[bar % 4]
        cn = chord(root, kind)
        for b in range(4):
            s.add(bass(cn[0] / 2 if b % 2 == 0 else cn[2] / 2, 0.3, 0.9), bar, b, gain=0.55)
            for f in cn:
                s.add(guitar(f * 2, 0.22, 0.7, 0.7), bar, b + 0.5, gain=0.16, bus='gtr')
            s.add(shaker(0.08, 0.8), bar, b + 0.5, gain=0.5)
            s.add(kick(0.25, 0.8), bar, b, gain=0.5 if b % 2 == 0 else 0.0)
            s.add(snare(0.18, 0.6), bar, b, gain=0.0 if b % 2 == 0 else 0.35)
    tune = [
        [(0, 'E5', 1), (1, 'G5', 0.5), (1.5, 'E5', 0.5), (2, 'C5', 1), (3, 'D5', 1)],
        [(0, 'F5', 1.5), (1.5, 'A5', 0.5), (2, 'G5', 1), (3, 'F5', 1)],
        [(0, 'E5', 0.5), (0.5, 'F5', 0.5), (1, 'G5', 1), (2, 'E5', 0.5), (2.5, 'D5', 0.5), (3, 'C5', 1)],
        [(0, 'D5', 1), (1, 'B4', 1), (2, 'G4', 1), (3, 'B4', 0.5), (3.5, 'D5', 0.5)],
    ]
    for bar in range(8):
        for b, n, ln in tune[bar % 4]:
            f = note(n) * (2 if bar >= 4 and bar % 2 == 0 and b == 0 else 1)
            s.add(pennywhistle(f, ln * s.beat * 0.92, 0.95), bar, b, bus='lead')
    fx = {'gtr': lambda x: reverb(x, 0.2, 1.2), 'lead': lambda x: 1.3 * reverb(x, 0.25, 1.4)}
    return s.render(fx=fx, master=0.9)


def race1_song():
    """amapiano-style race groove (log drum bass, shakers, marimba hook) - original."""
    s = Song(bpm=118, bars=8, tail=2.5)
    roots = ['A1', 'F1', 'C2', 'G1']
    kinds = ['min', 'maj', 'maj', 'maj']
    for bar in range(8):
        r = midi(roots[bar % 4])
        for k in range(16):
            s.add(shaker(0.07, 1.0 if k % 4 == 2 else 0.55), bar, k / 4, gain=0.7)
        for b in range(4):
            s.add(kick(0.3, 1.0), bar, b, gain=0.7)
        s.add(clap(0.3, 1.0), bar, 1, gain=0.45)
        s.add(clap(0.3, 1.0), bar, 3, gain=0.45)
        for st, semi, ln in ((0, 0, 3), (3, 12, 2), (6, 7, 2), (10, 12, 2), (12, 0, 2), (14, 10, 2)):
            s.add(logdrum(note(r + semi + 12), ln * s.beat / 4 + 0.1, 0.95, 1.9), bar, st / 4, gain=0.6)
        cn = chord(roots[bar % 4][0] + '4', kinds[bar % 4])
        for st in (0, 6, 10):
            for f in cn:
                s.add(piano(f, 0.35, 0.6), bar, st / 4, bus='keys')
    hook = [(0, 'E6', 1), (2, 'C6', 1), (3, 'A5', 1), (6, 'G5', 2), (8, 'A5', 1), (10, 'C6', 1), (12, 'D6', 2), (14, 'E6', 2)]
    for bar in range(2, 8):
        for st, n, ln in hook:
            if bar % 2 == 1 and st >= 8:
                continue
            s.add(marimba(note(n), 0.4, 0.9), bar, st / 4, bus='hook')
    fx = {'keys': lambda x: 1.4 * reverb(sidechain(x, s, [0, 1, 2, 3], 0.5), 0.3, 1.6),
          'hook': lambda x: 1.5 * reverb(delay(x, s.beat * 0.75, 0.3, 0.25), 0.2, 1.3)}
    return s.render(fx=fx, master=0.92)


def race2_song():
    """maskandi-flavoured: fast picked guitar riff, bass and driving drums - original."""
    s = Song(bpm=128, bars=8, tail=2.5)
    riff = ['E4', 'G4', 'A4', 'B4', 'A4', 'G4', 'E4', 'D4', 'E4', 'G4', 'B4', 'D5', 'B4', 'A4', 'G4', 'A4']
    riff2 = ['D4', 'F#4', 'A4', 'D5', 'A4', 'F#4', 'E4', 'D4', 'C4', 'E4', 'G4', 'C5', 'B4', 'G4', 'A4', 'B4']
    for bar in range(8):
        rf = riff if bar % 4 < 2 else riff2
        for k, n in enumerate(rf):
            s.add(guitar(note(n), 0.2, 0.9 if k % 4 == 0 else 0.7, 0.9), bar, k / 4, bus='gtr')
        rootn = 'E2' if bar % 4 < 2 else ('D2' if bar % 4 == 2 else 'C2')
        for b in range(4):
            s.add(bass(note(rootn), 0.22, 1.0), bar, b, gain=0.7)
            s.add(bass(note(rootn) * 1.5, 0.15, 0.8), bar, b + 0.5, gain=0.5)
            s.add(kick(0.25, 1.0), bar, b, gain=0.65)
            s.add(snare(0.2, 0.9), bar, b + 0.5, gain=0.0 if b % 2 == 0 else 0.0)
            s.add(hat(0.05, 0.8), bar, b + 0.5, gain=0.4)
        s.add(snare(0.22, 1.0), bar, 1, gain=0.5)
        s.add(snare(0.22, 1.0), bar, 3, gain=0.5)
        if bar % 4 == 3:
            for k in range(4):
                s.add(snare(0.12, 0.5 + 0.1 * k), bar, 3 + k / 4, gain=0.35)
    # concertina-like call in the second half
    call = [(0, 'B5', 1.5), (1.5, 'A5', 0.5), (2, 'G5', 1), (3, 'E5', 1)]
    for bar in (4, 5, 6, 7):
        for b, n, ln in call:
            s.add(brass(note(n), ln * s.beat * 0.9, 0.6), bar, b, bus='lead')
    fx = {'gtr': lambda x: 1.2 * reverb(x, 0.15, 1.0), 'lead': lambda x: 0.8 * reverb(x, 0.25, 1.3)}
    return s.render(fx=fx, master=0.92)


def win_jingle():
    s = Song(bpm=120, bars=2, tail=1.5)
    for k, n in enumerate(['C5', 'E5', 'G5', 'C6']):
        s.add(marimba(note(n), 0.5, 1.0), 0, k * 0.5)
        s.add(pennywhistle(note(n), 0.25, 0.8), 0, k * 0.5, gain=0.5)
    for f in chord('C5', 'maj'):
        s.add(brass(f, 1.6, 0.6), 1, 0)
    s.add(crowd(2.5, 1.0, True), 0, 2, gain=0.4)
    return s.render(loop=False, master=0.9)


# ================================================================== sound effects
def tone(f0, f1, dur, wave='sine', vol=0.5):
    t = t_(dur)
    f = np.linspace(f0, f1, len(t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) if wave == 'sine' else np.sign(np.sin(ph)) * 0.6 if wave == 'sq' else 2 * ((ph / (2 * np.pi)) % 1) - 1
    return x * vol


def env(x, a=0.005, r=0.1):
    n = len(x)
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return x * e


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def sfx_itembox():
    return env(tone(900, 1400, 0.08) + tone(1350, 2000, 0.08) * 0.5, 0.002, 0.04) * 0.9


def sfx_roulette():
    return env(tone(1800, 1800, 0.03, 'sq', 0.3), 0.001, 0.02)


def sfx_gotitem():
    return np.concatenate([marimba(note('G5'), 0.12), marimba(note('C6'), 0.12), marimba(note('E6'), 0.3)])


def sfx_boost():
    t = t_(0.7)
    x = bandpass(noise(0.7), 400, 3000) * np.exp(-t * 2.5) * 0.6
    x += tone(200, 700, 0.7, 'saw', 0.3) * np.exp(-t * 2)
    return env(x, 0.01, 0.2)


def sfx_turbo():
    t = t_(0.45)
    return env(bandpass(noise(0.45), 1200, 5000) * np.exp(-t * 5) * 0.7 + tone(500, 1200, 0.45, 'saw', 0.25), 0.003, 0.15)


def sfx_bump():
    t = t_(0.18)
    return env(lowpass(noise(0.18), 500) * np.exp(-t * 20) * 1.2 + tone(120, 60, 0.18) * np.exp(-t * 15), 0.001, 0.05)


def sfx_crashk():
    return sfx_crash() if 'sfx_crash' in globals() else sfx_bump()


def sfx_spin():
    x = tone(1200, 300, 0.6, 'sine', 0.4) * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t_(0.6)))
    return env(x, 0.005, 0.15)


def sfx_throw():
    t = t_(0.25)
    return env(bandpass(noise(0.25), 800, 3000) * np.exp(-t * 10) * 0.7 + tone(600, 300, 0.25, 'sine', 0.2), 0.002, 0.08)


def sfx_hadeda():
    """the famous 'ha-ha-haaa' call (synthesised: nasal formant bursts)."""
    parts = []
    for k, (f, d) in enumerate(((620, 0.16), (600, 0.16), (560, 0.36))):
        t = t_(d)
        ph = 2 * np.pi * np.cumsum(np.linspace(f * 1.1, f * 0.85, len(t))) / SR
        x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.4
        x = bandpass(x, 700, 2600)
        parts.append(env(x, 0.01, 0.06) * (1.2 if k == 2 else 1.0))
        parts.append(np.zeros(int(0.05 * SR)))
    return np.concatenate(parts) * 0.9


def sfx_vuvu():
    return vuvuzela(233, 1.1, 1.0)


def sfx_shield():
    return np.concatenate([marimba(note(n), 0.1, 0.9) for n in ('C6', 'E6', 'G6', 'C7')]) * 0.9


def sfx_baboon():
    parts = []
    for f in (420, 520, 380):
        t = t_(0.12)
        ph = 2 * np.pi * np.cumsum(np.linspace(f, f * 1.3, len(t))) / SR
        parts.append(env(bandpass(np.sign(np.sin(ph)), 300, 2000) * 0.6, 0.005, 0.04))
    return np.concatenate(parts)


def sfx_cheetah():
    t = t_(0.9)
    growl = bandpass(noise(0.9), 80, 600) * (0.5 + 0.5 * np.sin(2 * np.pi * 30 * t)) * 0.8
    return env(growl + tone(150, 500, 0.9, 'saw', 0.2), 0.02, 0.3)


def sfx_splash():
    t = t_(0.7)
    return env(bandpass(noise(0.7), 300, 5000) * np.exp(-t * 4) * 0.9, 0.002, 0.2)


def sfx_pothole():
    t = t_(0.35)
    x = lowpass(noise(0.35), 300) * np.exp(-t * 14) * 1.5 + tone(90, 45, 0.35) * np.exp(-t * 9)
    x += bandpass(noise(0.35), 2000, 6000) * np.exp(-t * 25) * 0.3   # rattle
    return env(x, 0.001, 0.08)


def sfx_beep():
    return env(tone(660, 660, 0.25, 'sq', 0.35), 0.002, 0.05)


def sfx_go():
    return env(tone(1320, 1320, 0.6, 'sq', 0.35), 0.002, 0.2)


def sfx_lap():
    return np.concatenate([marimba(note('E5'), 0.12), marimba(note('A5'), 0.3)])


def sfx_final():
    return np.concatenate([np.concatenate([marimba(note(n), 0.11) for n in ('A5', 'C6', 'E6')]), brass(note('A5'), 0.5, 0.7)])


def sfx_finish():
    c = crowd(1.6, 1.0, True) * 0.7
    m = np.concatenate([marimba(note(n), 0.15) for n in ('C6', 'E6', 'G6')])
    x = np.zeros(max(len(c), len(m)))
    x[:len(c)] += c
    x[:len(m)] += m
    return x


def sfx_elephant():
    t = t_(0.9)
    f = 420 + 160 * np.sin(np.pi * t / 0.9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 2) * 0.3) + bandpass(noise(0.9), 600, 2500) * 0.3
    return env(bandpass(x, 300, 3000), 0.08, 0.3) * 0.8


def sfx_sheep():
    t = t_(0.6)
    f = 380 * (1 + 0.04 * np.sin(2 * np.pi * 9 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = bandpass(np.sign(np.sin(ph)) * 0.6, 500, 2400)
    return env(x, 0.03, 0.2) * 0.8


def sfx_moo():
    t = t_(0.9)
    f = 140 + 30 * np.sin(np.pi * t / 0.9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return env(lowpass(np.sign(np.sin(ph)) * 0.6 + np.sin(2 * ph) * 0.4, 900), 0.1, 0.3) * 0.8


def engine_loop():
    """seamless engine rumble: 128-sample period at 16384 Hz (pitch-shifted at runtime)."""
    per, n = 128, 128 * 32
    tt = np.arange(n)
    x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.6), (3, 0.35), (4, 0.25), (6, 0.12)):
        x += a * np.sin(2 * np.pi * k * tt / per + k)
    r = np.random.default_rng(5)
    pulse = np.zeros(n)
    for c in range(64):
        i = c * per // 2
        pulse[i:i + 18] += r.uniform(0.6, 1.0) * np.exp(-np.arange(18) / 5.0)
    x = np.tanh((x * 0.5 + pulse * 0.8) * 1.2)
    x = x / np.max(np.abs(x)) * 0.75
    y = np.clip(x * 127, -127, 127).astype(np.int8).tobytes()
    with open(os.path.join(DATA, 'engine.bin'), 'wb') as f:
        f.write(y)


def main():
    sizes = {}
    sizes['mus_title'] = out(title_song(), 'mus_title', MUS_RATE)
    sizes['mus_race1'] = out(race1_song(), 'mus_race1', MUS_RATE)
    sizes['mus_race2'] = out(race2_song(), 'mus_race2', MUS_RATE)
    sizes['mus_win'] = out(win_jingle(), 'mus_win', MUS_RATE)
    S = [('itembox', sfx_itembox()), ('roulette', sfx_roulette()), ('gotitem', sfx_gotitem()), ('boost', sfx_boost()),
         ('drift', sfx_throw()), ('spark', sfx_roulette()), ('turbo', sfx_turbo()), ('bump', sfx_bump()),
         ('crash', sfx_crash()), ('spin', sfx_spin()), ('throw', sfx_throw()), ('hadeda', sfx_hadeda()),
         ('vuvu', sfx_vuvu()), ('shield', sfx_shield()), ('powerdown', sfx_powerdown()), ('baboon', sfx_baboon()),
         ('cheetah', sfx_cheetah()), ('splash', sfx_splash()), ('pothole', sfx_pothole()), ('beep', sfx_beep()),
         ('go', sfx_go()), ('lap', sfx_lap()), ('final', sfx_final()), ('finish', sfx_finish()),
         ('elephant', sfx_elephant()), ('sheep', sfx_sheep()), ('moo', sfx_moo()), ('hoot', sfx_hooter(2))]
    for name, x in S:
        sizes[name] = out(x, 'sfx_' + name)
    engine_loop()
    print('music KB:', sum(v for k, v in sizes.items() if k.startswith('mus')) // 1024,
          'sfx KB:', sum(v for k, v in sizes.items() if not k.startswith('mus')) // 1024)


if __name__ == '__main__':
    main()
