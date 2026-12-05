// Graphics + audio helpers for Lekker Kruger Snap
#include "ks.h"
#include <stdlib.h>
#include "animals_bin.h"
#include "sky_m_bin.h"
#include "sky_a_bin.h"
#include "sky_n_bin.h"
#include "hills_m_bin.h"
#include "hills_a_bin.h"
#include "trees_bin.h"
#include "ground_bin.h"
#include "bushes_bin.h"
#include "grass_bin.h"
#include "water_bin.h"
#include "deadtree_bin.h"
#include "camera_bin.h"
#include "menubg_bin.h"
#include "journal_bin.h"
#include "logo_bin.h"
#include "star_on_bin.h"
#include "star_off_bin.h"
#include "tick_bin.h"
#include "ic_morning_bin.h"
#include "ic_afternoon_bin.h"
#include "ic_night_bin.h"
#include "badge_bin.h"
#include "ranger_bin.h"
#include "arrow_bin.h"
#include "mus_drive_bin.h"
#include "mus_title_bin.h"
#include "sfx_shutter_bin.h"
#include "sfx_wind_bin.h"
#include "sfx_engine_bin.h"
#include "sfx_roar_bin.h"
#include "sfx_trumpet_bin.h"
#include "sfx_bird_bin.h"
#include "sfx_goaway_bin.h"
#include "sfx_eagle_bin.h"
#include "sfx_hippo_bin.h"
#include "sfx_chime_bin.h"
#include "sfx_newsp_bin.h"
#include "sfx_star_bin.h"
#include "sfx_crickets_bin.h"
#include "sfx_hyena_bin.h"
#include "sfx_results_bin.h"
#include "sfx_zoom_bin.h"
#include "sfx_focus_bin.h"
#include "sfx_empty_bin.h"
#include "sfx_owl_bin.h"

LkImage IMG_SKY[3], IMG_HILLS[2], IMG_TREES, IMG_GROUND, IMG_BUSHES, IMG_GRASS, IMG_WATER, IMG_DEADTREE;
LkImage IMG_CAMERA, IMG_MENUBG, IMG_JOURNAL, IMG_LOGO, IMG_STAR_ON, IMG_STAR_OFF, IMG_TICK;
LkImage IMG_DRIVEIC[3], IMG_BADGE, IMG_RANGER, IMG_ARROW;

volatile u32 ks_vbl = 0;
static void vbl_handler(void) { ks_vbl++; }

void gfx_init(void) {
    irqSet(IRQ_VBLANK, vbl_handler);
    irqEnable(IRQ_VBLANK);
    IMG_SKY[0] = lk_img(sky_m_bin);
    IMG_SKY[1] = lk_img(sky_a_bin);
    IMG_SKY[2] = lk_img(sky_n_bin);
    IMG_HILLS[0] = lk_img(hills_m_bin);
    IMG_HILLS[1] = lk_img(hills_a_bin);
    IMG_TREES = lk_img(trees_bin);
    IMG_GROUND = lk_img(ground_bin);
    IMG_BUSHES = lk_img(bushes_bin);
    IMG_GRASS = lk_img(grass_bin);
    IMG_WATER = lk_img(water_bin);
    IMG_DEADTREE = lk_img(deadtree_bin);
    IMG_CAMERA = lk_img(camera_bin);
    IMG_MENUBG = lk_img(menubg_bin);
    IMG_JOURNAL = lk_img(journal_bin);
    IMG_LOGO = lk_img(logo_bin);
    IMG_STAR_ON = lk_img(star_on_bin);
    IMG_STAR_OFF = lk_img(star_off_bin);
    IMG_TICK = lk_img(tick_bin);
    IMG_DRIVEIC[0] = lk_img(ic_morning_bin);
    IMG_DRIVEIC[1] = lk_img(ic_afternoon_bin);
    IMG_DRIVEIC[2] = lk_img(ic_night_bin);
    IMG_BADGE = lk_img(badge_bin);
    IMG_RANGER = lk_img(ranger_bin);
    IMG_ARROW = lk_img(arrow_bin);
}

// ---- fast paths
// ---- text cache: strings rendered once into small 256-stride buffers, then blitted (0 = transparent)
#define TC_N 16
typedef struct { char str[48]; const LkFont *f; u16 col, sh; int mode, w, h; u16 *buf; } TCache;
static TCache tc[TC_N];

