"""Build the SD-card language files for the Lekker games.

Each game (and the engine) has lang/en.txt: one English string per line, written as in the C source.
lang/<code>.txt holds the translation of the line with the same number (blank or "=" = keep English).
Output: dist/sd/_nds/lekker/lang/<code>/<game>.txt with "English<TAB>translation" lines, as the engine reads them.

usage: python tools/lang_build.py            build everything, report missing / extra lines
       python tools/lang_build.py --from-af  (one-off) create lang/en.txt + lang/af.txt from the old lang_af.py dicts"""
import os, sys, runpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAMES = ['braaimaster', 'springbokkick', 'taxirush', 'krugersnap', 'loadshedding', 'lekkerkart']
CODES = ['af', 'nr', 'xh', 'zu', 'nso', 'st', 'tn', 'ss', 've', 'ts']
OUT = os.path.join(ROOT, 'dist', 'sd', '_nds', 'lekker', 'lang')
UNITS = [('engine', os.path.join(ROOT, 'engine', 'lang'))] + [(g, os.path.join(ROOT, 'games', g, 'lang')) for g in GAMES]


def c_to_runtime(s):
    """C literal content -> the file form the engine reads: real characters, but new lines stay as \\n"""
    out, i = [], 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            nxt = s[i + 1]
            out.append('\\n' if nxt == 'n' else nxt)
            i += 2
        else:
            out.append(s[i]); i += 1
    return ''.join(out)


def read_lines(p):
    return [l.rstrip('\r\n') for l in open(p, encoding='utf-8')]


if '--from-af' in sys.argv:
    for g in GAMES:
        T = runpy.run_path(os.path.join(ROOT, 'games', g, 'lang_af.py'))['T']
        d = os.path.join(ROOT, 'games', g, 'lang')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'en.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(T.keys()) + '\n')
        open(os.path.join(d, 'af.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(T.values()) + '\n')
        print(g, len(T))
    sys.exit()

for code in CODES:
    os.makedirs(os.path.join(OUT, code), exist_ok=True)
for unit, d in UNITS:
    en = read_lines(os.path.join(d, 'en.txt'))
    while en and not en[-1]:
        en.pop()
    for code in CODES:
        p = os.path.join(d, code + '.txt')
        if not os.path.exists(p):
            print('%-14s %-4s MISSING' % (unit, code))
            continue
        tr = read_lines(p)
        while tr and not tr[-1]:
            tr.pop()
        if len(tr) != len(en):
            print('%-14s %-4s LINE COUNT %d != %d  <- fix before using' % (unit, code, len(tr), len(en)))
            continue
        lines = []
        for k, v in zip(en, tr):
            if v.strip() and v.strip() != '=':
                lines.append(c_to_runtime(k) + '\t' + c_to_runtime(v))
        open(os.path.join(OUT, code, unit + '.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('%-14s %d strings' % (unit, len(en)))
print('->', OUT)
