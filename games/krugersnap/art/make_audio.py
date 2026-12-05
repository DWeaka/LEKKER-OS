"""Music + SFX for Lekker Kruger Snap (original compositions, synthesised with sa_audio).
Run: python -I make_audio.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(GAME, '..', '..', 'tools'))
from sa_audio import *  # noqa
import sa_audio

DATA = os.path.join(GAME, 'data')
PREV = os.path.join(GAME, 'preview')
rng = np.random.default_rng(96)

CH = {  # chord tones (midi) G major family
    'G': (55, 59, 62), 'Em': (52, 55, 59), 'C': (48, 52, 55), 'D': (50, 54, 57), 'Am': (57, 60, 64),
}
ROOT = {'G': 43, 'Em': 40, 'C': 36, 'D': 38, 'Am': 45}


def mbira_ostinato(song, bar, chord, vel=1.0, bus='mar'):
    r, t, f = CH[chord]
    pat = [r, f, t + 12, f, r + 12, f, t + 12, f + 2 if chord in ('G', 'C') else f]
    for i, m in enumerate(pat):
        v = (0.75 if i % 2 == 0 else 0.5) * vel
        song.add(marimba(note(m), 0.5, v), bar, i * 0.5, bus=bus)


def bassline(song, bar, chord, vel=1.0):
    r = ROOT[chord]
    song.add(bass(note(r), 0.7, 0.85 * vel), bar, 0)
    song.add(bass(note(r + 7), 0.3, 0.55 * vel), bar, 1.5)
    song.add(bass(note(r + 12), 0.4, 0.6 * vel), bar, 2)
    song.add(bass(note(r + 7), 0.3, 0.5 * vel), bar, 3.5)


def perc(song, bar, full=True, wb=False):
    for i in range(16):
        v = 0.55 if i % 4 == 2 else (0.35 if i % 2 == 0 else 0.22)
        song.add(shaker(0.08, v), bar, i * 0.25, gain=0.8)
    song.add(kick(0.3, 0.55, 50), bar, 0)
    if full:
        song.add(kick(0.3, 0.4, 50), bar, 2)
        song.add(clap(0.25, 0.18), bar, 3)
    if wb:
        song.add(woodblock(1100, 0.1, 0.4), bar, 3.5)
        song.add(woodblock(800, 0.1, 0.35), bar, 3.75)


def melody(song, bar, notes, inst=kalimba, gain=1.0, bus='mel'):
    """notes: list of (beat, note-name, dur)"""
    for beat, n, dur in notes:
        song.add(inst(note(n), max(0.35, dur * song.beat * 1.6), 0.9), bar, beat, gain=gain, bus=bus)


MEL_A = [  # 4-bar phrase over G Em C D
    [(0, 'B4', 1), (1, 'D5', 0.5), (1.5, 'E5', 0.5), (2, 'D5', 1), (3, 'B4', 1)],
    [(0, 'G4', 1), (1, 'A4', 0.5), (1.5, 'B4', 0.5), (2, 'A4', 2)],
    [(0, 'E5', 1), (1, 'D5', 0.5), (1.5, 'B4', 0.5), (2, 'G4', 1), (3, 'A4', 1)],
    [(0, 'B4', 0.5), (0.5, 'A4', 0.5), (1, 'G4', 1), (2, 'A4', 1.5), (3.5, 'D5', 0.5)],
]
MEL_B = [
    [(0, 'D5', 0.5), (0.5, 'E5', 0.5), (1, 'G5', 1), (2.5, 'E5', 0.5), (3, 'D5', 1)],
    [(0, 'B4', 1), (1.5, 'D5', 0.5), (2, 'E5', 0.5), (2.5, 'D5', 0.5), (3, 'B4', 1)],
    [(0, 'C5', 0.5), (0.5, 'E5', 0.5), (1, 'G5', 1.5), (2.5, 'E5', 0.5), (3, 'D5', 1)],
    [(0, 'D5', 0.5), (0.5, 'B4', 0.5), (1, 'A4', 1), (2, 'F#4', 1), (3, 'A4', 1)],
]
PROG = ['G', 'Em', 'C', 'D']


def drive_song():
    song = Song(bpm=96, bars=12)
    for bar in range(12):
        ch = PROG[bar % 4]
        sec = bar // 4
        mbira_ostinato(song, bar, ch, 0.9 if sec == 0 else 0.8)
        bassline(song, bar, ch, 0.8 if sec == 0 else 1.0)
        perc(song, bar, full=sec > 0, wb=(bar % 4 == 3))
        song.add(pad([note(m) for m in CH[ch]], song.beat * 4.2, 0.35, 1200), bar, 0, bus='pad')
        if sec == 1:
            melody(song, bar, MEL_A[bar % 4])
        elif sec == 2:
            melody(song, bar, MEL_B[bar % 4])
            # high answering kalimba (mbira 'kutsinhira' line)
            for i, b in enumerate((0.75, 1.75, 2.75, 3.75)):
                song.add(kalimba(note(CH[ch][i % 3] + 24), 0.5, 0.4), bar, b, bus='mel')
        # birdsong sparkle every few bars
        if bar in (2, 7, 10):
            song.add(bird(0.5, 3200 + bar * 60, 0.35), bar, 2.5)
    return song.render(fx={'mel': lambda x: reverb(delay(x, song.beat * 0.75, 0.3, 0.25), 0.3, 1.8),
                           'mar': lambda x: reverb(x, 0.18, 1.2), 'pad': lambda x: reverb(x, 0.4, 2.0)}, master=0.9)


def title_song():
    song = Song(bpm=96, bars=8)
    prog = ['C', 'G', 'Am', 'D']
    tmel = [
        [(0, 'E5', 1.5), (1.5, 'D5', 0.5), (2, 'C5', 1), (3, 'G4', 1)],
        [(0, 'B4', 1), (1, 'D5', 1), (2, 'G5', 1.5), (3.5, 'D5', 0.5)],
        [(0, 'C5', 1), (1, 'E5', 0.5), (1.5, 'D5', 0.5), (2, 'C5', 1), (3, 'A4', 1)],
        [(0, 'B4', 0.5), (0.5, 'C5', 0.5), (1, 'D5', 1), (2, 'F#5', 1), (3, 'A5', 1)],
    ]
    for bar in range(8):
        ch = prog[bar % 4]
        song.add(pad([note(m) for m in CH[ch]] + [note(CH[ch][0] + 12)], song.beat * 4.2, 0.5, 1500), bar, 0, bus='pad')
        melody(song, bar, tmel[bar % 4], gain=1.0 if bar < 4 else 0.9)
        if bar >= 2:
            mbira_ostinato(song, bar, ch, 0.55 if bar < 4 else 0.8)
        if bar >= 4:
            bassline(song, bar, ch, 0.9)
            perc(song, bar, full=True, wb=bar == 7)
            melody(song, bar, [(b + 0.5, n, d) for b, n, d in tmel[bar % 4][:2]], inst=lambda f, d, v: marimba(f * 2, d, v * 0.5), gain=0.6)
        else:
            for i in range(8):
                song.add(shaker(0.08, 0.25 if i % 2 else 0.15), bar, i * 0.5)
    return song.render(fx={'mel': lambda x: reverb(delay(x, song.beat * 0.75, 0.35, 0.3), 0.35, 2.2),
                           'pad': lambda x: reverb(x, 0.45, 2.4)}, master=0.9)


# ------------------------------------------------------------------ SFX
def T(d):
    return np.arange(int(d * SR)) / SR


def norm(x, g=0.9):
    return x / (np.max(np.abs(x)) + 1e-9) * g


def s_shutter():
    x = sfx_shutter()
    t = T(0.05)
    click = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 200) * 0.6
    x[:len(click)] += click
    return norm(x, 0.95)


def s_wind():
    out = np.zeros(int(0.42 * SR))
    for k in range(7):
        i = int((0.02 + k * 0.055) * SR)
        t = T(0.03)
        c = bandpass(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 160)
        out[i:i + len(c)] += c * (0.6 + 0.1 * (k % 2))
    t = T(len(out) / SR)
    out += np.sin(2 * np.pi * 140 * t) * 0.05 * (np.sin(2 * np.pi * 18 * t) > 0)
    return norm(out, 0.7)


def s_engine():
    d = 0.5  # 25 cycles of 50 Hz -> seamless loop
    t = T(d)
    f = 50
    x = np.zeros(len(t))
    for k in range(1, 9):
        x += np.sin(2 * np.pi * f * k * t + k) / k ** 1.1
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 12.5 * t) ** 2  # firing pulses (period divides loop)
    n = rng.standard_normal(len(t))
    n = np.concatenate([n, n])
    n = lowpass(n, 500)[:len(t)]
    x = lowpass(np.tanh(x * 1.5) + n * 0.4, 900)
    return norm(x, 0.8)


def s_roar():
    d = 1.6
    t = T(d)
    f0 = 95 + 50 * np.sin(np.pi * t / d) - 30 * t
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.5
    x += rng.standard_normal(len(t)) * 0.7 * (0.5 + 0.5 * np.sin(np.pi * t / d))
    x = bandpass(x, 80, 1400)
    e = np.minimum(1, t * 6) * np.exp(-np.maximum(0, t - 0.7) * 3)
    x *= e * (0.8 + 0.2 * np.sin(2 * np.pi * 22 * t))
    return norm(np.tanh(x * 2.5), 0.95)


def s_trumpet():
    d = 1.1
    t = T(d)
    f0 = 420 + 260 * np.minimum(1, t * 5) + 30 * np.sin(2 * np.pi * 7 * t) - 120 * np.maximum(0, t - 0.7)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.zeros(len(t))
    for k in range(1, 10):
        x += np.sin(ph * k) / k ** 0.8
    x += rng.standard_normal(len(t)) * 0.35
    x = bandpass(x, 300, 4500)
    e = np.minimum(1, t * 12) * np.exp(-np.maximum(0, t - 0.75) * 7)
    return norm(np.tanh(x * e * 2), 0.9)


def s_goaway():  # grey go-away-bird 'gwaaay'
    d = 0.7
    t = T(d)
    f0 = 900 - 380 * t / d
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.sign(np.sin(ph)) * 0.4 + np.sin(ph * 2) * 0.3
    x = bandpass(x, 600, 3000) * np.minimum(1, t * 30) * np.exp(-t * 2.5)
    return norm(x, 0.6)


def s_eagle():
    out = []
    for i, (f0, f1, d) in enumerate(((1900, 1500, 0.32), (0, 0, 0.06), (1700, 1300, 0.14), (0, 0, 0.04), (1600, 1250, 0.13), (0, 0, 0.04), (1500, 1200, 0.13))):
        t = T(d)
        if f0 == 0:
            out.append(np.zeros(len(t)))
            continue
        f = f0 + (f1 - f0) * t / d
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.sin(np.pi * t / d) ** 0.6
        out.append(x)
    return norm(reverb(np.concatenate(out + [np.zeros(int(0.3 * SR))]), 0.3, 1.0), 0.7)


def s_hippo():
    out = []
    for k in range(4):
        t = T(0.16 - k * 0.015)
        f = 90 - k * 6
        x = np.sign(np.sin(2 * np.pi * f * t)) * 0.6 + rng.standard_normal(len(t)) * 0.4
        x = lowpass(x, 700) * np.sin(np.pi * t / t[-1]) ** 0.5
        out += [x, np.zeros(int(0.06 * SR))]
    return norm(np.tanh(np.concatenate(out) * 2), 0.9)


def s_chime():
    seq = ['G5', 'B5', 'D6', 'G6']
    out = np.zeros(int(1.1 * SR))
    for i, n in enumerate(seq):
        x = kalimba(note(n), 0.8, 0.9)
        j = int(i * 0.08 * SR)
        out[j:j + len(x)] += x[:len(out) - j]
    for k in range(10):
        j = int((0.3 + k * 0.05) * SR)
        x = np.sin(2 * np.pi * (3000 + 400 * (k % 3)) * T(0.08)) * np.exp(-T(0.08) * 40) * 0.2
        out[j:j + len(x)] += x
    return norm(reverb(out, 0.3, 1.2), 0.85)


def s_newsp():
    seq = [('C5', 0), ('E5', .1), ('G5', .2), ('C6', .3), ('E6', .45)]
    out = np.zeros(int(1.3 * SR))
    for n, st in seq:
        x = marimba(note(n), 0.7, 1.0)
        j = int(st * SR)
        out[j:j + len(x)] += x[:len(out) - j]
    x = kalimba(note('G6'), 0.8, 0.6)
    j = int(0.45 * SR)
    out[j:j + len(x)] += x
    return norm(reverb(out, 0.25, 1.2), 0.85)


def s_star():
    return norm(kalimba(note('E6'), 0.28, 1.0) + marimba(note('E5'), 0.28, 0.5), 0.7)


def s_crickets():
    d = 1.0
    t = T(d)
    x = np.zeros(len(t))
    for f, rate, ph in ((4400, 16, 0), (4900, 20, 0.3), (3900, 12, 0.6)):
        gate = (np.sin(2 * np.pi * rate * t + ph * 6) > 0.3).astype(float)
        chirp = (np.sin(2 * np.pi * 2 * t + ph * 6) > -0.2).astype(float)  # 2 Hz periodic, loops seamlessly
        x += np.sin(2 * np.pi * f * t) * gate * chirp
    x = lowpass(np.concatenate([x, x]), 6000)[:len(t)]
    return norm(x, 0.5)


def s_hyena():
    d = 1.1
    t = T(d)
    f = 300 + 700 * (t / d) ** 1.5
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.minimum(1, t * 8) * np.exp(-np.maximum(0, t - 0.8) * 10)
    return norm(reverb(x, 0.45, 1.6), 0.6)


def s_results():
    song = Song(bpm=120, bars=2, tail=1.5)
    notes = [(0, 'G4'), (0.5, 'B4'), (1, 'D5'), (1.5, 'G5'), (2.5, 'E5'), (3, 'G5'), (4, 'D5'), (4.5, 'G5'), (5, 'B5')]
    for b, n in notes:
        song.add(marimba(note(n), 0.6, 0.9), b // 4, b % 4)
        song.add(kalimba(note(n), 0.6, 0.4), b // 4, b % 4)
    song.add(pad([note('G3'), note('B3'), note('D4')], 2.5, 0.6), 1, 0)
    song.add(shaker(0.1, 0.4), 0, 0)
    song.add(kick(0.3, 0.5), 1, 1)
    x = song.render(loop=False, master=0.9)[:int(2.8 * SR)]
    x[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR))
    return x


def s_zoom():
    t = T(0.16)
    f = 900 + 500 * t / 0.16
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.2 + rng.standard_normal(len(t)) * 0.05
    return norm(lowpass(x, 2500) * np.sin(np.pi * t / 0.16), 0.4)


def s_focus():
    t = T(0.05)
    b = np.sin(2 * np.pi * 2600 * t) * np.sin(np.pi * t / 0.05)
    return norm(np.concatenate([b, np.zeros(int(0.03 * SR)), b]), 0.35)


def s_empty():
    t = T(0.22)
    x = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 18) + bandpass(rng.standard_normal(len(t)), 300, 1500) * np.exp(-t * 40) * 0.5
    return norm(x, 0.7)


def s_owl():
    out = []
    for k in range(3):
        t = T(0.18)
        out += [np.sin(2 * np.pi * (420 - k * 10) * t) * np.sin(np.pi * t / 0.18) ** 2, np.zeros(int(0.12 * SR))]
    return norm(reverb(np.concatenate(out), 0.4, 1.4), 0.5)


def main():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    total = 0
    m = drive_song()
    total += write_ds(m, os.path.join(DATA, 'mus_drive.bin'))
    write_wav(m, os.path.join(PREV, 'mus_drive.wav'))
    m = title_song()
    total += write_ds(m, os.path.join(DATA, 'mus_title.bin'))
    write_wav(m, os.path.join(PREV, 'mus_title.wav'))
    sfx = {'sfx_shutter': s_shutter(), 'sfx_wind': s_wind(), 'sfx_engine': s_engine(), 'sfx_roar': s_roar(),
           'sfx_trumpet': s_trumpet(), 'sfx_bird': norm(bird(0.5, 3000, 1.0), 0.5), 'sfx_goaway': s_goaway(),
           'sfx_eagle': s_eagle(), 'sfx_hippo': s_hippo(), 'sfx_chime': s_chime(), 'sfx_newsp': s_newsp(),
           'sfx_star': s_star(), 'sfx_crickets': s_crickets(), 'sfx_hyena': s_hyena(), 'sfx_results': s_results(),
           'sfx_zoom': s_zoom(), 'sfx_focus': s_focus(), 'sfx_empty': s_empty(), 'sfx_owl': s_owl()}
    for k, v in sfx.items():
        total += write_ds(v, os.path.join(DATA, k + '.bin'))
        write_wav(v, os.path.join(PREV, k + '.wav'))
    print('audio bytes', total)


if __name__ == '__main__':
    main()