void tc_draw(u16 *fb, int slot, const LkFont *f, int x, int y, const char *s, u16 col, u16 sh, int mode) {
    TCache *t = &tc[slot];
    int h = lk_font_h(f) + 4;
    if (!t->buf || t->h < h) { free(t->buf); t->buf = (u16 *)malloc(LK_W * h * 2); t->h = h; t->str[0] = 1; t->str[1] = 0; }
    if (t->f != f || t->col != col || t->sh != sh || t->mode != mode || strncmp(t->str, s, 47)) {
        strncpy(t->str, s, 47);
        t->str[47] = 0;
        t->f = f; t->col = col; t->sh = sh; t->mode = mode;
        memset(t->buf, 0, LK_W * t->h * 2);
        t->w = lk_min(lk_text_w(f, t->str) + 3, LK_W);
        // render using the engine text routine into the scratch buffer (rows 0..h-1)
        u16 *save = t->buf;
        if (mode == 2) {
            for (int dy = 0; dy <= 2; dy++)
                for (int dx = 0; dx <= 2; dx++)
                    if (dx != 1 || dy != 1) lk_text(save, f, dx, dy, t->str, sh);
            lk_text(save, f, 1, 1, t->str, col);
        } else if (mode == 1) {
            lk_text(save, f, 2, 2, t->str, sh);
            lk_text(save, f, 1, 1, t->str, col);
        } else lk_text(save, f, 1, 1, t->str, col);
    }
    LkImage im = {LK_W, t->h, t->buf};
    lk_blit_ex(fb, &im, 0, 0, t->w, t->h, x - 1, y - 1, 0);
}

int tc_width(int slot) { return tc[slot].w - 3; }

void cam_restore(int x, int y, int w, int h) {  // copy a sub-rect of the camera body into the bottom screen
    for (int j = 0; j < h; j++) {
        dmaCopyHalfWords(3, IMG_CAMERA.px + (y + j) * LK_W + x, lk_bot + (y + j) * LK_W + x, w * 2);
    }
}

void ks_copy(u16 *fb, const LkImage *im) {
    int rows = im->h < LK_H ? im->h : LK_H;
    if (im->w != LK_W) { lk_copy(fb, im); return; }
    DC_FlushRange(fb, LK_W * rows * 2);
    dmaCopyWords(3, im->px, fb, LK_W * rows * 2);
}

typedef struct { const LkImage *im; const u16 *px; u16 *rowOfs; u16 *runs; } Rle;
static Rle rles[112];
static int nRle;

static Rle *rle_get(const LkImage *im) {
    for (int i = 0; i < nRle; i++) if (rles[i].px == im->px) return &rles[i];
    if (nRle >= 112) return NULL;
    Rle *r = &rles[nRle++];
    r->im = im;
    r->px = im->px;
    int n = 0;
    for (int y = 0; y < im->h; y++) {
        const u16 *row = im->px + y * im->w;
        for (int x = 0; x < im->w; x++)
            if ((row[x] & 0x8000) && (x == 0 || !(row[x - 1] & 0x8000))) n++;
    }
    r->rowOfs = (u16 *)malloc((im->h + 1) * sizeof(u16) * 2);
    r->runs = (u16 *)malloc(n * 2 * sizeof(u16) + 4);
    u32 *ofs = (u32 *)r->rowOfs;
    int k = 0;
    for (int y = 0; y < im->h; y++) {
        ofs[y] = k;
        const u16 *row = im->px + y * im->w;
        int x = 0;
        while (x < im->w) {
            while (x < im->w && !(row[x] & 0x8000)) x++;
            if (x >= im->w) break;
            int st = x;
            while (x < im->w && (row[x] & 0x8000)) x++;
            r->runs[k * 2] = st;
            r->runs[k * 2 + 1] = x - st;
            k++;
        }
    }
    ofs[im->h] = k;
    return r;
}

static inline void run_copy(u16 *dst, const u16 *src, int n) {
    if (n >= 8) memcpy(dst, src, n * 2);
    else while (n-- > 0) *dst++ = *src++;
}

