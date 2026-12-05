"""Lekker Springbok Kick - original synthesised stadium music + SFX. Run: python -I art/make_audio.py"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(GAME))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from sa_audio import (SR, Song, note, midi, kick, snare, clap, shaker, hat, brass, bass, pad, pennywhistle,  # noqa: E402
                      vuvuzela, crowd, lowpass, highpass, bandpass, reverb, env_adsr, t_, write_ds, write_wav,
                      sidechain, woodblock)

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
rng = np.random.default_rng(77)
RATE = 16384


def out(x, name, gain=1.0, rate=RATE):
    write_ds(x, os.path.join(DATA, name + '.bin'), rate=rate, gain=gain)
    write_wav(x * gain, os.path.join(PREV, 'audio', name + '.wav'))


def norm(x, peak=0.95):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def tom(f=110, dur=0.5, vel=1.0):
    t = t_(dur)
    fr = f * (1 + 0.5 * np.exp(-t * 20))
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 6)
    x += lowpass(rng.standard_normal(len(t)), 1200) * np.exp(-t * 30) * 0.3
    return np.tanh(1.5 * x) * vel * 0.7


def big_drum(dur=0.6, vel=1.0):
    """Stadium bass drum: kick + body + room."""
    return (kick(dur, vel, 46) * 1.1 + tom(70, dur, vel * 0.5))


def chord_notes(root, kind='maj', octave=4):
    base = midi(root + str(octave))
    iv = {'maj': (0, 4, 7), 'min': (0, 3, 7), 'sus': (0, 5, 7)}[kind]
    return [base + i for i in iv]


def brass_chord(root, kind, dur, vel=1.0, octave=4):
    x = None
    for m in chord_notes(root, kind, octave):
        s = brass(note(m), dur, vel)
        x = s if x is None else x + s
    # add a low root for weight
    x = x + brass(note(chord_notes(root, kind, octave - 1)[0]), dur, vel * 0.7)
    return x


def crowd_hey(vel=1.0):
    """Many voices shouting 'HEY!' - formant-filtered noise + pitched cluster."""
    dur = 0.32
    t = t_(dur)
    nz = bandpass(rng.standard_normal(len(t)), 500, 2600)
    voices = np.zeros(len(t))
    for _ in range(14):
        f = rng.uniform(150, 330)
        voices += np.sign(np.sin(2 * np.pi * f * t + rng.uniform(0, 6))) * 0.3
    voices = bandpass(voices, 400, 2400)
    e = np.minimum(1, t * 60) * np.exp(-t * 9)
    return (nz * 0.5 + voices * 0.25) * e * vel


def crowd_clap(vel=1.0):
    x = np.zeros(int(0.35 * SR))
    for _ in range(10):
        c = clap(0.3, rng.uniform(0.5, 1.0))
        off = int(rng.uniform(0, 0.03) * SR)
        x[off:off + len(c)] += c[:len(x) - off]
    return x * 0.35 * vel


# ----------------------------------------------------------------------------- anthem
def anthem():
    bars = 16
    s = Song(bpm=120, bars=bars, tail=3.0)
    prog = [('Bb', 'maj'), ('F', 'maj'), ('G', 'min'), ('Eb', 'maj'), ('Bb', 'maj'), ('F', 'maj'), ('Eb', 'maj'), ('Bb', 'maj'),
            ('Eb', 'maj'), ('Bb', 'maj'), ('C', 'min'), ('F', 'maj'), ('Eb', 'maj'), ('Bb', 'maj'), ('F', 'sus'), ('F', 'maj')]
    bass_oct = {'Bb': 'Bb1', 'F': 'F2', 'G': 'G1', 'Eb': 'Eb2', 'C': 'C2'}
    for bar in range(bars):
        root, kind = prog[bar]
        # drums
        s.add(big_drum(0.5, 1.0), bar, 0, 0.9)
        s.add(big_drum(0.4, 0.8), bar, 1.5, 0.7)
        s.add(big_drum(0.5, 0.9), bar, 2, 0.85)
        for b in (1, 3):
            s.add(snare(0.25, 0.9), bar, b, 0.55)
            s.add(crowd_clap(1.0), bar, b, 0.9 if bar >= 8 else 0.6)
        for e in range(8):
            s.add(shaker(0.08, 0.8 if e % 2 else 0.5), bar, e * 0.5, 0.5)
        if bar % 4 == 3:   # tom fill
            for i, f in enumerate((180, 150, 120, 95)):
                s.add(tom(f, 0.3, 0.9), bar, 3 + i * 0.25, 0.6)
        # bass: pumping eighths
        bn = note(bass_oct[root])
        for e in range(8):
            f = bn * (2 if e in (3, 7) else 1)
            s.add(bass(f, 0.22, 0.9), bar, e * 0.5, 0.55, bus='bass')
        # brass stabs: beat 1 + the "and" of 2 + beat 4 push
        s.add(brass_chord(root, kind, 0.28, 1.0), bar, 0, 0.55, bus='brass')
        s.add(brass_chord(root, kind, 0.18, 0.8), bar, 1.5, 0.45, bus='brass')
        if bar % 2 == 1:
            s.add(brass_chord(root, kind, 0.2, 0.9), bar, 3.5, 0.45, bus='brass')
        # warm pad underneath
        s.add(pad([note(m) for m in chord_notes(root, kind, 3)], 2.0, 0.8, 1400), bar, 0, 0.35, bus='pad')
        if bar in (0, 8):
            s.add(vuvuzela(233, 1.6), bar, 0, 0.25, bus='fx')
            s.add(vuvuzela(220, 1.4), bar, 0.5, 0.18, bus='fx')
        if bar >= 8 and bar % 2 == 0:
            s.add(crowd_hey(1.0), bar, 3.5, 0.55, bus='fx')
    # chantable melody (A: bars 0-7, B: bars 8-15)
    A = [[('Bb4', 1), ('Bb4', 1), ('D5', 1), ('F5', 1)], [('F5', 1.5), ('Eb5', 0.5), ('D5', 1), ('C5', 1)],
         [('D5', 1), ('D5', 1), ('Bb4', 1), ('G4', 1)], [('G4', 1), ('A4', 1), ('Bb4', 1), ('C5', 1)],
         [('Bb4', 1), ('Bb4', 1), ('D5', 1), ('F5', 1)], [('G5', 1.5), ('F5', 0.5), ('Eb5', 1), ('D5', 1)],
         [('Eb5', 1), ('D5', 1), ('C5', 1), ('A4', 1)], [('Bb4', 3), (None, 1)]]
    B = [[('G5', 1), ('G5', 1), ('F5', 1), ('Eb5', 1)], [('D5', 1), ('F5', 1), ('Bb4', 2)],
         [('C5', 1), ('C5', 1), ('Eb5', 1), ('G5', 1)], [('F5', 3), (None, 1)],
         [('G5', 1), ('G5', 1), ('F5', 1), ('Eb5', 1)], [('D5', 1), ('F5', 1), ('Bb5', 2)],
         [('A5', 1), ('G5', 1), ('F5', 1), ('Eb5', 1)], [('D5', 1), ('C5', 1), ('A4', 1), ('F4', 1)]]
    for bar, phrase in enumerate(A + B):
        beat = 0.0
        for n, d in phrase:
            if n:
                dur = d * 0.5 * 0.92
                s.add(brass(note(n), dur, 1.0), bar, beat, 0.6, bus='lead')
                s.add(pennywhistle(note(n) * 2, dur, 0.8), bar, beat, 0.22 if bar < 8 else 0.32, bus='lead')
            beat += d
    mix = s.render(fx={'lead': lambda x: reverb(x, 0.25, 1.2), 'brass': lambda x: reverb(x, 0.2, 1.0),
                       'pad': lambda x: sidechain(x, s, [0, 2], 0.5), 'bass': lambda x: x,
                       'fx': lambda x: reverb(x, 0.3, 1.5)})
    # stadium crowd bed (looped seamlessly by crossfading the ends)
    n = len(mix)
    bed = bandpass(rng.standard_normal(n), 300, 3000) * 0.05
    mix = norm(mix + bed, 0.95)
    return mix


# ----------------------------------------------------------------------------- tension
def tension():
    bars = 8
    s = Song(bpm=120, bars=bars, tail=3.0)
    for bar in range(bars):
        # heartbeat
        s.add(kick(0.35, 1.0, 44), bar, 0, 0.9)
        s.add(kick(0.3, 0.7, 44), bar, 0.4, 0.6)
        s.add(kick(0.35, 0.9, 44), bar, 2, 0.75)
        s.add(kick(0.3, 0.6, 44), bar, 2.4, 0.5)
        # low toms on the off beats
        s.add(tom(90, 0.4, 0.7), bar, 1.5, 0.35)
        s.add(tom(80, 0.4, 0.7), bar, 3.5, 0.35)
        # ticking clock
        for b in range(4):
            s.add(woodblock(1600 if b == 0 else 1300, 0.05, 0.6), bar, b, 0.18)
        # drone: Bb minor with a rising tension note
        top = ['Db4', 'Db4', 'Eb4', 'Eb4', 'Db4', 'Db4', 'E4', 'F4'][bar]
        s.add(pad([note('Bb2'), note('F3'), note(top)], 2.2, 0.9, 900), bar, 0, 0.5, bus='pad')
        s.add(brass(note('Bb1'), 1.9, 0.7), bar, 0, 0.25, bus='pad')
        if bar >= 6:
            for i in range(16):
                s.add(tom(70 + i * 3, 0.2, 0.3 + i * 0.04), bar, i * 0.25, 0.25)
    mix = s.render(fx={'pad': lambda x: reverb(x, 0.35, 2.0)})
    n = len(mix)
    murmur = bandpass(rng.standard_normal(n), 250, 2200)
    sw = 0.7 + 0.3 * np.sin(2 * np.pi * np.arange(n) / n * 4)
    mix = mix + murmur * sw * 0.07
    return norm(mix, 0.9)


# ----------------------------------------------------------------------------- sfx
def sfx_kick():
    t = t_(0.3)
    thump = kick(0.3, 1.0, 85)
    slap = bandpass(rng.standard_normal(len(t)), 900, 5000) * np.exp(-t * 70) * 0.9
    return norm(thump * 0.8 + slap, 0.95)


def sfx_roar():
    dur = 3.2
    t = t_(dur)
    base = bandpass(rng.standard_normal(len(t)), 250, 4200)
    voices = np.zeros(len(t))
    for _ in range(30):
        f = rng.uniform(180, 520)
        vib = 1 + 0.02 * np.sin(2 * np.pi * rng.uniform(4, 7) * t)
        voices += np.sign(np.sin(2 * np.pi * np.cumsum(f * vib) / SR)) * rng.uniform(0.2, 0.5)
    voices = bandpass(voices, 400, 3000)
    e = np.minimum(1, t * 6) * np.exp(-np.maximum(0, t - 1.4) * 1.4)
    x = (base * 0.7 + voices * 0.06) * e
    for k, f in enumerate((233, 220, 247, 233)):
        st = int((0.3 + k * 0.35) * SR)
        v = vuvuzela(f, 1.4, 1.0)
        x[st:st + len(v)] += v[:len(x) - st] * 0.5
    # whistles from the crowd
    for k in range(3):
        st = int((0.4 + k * 0.6) * SR)
        tt = t_(0.35)
        w = np.sin(2 * np.pi * np.cumsum(2400 + 600 * np.sin(np.pi * tt / 0.35)) / SR) * np.sin(np.pi * tt / 0.35)
        x[st:st + len(w)] += w[:len(x) - st] * 0.12
    return norm(reverb(x, 0.3, 1.5), 0.95)


def formant_crowd(dur, f_start, f_end, vel=1.0):
    t = t_(dur)
    voices = np.zeros(len(t))
    for _ in range(24):
        f0 = rng.uniform(120, 260)
        glide = np.linspace(1.0, f_end / f_start, len(t))
        ph = 2 * np.pi * np.cumsum(f0 * glide) / SR + rng.uniform(0, 6)
        voices += (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * rng.uniform(0.5, 1)
    voices = lowpass(voices, 1100)
    nz = bandpass(rng.standard_normal(len(t)), 200, 1500) * 0.6
    return (voices * 0.05 + nz) * vel


def sfx_groan():
    dur = 2.2
    t = t_(dur)
    x = formant_crowd(dur, 300, 200)
    e = np.minimum(1, t * 3) * np.exp(-np.maximum(0, t - 0.8) * 1.8)
    return norm(reverb(x * e, 0.3, 1.4), 0.9)


def sfx_ooh():
    dur = 1.4
    t = t_(dur)
    x = formant_crowd(dur, 220, 330)
    e = np.minimum(1, t * 5) * np.exp(-np.maximum(0, t - 0.5) * 2.5)
    return norm(reverb(x * e, 0.3, 1.2), 0.9)


def sfx_vuvu():
    dur = 1.8
    x = np.zeros(int(dur * SR))
    for k, (f, st) in enumerate(((233, 0.0), (220, 0.12), (247, 0.25), (233, 0.5))):
        v = vuvuzela(f, 1.2, 1.0)
        i = int(st * SR)
        x[i:i + len(v)] += v[:len(x) - i]
    return norm(reverb(x, 0.25, 1.0), 0.9)


def ref_whistle(blasts):
    seg = []
    for d in blasts:
        t = t_(d)
        fr = 2900 * (1 + 0.06 * np.sign(np.sin(2 * np.pi * 34 * t)))
        x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_adsr(len(t), 0.01, 0.03, 0.85, 0.05)
        x += bandpass(rng.standard_normal(len(t)), 2000, 6000) * 0.08 * env_adsr(len(t), 0.01, 0.03, 0.85, 0.05)
        seg += [x, np.zeros(int(0.09 * SR))]
    return norm(np.concatenate(seg), 0.75)


def sfx_doink():
    dur = 1.0
    t = t_(dur)
    x = np.zeros(len(t))
    for f, a, dcy in ((612, 1.0, 4.0), (1530, 0.6, 6.0), (2870, 0.35, 9.0), (4100, 0.2, 14.0), (980, 0.4, 5.0)):
        x += np.sin(2 * np.pi * f * t) * a * np.exp(-t * dcy)
    x += bandpass(rng.standard_normal(len(t)), 1500, 7000) * np.exp(-t * 80) * 0.8
    return norm(x, 0.9)


def sfx_firework():
    dur = 1.0
    t = t_(dur)
    pop = lowpass(rng.standard_normal(len(t)), 1500) * np.exp(-t * 25)
    crack = (rng.random(len(t)) > 0.995) * rng.uniform(-1, 1, len(t)) * np.exp(-np.maximum(0, t - 0.15) * 4)
    crack[:int(0.15 * SR)] = 0
    return norm(pop + highpass(crack, 2000) * 2, 0.8)


def sfx_swoosh():
    dur = 0.45
    t = t_(dur)
    x = rng.standard_normal(len(t))
    out_ = np.zeros(len(t))
    for i, c in enumerate(np.linspace(600, 3000, 6)):
        seg = slice(i * len(t) // 6, (i + 1) * len(t) // 6)
        out_[seg] = bandpass(x, c * 0.6, c * 1.4)[seg]
    e = np.sin(np.pi * t / dur) ** 2
    return norm(out_ * e, 0.6)


def sfx_tick():
    return norm(woodblock(2000, 0.05, 1.0), 0.5)


def sfx_score():
    """Scoreboard ding-ding (stadium PA)."""
    a = np.sin(2 * np.pi * note('F5') * t_(0.18)) * np.exp(-t_(0.18) * 8)
    b = np.sin(2 * np.pi * note('Bb5') * t_(0.5)) * np.exp(-t_(0.5) * 5)
    return norm(np.concatenate([a, b]) + 0, 0.6)


if __name__ == '__main__':
    os.makedirs(os.path.join(PREV, 'audio'), exist_ok=True)
    a = anthem()
    out(a, 'mus_anthem')
    tn = tension()
    out(tn, 'mus_tension')
    out(sfx_kick(), 'sfx_kick')
    out(sfx_roar(), 'sfx_roar')
    out(sfx_groan(), 'sfx_groan')
    out(sfx_ooh(), 'sfx_ooh')
    out(sfx_vuvu(), 'sfx_vuvu')
    out(ref_whistle([0.35]), 'sfx_whistle')
    out(ref_whistle([0.25, 0.25, 0.9]), 'sfx_fulltime')
    out(sfx_doink(), 'sfx_doink')
    out(sfx_firework(), 'sfx_firework')
    out(sfx_swoosh(), 'sfx_swoosh')
    out(sfx_tick(), 'sfx_tick')
    out(sfx_score(), 'sfx_score')
    print('audio done', len(a) / SR, len(tn) / SR)
