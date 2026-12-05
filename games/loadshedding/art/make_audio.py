"""Music (amapiano/gqom @124 bpm + blackout mix) and SFX for Lekker Load Shedding Dash."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, PREV, ROOT  # noqa
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import numpy as np
import sa_audio as SA
from sa_audio import SR, note, t_, env_adsr, lowpass, highpass, bandpass, reverb, delay, Song, sidechain

rng = np.random.default_rng(124)
RATE = 16384

VOWELS = {'a': (760, 1250, 2600), 'e': (520, 1850, 2550), 'i': (310, 2250, 2950), 'o': (480, 880, 2450),
          'u': (330, 800, 2300), 'h': (600, 1500, 2600)}


def fenv(freqs, formants, bw=(90, 120, 170), gains=(1.0, 0.7, 0.35)):
    e = np.zeros_like(freqs)
    for f, b, g in zip(formants, bw, gains):
        e += g * np.exp(-0.5 * ((freqs - f) / b) ** 2)
    return e + 0.02


def saw_src(f0_curve):
    ph = np.cumsum(f0_curve) / SR
    x = np.zeros(len(f0_curve))
    fmax = np.max(f0_curve)
    nh = int(5000 / fmax)
    for k in range(1, nh + 1):
        x += np.sin(2 * np.pi * k * ph) / k
    return x


def vchop(f, vowel='a', dur=0.18, vel=1.0, scoop=0.94):
    """Vocal-chop style synth stab: saw through vowel formants, with a scoop into pitch."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = f * (1 - (1 - scoop) * np.exp(-t * 40)) * (1 + 0.006 * np.sin(2 * np.pi * 6 * t))
    x = saw_src(f0) + 0.05 * rng.standard_normal(n)
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(X * fenv(fr, VOWELS[vowel]), n)
    x /= np.max(np.abs(x)) + 1e-9
    return x * env_adsr(n, 0.008, 0.06, 0.7, 0.05) * vel * 0.5


def speak(segments, f0s):
    """Tiny formant 'voice'. segments: list of (dur, vowel_from, vowel_to, kind) kind in v/n(noise sh)/s(silence)/b(burst)."""
    total = sum(s[0] for s in segments)
    n = int(total * SR)
    t = np.arange(n) / SR
    # f0 contour from list of (time, hz)
    tt = [p[0] for p in f0s]
    ff = [p[1] for p in f0s]
    f0 = np.interp(t, tt, ff) * (1 + 0.01 * np.sin(2 * np.pi * 5.5 * t))
    src = saw_src(f0) + 0.04 * rng.standard_normal(n)
    out = np.zeros(n)
    hop, win = 160, 640
    w = np.hanning(win)
    fr = np.fft.rfftfreq(win, 1 / SR)
    # per-sample segment info
    seg_t = np.cumsum([0] + [s[0] for s in segments])
    noise = rng.standard_normal(n)
    for i0 in range(0, n - win, hop):
        tc = (i0 + win / 2) / SR
        si = min(len(segments) - 1, np.searchsorted(seg_t, tc, side='right') - 1)
        dur, v0, v1, kind = segments[si]
        u = (tc - seg_t[si]) / dur
        if kind == 's':
            continue
        if kind == 'n':
            fr_env = np.exp(-0.5 * ((fr - 3400) / 1300) ** 2)
            seg = noise[i0:i0 + win] * w
            g = 0.5 * min(1, u * 4) * min(1, (1 - u) * 3)
        elif kind == 'b':
            fr_env = fenv(fr, VOWELS['u'])
            seg = (src[i0:i0 + win] * 0.4 + noise[i0:i0 + win] * 0.3) * w
            g = 0.5
        else:
            fm = [a + (b - a) * u for a, b in zip(VOWELS[v0], VOWELS[v1])]
            fr_env = fenv(fr, fm)
            seg = src[i0:i0 + win] * w
            g = 1.0
        y = np.fft.irfft(np.fft.rfft(seg) * fr_env, win)
        out[i0:i0 + win] += y * g
    out /= np.max(np.abs(out)) + 1e-9
    return out * env_adsr(n, 0.01, 0.05, 1.0, 0.04)


