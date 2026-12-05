// Lekker Load Shedding Dash - graphics: art loading, clipped blitters, torch-light compositing
#include "game.h"
#include <stdlib.h>
#include <string.h>

#include "sky_bin.h"
#include "sky_d_bin.h"
#include "hills_bin.h"
#include "hills_d_bin.h"
#include "houses_bin.h"
#include "houses_d_bin.h"
#include "street_bin.h"
#include "street_d_bin.h"
#include "pole_bin.h"
#include "pole_d_bin.h"
#include "shop_bin.h"
#include "shop_d_bin.h"
#include "robot_bin.h"
#include "taxi_bin.h"
#include "runner_bin.h"
#include "runner_sad_bin.h"
#include "dog_bin.h"
#include "ob_bin_bin.h"
#include "ob_braai_bin.h"
#include "ob_pothole_bin.h"
#include "ob_hole_bin.h"
#include "ob_trolley_bin.h"
#include "ob_boom_bin.h"
#include "ob_cables_bin.h"
#include "hadeda_bin.h"
#include "coin_bin.h"
#include "it_battery_bin.h"
#include "it_bank_bin.h"
#include "it_lamp_bin.h"
#include "powerups_bin.h"
#include "pu_mini_bin.h"
#include "fx_sparkle_bin.h"
#include "fx_dust_bin.h"
#include "fx_smoke_bin.h"
#include "fx_spark_bin.h"
#include "phone_app_bin.h"
#include "phone_dark_bin.h"
#include "phone_home_bin.h"
#include "buttons_bin.h"
#include "logo_bin.h"
#include "shedule_icon_bin.h"

Art art;
Clip gclip = {0, 0, LK_W, LK_H};
static u16 litMem[LK_W * LK_H] __attribute__((aligned(32)));
u16 *litbuf = litMem;

// night grading of a sprite (same idea as art/common.py night())
static void rl_build(RLayer *L, const LkImage *img, int transRows);

// VRAM-safe copy (never byte writes): 32-bit when src/dst share alignment, else 16-bit
void copy16(u16 *d, const u16 *s, int n) {
    if (n <= 0) return;
    if ((((u32)d) ^ ((u32)s)) & 2) {
        while (n >= 4) { d[0] = s[0]; d[1] = s[1]; d[2] = s[2]; d[3] = s[3]; d += 4; s += 4; n -= 4; }
        while (n--) *d++ = *s++;
        return;
    }
    if (((u32)d) & 2) { *d++ = *s++; n--; }
    u32 *dw = (u32 *)d;
    const u32 *sw = (const u32 *)s;
    int m = n >> 1;
    while (m >= 4) { dw[0] = sw[0]; dw[1] = sw[1]; dw[2] = sw[2]; dw[3] = sw[3]; dw += 4; sw += 4; m -= 4; }
    while (m--) *dw++ = *sw++;
    if (n & 1) *(u16 *)dw = *(const u16 *)sw;
}

static LkImage mk_dark(const LkImage *src) {
    int n = src->w * src->h;
    u16 *px = (u16 *)malloc(n * 2);
    for (int i = 0; i < n; i++) {
        u16 p = src->px[i];
        if (!(p & 0x8000)) { px[i] = 0; continue; }
        int r = p & 31, g = (p >> 5) & 31, b = (p >> 10) & 31;
        r = (r * 7 + 13) >> 5;
        g = (g * 8 + 19) >> 5;
        b = (b * 13 + 56) >> 5;
        if (b > 31) b = 31;
        px[i] = (u16)(r | (g << 5) | (b << 10) | 0x8000);
    }
    LkImage im = { src->w, src->h, px };
    return im;
}