static void rle_wrap(u16 *fb, const LkImage *im, int scroll, int y0) {
    Rle *r = rle_get(im);
    if (!r) { layer_wrap(fb, im, scroll, y0); return; }
    int W = im->w;
    scroll %= W;
    if (scroll < 0) scroll += W;
    const u32 *ofs = (const u32 *)r->rowOfs;
    for (int y = 0; y < im->h; y++) {
        int dy = y0 + y;
        if (dy < 0 || dy >= LK_H) continue;
        u16 *dst = fb + dy * LK_W;
        const u16 *src = im->px + y * W;
        for (u32 k = ofs[y]; k < ofs[y + 1]; k++) {
            int x = r->runs[k * 2], len = r->runs[k * 2 + 1];
            int dx = x - scroll;
            for (int pass = 0; pass < 2; pass++) {
                int a = dx < 0 ? 0 : dx, b = dx + len > LK_W ? LK_W : dx + len;
                if (b > a) run_copy(dst + a, src + x + (a - dx), b - a);
                if (dx >= 0) break;
                dx += W;
            }
        }
    }
}

void blit_rle(u16 *fb, const LkImage *im, int x0, int y0, int flip) {
    if (x0 >= LK_W || x0 + im->w <= 0 || y0 >= LK_H || y0 + im->h <= 0) return;
    Rle *r = rle_get(im);
    if (!r) { blit_flip(fb, im, x0, y0, flip); return; }
    const u32 *ofs = (const u32 *)r->rowOfs;
    int W = im->w;
    for (int y = 0; y < im->h; y++) {
        int dy = y0 + y;
        if (dy < 0) continue;
        if (dy >= LK_H) break;
        u16 *dst = fb + dy * LK_W;
        const u16 *src = im->px + y * W;
        for (u32 k = ofs[y]; k < ofs[y + 1]; k++) {
            int x = r->runs[k * 2], len = r->runs[k * 2 + 1];
            if (!flip) {
                int dx = x0 + x;
                int a = dx < 0 ? 0 : dx, b = dx + len > LK_W ? LK_W : dx + len;
                if (b > a) run_copy(dst + a, src + x + (a - dx), b - a);
            } else {
                int dx = x0 + (W - x - len);   // mirrored run start
                int a = dx < 0 ? 0 : dx, b = dx + len > LK_W ? LK_W : dx + len;
                for (int px = a; px < b; px++) dst[px] = src[x + len - 1 - (px - dx)];
            }
        }
    }
}

void vf_blit(u16 *dst, const u16 *src, int rx, int ry, int zoom) {
    // viewfinder: zoom 2 -> 96x80 to 192x160, zoom 3 -> 64x53 to 192x159 at (4,4); all source pixels opaque
    int sw = zoom == 2 ? 96 : 64, sh = zoom == 2 ? 80 : 53;
    for (int y = 0; y < sh; y++) {
        const u16 *s = src + (ry + y) * LK_W + rx;
        u16 *d = dst + (4 + y * zoom) * LK_W + 4;
        if (zoom == 2) {
            u32 *d32 = (u32 *)d;
            for (int x = 0; x < sw; x++) { u32 p = s[x]; d32[x] = p | (p << 16); }
        } else {
            for (int x = 0; x < sw; x++) { u16 p = s[x]; d[0] = p; d[1] = p; d[2] = p; d += 3; }
            d -= 192;
        }
        DC_FlushRange(d, 192 * 2);
        for (int k = 1; k < zoom; k++) dmaCopyWords(3, d, d + k * LK_W, 192 * 2);
    }
}

static int spr_index(int species, int frame, int far) { return (species * 3 + frame) * 2 + (far ? 1 : 0); }

LkImage spr(int species, int frame, int far) {
    return lk_img((const u8 *)animals_bin + SPR_OFS[spr_index(species, frame, far)]);
}

const s16 *spr_meta(int species, int frame, int far) { return SPR_META[spr_index(species, frame, far)]; }

void blit_flip(u16 *fb, const LkImage *im, int x, int y, int flip) {
    lk_blit_ex(fb, im, 0, 0, im->w, im->h, x, y, flip ? LK_FLIPX : 0);
}

void blit_sil(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh, u16 col) {
    if (dw <= 0 || dh <= 0) return;
    int stepx = (sw << 16) / dw, stepy = (sh << 16) / dh;
    col |= 0x8000;
    for (int y = 0; y < dh; y++) {
        int yy = dy + y;
        if (yy < 0 || yy >= LK_H) continue;
        const u16 *src = img->px + (sy + ((y * stepy) >> 16)) * img->w + sx;
        u16 *dst = fb + yy * LK_W;
        int fx = 0;
        for (int x = 0; x < dw; x++, fx += stepx) {
            int xx = dx + x;
            if (xx < 0 || xx >= LK_W) continue;
            if (src[fx >> 16] & 0x8000) dst[xx] = col;
        }
    }
}