# ------------------------------------------------------------------ music
def make_music():
    bpm, bars = 124, 16
    song = Song(bpm=bpm, bars=bars, tail=3.0)
    beat = 60 / bpm
    chords = [
        ['A3', 'C4', 'E4', 'G4', 'B4'],
        ['F3', 'A3', 'C4', 'E4', 'G4'],
        ['D3', 'F3', 'A3', 'C4', 'E4'],
        ['E3', 'G3', 'B3', 'D4', 'F#4'],
    ]
    roots = ['A1', 'F1', 'D1', 'E1']
    fifths = ['E2', 'C2', 'A1', 'B1']
    octs = ['A2', 'F2', 'D2', 'E2']
    K = kick_s = SA.kick(0.32, 1.0, 50)
    CL = SA.clap(0.3)
    SH = [SA.shaker(0.08, v) for v in (0.5, 0.8, 0.6, 1.0)]
    OH = SA.hat(0.2, 0.7, open_=True)
    CH = SA.hat(0.05, 0.6)
    WB = SA.woodblock(1250, 0.1, 0.6)
    TOM_HI = SA.kick(0.25, 0.8, 150)
    TOM_LO = SA.kick(0.3, 0.8, 105)
    for bar in range(bars):
        sec = 0 if bar < 8 else 1
        ci = bar % 4
        # ---- drums
        for b in range(4):
            song.add(K, bar, b, 0.95)
        song.add(CL, bar, 1, 0.75)
        song.add(CL, bar, 3, 0.75)
        if bar % 2 == 1:
            song.add(CL, bar, 3.75, 0.35)
        for s16 in range(16):
            song.add(SH[(s16 % 4)], bar, s16 / 4, 0.55 if s16 % 4 else 0.35)
        for b in range(4):
            song.add(OH, bar, b + 0.5, 0.45)
        song.add(WB, bar, 2.75, 0.8)
        song.add(WB, bar, 3.5, 0.6)
        if sec == 1:
            # gqom tom pattern (3-3-2 feel)
            for pos, tom in ((0.75, TOM_HI), (1.5, TOM_LO), (2.25, TOM_HI), (3.0, TOM_LO), (3.5, TOM_HI)):
                song.add(tom, bar, pos, 0.45)
            for s16 in range(0, 16, 2):
                song.add(CH, bar, s16 / 4 + 0.25, 0.4)
        if bar in (7, 15):  # snare roll fill into the next section
            for k in range(8):
                song.add(SA.snare(0.12, 0.3 + k * 0.08), bar, 3 + k / 8, 0.6)
        # ---- log drum (the amapiano bass)
        r, f5, o = note(roots[ci]), note(fifths[ci]), note(octs[ci])
        if sec == 0:
            pat = [(0, r, 0.5), (0.75, r, 0.35), (1.5, o, 0.4), (2.5, r, 0.45), (3.0, f5, 0.3), (3.5, o, 0.35)]
        else:
            pat = [(0, r, 0.45), (0.5, r, 0.25), (1.25, o, 0.4), (2.0, f5, 0.3), (2.75, r, 0.35), (3.25, o, 0.3), (3.75, f5, 0.2)]
        for pos, f, dur in pat:
            song.add(SA.logdrum(f * 2, dur + 0.1, 1.0, bend=1.6), bar, pos, 0.95, bus='log')
        # ---- piano stabs (offbeat amapiano comping)
        for pos, ln in ((0.5, 0.3), (1.25, 0.2), (2.5, 0.3), (3.25, 0.25)):
            for nn in chords[ci]:
                song.add(SA.piano(note(nn), ln + 0.25, 0.55), bar, pos, 0.5, bus='keys')
        if sec == 1:
            song.add(SA.pad([note(nn) for nn in chords[ci][:4]], 4 * beat + 0.2, 0.7, 1300), bar, 0, 0.55, bus='keys')
    # ---- vocal chop hook (A min pentatonic), 2-bar phrase, varied every 8 bars
    hookA = [(0, 'E5', 'a', 0.2), (0.75, 'D5', 'o', 0.18), (1.5, 'C5', 'e', 0.2), (2.5, 'A4', 'a', 0.25), (3.0, 'C5', 'o', 0.15),
             (3.5, 'D5', 'e', 0.15), (4.0, 'E5', 'a', 0.35), (5.0, 'G5', 'o', 0.18), (5.5, 'E5', 'a', 0.18), (6.5, 'D5', 'e', 0.3),
             (7.25, 'C5', 'o', 0.2)]
    hookB = [(0, 'A5', 'a', 0.18), (0.5, 'G5', 'e', 0.15), (0.75, 'E5', 'a', 0.25), (1.5, 'G5', 'o', 0.18), (2.0, 'E5', 'a', 0.18),
             (2.5, 'D5', 'e', 0.25), (3.25, 'C5', 'a', 0.2), (4.0, 'D5', 'o', 0.3), (4.75, 'E5', 'a', 0.2), (5.5, 'G5', 'e', 0.2),
             (6.0, 'A5', 'a', 0.4), (7.0, 'G5', 'o', 0.15), (7.5, 'E5', 'e', 0.15)]
    for ph in range(8):
        bar0 = ph * 2
        hook = hookA if bar0 < 8 else hookB
        if bar0 in (0,):  # first phrase sparse intro: only half the hook
            hook = hook[:5]
        for pos, nn, v, dur in hook:
            b = bar0 + int(pos // 4)
            song.add(vchop(note(nn), v, dur, 0.9), b, pos % 4, 0.55, bus='vox')
    # kalimba counter-melody in section B
    kal = ['A4', 'C5', 'E5', 'C5', 'D5', 'E5', 'G5', 'E5']
    for bar in range(8, 16):
        for k in range(4):
            nn = kal[(bar * 4 + k) % len(kal)]
            song.add(SA.kalimba(note(nn) * 2, 0.4, 0.5), bar, k + 0.25, 0.25, bus='keys')
    # rising sweep into section B
    sweep_n = int(4 * beat * SR)
    tt = np.arange(sweep_n) / SR
    sweep = highpass(rng.standard_normal(sweep_n), 2000) * (tt / tt[-1]) ** 2 * 0.25
    song.add(sweep, 7, 0, 1.0)
    song.add(sweep * 0.7, 15, 0, 1.0)
    fx = {
        'log': lambda x: sidechain(x, song, [0, 1, 2, 3], 0.25, 10),
        'keys': lambda x: sidechain(reverb(x, 0.25, 1.4), song, [0, 1, 2, 3], 0.45, 7),
        'vox': lambda x: delay(reverb(x, 0.2, 1.2), 0.75 * beat, 0.3, 0.25),
    }
    mix = song.render(fx=fx, master=0.95)
    return mix, song


def crickets(n):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, rate, ph, amp in ((4300, 2.1, 0.0, 0.10), (4700, 1.6, 0.4, 0.07), (3900, 2.6, 0.7, 0.05)):
        gate = (np.sin(2 * np.pi * rate * t + ph) > 0.2).astype(float)
        trill = (np.sin(2 * np.pi * 28 * t) > 0).astype(float)
        out += np.sin(2 * np.pi * f * t) * gate * trill * amp
    return lowpass(out, 6000)


def dark_mix(mix):
    """Blackout version: music muffled like it's coming from the neighbour's inverter, plus crickets."""
    x = lowpass(mix, 420) * 1.9
    x = reverb(x, 0.3, 1.8)
    n = len(x)
    # slow tremolo 'flicker'
    t = np.arange(n) / SR
    x *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)
    x += crickets(n)
    x = np.tanh(x * 1.1)
    return x / (np.max(np.abs(x)) + 1e-9) * 0.85


