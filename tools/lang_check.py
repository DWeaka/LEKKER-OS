"""Check every translation: printf slots (%d %s ...) must match English in order (a translation may drop
trailing slots, e.g. a plural "s"), no letters the fonts lack, and C-quote escapes stay balanced."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lkassets import FONT_EXTRA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNITS = [os.path.join(ROOT, 'engine', 'lang')] + [os.path.join(ROOT, 'games', g, 'lang') for g in
                                                   ['braaimaster', 'springbokkick', 'taxirush', 'krugersnap', 'loadshedding']]
SPEC = re.compile(r'%[-+ 0#]*\d*(?:\.\d+)?[lh]*[diouxXscfgp%]')
OK = set(chr(c) for c in range(32, 127)) | set(FONT_EXTRA)
bad = 0
for d in UNITS:
    en = [l.rstrip('\r\n') for l in open(os.path.join(d, 'en.txt'), encoding='utf-8')]
    for f in sorted(os.listdir(d)):
        if f == 'en.txt' or not f.endswith('.txt'):
            continue
        tr = [l.rstrip('\r\n') for l in open(os.path.join(d, f), encoding='utf-8')]
        for i, (k, v) in enumerate(zip(en, tr), 1):
            if not v.strip() or v.strip() == '=':
                continue
            a, b = SPEC.findall(k), SPEC.findall(v)
            if b != a[:len(b)] or (len(b) < len(a) and a[len(b):] != ['%s'] * (len(a) - len(b)) and a[len(b):] != ['%d'] * 0):
                if b != a:
                    print('%s/%s:%d slots %s vs %s: %s' % (os.path.basename(os.path.dirname(d)), f, i, a, b, v[:60])); bad += 1
            miss = set(v) - OK
            if miss:
                print('%s/%s:%d missing glyphs %s: %s' % (os.path.basename(os.path.dirname(d)), f, i, ''.join(sorted(miss)), v[:60])); bad += 1
            if v.count('\\"') != k.count('\\"') or re.search(r'(?<!\\)"', v):
                print('%s/%s:%d quotes: %s' % (os.path.basename(os.path.dirname(d)), f, i, v[:60])); bad += 1
print('problems:', bad)
