// Lekker Engine implementation - see lekker.h
#include "lekker.h"
#include <fat.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

#include "font_s_bin.h"
#include "font_m_bin.h"
#include "font_l_bin.h"
#include "font_xl_bin.h"
#include "ui_select_bin.h"
#include "ui_back_bin.h"
#include "ui_move_bin.h"
#include "intro_top_bin.h"
#include "intro_bot_bin.h"
#include "protea_bin.h"
#include "jingle_bin.h"
#include "saflag_bin.h"
#include "wink0_bin.h"
#include "wink1_bin.h"
#include "wink2_bin.h"
#include "wink3_bin.h"
#include "wink4_bin.h"
#include "ting_bin.h"

#define FB_PIXELS (LK_W * LK_H)
#define FB_BYTES (FB_PIXELS * 2)

static u16 fbTopMem[FB_PIXELS] __attribute__((aligned(32)));
static u16 fbBotMem[FB_PIXELS] __attribute__((aligned(32)));
u16 *lk_top = fbTopMem;
u16 *lk_bot = fbBotMem;
u32 lk_frame = 0;

static int bgMain, bgSub;
static int topBackBase = 8;     // map base (16KB units) we draw into next
static bool topReady = false;

// ---------------------------------------------------------------- images
LkImage lk_img(const void *bin) {
    const u16 *p = (const u16 *)bin;
    LkImage im = { p[0], p[1], p + 2 };
    return im;
}

u16 lk_blend(u16 a, u16 b, int t) {
    if (t >= 32) return a | 0x8000;
    if (t <= 0) return b | 0x8000;
    int it = 32 - t;
    int r = ((a & 31) * t + (b & 31) * it) >> 5;
    int g = (((a >> 5) & 31) * t + ((b >> 5) & 31) * it) >> 5;
    int bl = (((a >> 10) & 31) * t + ((b >> 10) & 31) * it) >> 5;
    return (u16)(r | (g << 5) | (bl << 10) | 0x8000);
}

void lk_clear(u16 *fb, u16 color) {
    u32 v = color | ((u32)color << 16);
    u32 *d = (u32 *)fb;
    for (int i = 0; i < FB_PIXELS / 2; i++) d[i] = v;
}

void lk_copy(u16 *fb, const LkImage *full) {
    if (full->w == LK_W && full->h >= LK_H) {
        memcpy(fb, full->px, FB_BYTES);
    } else {
        lk_clear(fb, LK_BLACK);
        lk_blit(fb, full, 0, 0);
    }
}

void lk_bg_hscroll(u16 *fb, const LkImage *bg, int scroll, int y0, int h) {
    int w = bg->w;
    scroll %= w;
    if (scroll < 0) scroll += w;
    for (int y = 0; y < h; y++) {
        int dy = y0 + y;
        if (dy < 0 || dy >= LK_H || y >= bg->h) continue;
        const u16 *src = bg->px + y * w;
        u16 *dst = fb + dy * LK_W;
        int x = 0, sx = scroll;
        while (x < LK_W) {
            int run = w - sx;
            if (run > LK_W - x) run = LK_W - x;
            memcpy(dst + x, src + sx, run * 2);
            x += run;
            sx = 0;
        }
    }
}

void lk_blit_ex(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int flags) {
    int x0 = 0, y0 = 0, x1 = sw, y1 = sh;
    if (dx < 0) x0 = -dx;
    if (dy < 0) y0 = -dy;
    if (dx + sw > LK_W) x1 = LK_W - dx;
    if (dy + sh > LK_H) y1 = LK_H - dy;
    if (x0 >= x1 || y0 >= y1) return;
    for (int y = y0; y < y1; y++) {
        int syy = (flags & LK_FLIPY) ? (sy + sh - 1 - y) : (sy + y);
        const u16 *src = img->px + syy * img->w + sx;
        u16 *dst = fb + (dy + y) * LK_W + dx;
        if (flags & LK_FLIPX) {
            for (int x = x0; x < x1; x++) { u16 p = src[sw - 1 - x]; if (p & 0x8000) dst[x] = p; }
        } else {
            for (int x = x0; x < x1; x++) { u16 p = src[x]; if (p & 0x8000) dst[x] = p; }
        }
    }
}

void lk_blit(u16 *fb, const LkImage *img, int x, int y) {
    lk_blit_ex(fb, img, 0, 0, img->w, img->h, x, y, 0);
}