# ------------------------------------------------------------------ sfx
def sfx_jump():
    t = t_(0.18)
    fr = 260 + 700 * (t / 0.18) ** 0.7
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 10)
    w = bandpass(rng.standard_normal(len(t)), 800, 4000) * np.exp(-t * 18) * 0.3
    return (x * 0.45 + w)


def sfx_djump():
    t = t_(0.22)
    fr = 500 + 1200 * (t / 0.22)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 9)
    m = SA.marimba(note('E6'), 0.2, 0.5) * 0.8
    x = x * 0.4
    x[:len(m)] += m
    return x


def sfx_slide():
    t = t_(0.4)
    x = bandpass(rng.standard_normal(len(t)), 700, 3500) * env_adsr(len(t), 0.02, 0.1, 0.7, 0.2)
    return x * 0.45


def sfx_coin():
    a = SA.marimba(note('E6'), 0.08, 1.0)
    b = SA.marimba(note('B6'), 0.3, 1.0)
    x = np.concatenate([a[:int(0.06 * SR)], b])
    x += np.concatenate([np.sin(2 * np.pi * note('E7') * t_(0.06)) * 0.1, np.sin(2 * np.pi * note('B7') * t_(0.3)) * np.exp(-t_(0.3) * 12) * 0.15])
    return x