void layer_wrap_rle(u16 *fb, const LkImage *im, int scroll, int y) { rle_wrap(fb, im, scroll, y); }

void layer_wrap(u16 *fb, const LkImage *im, int scroll, int y) {
    int W = im->w;
    scroll %= W;
    if (scroll < 0) scroll += W;
    int first = W - scroll;
    if (first > LK_W) first = LK_W;
    lk_blit_ex(fb, im, scroll, 0, first, im->h, 0, y, 0);
    if (first < LK_W) lk_blit_ex(fb, im, 0, 0, LK_W - first, im->h, first, y, 0);
}

int gfx_ground_factor(int y) {  // 0.40 at the horizon (row 108) -> 1.0 at row 172
    return 102 + (((y - 108) * 154) >> 6);
}

void ground_rows(u16 *fb, const LkImage *g, int camPx) {
    int W = g->w;
    DC_FlushRange(fb + 108 * LK_W, (LK_H - 108) * LK_W * 2);
    for (int r = 0; r < g->h; r++) {
        int y = 108 + r;
        if (y >= LK_H) break;
        int s = (camPx * gfx_ground_factor(y)) >> 8;
        s %= W;
        if (s < 0) s += W;
        const u16 *src = g->px + r * W;
        u16 *dst = fb + y * LK_W;
        int first = W - s;
        if (first > LK_W) first = LK_W;
        dmaCopyHalfWords(3, src + s, dst, first * 2);
        if (first < LK_W) dmaCopyHalfWords(3, src, dst + first, (LK_W - first) * 2);
    }
}

// ---- night: sky fill (where nothing was drawn) + moonlit darkening outside the spotlight
#define DARK(p) ((u16)((((p) >> 2) & 0x1CE7) + (((p) >> 3) & 0x0C63) + 0x1020 + 0x8000))
#define RING(p) ((u16)((((p) >> 1) & 0x3DEF) + (((p) >> 3) & 0x0C63) + 0x8000))
#define CORE(p) ((u16)((((p) >> 1) & 0x3DEF) + (((p) >> 2) & 0x1CE7) + 0x8000))

static inline u16 nop1(u16 p, int mode) { return mode == 0 ? DARK(p) : (mode == 1 ? RING(p) : p); }

static inline u32 op32(u32 v, int mode) {
    if (mode == 0) return (((v >> 2) & 0x1CE71CE7) + ((v >> 3) & 0x0C630C63) + 0x10201020) | 0x80008000;
    if (mode == 1) return (((v >> 1) & 0x3DEF3DEF) + ((v >> 3) & 0x0C630C63)) | 0x80008000;
    return v;
}

static void span(u16 *row, const u16 *sky, int x0, int x1, int mode) {
    if (x0 < 0) x0 = 0;
    if (x1 > LK_W) x1 = LK_W;
    if (x1 <= x0) return;
    if (!sky && mode == 2) return;
    if (x0 & 1) {
        u16 p = row[x0];
        row[x0] = (p & 0x8000) ? nop1(p, mode) : (sky ? sky[x0] : 0x8000);
        x0++;
    }
    int n = (x1 - x0) >> 1;
    u32 *p32 = (u32 *)(row + x0);
    const u32 *s32 = sky ? (const u32 *)(sky + x0) : NULL;
    for (int i = 0; i < n; i++) {
        u32 v = p32[i];
        u32 o = v & 0x80008000;
        if (o == 0x80008000) p32[i] = op32(v, mode);
        else if (o == 0) p32[i] = s32 ? s32[i] : 0x80008000;
        else {
            u16 *q = (u16 *)&p32[i];
            const u16 *sq = s32 ? (const u16 *)&s32[i] : NULL;
            for (int k = 0; k < 2; k++) q[k] = (q[k] & 0x8000) ? nop1(q[k], mode) : (sq ? sq[k] : 0x8000);
        }
    }
    if ((x1 - x0) & 1) {
        int x = x1 - 1;
        u16 p = row[x];
        row[x] = (p & 0x8000) ? nop1(p, mode) : (sky ? sky[x] : 0x8000);
    }
}

