"""Lekker Studios - South African sound toolkit (numpy). All sounds are synthesised from scratch.

Typical use:
    from sa_audio import *
    song = Song(bpm=112, bars=16)
    for bar in range(16):
        song.add(logdrum(note('A1'), 0.5), bar, 0)       # at beat 0 of bar
    mix = song.render()
    write_ds(mix, 'data/music.bin', rate=16384)          # engine plays signed 8-bit mono
    write_wav(mix, 'preview/music.wav')

Engine format: signed 8-bit mono PCM, raw, padded to 4 bytes (rate given to lk_music_play/lk_sfx).
Everything here works at SR=32000 internally and is resampled on export.
"""
import wave
import numpy as np

SR = 32000
_rng = np.random.default_rng(2026)

NOTE_NAMES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6,
              'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def note(n):
    """'A4' -> Hz. Also accepts midi int."""
    if isinstance(n, (int, float)):
        m = n
    else:
        name, octv = n[:-1], int(n[-1])
        m = 12 * (octv + 1) + NOTE_NAMES[name]
    return 440.0 * 2 ** ((m - 69) / 12)


def midi(n):
    name, octv = n[:-1], int(n[-1])
    return 12 * (octv + 1) + NOTE_NAMES[name]


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env_adsr(n, a=0.005, d=0.1, s=0.6, r=0.1):
    e = np.ones(n) * s
    ai, di, ri = int(a * SR), int(d * SR), int(r * SR)
    ai = min(ai, n)
    e[:ai] = np.linspace(0, 1, ai, endpoint=False) if ai else e[:ai]
    di = min(di, n - ai)
    if di > 0:
        e[ai:ai + di] = np.linspace(1, s, di)
    if ri and ri < n:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def lowpass(x, fc):
    """Simple FFT brick-ish lowpass with soft knee (fast, zero-phase)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def highpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 - 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def bandpass(x, lo, hi):
    return highpass(lowpass(x, hi), lo)


def reverb(x, wet=0.25, decay=1.6, predelay=0.012):
    """Convolution reverb with a synthetic exponentially decaying noise impulse."""
    n = int(decay * SR)
    ir = _rng.standard_normal(n) * np.exp(-np.arange(n) / SR * (6.9 / decay))
    ir = lowpass(ir, 5000)
    ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    L = len(x) + len(ir)
    nfft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return x * (1 - wet) + y * wet * 0.6


def delay(x, secs, fb=0.35, mix=0.3):
    d = int(secs * SR)
    y = x.copy()
    out = x.copy()
    g = 1.0
    for k in range(1, 6):
        g *= fb
        if d * k >= len(x):
            break
        out[d * k:] += x[:-d * k] * g
    return x * (1 - mix) + out * mix


# ---------------- instruments (each returns a mono numpy array) ----------------
def marimba(f, dur=0.6, vel=1.0):
    t = t_(dur)
    # wooden bar modes: 1, 3.9, 9.2 with fast decays on uppers + mallet click
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 5.5)
         + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 16)
         + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 35))
    click = _rng.standard_normal(len(t)) * np.exp(-t * 400) * 0.15
    return (x + click) * vel * 0.55


def kalimba(f, dur=0.9, vel=1.0):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 22)
    return x * vel * 0.5


def logdrum(f, dur=0.55, vel=1.0, bend=1.9):
    """Amapiano log drum: pitched, sliding, slightly overdriven bass hit."""
    t = t_(dur)
    fr = f * (1 + (bend - 1) * np.exp(-t * 28))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sin(ph) + 0.35 * np.sin(2 * ph) * np.exp(-t * 9)
    x *= np.exp(-t * 4.2) * np.minimum(1, t * 400)
    return np.tanh(2.2 * x) * vel * 0.7


def kick(dur=0.35, vel=1.0, tone=52):
    t = t_(dur)
    fr = tone + 120 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 9)
    x += _rng.standard_normal(len(t)) * np.exp(-t * 200) * 0.1
    return np.tanh(1.6 * x) * vel * 0.8


def snare(dur=0.25, vel=1.0):
    t = t_(dur)
    nz = highpass(_rng.standard_normal(len(t)), 1500) * np.exp(-t * 18)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
    return (nz * 0.5 + body * 0.4) * vel


def clap(dur=0.3, vel=1.0):
    t = t_(dur)
    nz = bandpass(_rng.standard_normal(len(t)), 900, 5000)
    e = np.zeros(len(t))
    for k, off in enumerate((0, 0.008, 0.017, 0.026)):
        i = int(off * SR)
        e[i:] += np.exp(-(t[:len(t) - i]) * (90 if k < 3 else 14))
    return nz * e * 0.45 * vel


def shaker(dur=0.09, vel=1.0):
    t = t_(dur)
    nz = highpass(_rng.standard_normal(len(t)), 6000)
    e = np.minimum(1, t * 250) * np.exp(-t * 45)
    return nz * e * 0.35 * vel


def hat(dur=0.06, vel=1.0, open_=False):
    t = t_(0.3 if open_ else dur)
    nz = highpass(_rng.standard_normal(len(t)), 8000)
    return nz * np.exp(-t * (12 if open_ else 70)) * 0.3 * vel


def woodblock(f=900, dur=0.12, vel=1.0):
    t = t_(dur)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 60) * 0.5 * vel


def pennywhistle(f, dur, vel=1.0, vib=0.012):
    """Kwela pennywhistle: bright flute tone with breath, vibrato and a scoop into the note."""
    t = t_(dur)
    fr = f * (1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t * 3)) * (1 - 0.03 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    breath = bandpass(_rng.standard_normal(len(t)), 2000, 7000) * 0.06
    return (x + breath) * env_adsr(len(t), 0.02, 0.08, 0.8, 0.06) * vel * 0.38


def guitar(f, dur=0.4, vel=1.0, bright=0.6):
    """Karplus-Strong plucked string (mbaqanga/kwela skank)."""
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = _rng.uniform(-1, 1, p)
    buf = lowpass(np.concatenate([buf, buf]), 2000 + 6000 * bright)[:p]
    out = np.empty(n)
    damp = 0.996
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = damp * 0.5 * (buf[j] + buf[(j + 1) % p])
    return out * np.exp(-np.arange(n) / SR * 3) * vel * 0.6


def pad(freqs, dur, vel=1.0, bright=1500):
    t = t_(dur)
    x = np.zeros(len(t))
    for f in freqs:
        for det in (-0.3, 0, 0.3):
            ff = f * 2 ** (det / 12 / 10)
            for k in range(1, 7):
                x += np.sin(2 * np.pi * ff * k * t + k) / k
    x = lowpass(x, bright)
    return x / (len(freqs) * 3) * env_adsr(len(t), 0.4, 0.2, 0.85, 0.5) * vel * 0.5


def piano(f, dur=0.8, vel=1.0):
    """Soft electric-piano style chord tone (amapiano keys)."""
    t = t_(dur)
    x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
         + 0.08 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 9))
    return x * np.exp(-t * 2.6) * np.minimum(1, t * 300) * vel * 0.35


def bass(f, dur=0.4, vel=1.0):
    t = t_(dur)
    x = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.4 * x) * env_adsr(len(t), 0.005, 0.1, 0.7, 0.05) * vel * 0.6


def brass(f, dur, vel=1.0):
    t = t_(dur)
    x = np.zeros(len(t))
    for k in range(1, 12):
        x += np.sin(2 * np.pi * f * k * t) / k ** 1.15
    x = lowpass(x * env_adsr(len(t), 0.04, 0.1, 0.8, 0.1), 2600)
    return x * vel * 0.32


def vuvuzela(f=233, dur=1.0, vel=1.0):
    """Buzzy stadium horn (B-flat-ish drone)."""
    t = t_(dur)
    fr = f * (1 + 0.004 * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sign(np.sin(ph)) * 0.6 + np.sin(ph) * 0.4
    x = bandpass(x, 180, 2200)
    return x * env_adsr(len(t), 0.06, 0.05, 0.9, 0.12) * vel * 0.35


def crowd(dur=2.0, vel=1.0, cheer=True):
    t = t_(dur)
    x = bandpass(_rng.standard_normal(len(t)), 300, 3500)
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t)
    e = env_adsr(len(t), 0.15 if cheer else 0.6, 0.3, 0.8, 0.5)
    return x * swell * e * 0.3 * vel


def bird(dur=0.5, f0=2800, vel=1.0):
    """Little bush bird chirps."""
    t = t_(dur)
    out = np.zeros(len(t))
    for k in range(3):
        st = int((0.04 + k * 0.13) * SR)
        n = int(0.08 * SR)
        tt = np.arange(n) / SR
        fr = f0 * (1 + 0.35 * np.sin(2 * np.pi * 18 * tt))
        s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * tt / 0.08)
        out[st:st + n] += s[:max(0, min(n, len(t) - st))]
    return out * 0.25 * vel


# ---------------- sound effects ----------------
def sfx_coin():
    a = np.sin(2 * np.pi * note('B5') * t_(0.06))
    b = np.sin(2 * np.pi * note('E6') * t_(0.22)) * np.exp(-t_(0.22) * 12)
    return np.concatenate([a, b]) * 0.5


def sfx_hooter(n=2):
    """Taxi hooter 'hoot hoot' (two-tone car horn)."""
    seg = []
    for i in range(n):
        t = t_(0.16)
        x = np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 523 * t)) * 0.5
        x = lowpass(x, 2500) * env_adsr(len(t), 0.005, 0.02, 0.9, 0.02)
        seg += [x, np.zeros(int(0.06 * SR))]
    return np.concatenate(seg) * 0.45


def sfx_crash():
    t = t_(0.6)
    x = lowpass(_rng.standard_normal(len(t)), 2500) * np.exp(-t * 7)
    x += np.sin(2 * np.pi * 70 * t) * np.exp(-t * 12) * 0.8
    return np.tanh(2 * x) * 0.55


def sfx_jump():
    t = t_(0.2)
    fr = 300 + 600 * t / 0.2
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 8) * 0.4


def sfx_powerdown():
    t = t_(0.9)
    fr = 600 * np.exp(-t * 3)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(fr) / SR))
    return lowpass(x, 1800) * np.exp(-t * 2.5) * 0.35


def sfx_powerup():
    t = t_(0.5)
    fr = 300 * np.exp(t * 3.2)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_adsr(len(t), 0.01, 0.1, 0.6, 0.2) * 0.4


def sfx_shutter():
    t = t_(0.18)
    a = highpass(_rng.standard_normal(len(t)), 2500) * np.exp(-t * 60)
    b = np.zeros(len(t))
    i = int(0.07 * SR)
    b[i:] = highpass(_rng.standard_normal(len(t) - i), 3000) * np.exp(-t[:len(t) - i] * 80)
    return (a + b) * 0.5


def sfx_sizzle(dur=1.0):
    t = t_(dur)
    x = highpass(_rng.standard_normal(len(t)), 3000)
    crackle = (_rng.random(len(t)) > 0.997) * _rng.uniform(-1, 1, len(t)) * 3
    return (x * 0.18 + crackle * 0.3) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * t))


def sfx_flip():
    t = t_(0.15)
    return bandpass(_rng.standard_normal(len(t)), 400, 3000) * np.exp(-t * 30) * 0.5 + \
        np.sin(2 * np.pi * 220 * t) * np.exp(-t * 40) * 0.3


def sfx_thud():
    return kick(0.3, 1.0, 60) * 0.9


def sfx_whistle(dur=0.6):
    t = t_(dur)
    fr = 3000 * (1 + 0.05 * np.sign(np.sin(2 * np.pi * 30 * t)))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_adsr(len(t), 0.01, 0.05, 0.8, 0.08) * 0.35


def sfx_select():
    return np.concatenate([marimba(note('G5'), 0.12), marimba(note('D6'), 0.25)]) * 0.9


def sfx_back():
    return np.concatenate([marimba(note('D5'), 0.1), marimba(note('G4'), 0.2)]) * 0.9


def sfx_error():
    t = t_(0.25)
    return np.sign(np.sin(2 * np.pi * 140 * t)) * np.exp(-t * 8) * 0.3


def sfx_success():
    seq = [('C5', .09), ('E5', .09), ('G5', .09), ('C6', .35)]
    return np.concatenate([marimba(note(n), d + 0.05)[:int(d * SR)] if i < 3 else marimba(note(n), d)
                           for i, (n, d) in enumerate(seq)])


# ---------------- song arrangement ----------------
class Song:
    def __init__(self, bpm=110, bars=16, beats_per_bar=4, tail=4.0):
        self.bpm, self.bars, self.bpb = bpm, bars, beats_per_bar
        self.beat = 60.0 / bpm
        self.length = int(bars * beats_per_bar * self.beat * SR)
        self.buf = np.zeros(self.length + int(tail * SR))
        self.buses = {}

    def time(self, bar, beat=0.0):
        return (bar * self.bpb + beat) * self.beat

    def add(self, sig, bar, beat=0.0, gain=1.0, bus=None):
        i = int(self.time(bar, beat) * SR)
        target = self.buf if bus is None else self.buses.setdefault(bus, np.zeros(len(self.buf)))
        j = min(len(target), i + len(sig))
        if i < len(target):
            target[i:j] += sig[:j - i] * gain

    def render(self, fx=None, loop=True, master=0.92):
        """fx: dict bus-> function(array)->array (e.g. reverb). Tail wraps to start for seamless loops."""
        out = self.buf.copy()
        for name, b in self.buses.items():
            out += (fx[name](b) if fx and name in fx else b)
        if loop:
            tail = out[self.length:]
            out = out[:self.length].copy()
            out[:len(tail)] += tail[:self.length]
        out = np.tanh(out * 1.2) / np.tanh(1.2)
        return out / (np.max(np.abs(out)) + 1e-9) * master


def sidechain(x, song, beats, depth=0.5, rel=8.0):
    """Duck x on the given beat positions (list of beats within a bar) for a pumping feel."""
    g = np.ones(len(x))
    for bar in range(song.bars):
        for b in beats:
            i = int(song.time(bar, b) * SR)
            n = int(0.3 * SR)
            j = min(len(g), i + n)
            if i < len(g):
                g[i:j] = np.minimum(g[i:j], 1 - depth * np.exp(-np.arange(j - i) / SR * rel))
    return x * g


# ---------------- export ----------------
def resample(x, rate):
    if rate == SR:
        return x
    n = int(len(x) * rate / SR)
    xi = np.linspace(0, len(x) - 1, n)
    y = np.interp(xi, np.arange(len(x)), lowpass(x, rate * 0.45))
    return y


def write_ds(x, path, rate=16384, gain=1.0):
    """Write signed 8-bit raw PCM for the DS (with light TPDF dither)."""
    import os
    y = resample(np.asarray(x, dtype=float), rate) * gain
    y = np.clip(y * 127 + (_rng.random(len(y)) - _rng.random(len(y))) * 0.5, -127, 127)
    b = y.astype(np.int8).tobytes()
    b += b'\0' * ((-len(b)) % 4)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b)
    return len(b)


def write_wav(x, path, rate=32000):
    import os
    y = resample(np.asarray(x, dtype=float), rate)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