def sfx_battery():
    out = []
    for nn in ('C5', 'E5', 'G5', 'C6'):
        out.append(SA.marimba(note(nn), 0.07, 0.9)[:int(0.055 * SR)])
    x = np.concatenate(out + [SA.kalimba(note('E6'), 0.3, 0.8)])
    t = np.arange(len(x)) / SR
    x += np.sin(2 * np.pi * (600 + 900 * t / t[-1]) * t) * 0.08 * np.exp(-t * 3)
    return x


def sfx_charge():
    """Charging point: plug clunk + rising charge tone + 'ding'."""
    t = t_(0.9)
    fr = 220 * np.exp(t * 1.8)
    tone = np.sin(2 * np.pi * np.cumsum(fr) / SR) * 0.25 * env_adsr(len(t), 0.05, 0.1, 0.8, 0.2)
    clunk = SA.woodblock(300, 0.1, 1.0)
    x = tone.copy()
    x[:len(clunk)] += clunk
    ding = SA.marimba(note('C7'), 0.4, 0.9)
    i = int(0.7 * SR)
    x = np.concatenate([x, np.zeros(int(0.3 * SR))])
    x[i:i + len(ding)] += ding
    return x


def sfx_bark():
    out = []
    for k, f0 in enumerate((420, 380)):
        n = int(0.16 * SR)
        t = np.arange(n) / SR
        f = f0 * (1 + 0.5 * np.exp(-t * 30)) * (1 - 0.3 * t / t[-1])
        src = saw_src(f) * 0.6 + rng.standard_normal(n) * 0.5
        X = np.fft.rfft(src)
        fr = np.fft.rfftfreq(n, 1 / SR)
        y = np.fft.irfft(X * fenv(fr, (700, 1300, 2800), (200, 300, 400)), n)
        y /= np.max(np.abs(y)) + 1e-9
        y *= np.exp(-t * 14) * np.minimum(1, t * 300)
        out += [y, np.zeros(int(0.08 * SR))]
    return np.tanh(np.concatenate(out) * 2) * 0.55


def sfx_hit():
    t = t_(0.35)
    thud = SA.kick(0.3, 1.0, 70)
    x = np.zeros(len(t))
    x[:len(thud)] += thud
    x += lowpass(rng.standard_normal(len(t)), 1800) * np.exp(-t * 16) * 0.5
    oof = speak([(0.16, 'u', 'h', 'v')], [(0, 190), (0.16, 140)])
    y = np.zeros(max(len(x), len(oof) + int(0.03 * SR)))
    y[:len(x)] += x
    y[int(0.03 * SR):int(0.03 * SR) + len(oof)] += oof * 0.5
    return np.tanh(y * 1.4) * 0.6