static inline void span_dark_fast(u16 *row, int x0, int x1) {
    if (x0 < 0) x0 = 0;
    if (x1 > LK_W) x1 = LK_W;
    if (x0 & 1) { row[x0] = DARK(row[x0]); x0++; }
    u32 *p = (u32 *)(row + x0);
    int n = (x1 - x0) >> 1;
    for (int i = 0; i < n; i++) {
        u32 v = p[i];
        p[i] = (((v >> 2) & 0x1CE71CE7) + ((v >> 3) & 0x0C630C63) + 0x10201020) | 0x80008000;
    }
    if ((x1 - x0) & 1) row[x1 - 1] = DARK(row[x1 - 1]);
}

static int isqrt(int v) {
    if (v <= 0) return 0;
    int s = 0;
    while ((s + 1) * (s + 1) <= v) s++;
    return s;
}

void night_pass(u16 *fb, const LkImage *skyImg, int cx, int cy, int r) {
    int rc = r - 7;
    for (int y = 0; y < LK_H; y++) {
        u16 *row = fb + y * LK_W;
        const u16 *sky = (y < skyImg->h) ? skyImg->px + y * skyImg->w : NULL;
        int dy = y - cy;
        if (dy * dy >= r * r) { if (sky) span(row, sky, 0, LK_W, 0); else span_dark_fast(row, 0, LK_W); continue; }
        int ho = isqrt(r * r - dy * dy);
        int hi = dy * dy < rc * rc ? isqrt(rc * rc - dy * dy) : -1;
        if (sky) span(row, sky, 0, cx - ho, 0); else span_dark_fast(row, 0, cx - ho);
        if (hi < 0) {
            span(row, sky, cx - ho, cx + ho + 1, 1);
        } else {
            span(row, sky, cx - ho, cx - hi, 1);
            span(row, sky, cx - hi, cx + hi + 1, 2);
            span(row, sky, cx + hi + 1, cx + ho + 1, 1);
        }
        if (sky) span(row, sky, cx + ho + 1, LK_W, 0); else span_dark_fast(row, cx + ho + 1, LK_W);
    }
}

void dim_screen(u16 *fb) {
    u32 *p = (u32 *)fb;
    for (int i = 0; i < LK_W * LK_H / 2; i++) p[i] = ((p[i] >> 1) & 0x3DEF3DEF) | 0x80008000;
}

void dim_rect(u16 *fb, int x, int y, int w, int h) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > LK_W) w = LK_W - x;
    if (y + h > LK_H) h = LK_H - y;
    for (int j = 0; j < h; j++) {
        u16 *d = fb + (y + j) * LK_W + x;
        for (int i = 0; i < w; i++) d[i] = ((d[i] >> 1) & 0x3DEF) | 0x8000;
    }
}

void shadow_ellipse(u16 *fb, int cx, int cy, int rx, int ry) {
    if (rx <= 0 || ry <= 0) return;
    for (int dy = -ry; dy <= ry; dy++) {
        int y = cy + dy;
        if (y < 0 || y >= LK_H) continue;
        int hw = (rx * isqrt((ry * ry - dy * dy) * 64)) / (ry * 8);
        u16 *row = fb + y * LK_W;
        for (int x = cx - hw; x <= cx + hw; x++) {
            if (x < 0 || x >= LK_W) continue;
            u16 p = row[x];
            row[x] = CORE(p);
        }
    }
}

void draw_stars(u16 *fb, int x, int y, int n, int of) {
    for (int i = 0; i < of; i++) lk_blit(fb, i < n ? &IMG_STAR_ON : &IMG_STAR_OFF, x + i * 14, y);
}

void panel(u16 *fb, int x, int y, int w, int h, int alpha) {
    (void)alpha;
    lk_round_rect(fb, x, y, w, h, 5, LK_RGB(22, 28, 20), 32);
    lk_fill(fb, x + 3, y, w - 6, 1, LK_GOLD);
}

void panel_dim(u16 *fb, int x, int y, int w, int h) {
    static const u8 inset[4] = {3, 1, 1, 0};
    for (int j = 0; j < h; j++) {
        int k = j < 4 ? inset[j] : (j >= h - 4 ? inset[h - 1 - j] : 0);
        int yy = y + j;
        if (yy < 0 || yy >= LK_H) continue;
        int x0 = lk_max(0, x + k), x1 = lk_min(LK_W, x + w - k);
        u16 *d = fb + yy * LK_W;
        for (int i = x0; i < x1; i++) { u16 p = d[i]; d[i] = ((p >> 2) & 0x1CE7) + ((p >> 3) & 0x0C63) + 0x8000; }
    }
    lk_fill(fb, x + 3, y, w - 6, 1, LK_GOLD);
}

