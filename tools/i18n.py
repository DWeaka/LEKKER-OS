"""Make a game's text translatable into the 11 official languages of South Africa.

usage: python tools/i18n.py <game>

Reads games/<game>/lang/en.txt (one English string per line, written exactly as the C literal content)
and rewrites every matching string literal in games/<game>/source_en/ to LK_TR("...") in games/<game>/source/.
The untouched English sources live in source_en/ (created on the first run); every run starts from them.
- Function-local `static` initialisers that got LK_TR lose `static` (evaluated at run time).
- File-scope tables cannot call LK_TR in their initialiser: their strings stay plain and the table is listed
  as TABLE - the game translates those fields itself in lk_game_lang() (see engine/lekker.h).
Remaining English-looking literals that are not in en.txt are listed as LEFT so nothing is missed."""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
game = sys.argv[1]
G = os.path.join(ROOT, 'games', game)
src, orig = os.path.join(G, 'source'), os.path.join(G, 'source_en')
if not os.path.isdir(orig):
    shutil.copytree(src, orig)
KEYS = [l.rstrip('\n') for l in open(os.path.join(G, 'lang', 'en.txt'), encoding='utf-8') if l.strip()]
KEYSET = set(KEYS)
LKTR = re.compile(r'LK_TR\(("(?:[^"\\]|\\.)*")\)')
TABLE = re.compile(r'(?m)^((?:static )?(?:const )?[A-Za-z_][^=;\n(]*?\b)(\w+)((?:\[[^\]]*\])+\s*=\s*\{)')

used, left, tables, auto = set(), [], [], {}


def fn_name(f):
    return 'lk_lang_' + re.sub(r'\W', '_', f)


def unwrap_tables(res, name):
    out, pos = [], 0
    for m in TABLE.finditer(res):
        if m.start() < pos:
            continue
        depth, j = 0, m.end() - 1
        while True:
            if res[j] == '{': depth += 1
            elif res[j] == '}':
                depth -= 1
                if depth == 0: break
            elif res[j] == '"':
                j += 1
                while res[j] != '"':
                    j += 2 if res[j] == '\\' else 1
            j += 1
        end = res.index(';', j) + 1
        block = res[m.start():end]
        if 'LK_TR(' in block:
            block = LKTR.sub(lambda x: x.group(1), block)
            if re.search(r'char\s*\*\s*$', m.group(1)) and '*const' not in m.group(1).replace(' ', ''):
                auto.setdefault(name, []).append(m.group(2))   # plain string array: translated automatically
            else:
                tables.append('%s: %s' % (name, m.group(2)))
        out.append(res[pos:m.start()])
        out.append(block)
        pos = end
    out.append(res[pos:])
    return ''.join(out)


for name in sorted(os.listdir(orig)):
    if not name.endswith(('.c', '.h')):
        continue
    text = open(os.path.join(orig, name), encoding='utf-8').read()
    out, i, n, line = [], 0, len(text), 1
    while i < n:
        c = text[i]
        if text.startswith('//', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            out.append(text[i:j]); i = j; continue
        if text.startswith('/*', i):
            j = text.find('*/', i) + 2
            out.append(text[i:j]); line += text.count('\n', i, j); i = j; continue
        if c == "'":
            j = i + 1
            while text[j] != "'":
                j += 2 if text[j] == '\\' else 1
            out.append(text[i:j + 1]); i = j + 1; continue
        if c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            lit = text[i + 1:j]
            ls = text.rfind('\n', 0, i) + 1
            is_inc = text[ls:i].lstrip().startswith('#include')
            already = text[max(0, i - 6):i] == 'LK_TR('
            if not is_inc and lit in KEYSET and not already:
                used.add(lit)
                out.append('LK_TR("%s")' % lit)
            else:
                if not is_inc and not already and re.search('[A-Za-z]{3}', lit):
                    left.append('%s:%d: "%s"' % (name, line, lit))
                out.append(text[i:j + 1])
            i = j + 1; continue
        if c == '\n':
            line += 1
        out.append(c); i += 1
    res = ''.join(out)
    res = unwrap_tables(res, name)
    res = re.sub(r'(?m)^(\s+)static (const char \*(?:const )?\w+(?:\[[^\]]*\])*\s*=[^;]*LK_TR\()', r'\1\2', res)
    res = re.sub(r'\bstatic (const (?:struct \{[^}]*\}\s*)?[^;={]*=\s*\{[^;]*?LK_TR\()', r'\1', res)
    if name in auto:
        res += "\n// LEKKER i18n: translate this file's string tables once the language is loaded\nvoid %s(void) {\n" % fn_name(name)
        for t in auto[name]:
            res += '    for (unsigned i = 0; i < sizeof(%s) / sizeof(%s[0]); i++) %s[i] = lk_tr(%s[i]);\n' % (t, t, t, t)
        res += '}\n'
    open(os.path.join(src, name), 'w', encoding='utf-8', newline='\n').write(res)

# one lk_game_lang() per game: the automatic tables + the game's own lk_game_lang_extra() (struct tables)
calls = ''.join('    %s();\n' % fn_name(f) for f in sorted(auto))
decls = ''.join('void %s(void);\n' % fn_name(f) for f in sorted(auto))
open(os.path.join(src, 'lk_lang_tables.c'), 'w', encoding='utf-8', newline='\n').write(
    '// generated by tools/i18n.py\n#include "lekker.h"\n' + decls +
    'void lk_game_lang_extra(void) __attribute__((weak));\n\nvoid lk_game_lang(void) {\n' + calls +
    '    if (lk_game_lang_extra) lk_game_lang_extra();\n}\n')
for f, ts in sorted(auto.items()):
    print('AUTO  : %s: %s' % (f, ', '.join(ts)))

for k in KEYS:
    if k not in used:
        print('UNUSED:', k)
for l in left:
    print('LEFT  :', l)
for t in tables:
    print('TABLE :', t, '(translate in lk_game_lang)')
print('%s: %d strings translatable' % (game, len(used)))