def sfx_powerdown():
    """'vvvoom': mains hum collapsing + relay clunk."""
    t = t_(1.3)
    f = 100 * np.exp(-t * 1.6) + 18
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = (np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 2) * 0.3 + np.sin(ph * 3) * 0.2)
    hum = lowpass(hum, 1200) * np.exp(-t * 1.5)
    whine = np.sin(2 * np.pi * np.cumsum(2400 * np.exp(-t * 2.2) + 80) / SR) * 0.15 * np.exp(-t * 2)
    clunk = np.zeros(len(t))
    c = SA.kick(0.25, 1.0, 55) + 0.4 * lowpass(rng.standard_normal(int(0.25 * SR)), 900) * np.exp(-t_(0.25) * 30)
    clunk[:len(c)] += c
    x = hum * 0.7 + whine + clunk * 0.8
    return np.tanh(x * 1.5) * 0.6


def sfx_eish():
    return speak([(0.20, 'e', 'i', 'v'), (0.17, 'i', 'i', 'n')], [(0, 240), (0.12, 225), (0.37, 190)]) * 0.75


def sfx_ayoba():
    v = speak([(0.13, 'a', 'a', 'v'), (0.07, 'a', 'i', 'v'), (0.14, 'i', 'o', 'v'), (0.03, 'o', 'o', 's'), (0.02, 'u', 'u', 'b'),
               (0.24, 'a', 'a', 'v')],
              [(0, 230), (0.2, 260), (0.34, 300), (0.39, 290), (0.63, 220)])
    cheer = SA.crowd(1.3, 1.0)
    out = np.zeros(len(cheer))
    out += cheer * 0.9
    out[:len(v)] += v * 0.75
    # little celebratory marimba
    for k, nn in enumerate(('C5', 'E5', 'G5', 'C6')):
        m = SA.marimba(note(nn), 0.25, 0.6)
        i = int((0.66 + k * 0.07) * SR)
        out[i:i + len(m)] += m[:len(out) - i]
    return out / (np.max(np.abs(out)) + 1e-9) * 0.8


def sfx_powerup():
    t = t_(0.6)
    out = np.zeros(len(t))
    for k, nn in enumerate(('A5', 'C6', 'E6', 'A6', 'C7')):
        m = SA.kalimba(note(nn), 0.3, 0.8)
        i = int(k * 0.06 * SR)
        out[i:i + len(m)] += m[:len(out) - i]
    out += np.sin(2 * np.pi * np.cumsum(400 * np.exp(t * 2.5)) / SR) * 0.12 * np.exp(-t * 3)
    return out


def sfx_generator():
    """Seamless ~1s generator rumble loop."""
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    f = 30  # whole cycles in 1s -> seamless
    x = np.sign(np.sin(2 * np.pi * f * t)) * 0.4 + np.sin(2 * np.pi * 2 * f * t) * 0.3 + np.sin(2 * np.pi * 4 * f * t) * 0.15
    chug = 0.6 + 0.4 * (np.sin(2 * np.pi * 10 * t) > 0)
    nz = rng.standard_normal(n)
    nz = lowpass(np.concatenate([nz, nz]), 600)[:n] * 0.4
    y = lowpass(x * chug, 500) + nz * chug
    return y / (np.max(np.abs(y)) + 1e-9) * 0.5


def sfx_notify():
    return np.concatenate([SA.marimba(note('G5'), 0.09, 0.9)[:int(0.08 * SR)], SA.marimba(note('D6'), 0.35, 0.9)]) * 0.9


def sfx_stage():
    """Stage escalation: two-tone alert."""
    out = []
    for k in range(3):
        for f in (880, 660):
            t = t_(0.11)
            out.append(np.sign(np.sin(2 * np.pi * f * t)) * 0.25 * env_adsr(len(t), 0.005, 0.02, 0.9, 0.02))
    return lowpass(np.concatenate(out), 3500)


def sfx_hadeda():
    out = []
    for k, f0 in enumerate((560, 520, 470)):
        n = int(0.2 * SR)
        t = np.arange(n) / SR
        f = f0 * (1 + 0.25 * np.exp(-t * 15)) * (1 - 0.2 * t / t[-1])
        src = saw_src(f) + rng.standard_normal(n) * 0.2
        X = np.fft.rfft(src)
        fr = np.fft.rfftfreq(n, 1 / SR)
        y = np.fft.irfft(X * fenv(fr, (900, 1500, 3000), (150, 250, 300)), n)
        y /= np.max(np.abs(y)) + 1e-9
        out += [y * env_adsr(n, 0.01, 0.05, 0.8, 0.06) * (1 - k * 0.15), np.zeros(int(0.05 * SR))]
    return np.tanh(np.concatenate(out) * 1.5) * 0.5