void lk_blit_scaled(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh, int flags) {
    if (dw <= 0 || dh <= 0) return;
    int stepx = (sw << 16) / dw, stepy = (sh << 16) / dh;
    int x0 = 0, y0 = 0, x1 = dw, y1 = dh;
    if (dx < 0) x0 = -dx;
    if (dy < 0) y0 = -dy;
    if (dx + dw > LK_W) x1 = LK_W - dx;
    if (dy + dh > LK_H) y1 = LK_H - dy;
    for (int y = y0; y < y1; y++) {
        int syy = (y * stepy) >> 16;
        if (flags & LK_FLIPY) syy = sh - 1 - syy;
        const u16 *src = img->px + (sy + syy) * img->w + sx;
        u16 *dst = fb + (dy + y) * LK_W + dx;
        int fx = x0 * stepx;
        for (int x = x0; x < x1; x++, fx += stepx) {
            int s = fx >> 16;
            if (flags & LK_FLIPX) s = sw - 1 - s;
            u16 p = src[s];
            if (p & 0x8000) dst[x] = p;
        }
    }
}

void lk_blit_alpha(u16 *fb, const LkImage *img, int dx, int dy, int alpha) {
    if (alpha >= 32) { lk_blit(fb, img, dx, dy); return; }
    if (alpha <= 0) return;
    for (int y = 0; y < img->h; y++) {
        int yy = dy + y;
        if (yy < 0 || yy >= LK_H) continue;
        const u16 *src = img->px + y * img->w;
        u16 *dst = fb + yy * LK_W;
        for (int x = 0; x < img->w; x++) {
            int xx = dx + x;
            if (xx < 0 || xx >= LK_W) continue;
            u16 p = src[x];
            if (p & 0x8000) dst[xx] = lk_blend(p, dst[xx], alpha);
        }
    }
}

void lk_blit_tint(u16 *fb, const LkImage *img, int dx, int dy, u16 color, int amt) {
    for (int y = 0; y < img->h; y++) {
        int yy = dy + y;
        if (yy < 0 || yy >= LK_H) continue;
        const u16 *src = img->px + y * img->w;
        u16 *dst = fb + yy * LK_W;
        for (int x = 0; x < img->w; x++) {
            int xx = dx + x;
            if (xx < 0 || xx >= LK_W) continue;
            u16 p = src[x];
            if (p & 0x8000) dst[xx] = lk_blend(color, p, amt);
        }
    }
}

void lk_fill(u16 *fb, int x, int y, int w, int h, u16 color) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > LK_W) w = LK_W - x;
    if (y + h > LK_H) h = LK_H - y;
    if (w <= 0 || h <= 0) return;
    color |= 0x8000;
    for (int j = 0; j < h; j++) {
        u16 *d = fb + (y + j) * LK_W + x;
        for (int i = 0; i < w; i++) d[i] = color;
    }
}

void lk_fill_alpha(u16 *fb, int x, int y, int w, int h, u16 color, int alpha) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > LK_W) w = LK_W - x;
    if (y + h > LK_H) h = LK_H - y;
    if (w <= 0 || h <= 0) return;
    for (int j = 0; j < h; j++) {
        u16 *d = fb + (y + j) * LK_W + x;
        for (int i = 0; i < w; i++) d[i] = lk_blend(color, d[i], alpha);
    }
}

void lk_round_rect(u16 *fb, int x, int y, int w, int h, int r, u16 color, int alpha) {
    if (r * 2 > h) r = h / 2;
    if (r * 2 > w) r = w / 2;
    for (int j = 0; j < h; j++) {
        int inset = 0;
        int dyr = -1;
        if (j < r) dyr = r - j;
        else if (j >= h - r) dyr = j - (h - r - 1);
        if (dyr > 0) {
            // inset = r - sqrt(r^2 - dyr^2)
            int rr = r * r - dyr * dyr, s = 0;
            while ((s + 1) * (s + 1) <= rr) s++;
            inset = r - s;
        }
        if (alpha >= 32) lk_fill(fb, x + inset, y + j, w - 2 * inset, 1, color);
        else lk_fill_alpha(fb, x + inset, y + j, w - 2 * inset, 1, color, alpha);
    }
}

void lk_circle(u16 *fb, int cx, int cy, int r, u16 color, int alpha) {
    for (int dy = -r; dy <= r; dy++) {
        int rr = r * r - dy * dy, s = 0;
        while ((s + 1) * (s + 1) <= rr) s++;
        if (alpha >= 32) lk_fill(fb, cx - s, cy + dy, 2 * s + 1, 1, color);
        else lk_fill_alpha(fb, cx - s, cy + dy, 2 * s + 1, 1, color, alpha);
    }
}