void art_load(void) {
    art.sky = lk_img(sky_bin);         art.sky_d = lk_img(sky_d_bin);
    art.hills = lk_img(hills_bin);     art.hills_d = lk_img(hills_d_bin);
    art.houses = lk_img(houses_bin);   art.houses_d = lk_img(houses_d_bin);
    art.street = lk_img(street_bin);   art.street_d = lk_img(street_d_bin);
    art.pole = lk_img(pole_bin);       art.pole_d = lk_img(pole_d_bin);
    art.shop = lk_img(shop_bin);       art.shop_d = lk_img(shop_d_bin);
    art.robot = lk_img(robot_bin);     art.robot_d = mk_dark(&art.robot);
    art.taxi = lk_img(taxi_bin);
    art.runner = lk_img(runner_bin);   art.runner_sad = lk_img(runner_sad_bin);
    art.dog = lk_img(dog_bin);         art.dog_d = mk_dark(&art.dog);
    art.bin = lk_img(ob_bin_bin);      art.bin_d = mk_dark(&art.bin);
    art.braai = lk_img(ob_braai_bin);
    art.pothole = lk_img(ob_pothole_bin); art.pothole_d = mk_dark(&art.pothole);
    art.hole = lk_img(ob_hole_bin);    art.hole_d = mk_dark(&art.hole);
    art.trolley = lk_img(ob_trolley_bin); art.trolley_d = mk_dark(&art.trolley);
    art.boom = lk_img(ob_boom_bin);    art.boom_d = mk_dark(&art.boom);
    art.cables = lk_img(ob_cables_bin); art.cables_d = mk_dark(&art.cables);
    art.hadeda = lk_img(hadeda_bin);   art.hadeda_d = mk_dark(&art.hadeda);
    art.coin = lk_img(coin_bin);
    art.battery = lk_img(it_battery_bin);
    art.bank = lk_img(it_bank_bin);
    art.lamp = lk_img(it_lamp_bin);
    art.powerups = lk_img(powerups_bin);
    art.pu_mini = lk_img(pu_mini_bin);
    art.sparkle = lk_img(fx_sparkle_bin);
    art.dust = lk_img(fx_dust_bin);
    art.smoke = lk_img(fx_smoke_bin);
    art.spark = lk_img(fx_spark_bin);
    art.phone_app = lk_img(phone_app_bin);
    art.phone_dark = lk_img(phone_dark_bin);
    art.phone_home = lk_img(phone_home_bin);
    art.buttons = lk_img(buttons_bin);
    art.logo = lk_img(logo_bin);
    art.shedule_icon = lk_img(shedule_icon_bin);
    rl_build(&rl_hills, &art.hills, 62);
    rl_build(&rl_hills_d, &art.hills_d, 62);
    rl_build(&rl_houses, &art.houses, 104);
    rl_build(&rl_houses_d, &art.houses_d, 104);
    rl_build(&rl_street, &art.street, STREET_TRANS_ROWS);
    rl_build(&rl_street_d, &art.street_d, STREET_TRANS_ROWS);
}

// ---------------------------------------------------------------- run-length layers
// Precomputed opaque spans per row so transparent parallax layers draw with memcpy instead of per-pixel tests.
RLayer rl_hills, rl_hills_d, rl_houses, rl_houses_d, rl_street, rl_street_d;

static void rl_build(RLayer *L, const LkImage *img, int transRows) {
    L->img = img;
    L->transRows = transRows < img->h ? transRows : img->h;
    int cap = 1024, n = 0;
    u16 *runs = (u16 *)malloc(cap * 4);
    L->off = (int *)malloc((L->transRows + 1) * sizeof(int));
    for (int y = 0; y < L->transRows; y++) {
        L->off[y] = n;
        const u16 *row = img->px + y * img->w;
        int x = 0;
        while (x < img->w) {
            while (x < img->w && !(row[x] & 0x8000)) x++;
            if (x >= img->w) break;
            int x0 = x;
            while (x < img->w && (row[x] & 0x8000)) x++;
            if (n >= cap) { cap *= 2; runs = (u16 *)realloc(runs, cap * 4); }
            runs[n * 2] = (u16)x0;
            runs[n * 2 + 1] = (u16)(x - x0);
            n++;
        }
    }
    L->off[L->transRows] = n;
    L->runs = runs;
}

static inline void rl_span(u16 *dst, const u16 *src, int rs, int re, int ws, int we, int dx) {
    // copy part of source run [rs,re) inside window [ws,we) to dst at dx + (x - ws)
    int a = rs > ws ? rs : ws, b = re < we ? re : we;
    if (a < b) copy16(dst + dx + (a - ws), src + a, b - a);
}