def sfx_gameover():
    """Phone dying: descending sad tones + shutdown blip."""
    out = []
    for nn in ('E5', 'C5', 'A4', 'E4'):
        out.append(SA.marimba(note(nn), 0.22, 0.9)[:int(0.18 * SR)])
    t = t_(0.5)
    fr = 600 * np.exp(-t * 6) + 60
    out.append(np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 5) * 0.4)
    return np.concatenate(out)


def sfx_fanfare():
    seq = [('C5', 0.12), ('E5', 0.12), ('G5', 0.12), ('C6', 0.25), ('G5', 0.12), ('C6', 0.5)]
    out = []
    for nn, d in seq:
        x = SA.brass(note(nn), d + 0.05, 0.9) + SA.marimba(note(nn), d + 0.05, 0.5)
        out.append(x[:int(d * SR)])
    x = np.concatenate(out)
    x = np.concatenate([x, np.zeros(int(0.4 * SR))])
    return reverb(x, 0.25, 1.2) * 1.4


def sfx_flicker():
    """Electric buzz/click when lights flicker back on."""
    t = t_(0.25)
    buzz = np.sign(np.sin(2 * np.pi * 100 * t)) * (rng.random(len(t)) > 0.5) * 0.25
    clicks = np.zeros(len(t))
    for c in (0.0, 0.07, 0.15):
        i = int(c * SR)
        clicks[i:i + 80] += rng.standard_normal(80) * 0.6
    return lowpass(buzz, 2500) * np.exp(-t * 6) + clicks


def sfx_zap():
    t = t_(0.3)
    x = highpass(rng.standard_normal(len(t)), 2000) * (rng.random(len(t)) > 0.7) * np.exp(-t * 10)
    return x * 0.7 + np.sign(np.sin(2 * np.pi * 120 * t)) * 0.2 * np.exp(-t * 12)


def main():
    mix, song = make_music()
    dark = dark_mix(mix)
    n1 = SA.write_ds(mix, os.path.join(DATA, 'mus_main.bin'), RATE)
    n2 = SA.write_ds(dark, os.path.join(DATA, 'mus_dark.bin'), RATE)
    SA.write_wav(mix, os.path.join(PREV, 'music_main.wav'))
    SA.write_wav(dark, os.path.join(PREV, 'music_blackout.wav'))
    print('music bytes', n1, n2, 'secs', len(mix) / SR)
    sfx = {
        'sfx_jump': sfx_jump(), 'sfx_djump': sfx_djump(), 'sfx_slide': sfx_slide(), 'sfx_coin': sfx_coin(),
        'sfx_battery': sfx_battery(), 'sfx_charge': sfx_charge(), 'sfx_bark': sfx_bark(), 'sfx_hit': sfx_hit(),
        'sfx_powerdown': sfx_powerdown(), 'sfx_eish': sfx_eish(), 'sfx_ayoba': sfx_ayoba(), 'sfx_powerup': sfx_powerup(),
        'sfx_gen': sfx_generator(), 'sfx_notify': sfx_notify(), 'sfx_stage': sfx_stage(), 'sfx_hadeda': sfx_hadeda(),
        'sfx_gameover': sfx_gameover(), 'sfx_fanfare': sfx_fanfare(), 'sfx_flicker': sfx_flicker(), 'sfx_zap': sfx_zap(),
    }
    tot = 0
    for name, x in sfx.items():
        x = np.asarray(x, dtype=float)
        x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
        tot += SA.write_ds(x, os.path.join(DATA, name + '.bin'), RATE)
        SA.write_wav(x, os.path.join(PREV, name + '.wav'))
    print('sfx bytes', tot)


if __name__ == '__main__':
    main()