void lk_line(u16 *fb, int x0, int y0, int x1, int y1, u16 color) {
    int dx = LK_ABS(x1 - x0), sx = x0 < x1 ? 1 : -1;
    int dy = -LK_ABS(y1 - y0), sy = y0 < y1 ? 1 : -1;
    int err = dx + dy;
    color |= 0x8000;
    for (;;) {
        if (x0 >= 0 && x0 < LK_W && y0 >= 0 && y0 < LK_H) fb[y0 * LK_W + x0] = color;
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

void lk_darken(u16 *fb, int amt) {
    lk_fill_alpha(fb, 0, 0, LK_W, LK_H, LK_BLACK, amt);
}

// ---------------------------------------------------------------- text
struct LkFont { int height, ascent, count, packed; const u8 *recs; const u8 *data; };
static struct LkFont fontS, fontM, fontL, fontXL;
const LkFont *LK_FONT_S = &fontS;
const LkFont *LK_FONT_M = &fontM;
const LkFont *LK_FONT_L = &fontL;
const LkFont *LK_FONT_XL = &fontXL;

static void font_load(struct LkFont *f, const u8 *bin) {
    f->height = bin[4];
    f->ascent = bin[5];
    f->packed = bin[3] == '2';   // LKF2: 4-bit coverage, 2 pixels per byte
    f->count = bin[6] | (bin[7] << 8);
    if (!f->count) f->count = 95;
    f->recs = bin + 8;
    f->data = bin + 8 + f->count * 8;
}

// UTF-8 aware: ASCII + the extra letters below (same order as FONT_EXTRA in tools/lkassets.py)
static const u16 LK_EXTRA[] = {0xC1, 0xC4, 0xC8, 0xC9, 0xCA, 0xCB, 0xCE, 0xCF, 0xD3, 0xD4, 0xD6, 0xDA, 0xDB, 0xDC,
                               0xE1, 0xE4, 0xE8, 0xE9, 0xEA, 0xEB, 0xED, 0xEE, 0xEF, 0xF3, 0xF4, 0xF6, 0xFA, 0xFB, 0xFC,
                               0x160, 0x161, 0x1E12, 0x1E13, 0x1E3C, 0x1E3D, 0x1E44, 0x1E45, 0x1E4A, 0x1E4B, 0x1E70, 0x1E71};
static int lk_glyph(const struct LkFont *f, const char **ps) {
    const unsigned char *s = (const unsigned char *)*ps;
    int c = *s++;
    if (c >= 0xC0 && c < 0xE0 && (s[0] & 0xC0) == 0x80) { c = ((c & 0x1F) << 6) | (s[0] & 0x3F); s += 1; }
    else if (c >= 0xE0 && c < 0xF0 && (s[0] & 0xC0) == 0x80 && (s[1] & 0xC0) == 0x80) {
        c = ((c & 0x0F) << 12) | ((s[0] & 0x3F) << 6) | (s[1] & 0x3F); s += 2;
    } else if (c >= 0x80) { while ((*s & 0xC0) == 0x80) s++; c = '?'; }
    *ps = (const char *)s;
    if (c >= 32 && c <= 126) return c - 32;
    for (int i = 0; i < (int)sizeof(LK_EXTRA) / 2 && 95 + i < f->count; i++)
        if (LK_EXTRA[i] == c) return 95 + i;
    return '?' - 32;
}

int lk_font_h(const LkFont *f) { return f->height; }

int lk_text_w(const LkFont *f, const char *s) {
    int w = 0;
    while (*s) w += f->recs[lk_glyph(f, &s) * 8];
    return w;
}

int lk_text(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 color) {
    int x0 = x;
    while (*s) {
        const u8 *r = f->recs + lk_glyph(f, &s) * 8;
        int adv = r[0], w = r[1], h = r[2];
        int xo = (s8)r[3], yo = (s8)r[4];
        int off = r[6] | (r[7] << 8) | (r[5] << 16);
        const u8 *g = f->data + off;
        for (int j = 0; j < h; j++) {
            int py = y + yo + j;
            if (py < 0 || py >= LK_H) continue;
            u16 *row = fb + py * LK_W;
            for (int i = 0; i < w; i++) {
                int k = j * w + i;
                int cov = f->packed ? (g[k >> 1] >> ((k & 1) << 2)) & 15 : g[k];
                if (!cov) continue;
                int px = x + xo + i;
                if (px < 0 || px >= LK_W) continue;
                row[px] = cov >= 4 ? (color | 0x8000) : lk_blend(color, row[px], cov * 8);
            }
        }
        x += adv;
    }
    return x - x0;
}

// longer translations: step down XL > L > M > S until centred text fits on the screen (or in maxw)
static const LkFont *lk_fit(const LkFont *f, const char *s, int maxw, int *y) {
    const LkFont *order[4] = {LK_FONT_XL, LK_FONT_L, LK_FONT_M, LK_FONT_S};
    int i = 0;
    while (i < 3 && order[i] != f) i++;
    const LkFont *g = f;
    while (i < 3 && lk_text_w(g, s) > maxw) g = order[++i];
    if (y && g != f) *y += (lk_font_h(f) - lk_font_h(g)) / 2;
    return g;
}

static int lk_room(int cx) { int r = cx < LK_W - cx ? cx : LK_W - cx; return r * 2 - 2; }

// still too wide at the smallest font: scroll it across the screen like a ticker (two copies, seamless)
static int lk_marquee(const LkFont *f, const char *s, int cx, int *x2) {
    int w = lk_text_w(f, s);
    if (w <= lk_room(cx)) { *x2 = -10000; return cx - w / 2; }
    int period = w + 48;
    int off = (int)((lk_frame / 2) % (u32)period);
    *x2 = 4 - off + period;
    return 4 - off;
}

void lk_text_c(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color) {
    f = lk_fit(f, s, lk_room(cx), &y);
    int x2, x = lk_marquee(f, s, cx, &x2);
    lk_text(fb, f, x, y, s, color);
    if (x2 > -10000) lk_text(fb, f, x2, y, s, color);
}

void lk_text_sh(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 color, u16 shadow) {
    lk_text(fb, f, x + 1, y + 1, s, shadow);
    lk_text(fb, f, x, y, s, color);
}

void lk_text_csh(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color, u16 shadow) {
    f = lk_fit(f, s, lk_room(cx), &y);
    int x2, x = lk_marquee(f, s, cx, &x2);
    lk_text_sh(fb, f, x, y, s, color, shadow);
    if (x2 > -10000) lk_text_sh(fb, f, x2, y, s, color, shadow);
}

void lk_text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color, u16 outline) {
    f = lk_fit(f, s, lk_room(cx) - 2, &y);
    int x2, x = lk_marquee(f, s, cx, &x2);
    for (int k = 0; k < 2; k++, x = x2) {
        if (x <= -10000) break;
        for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
                if (dx || dy) lk_text(fb, f, x + dx, y + dy, s, outline);
        lk_text(fb, f, x, y, s, color);
    }
}

int lk_text_wrap(u16 *fb, const LkFont *f, int x, int y, int w, const char *s, u16 color, int lineh) {
    char line[128];
    int ly = y;
    const char *p = s;
    while (*p) {
        int n = 0, lastSpace = -1;
        char buf[128];
        while (p[n] && p[n] != '\n' && n < 120) {
            buf[n] = p[n];
            buf[n + 1] = 0;
            if (p[n] == ' ') lastSpace = n;
            if (lk_text_w(f, buf) > w && lastSpace > 0) { n = lastSpace; break; }
            n++;
        }
        memcpy(line, p, n);
        line[n] = 0;
        if (fb) lk_text(fb, f, x, ly, line, color);
        ly += lineh;
        p += n;
        while (*p == ' ') p++;
        if (*p == '\n') p++;
    }
    return ly - y;
}

// ---------------------------------------------------------------- input
u32 lk_down, lk_held, lk_up;
int lk_tx, lk_ty;
bool lk_touching, lk_tapped, lk_released;

void lk_input(void) {
    scanKeys();
    lk_down = keysDown();
    lk_held = keysHeld();
    lk_up = keysUp();
    bool was = lk_touching;
    lk_touching = (lk_held & KEY_TOUCH) != 0;
    if (lk_touching) {
        touchPosition t;
        touchRead(&t);
        lk_tx = t.px;
        lk_ty = t.py;
    }
    lk_tapped = lk_touching && !was;
    lk_released = !lk_touching && was;
}

bool lk_tap_in(int x, int y, int w, int h) {
    return lk_tapped && lk_tx >= x && lk_tx < x + w && lk_ty >= y && lk_ty < y + h;
}

bool lk_touch_in(int x, int y, int w, int h) {
    return lk_touching && lk_tx >= x && lk_tx < x + w && lk_ty >= y && lk_ty < y + h;
}

// ---------------------------------------------------------------- UI
void lk_button(u16 *fb, int x, int y, int w, int h, const char *label, bool selected) {
    if (selected) {
        lk_round_rect(fb, x - 2, y - 2, w + 4, h + 4, h / 2 + 2, LK_GOLD, 32);
        lk_round_rect(fb, x, y, w, h, h / 2, LK_GREEN, 32);
        lk_round_rect(fb, x + 2, y + 2, w - 4, h / 2 - 2, h / 4, LK_WHITE, 5);
        const LkFont *bf = lk_fit(LK_FONT_M, label, w - 10, NULL);
        lk_text_sh(fb, bf, x + w / 2 - lk_text_w(bf, label) / 2, y + (h - lk_font_h(bf)) / 2 + 1, label, LK_GOLD_L, LK_GREEN_D);
    } else {
        lk_round_rect(fb, x, y, w, h, h / 2, LK_BLACK, 18);
        lk_round_rect(fb, x, y, w, 1, 0, LK_GOLD, 10);
        const LkFont *bf = lk_fit(LK_FONT_M, label, w - 10, NULL);
        lk_text_sh(fb, bf, x + w / 2 - lk_text_w(bf, label) / 2, y + (h - lk_font_h(bf)) / 2 + 1, label, LK_WHITE, LK_BLACK);
    }
}

int lk_menu_update(LkMenu *m) {
    if (lk_down & KEY_UP) { m->sel = (m->sel + m->n - 1) % m->n; lk_ui_move(); }
    if (lk_down & KEY_DOWN) { m->sel = (m->sel + 1) % m->n; lk_ui_move(); }
    if (lk_down & (KEY_A | KEY_START)) { lk_ui_select(); return m->sel; }
    for (int i = 0; i < m->n; i++) {
        int by = m->y + i * (m->h + m->gap);
        if (lk_tap_in(m->x, by, m->w, m->h)) { m->sel = i; lk_ui_select(); return i; }
    }
    return -1;
}

void lk_menu_draw(u16 *fb, LkMenu *m) {
    for (int i = 0; i < m->n; i++)
        lk_button(fb, m->x, m->y + i * (m->h + m->gap), m->w, m->h, m->items[i], i == m->sel);
}

// ---------------------------------------------------------------- sound
static int musicCh = -1;

void lk_music(const void *data, u32 bytes, u16 rate, u8 vol) {
    lk_music_stop();
    musicCh = soundPlaySample(data, SoundFormat_8Bit, bytes & ~3u, rate, vol, 64, true, 0);
}

void lk_music_stop(void) {
    if (musicCh >= 0) soundKill(musicCh);
    musicCh = -1;
}

void lk_music_volume(u8 vol) {
    if (musicCh >= 0) soundSetVolume(musicCh, vol);
}

int lk_sfx_ex(const void *data, u32 bytes, u16 rate, u8 vol, u8 pan) {
    return soundPlaySample(data, SoundFormat_8Bit, bytes & ~3u, rate, vol, pan, false, 0);
}

int lk_sfx(const void *data, u32 bytes, u16 rate) { return lk_sfx_ex(data, bytes, rate, 127, 64); }
void lk_sfx_stop(int ch) { if (ch >= 0) soundKill(ch); }
void lk_ui_select(void) { lk_sfx(ui_select_bin, ui_select_bin_size, 16384); }
void lk_ui_back(void) { lk_sfx(ui_back_bin, ui_back_bin_size, 16384); }
void lk_ui_move(void) { lk_sfx_ex(ui_move_bin, ui_move_bin_size, 16384, 90, 64); }

// ---------------------------------------------------------------- video
void lk_init(void) {
    powerOn(POWER_ALL_2D);
    videoSetMode(MODE_5_2D | DISPLAY_BG3_ACTIVE);
    videoSetModeSub(MODE_5_2D | DISPLAY_BG3_ACTIVE);
    vramSetBankA(VRAM_A_MAIN_BG_0x06000000);
    vramSetBankB(VRAM_B_MAIN_BG_0x06020000);
    vramSetBankC(VRAM_C_SUB_BG_0x06200000);
    bgMain = bgInit(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    bgSub = bgInitSub(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    lcdMainOnTop();
    setBrightness(3, -16);
    memset((void *)BG_BMP_RAM(0), 0, 256 * 1024);
    memset((void *)BG_BMP_RAM_SUB(0), 0, FB_BYTES);
    soundEnable();
    font_load(&fontS, font_s_bin);
    font_load(&fontM, font_m_bin);
    font_load(&fontL, font_l_bin);
    font_load(&fontXL, font_xl_bin);
    lk_clear(lk_top, LK_BLACK);
    lk_clear(lk_bot, LK_BLACK);
    lk_rand();
}

void lk_present(void) {
    DC_FlushRange(lk_top, FB_BYTES);
    DC_FlushRange(lk_bot, FB_BYTES);
    swiWaitForVBlank();
    if (topReady) {
        bgSetMapBase(bgMain, topBackBase);
        bgUpdate();
        topBackBase = (topBackBase == 0) ? 8 : 0;
    }
    dmaCopyWords(3, lk_bot, (void *)BG_BMP_RAM_SUB(0), FB_BYTES);
    dmaCopyWords(3, lk_top, (void *)BG_BMP_RAM(topBackBase), FB_BYTES);
    topReady = true;
    lk_frame++;
}

void lk_brightness(int level) { setBrightness(3, level); }

void lk_fade_in(int frames) {
    for (int i = 0; i <= frames; i++) {
        lk_brightness(-16 + (16 * i) / frames);
        lk_present();
    }
}

void lk_fade_out(int frames) {
    for (int i = 0; i <= frames; i++) {
        lk_brightness(-(16 * i) / frames);
        lk_present();
    }
}

// ---------------------------------------------------------------- intro
static int ease_out(int t, int n) { // 0..256
    if (t >= n) return 256;
    int u = 256 - (t * 256) / n;
    return 256 - (u * u >> 8) * u / 256;
}

void lk_studio_intro(void) {
    LkImage top = lk_img(intro_top_bin), bot = lk_img(intro_bot_bin), flag = lk_img(saflag_bin);
    LkImage wink[5] = {lk_img(wink0_bin), lk_img(wink1_bin), lk_img(wink2_bin), lk_img(wink3_bin), lk_img(wink4_bin)};
    int jingle = lk_sfx(jingle_bin, jingle_bin_size, 16384);
    const char *title = "LEKKER STUDIOS";
    const char *sub = LK_TR("PROUDLY SOUTH AFRICAN");
    int total = 210, outStart = total - 18;
    u16 bgc = LK_RGB(6, 40, 26);
    for (int f = 0; f < total; f++) {
        lk_input();
        if (f > 25 && f < outStart && (lk_down || lk_tapped)) { f = outStart; }
        // top screen
        lk_copy(lk_top, &top);
        // springbok mascot: grows in, then lifts the shades and winks ("TING!")
        int pose = 4;
        if (f >= 70 && f < 78) pose = 0;
        else if (f >= 78 && f < 86) pose = 1;
        else if (f >= 86 && f < 110) pose = 2;
        else if (f >= 110 && f < 118) pose = 3;
        else if (f >= 118 && f < 126) pose = 1;
        else if (f >= 126 && f < 134) pose = 0;
        if (f == 86) lk_sfx(ting_bin, ting_bin_size, 16384);
        const LkImage *m = &wink[pose];
        int s = ease_out(f, 45);
        int pw = (m->w * (90 + (166 * s >> 8))) / 256, ph = (m->h * (90 + (166 * s >> 8))) / 256;
        lk_blit_scaled(lk_top, m, 0, 0, m->w, m->h, 128 - pw / 2, 68 - ph / 2, pw, ph, 0);
        int n = (f - 35) / 3;
        if (n > 0) {
            char buf[32];
            int len = (int)strlen(title);
            if (n > len) n = len;
            int tw = lk_text_w(LK_FONT_L, title);
            memcpy(buf, title, n);
            buf[n] = 0;
            lk_text_sh(lk_top, LK_FONT_L, 128 - tw / 2, 130, buf, LK_GOLD_L, LK_RGB(0, 30, 18));
        }
        int u = ease_out(f - 75, 30);
        if (f > 75) {
            int half = (100 * u) >> 8;
            lk_fill(lk_top, 128 - half, 160, half * 2, 2, LK_GOLD);
        }
        // bottom screen
        lk_copy(lk_bot, &bot);
        int a = lk_clamp((f - 60) * 2, 0, 32);
        lk_text_c(lk_bot, LK_FONT_M, 128, 72, sub, lk_blend(LK_WHITE, bgc, a));
        int sw = ease_out(f - 50, 50);
        {   // South African flag (normal 3:2), growing in from the centre
            int w = (sw * flag.w) >> 8, h = (sw * flag.h) >> 8;
            if (w > 2 && h > 2) {
                int fx = 128 - w / 2, fy = 120 - h / 2;
                lk_fill(lk_bot, fx - 1, fy - 1, w + 2, h + 2, LK_BLACK);
                lk_blit_scaled(lk_bot, &flag, 0, 0, flag.w, flag.h, fx, fy, w, h, 0);
            }
        }
        lk_text_c(lk_bot, LK_FONT_S, 128, 152, LK_TR("presents"), lk_blend(LK_GOLD_L, bgc, lk_clamp((f - 110) * 2, 0, 32)));
        // fades
        if (f < 16) lk_brightness(-16 + f);
        else if (f >= outStart) lk_brightness(-((f - outStart + 1) * 16) / (total - outStart));
        else lk_brightness(0);
        lk_present();
    }
    lk_sfx_stop(jingle);
    lk_brightness(-16);
    lk_language_select();
}

// ---------------------------------------------------------------- languages
// The 11 official languages of South Africa, alphabetical. English is built in; the others are loaded
// from /_nds/lekker/lang/<code>/engine.txt and <game>.txt ("English<TAB>translation" per line, \n = new line).
int lk_lang = LK_EN;
static bool lk_fat(void);
static const char *const LK_LANG_CODE[LK_NLANG] = {"af", "en", "nr", "xh", "zu", "nso", "st", "tn", "ss", "ve", "ts"};
static const char *const LK_LANG_NAME[LK_NLANG] = {"Afrikaans", "English", "isiNdebele", "isiXhosa", "isiZulu", "Sepedi",
                                                  "Sesotho", "Setswana", "siSwati", "Tshivenḓa", "Xitsonga"};
static const char *const LK_LANG_TITLE[LK_NLANG] = {"Kies jou taal", "Choose your language", "Khetha ilimi lakho",
    "Khetha ulwimi lwakho", "Khetha ulimi lwakho", "Kgetha polelo ya gago", "Kgetha puo ya hao", "Tlhopha puo ya gago",
    "Khetsa lulwimi lwakho", "Nanga luambo lwaṋu", "Hlawula ririmi ra wena"};
static const char *const LK_LANG_HINT[LK_NLANG] = {"Druk A of tik om te kies", "Press A or tap to choose",
    "Cindezela u-A namkha uthinte", "Cofa u-A okanye uchukumise", "Cindezela u-A noma uthinte", "Tobetša A goba o kgome",
    "Tobetsa A kapa o ame", "Tobetsa A kgotsa o ame", "Cindzetela A nobe uthintse", "Kwamani A kana ni kwame",
    "Tshikilela A kumbe u khumba"};

typedef struct { u32 h; const char *s; } LkTr;
static LkTr *trTab;
static int trCap;
static const char *trCacheK[512], *trCacheV[512];

static u32 lk_hash(const char *s) {
    u32 h = 2166136261u;
    while (*s) { h ^= (u8)*s++; h *= 16777619u; }
    return h ? h : 1;
}

const char *lk_tr(const char *en) {
    if (!trTab || !en) return en;
    u32 i = ((u32)en >> 2) & 511;
    if (trCacheK[i] == en) return trCacheV[i];
    u32 h = lk_hash(en);
    const char *r = en;
    for (u32 k = h & (trCap - 1); trTab[k].h; k = (k + 1) & (trCap - 1))
        if (trTab[k].h == h) { r = trTab[k].s; break; }
    trCacheK[i] = en;
    trCacheV[i] = r;
    return r;
}

// unescape "\n" in place, return the length
static int lk_unescape(char *s) {
    char *d = s, *p = s;
    while (*p) {
        if (p[0] == '\\' && p[1] == 'n') { *d++ = '\n'; p += 2; }
        else *d++ = *p++;
    }
    *d = 0;
    return d - s;
}

// pass 0: count lines and bytes; pass 1: fill the table (only the translations are kept in memory)
static void lk_lang_file(const char *path, int pass, int *n, int *bytes, char **pool) {
    FILE *f = fopen(path, "rb");
    if (!f) return;
    static char line[640];
    while (fgets(line, sizeof line, f)) {
        int L = strlen(line);
        while (L && (line[L - 1] == '\n' || line[L - 1] == '\r')) line[--L] = 0;
        char *tab = strchr(line, '\t');
        if (!tab || tab == line || !tab[1]) continue;
        *tab = 0;
        char *val = tab + 1;
        lk_unescape(line);
        int vl = lk_unescape(val);
        if (pass == 0) { (*n)++; *bytes += vl + 1; continue; }
        u32 h = lk_hash(line);
        u32 k = h & (trCap - 1);
        while (trTab[k].h && trTab[k].h != h) k = (k + 1) & (trCap - 1);
        memcpy(*pool, val, vl + 1);
        trTab[k].h = h;
        trTab[k].s = *pool;
        *pool += vl + 1;
    }
    fclose(f);
}

#ifndef LK_GAME
#define LK_GAME "game"
#endif
void lk_game_lang(void) __attribute__((weak));

static void lk_lang_apply(void) {
    memset(trCacheK, 0, sizeof trCacheK);
    if (lk_lang == LK_EN || !lk_fat()) return;
    char p1[64], p2[64];
    snprintf(p1, sizeof p1, "/_nds/lekker/lang/%s/engine.txt", LK_LANG_CODE[lk_lang]);
    snprintf(p2, sizeof p2, "/_nds/lekker/lang/%s/%s.txt", LK_LANG_CODE[lk_lang], LK_GAME);
    int n = 0, bytes = 0;
    lk_lang_file(p1, 0, &n, &bytes, NULL);
    lk_lang_file(p2, 0, &n, &bytes, NULL);
    if (!n) return;
    trCap = 64;
    while (trCap < n * 2) trCap <<= 1;
    trTab = (LkTr *)calloc(trCap, sizeof(LkTr));
    char *pool = (char *)malloc(bytes);
    if (!trTab || !pool) { free(trTab); free(pool); trTab = NULL; return; }
    lk_lang_file(p1, 1, &n, &bytes, &pool);
    lk_lang_file(p2, 1, &n, &bytes, &pool);
    if (lk_game_lang) lk_game_lang();
}

void lk_language_select(void) {
    LkImage top = lk_img(intro_top_bin), bot = lk_img(intro_bot_bin), mascot = lk_img(wink4_bin);
    int sel = LK_EN, chosen = -1, out = 0;
    const int bw = 120, bh = 26, rows = 6;
    for (int f = 0; ; f++) {
        lk_input();
        if (chosen < 0) {
            int col = sel / rows, row = sel % rows, old = sel;
            if (lk_down & KEY_UP) row = (row + (col ? 4 : 5)) % (col ? 5 : 6);
            if (lk_down & KEY_DOWN) row = (row + 1) % (col ? 5 : 6);
            if (lk_down & (KEY_LEFT | KEY_RIGHT)) { col ^= 1; if (col && row > 4) row = 4; }
            sel = col * rows + row;
            if (sel != old) lk_ui_move();
            if (lk_down & (KEY_A | KEY_START)) chosen = sel;
            for (int i = 0; i < LK_NLANG; i++)
                if (lk_tap_in(i < rows ? 6 : 130, 8 + (i % rows) * 30, bw, bh)) { sel = i; chosen = i; }
            if (chosen >= 0) { lk_lang = chosen; lk_ui_select(); }
        }
        // top: mascot + "choose your language" in the highlighted language
        lk_copy(lk_top, &top);
        int mw = mascot.w * 3 / 4, mh = mascot.h * 3 / 4;
        int bob = lk_isin((f * 40) & 4095) * 3 / 4096;
        lk_blit_scaled(lk_top, &mascot, 0, 0, mascot.w, mascot.h, 128 - mw / 2, 56 - mh / 2 + bob, mw, mh, 0);
        lk_text_csh(lk_top, LK_FONT_L, 128, 112, LK_LANG_TITLE[sel], LK_GOLD_L, LK_RGB(0, 30, 18));
        if (sel != LK_EN) lk_text_c(lk_top, LK_FONT_S, 128, 140, "Choose your language", LK_RGB(170, 200, 180));
        lk_fill(lk_top, 78, 158, 100, 2, LK_GOLD);
        lk_text_c(lk_top, LK_FONT_S, 128, 166, LK_LANG_HINT[sel], LK_RGB(170, 200, 180));
        // bottom: 11 languages in two columns
        lk_copy(lk_bot, &bot);
        for (int i = 0; i < LK_NLANG; i++) {
            bool on = i == sel;
            int pulse = (on && chosen < 0) ? (lk_isin((f * 90) & 4095) > 0 ? 1 : 0) : 0;
            int x = i < rows ? 6 : 130, y = 8 + (i % rows) * 30;
            lk_button(lk_bot, x - pulse, y - pulse, bw + pulse * 2, bh + pulse * 2, LK_LANG_NAME[i], on);
        }
        if (f < 12) lk_brightness(-16 + (f * 16) / 12);
        else if (chosen >= 0) { out++; lk_brightness(-(out * 16) / 12); }
        else lk_brightness(0);
        lk_present();
        if (out >= 12) break;
    }
    lk_brightness(-16);
    lk_lang_apply();
}

// ---------------------------------------------------------------- persistence
static int saveVals[32];
static char savePath[64];
static bool fatOk = false, fatTried = false, saveLoaded = false;

static bool lk_fat(void) {
    if (!fatTried) { fatTried = true; fatOk = fatInitDefault(); }
    return fatOk;
}

void lk_save_open(const char *name) {
    memset(saveVals, 0, sizeof(saveVals));
    saveLoaded = false;
    if (!lk_fat()) return;
    mkdir("/_nds", 0777);
    mkdir("/_nds/lekker", 0777);
    snprintf(savePath, sizeof(savePath), "/_nds/lekker/%s.sav", name);
    FILE *f = fopen(savePath, "rb");
    if (f) {
        u32 magic = 0;
        if (fread(&magic, 4, 1, f) == 1 && magic == 0x524B4B4C) {
            if (fread(saveVals, sizeof(saveVals), 1, f) == 1) saveLoaded = true;
        }
        fclose(f);
    }
}

bool lk_save_ok(void) { return fatOk; }
int lk_save_get(int idx, int def) { return (saveLoaded && idx >= 0 && idx < 32) ? saveVals[idx] : def; }

void lk_save_set(int idx, int value) {
    if (idx < 0 || idx >= 32) return;
    if (!saveLoaded) { saveLoaded = true; }
    saveVals[idx] = value;
}

void lk_save_commit(void) {
    if (!fatOk) return;
    FILE *f = fopen(savePath, "wb");
    if (!f) return;
    u32 magic = 0x524B4B4C;
    fwrite(&magic, 4, 1, f);
    fwrite(saveVals, sizeof(saveVals), 1, f);
    fclose(f);
}

// ---------------------------------------------------------------- misc
static u32 rngState = 0;
u32 lk_rand(void) {
    if (!rngState) rngState = (u32)time(NULL) ^ 0x9E3779B9u ^ (REG_VCOUNT << 16);
    rngState ^= rngState << 13;
    rngState ^= rngState >> 17;
    rngState ^= rngState << 5;
    return rngState;
}

int lk_rand_range(int lo, int hi) {
    if (hi <= lo) return lo;
    return lo + (int)(lk_rand() % (u32)(hi - lo + 1));
}

int lk_clamp(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

int lk_isin(int angle) { return sinLerp((angle & 4095) * 8); }  // libnds: 32768 per circle
int lk_icos(int angle) { return cosLerp((angle & 4095) * 8); }