void g_rlayer(u16 *fb, const RLayer *L, int scroll, int y0) {
    const LkImage *img = L->img;
    int w = img->w;
    scroll %= w;
    if (scroll < 0) scroll += w;
    int ya = y0 < gclip.y0 ? gclip.y0 : y0;
    int yb = y0 + img->h;
    if (yb > gclip.y1) yb = gclip.y1;
    int xa = gclip.x0, xb = gclip.x1, W = xb - xa;
    int s0 = (scroll + xa) % w;
    int endA = s0 + W > w ? w : s0 + W;     // window A: [s0, endA) -> dst xa
    int lenB = s0 + W - w;                   // window B: [0, lenB) -> dst xa + (w - s0)
    for (int y = ya; y < yb; y++) {
        int row = y - y0;
        const u16 *src = img->px + row * w;
        u16 *dst = fb + y * LK_W;
        if (row >= L->transRows) {
            copy16(dst + xa, src + s0, endA - s0);
            if (lenB > 0) copy16(dst + xa + (w - s0), src, lenB);
            continue;
        }
        const u16 *r = L->runs + L->off[row] * 2, *re = L->runs + L->off[row + 1] * 2;
        for (; r < re; r += 2) {
            int rs = r[0], rend = r[0] + r[1];
            rl_span(dst, src, rs, rend, s0, endA, xa);
            if (lenB > 0 && rs < lenB) rl_span(dst, src, rs, rend, 0, lenB, xa + (w - s0));
        }
    }
}

// sky rows: DMA when drawing the full top screen right after present (framebuffer is not in the data cache)
void g_sky(u16 *fb, const LkImage *sky, int rows) {
    if (fb == lk_top && gclip.x0 == 0 && gclip.x1 == LK_W && gclip.y0 == 0) {   // lk_top lives in VRAM (uncached)
        int n = rows < gclip.y1 ? rows : gclip.y1;
        dmaCopyWords(3, sky->px, fb, n * LK_W * 2);
        return;
    }
    int ya = gclip.y0, yb = gclip.y1 < rows ? gclip.y1 : rows;
    for (int y = ya; y < yb; y++) copy16(fb + y * LK_W + gclip.x0, sky->px + y * LK_W + gclip.x0, gclip.x1 - gclip.x0);
}

// ---------------------------------------------------------------- present
// The top screen is drawn straight into the hidden VRAM bitmap and page-flipped (no 96 KB copy).
// The bottom screen stays in RAM and is uploaded only when botDirty is set.
bool botDirty = true;
static int topShownBase = 0;

static u16 *vbuf(int base) { return (u16 *)BG_BMP_RAM(base); }

void g_top_init(void) {
    topShownBase = bgGetMapBase(3);
    int back = topShownBase == 0 ? 8 : 0;
    copy16(vbuf(back), vbuf(topShownBase), LK_W * LK_H);
    lk_top = vbuf(back);
}

u16 *g_top_shown(void) { return vbuf(topShownBase); }

static void upload_bottom(void) {
    if (!botDirty) return;
    DC_FlushRange(lk_bot, LK_W * LK_H * 2);
    dmaCopyWords(3, lk_bot, (void *)BG_BMP_RAM_SUB(0), LK_W * LK_H * 2);
    botDirty = false;
}

void present(void) {
    swiWaitForVBlank();
    int back = topShownBase == 0 ? 8 : 0;
    bgSetMapBase(3, back);
    bgUpdate();
    lk_top = vbuf(topShownBase);
    topShownBase = back;
    upload_bottom();
    lk_frame++;
    mus_update();
}

// wait a frame without flipping (used by fades: keeps showing the last presented frame)
void present_hold(void) {
    swiWaitForVBlank();
    upload_bottom();
    lk_frame++;
    mus_update();
}

void g_clip_full(void) {
    gclip.x0 = 0; gclip.y0 = 0; gclip.x1 = LK_W; gclip.y1 = LK_H;
}