void bracket(u16 *fb, int x, int y, int w, int h, int len, u16 col) {
    int x1 = x + w - 1, y1 = y + h - 1;
    lk_fill(fb, x, y, len, 2, col);
    lk_fill(fb, x, y, 2, len, col);
    lk_fill(fb, x1 - len + 1, y, len, 2, col);
    lk_fill(fb, x1 - 1, y, 2, len, col);
    lk_fill(fb, x, y1 - 1, len, 2, col);
    lk_fill(fb, x, y1 - len + 1, 2, len, col);
    lk_fill(fb, x1 - len + 1, y1 - 1, len, 2, col);
    lk_fill(fb, x1 - 1, y1 - len + 1, 2, len, col);
}

void text_box_wrap(u16 *fb, const LkFont *f, int x, int y, int w, const char *s, u16 col, int lineh) {
    lk_text_wrap(fb, f, x, y, w, s, col, lineh);
}

// ---------------------------------------------------------------- audio
typedef struct { const void *d; u32 n; } Snd;
static const Snd SND[S_COUNT] = {
    {sfx_shutter_bin, 0}, {sfx_wind_bin, 0}, {sfx_roar_bin, 0}, {sfx_trumpet_bin, 0}, {sfx_bird_bin, 0},
    {sfx_goaway_bin, 0}, {sfx_eagle_bin, 0}, {sfx_hippo_bin, 0}, {sfx_chime_bin, 0}, {sfx_newsp_bin, 0},
    {sfx_star_bin, 0}, {sfx_hyena_bin, 0}, {sfx_results_bin, 0}, {sfx_zoom_bin, 0}, {sfx_focus_bin, 0},
    {sfx_empty_bin, 0}, {sfx_owl_bin, 0},
};
static u32 sndSize[S_COUNT];
static int engineCh = -1, cricketCh = -1;

void snd_init(void) {
    const u32 sizes[S_COUNT] = {
        sfx_shutter_bin_size, sfx_wind_bin_size, sfx_roar_bin_size, sfx_trumpet_bin_size, sfx_bird_bin_size,
        sfx_goaway_bin_size, sfx_eagle_bin_size, sfx_hippo_bin_size, sfx_chime_bin_size, sfx_newsp_bin_size,
        sfx_star_bin_size, sfx_hyena_bin_size, sfx_results_bin_size, sfx_zoom_bin_size, sfx_focus_bin_size,
        sfx_empty_bin_size, sfx_owl_bin_size};
    for (int i = 0; i < S_COUNT; i++) sndSize[i] = sizes[i];
}

void sfx(const void *d, u32 n) { lk_sfx(d, n, 16384); }
void sfx_v(const void *d, u32 n, int vol, int pan) { lk_sfx_ex(d, n, 16384, vol, pan); }
void play(int id) { lk_sfx(SND[id].d, sndSize[id], 16384); }
void play_v(int id, int vol, int pan) { lk_sfx_ex(SND[id].d, sndSize[id], 16384, lk_clamp(vol, 0, 127), lk_clamp(pan, 0, 127)); }

void music_title(void) { lk_music(mus_title_bin, mus_title_bin_size, 16384, 100); }
void music_drive(int vol) { lk_music(mus_drive_bin, mus_drive_bin_size, 16384, vol); }

void engine_start(void) {
    if (engineCh < 0)
        engineCh = soundPlaySample(sfx_engine_bin, SoundFormat_8Bit, sfx_engine_bin_size & ~3u, 16384, 30, 64, true, 0);
}

void engine_set(int lvl) {  // lvl -1..3
    if (engineCh < 0) return;
    static const u16 freq[5] = {15000, 13000, 16384, 19500, 24000};
    static const u8 vol[5] = {34, 22, 32, 40, 50};
    soundSetFreq(engineCh, freq[lvl + 1]);
    soundSetVolume(engineCh, vol[lvl + 1]);
}

void engine_stop(void) {
    if (engineCh >= 0) soundKill(engineCh);
    engineCh = -1;
}

void crickets_start(void) {
    if (cricketCh < 0)
        cricketCh = soundPlaySample(sfx_crickets_bin, SoundFormat_8Bit, sfx_crickets_bin_size & ~3u, 16384, 26, 64, true, 0);
}

void crickets_stop(void) {
    if (cricketCh >= 0) soundKill(cricketCh);
    cricketCh = -1;
}
