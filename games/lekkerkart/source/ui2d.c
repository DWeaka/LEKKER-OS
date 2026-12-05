// Lekker Kart - 2D helpers for menus and HUD: 8-bit sprite sheets and text that always fits its box
#include "kart.h"
#include <string.h>

// ---------------------------------------------------------------- 8-bit sheets (.bin from art/sheet8.py)
void sheet_load(Sheet *s, const void *bin) {
    const u16 *h = (const u16 *)bin;
    s->n = h[0];
    s->cw = h[1];
    s->ch = h[2];
    s->ncol = h[3];
    s->ay = h[4];
    s->pal = h + 6;
    int off = 12 + s->ncol * 2;
    off = (off + 3) & ~3;
    s->fr = (const SprFrame *)((const u8 *)bin + off);
    s->px = (const u8 *)bin + off + s->n * sizeof(SprFrame);
}

// anchor = bottom-centre of the canvas at (sx, sy); scale 16.16 (1 << 16 = native size)
void spr_draw(u16 *fb, const Sheet *s, int frame, int sx, int sy, int scale, int flags) {
    if (frame < 0 || frame >= s->n || scale <= 0) return;
    const SprFrame *f = &s->fr[frame];
    if (!f->w || !f->h) return;
    int left = (sx << 16) - (s->cw * scale) / 2;
    int top = (sy << 16) - (s->ch - s->ay) * scale;
    int fxo = (flags & LK_FLIPX) ? (s->cw - f->x - f->w) : f->x;
    int dx0 = (left + fxo * scale) >> 16, dy0 = (top + f->y * scale) >> 16;
    int dw = (f->w * scale + 0x8000) >> 16, dh = (f->h * scale + 0x8000) >> 16;
    if (dw <= 0 || dh <= 0) return;
    const u8 *src = s->px + f->off;
    int stx = (f->w << 16) / dw, sty = (f->h << 16) / dh;
    int x0 = dx0 < 0 ? -dx0 : 0, x1 = dx0 + dw > LK_W ? LK_W - dx0 : dw;
    int y0 = dy0 < 0 ? -dy0 : 0, y1 = dy0 + dh > LK_H ? LK_H - dy0 : dh;
    for (int y = y0; y < y1; y++) {
        const u8 *row = src + ((y * sty) >> 16) * f->w;
        u16 *d = fb + (dy0 + y) * LK_W + dx0;
        int fx = x0 * stx;
        for (int x = x0; x < x1; x++, fx += stx) {
            int c = (flags & LK_FLIPX) ? row[f->w - 1 - (fx >> 16)] : row[fx >> 16];
            if (c) d[x] = s->pal[c] | 0x8000;
        }
    }
}

// ---------------------------------------------------------------- fitted text
static int utf8_prev(const char *s, int n) {   // length of s without its last UTF-8 character
    if (n <= 0) return 0;
    n--;
    while (n > 0 && ((u8)s[n] & 0xC0) == 0x80) n--;
    return n;
}

void txt(u16 *fb, const LkFont *f, int x, int y, int w, int align, const char *s, u16 col, u16 ol, int style) {
    if (!s || !*s) return;
    static const LkFont *const *order = NULL;
    const LkFont *fonts[4] = {LK_FONT_XL, LK_FONT_L, LK_FONT_M, LK_FONT_S};
    (void)order;
    int i = 0;
    while (i < 3 && fonts[i] != f) i++;
    const LkFont *g = f;
    int pad = style == 2 ? 2 : style == 1 ? 1 : 0;
    while (i < 3 && lk_text_w(g, s) + pad > w) g = fonts[++i];
    int yy = y + (lk_font_h(f) - lk_font_h(g)) / 2;
    char buf[160];
    strncpy(buf, s, sizeof buf - 1);
    buf[sizeof buf - 1] = 0;
    int n = strlen(buf);
    if (lk_text_w(g, buf) + pad > w) {      // still too long: cut and add ".."
        while (n > 0) {
            n = utf8_prev(buf, n);
            buf[n] = 0;
            char tmp[164];
            strcpy(tmp, buf);
            strcat(tmp, "..");
            if (lk_text_w(g, tmp) + pad <= w) { strcpy(buf, tmp); break; }
        }
    }
    int tw = lk_text_w(g, buf);
    int tx = align == 0 ? x : align == 1 ? x + (w - tw) / 2 : x + w - tw;
    if (style == 2) {
        for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
                if (dx || dy) lk_text(fb, g, tx + dx, yy + dy, buf, ol);
    } else if (style == 1) lk_text(fb, g, tx + 1, yy + 1, buf, ol);
    lk_text(fb, g, tx, yy, buf, col);
}