// Horizontally tiling layer, clipped. Rows < transRows test the opaque bit, the rest are copied.
void g_layer(u16 *fb, const LkImage *img, int scroll, int y0, int transRows) {
    int w = img->w;
    scroll %= w;
    if (scroll < 0) scroll += w;
    int ya = y0 < gclip.y0 ? gclip.y0 : y0;
    int yb = y0 + img->h;
    if (yb > gclip.y1) yb = gclip.y1;
    int xa = gclip.x0, xb = gclip.x1;
    for (int y = ya; y < yb; y++) {
        int row = y - y0;
        const u16 *src = img->px + row * w;
        u16 *dst = fb + y * LK_W;
        int x = xa, sx = (scroll + xa) % w;
        if (row >= transRows) {
            while (x < xb) {
                int run = w - sx;
                if (run > xb - x) run = xb - x;
                memcpy(dst + x, src + sx, run * 2);
                x += run;
                sx = 0;
            }
        } else {
            while (x < xb) {
                int run = w - sx;
                if (run > xb - x) run = xb - x;
                const u16 *s = src + sx;
                u16 *d = dst + x;
                for (int i = 0; i < run; i++) {
                    u16 p = s[i];
                    if (p & 0x8000) d[i] = p;
                }
                x += run;
                sx = 0;
            }
        }
    }
}

// Blit one frame (frames packed horizontally, width fw) with clipping and optional horizontal flip.
void g_button(u16 *fb, int kind, int pressed, int x, int y) {
    g_spr(fb, &art.buttons, kind * 2 + pressed, 104, x, y, 0);
    const char *s = kind ? LK_TR("SLIDE") : LK_TR("JUMP");
    u16 sh = kind ? LK_RGB(104, 68, 9) : LK_RGB(0, 68, 39);
    int cy = y + 20 + (pressed ? 2 : 0);
    lk_text_csh(fb, LK_FONT_M, x + 71, cy - lk_font_h(LK_FONT_M) / 2, s, LK_WHITE, sh);
}

void g_spr(u16 *fb, const LkImage *img, int frame, int fw, int dx, int dy, int flip) {
    int sx0 = frame * fw, h = img->h;
    int x0 = 0, x1 = fw, y0 = 0, y1 = h;
    if (dx < gclip.x0) x0 = gclip.x0 - dx;
    if (dy < gclip.y0) y0 = gclip.y0 - dy;
    if (dx + fw > gclip.x1) x1 = gclip.x1 - dx;
    if (dy + h > gclip.y1) y1 = gclip.y1 - dy;
    if (x0 >= x1 || y0 >= y1) return;
    for (int y = y0; y < y1; y++) {
        const u16 *src = img->px + y * img->w + sx0;
        u16 *dst = fb + (dy + y) * LK_W + dx;
        if (flip) {
            for (int x = x0; x < x1; x++) { u16 p = src[fw - 1 - x]; if (p & 0x8000) dst[x] = p; }
        } else {
            for (int x = x0; x < x1; x++) { u16 p = src[x]; if (p & 0x8000) dst[x] = p; }
        }
    }
}

static int isqrt(int v) {
    if (v <= 0) return 0;
    int r = v, x = (v + 1) >> 1;
    while (x < r) { r = x; x = (x + v / x) >> 1; }
    return r;
}

// soft ellipse shadow: halves brightness
void g_shadow(u16 *fb, int cx, int cy, int rx, int ry) {
    if (ry <= 0 || rx <= 0) return;
    for (int dy = -ry; dy <= ry; dy++) {
        int y = cy + dy;
        if (y < gclip.y0 || y >= gclip.y1) continue;
        int hw = rx * isqrt((ry * ry - dy * dy) * 256) / (ry * 16);
        int xa = cx - hw, xb = cx + hw;
        if (xa < gclip.x0) xa = gclip.x0;
        if (xb > gclip.x1) xb = gclip.x1;
        u16 *d = fb + y * LK_W;
        for (int x = xa; x < xb; x++) d[x] = ((d[x] & 0x7BDE) >> 1) | 0x8000;
    }
}

