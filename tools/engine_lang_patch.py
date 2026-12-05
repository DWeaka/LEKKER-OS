"""One-off: switch the engine from English/Afrikaans (LK_T) to the 11-language system (LK_TR + SD text files)."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = os.path.join(ROOT, 'engine')

p = os.path.join(E, 'lekker.c')
s = open(p, encoding='utf-8').read()
# 1. glyph table + UTF-8 decoding (2 and 3 byte sequences)
a = s.index("static const u16 LK_EXTRA[]"); b = s.index("static int lk_glyph")
s = s[:a] + """static const u16 LK_EXTRA[] = {0xC1, 0xC4, 0xC8, 0xC9, 0xCA, 0xCB, 0xCE, 0xCF, 0xD3, 0xD4, 0xD6, 0xDA, 0xDB, 0xDC,
                               0xE1, 0xE4, 0xE8, 0xE9, 0xEA, 0xEB, 0xED, 0xEE, 0xEF, 0xF3, 0xF4, 0xF6, 0xFA, 0xFB, 0xFC,
                               0x160, 0x161, 0x1E12, 0x1E13, 0x1E3C, 0x1E3D, 0x1E44, 0x1E45, 0x1E4A, 0x1E4B, 0x1E70, 0x1E71};
""" + s[b:]
old = """    if ((c == 0xC2 || c == 0xC3) && (*s & 0xC0) == 0x80) c = ((c & 0x1F) << 6) | (*s++ & 0x3F);
    else if (c >= 0x80) { while ((*s & 0xC0) == 0x80) s++; c = '?'; }"""
assert old in s
s = s.replace(old, """    if (c >= 0xC0 && c < 0xE0 && (s[0] & 0xC0) == 0x80) { c = ((c & 0x1F) << 6) | (s[0] & 0x3F); s += 1; }
    else if (c >= 0xE0 && c < 0xF0 && (s[0] & 0xC0) == 0x80 && (s[1] & 0xC0) == 0x80) {
        c = ((c & 0x0F) << 12) | ((s[0] & 0x3F) << 6) | (s[1] & 0x3F); s += 2;
    } else if (c >= 0x80) { while ((*s & 0xC0) == 0x80) s++; c = '?'; }""")
s = s.replace("// UTF-8 aware: ASCII + the accented letters below", "// UTF-8 aware: ASCII + the extra letters below")
# 2. intro text through the translator (English at that point)
s = s.replace("""    lk_lang_load();
    const char *sub = LK_T("PROUDLY SOUTH AFRICAN", "TROTS SUID-AFRIKAANS");""", """    const char *sub = LK_TR("PROUDLY SOUTH AFRICAN");""")
s = s.replace('LK_T("presents", "bied aan")', 'LK_TR("presents")')
s = s.replace("static void lk_lang_load(void);\n\nvoid lk_studio_intro(void) {", "void lk_studio_intro(void) {")
# 3. new language system
a = s.index("// ---------------------------------------------------------------- language picker")
b = s.index("// ---------------------------------------------------------------- persistence")
s = s[:a] + open(os.path.join(ROOT, 'tools', 'engine_lang.c.txt'), encoding='utf-8').read() + s[b:]
if '#include <stdlib.h>' not in s:
    s = s.replace('#include <stdio.h>\n', '#include <stdio.h>\n#include <stdlib.h>\n', 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)

p = os.path.join(E, 'lekker.h')
s = open(p, encoding='utf-8').read()
a = s.index("// ---- language (English / Afrikaans) ----"); b = s.index("// ---- persistence:")
s = s[:a] + """// ---- languages: the 11 official languages of South Africa (alphabetical) ----
// Chosen on the picker shown right after lk_studio_intro(). English text is in the code; LK_TR("English")
// returns the chosen language's text, loaded from /_nds/lekker/lang/<code>/ (falls back to English).
enum { LK_AF, LK_EN, LK_NR, LK_XH, LK_ZU, LK_NSO, LK_ST, LK_TN, LK_SS, LK_VE, LK_TS, LK_NLANG };
extern int lk_lang;
const char *lk_tr(const char *en);
#define LK_TR(s) lk_tr(s)
void lk_language_select(void);       // picker (called by lk_studio_intro); sets lk_lang and loads its text
void lk_game_lang(void);             // optional in a game: translate its own tables (called after loading)

""" + s[b:]
open(p, 'w', encoding='utf-8', newline='\n').write(s)

p = os.path.join(E, 'lk_howto.c')
s = open(p, encoding='utf-8').read()
s = re.sub(r'LK_T\("((?:[^"\\]|\\.)*)", "(?:[^"\\]|\\.)*"\)', r'LK_TR("\1")', s)
open(p, 'w', encoding='utf-8', newline='\n').write(s)

p = os.path.join(E, 'game.mk')
s = open(p, encoding='utf-8').read()
if 'LK_GAME' not in s:
    s = s.replace("-DARM9\n", "-DARM9 -DLK_GAME=\\\"$(TARGET)\\\"\n", 1)
open(p, 'w', encoding='utf-8').write(s)
print('engine patched')