// warm glow: blend towards colour, stronger in the middle (two rings)
void g_glow(u16 *fb, int cx, int cy, int r, u16 col) {
    for (int ring = 0; ring < 3; ring++) {
        int rr = r - ring * r / 3;
        int a = 5 + ring * 4;
        for (int dy = -rr; dy <= rr; dy++) {
            int y = cy + dy;
            if (y < gclip.y0 || y >= gclip.y1) continue;
            int hw = isqrt(rr * rr - dy * dy);
            int xa = cx - hw, xb = cx + hw;
            if (xa < gclip.x0) xa = gclip.x0;
            if (xb > gclip.x1) xb = gclip.x1;
            u16 *d = fb + y * LK_W;
            for (int x = xa; x < xb; x++) d[x] = lk_blend(col, d[x], a);
        }
    }
}

// Copy an elliptical torch-lit region from 'lit' into 'dst' with a soft edge.
void g_light_compose(u16 *dst, const u16 *lit, int cx, int cy, int rx, int ry) {
    for (int dy = -ry; dy <= ry; dy++) {
        int y = cy + dy;
        if (y < 0 || y >= LK_H) continue;
        int hw = rx * isqrt((ry * ry - dy * dy) * 256) / (ry * 16);
        if (hw <= 0) continue;
        u16 *d = dst + y * LK_W;
        const u16 *s = lit + y * LK_W;
        int inner = hw - 4;
        int xa = cx - inner, xb = cx + inner;
        if (xa < 0) xa = 0;
        if (xb > LK_W) xb = LK_W;
        if (xb > xa) copy16(d + xa, s + xa, xb - xa);
        // soft edges: 4 px half-blend, then 3 px quarter-blend
        for (int e = 0; e < 7; e++) {
            int xl = cx - inner - 1 - e, xr = cx + inner + e;
            int y2 = (e < 4);
            if (xl >= 0 && xl < LK_W) {
                u16 a = s[xl], b = d[xl];
                d[xl] = y2 ? ((((a & 0x7BDE) >> 1) + ((b & 0x7BDE) >> 1)) | 0x8000)
                           : ((((a & 0x739C) >> 2) + ((b & 0x7BDE) >> 1) + ((b & 0x739C) >> 2)) | 0x8000);
            }
            if (xr >= 0 && xr < LK_W) {
                u16 a = s[xr], b = d[xr];
                d[xr] = y2 ? ((((a & 0x7BDE) >> 1) + ((b & 0x7BDE) >> 1)) | 0x8000)
                           : ((((a & 0x739C) >> 2) + ((b & 0x7BDE) >> 1) + ((b & 0x739C) >> 2)) | 0x8000);
            }
        }
    }
}

void g_dim_copy(u16 *dst, const u16 *src, int shift) {
    u32 *d = (u32 *)dst;
    const u32 *s = (const u32 *)src;
    int n = LK_W * LK_H / 2;
    if (shift == 1) {
        for (int i = 0; i < n; i++) d[i] = ((s[i] & 0x7BDE7BDE) >> 1) | 0x80008000;
    } else {
        for (int i = 0; i < n; i++) d[i] = ((s[i] & 0x739C739C) >> 2) | 0x80008000;
    }
}

void g_flash(u16 *fb, int amt) {
    lk_fill_alpha(fb, 0, 0, LK_W, LK_H, LK_WHITE, amt);
}

// ---------------------------------------------------------------- text helpers
void text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 col, u16 ol) {
    lk_text_ol(fb, f, cx, y, s, col, ol);
}

// speech bubble with a tail pointing down-left at (x, y)
void bubble(u16 *fb, int x, int y, const char *s, u16 bg, u16 fg) {
    int w = lk_text_w(LK_FONT_M, s) + 14, h = 20;
    int bx = x - 6, by = y - h - 6;
    if (bx + w > LK_W - 2) bx = LK_W - 2 - w;
    if (bx < 2) bx = 2;
    if (by < 2) by = 2;
    lk_round_rect(fb, bx - 1, by - 1, w + 2, h + 2, 9, LK_BLACK, 32);
    lk_round_rect(fb, bx, by, w, h, 8, bg, 32);
    for (int i = 0; i < 6; i++) lk_fill(fb, x + 2, by + h + i - 1, 7 - i, 1, bg);
    lk_line(fb, x + 1, by + h, x + 1, by + h + 6, LK_BLACK);
    lk_line(fb, x + 1, by + h + 6, x + 8, by + h, LK_BLACK);
    lk_text(fb, LK_FONT_M, bx + 7, by + 2, s, fg);
}
