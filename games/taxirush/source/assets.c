// Asset table, sound helpers and fast software-render helpers for Taxi Rush
#include "tr.h"
#include <stdio.h>
#include <string.h>

#include "road_bin.h"
#include "inter_bin.h"
#include "sky_morning_bin.h"
#include "sky_midday_bin.h"
#include "sky_evening_bin.h"
#include "far_morning_bin.h"
#include "far_midday_bin.h"
#include "far_evening_bin.h"
#include "near_morning_bin.h"
#include "near_midday_bin.h"
#include "near_evening_bin.h"
#include "taxi_bin.h"
#include "car0_bin.h"
#include "car1_bin.h"
#include "car2_bin.h"
#include "car3_bin.h"
#include "car4_bin.h"
#include "car5_bin.h"
#include "car6_bin.h"
#include "car7_bin.h"
#include "car8_bin.h"
#include "xcar0_bin.h"
#include "xcar1_bin.h"
#include "xcar2_bin.h"
#include "xcar3_bin.h"
#include "hole0_bin.h"
#include "hole1_bin.h"
#include "works_bin.h"
#include "goat_bin.h"
#include "cow_bin.h"
#include "people_bin.h"
#include "bubbles_bin.h"
#include "tree0_bin.h"
#include "tree1_bin.h"
#include "tree2_bin.h"
#include "stall_bin.h"
#include "mielie_bin.h"
#include "kiosk_bin.h"
#include "bin_bin.h"
#include "robot_bin.h"
#include "puff_bin.h"
#include "spark_bin.h"
#include "coin_bin.h"
#include "warn_bin.h"
#include "arrowl_bin.h"
#include "dash_bin.h"
#include "boards_bin.h"
#include "meter_bin.h"
#include "seats_bin.h"
#include "hooter_bin.h"
#include "dropbtn_bin.h"
#include "dice_bin.h"
#include "icons_bin.h"
#include "title_bg_bin.h"
#include "title_near_bin.h"
#include "title_road_bin.h"
#include "taxiside_bin.h"
#include "logo_bin.h"
#include "menu_bg_bin.h"
#include "mus_game_bin.h"
#include "mus_title_bin.h"
#include "engine_bin.h"
#include "sfx_hoot_bin.h"
#include "sfx_sharp_bin.h"
#include "sfx_goat_bin.h"
#include "sfx_moo_bin.h"
#include "sfx_cash_bin.h"
#include "sfx_brake_bin.h"
#include "sfx_rev_bin.h"
#include "sfx_crash_bin.h"
#include "sfx_beep_bin.h"
#include "sfx_fine_bin.h"
#include "sfx_door_bin.h"
#include "sfx_wrong_bin.h"
#include "sfx_full_bin.h"
#include "sfx_stage_bin.h"
#include "sfx_over_bin.h"
#include "sfx_cheer_bin.h"
#include "sfx_route_bin.h"
#include "sfx_bump_bin.h"
#include "sfx_swish_bin.h"
#include "sfx_tick_bin.h"

LkImage imRoad, imInter, imSky[3], imFar[3], imNear[3];
Sheet shTaxi, shPeople, shBubble, shGoat, shCow, shRobot, shPuff, shBoards, shSeats, shHooter, shDrop, shDice, shIcons, shTaxiSide;
LkImage imCar[9], imXCar[4], imHole[2], imWorks, imTree[3], imStall, imMielie, imKiosk, imBin;
LkImage imSpark, imCoin, imWarn, imArrowL, imDash, imMeter, imTitleBg, imTitleNear, imTitleRoad, imLogo, imMenuBg;

static Sheet mk(const void *bin, int cols, int rows) {
    Sheet s;
    s.im = lk_img(bin);
    s.fw = s.im.w / cols;
    s.fh = s.im.h / rows;
    return s;
}

void assets_init(void) {
    imRoad = lk_img(road_bin);
    imInter = lk_img(inter_bin);
    imSky[0] = lk_img(sky_morning_bin);
    imSky[1] = lk_img(sky_midday_bin);
    imSky[2] = lk_img(sky_evening_bin);
    imFar[0] = lk_img(far_morning_bin);
    imFar[1] = lk_img(far_midday_bin);
    imFar[2] = lk_img(far_evening_bin);
    imNear[0] = lk_img(near_morning_bin);
    imNear[1] = lk_img(near_midday_bin);
    imNear[2] = lk_img(near_evening_bin);
    shTaxi = mk(taxi_bin, 3, 3);
    shPeople = mk(people_bin, 4, 6);
    shBubble = mk(bubbles_bin, 3, 1);
    shGoat = mk(goat_bin, 2, 1);
    shCow = mk(cow_bin, 2, 1);
    shRobot = mk(robot_bin, 3, 1);
    shPuff = mk(puff_bin, 4, 1);
    shBoards = mk(boards_bin, 1, 3);
    shSeats = mk(seats_bin, 7, 1);
    shHooter = mk(hooter_bin, 2, 1);
    shDrop = mk(dropbtn_bin, 3, 1);
    shDice = mk(dice_bin, 2, 1);
    shIcons = mk(icons_bin, 4, 1);
    shTaxiSide = mk(taxiside_bin, 1, 2);
    const void *cars[9] = {car0_bin, car1_bin, car2_bin, car3_bin, car4_bin, car5_bin, car6_bin, car7_bin, car8_bin};
    for (int i = 0; i < 9; i++) imCar[i] = lk_img(cars[i]);
    const void *xc[4] = {xcar0_bin, xcar1_bin, xcar2_bin, xcar3_bin};
    for (int i = 0; i < 4; i++) imXCar[i] = lk_img(xc[i]);
    imHole[0] = lk_img(hole0_bin);
    imHole[1] = lk_img(hole1_bin);
    imWorks = lk_img(works_bin);
    imTree[0] = lk_img(tree0_bin);
    imTree[1] = lk_img(tree1_bin);
    imTree[2] = lk_img(tree2_bin);
    imStall = lk_img(stall_bin);
    imMielie = lk_img(mielie_bin);
    imKiosk = lk_img(kiosk_bin);
    imBin = lk_img(bin_bin);
    imSpark = lk_img(spark_bin);
    imCoin = lk_img(coin_bin);
    imWarn = lk_img(warn_bin);
    imArrowL = lk_img(arrowl_bin);
    imDash = lk_img(dash_bin);
    imMeter = lk_img(meter_bin);
    imTitleBg = lk_img(title_bg_bin);
    imTitleNear = lk_img(title_near_bin);
    imTitleRoad = lk_img(title_road_bin);
    imLogo = lk_img(logo_bin);
    imMenuBg = lk_img(menu_bg_bin);
}

void sheet_draw(u16 *fb, const Sheet *s, int col, int row, int x, int y, int flags) {
    gx_blit(fb, &s->im, col * s->fw, row * s->fh, s->fw, s->fh, x, y, flags);
}

// ---------------------------------------------------------------- sound
typedef struct { const void *d; const size_t *n; } SfxRef;
static const SfxRef sfxTab[S_COUNT] = {
    {sfx_hoot_bin, &sfx_hoot_bin_size}, {sfx_sharp_bin, &sfx_sharp_bin_size}, {sfx_goat_bin, &sfx_goat_bin_size},
    {sfx_moo_bin, &sfx_moo_bin_size}, {sfx_cash_bin, &sfx_cash_bin_size}, {sfx_brake_bin, &sfx_brake_bin_size},
    {sfx_rev_bin, &sfx_rev_bin_size}, {sfx_crash_bin, &sfx_crash_bin_size}, {sfx_beep_bin, &sfx_beep_bin_size},
    {sfx_fine_bin, &sfx_fine_bin_size}, {sfx_door_bin, &sfx_door_bin_size}, {sfx_wrong_bin, &sfx_wrong_bin_size},
    {sfx_full_bin, &sfx_full_bin_size}, {sfx_stage_bin, &sfx_stage_bin_size}, {sfx_over_bin, &sfx_over_bin_size},
    {sfx_cheer_bin, &sfx_cheer_bin_size}, {sfx_route_bin, &sfx_route_bin_size}, {sfx_bump_bin, &sfx_bump_bin_size},
    {sfx_swish_bin, &sfx_swish_bin_size}, {sfx_tick_bin, &sfx_tick_bin_size},
};

void snd_vol(int id, int vol, int pan) {
    if (id < 0 || id >= S_COUNT) return;
    lk_sfx_ex(sfxTab[id].d, *sfxTab[id].n, 16384, (u8)vol, (u8)pan);
}
void snd(int id) { snd_vol(id, 120, 64); }

void music_title(void) { lk_music(mus_title_bin, mus_title_bin_size, 16384, 100); }
void music_game(void) { lk_music(mus_game_bin, mus_game_bin_size, 16384, 88); }

static int engineCh = -1;
void engine_start(void) {
    if (engineCh >= 0) return;
    engineCh = soundPlaySample(engine_bin, SoundFormat_8Bit, engine_bin_size & ~3u, 9000, 34, 64, true, 0);
}
void engine_set(int speedFx) {
    if (engineCh < 0) return;
    int f = 8000 + ((speedFx * 6500) >> FX);
    if (f > 32000) f = 32000;
    soundSetFreq(engineCh, (u16)f);
    soundSetVolume(engineCh, (u8)(26 + ((speedFx * 6) >> FX)));
}
void engine_stop(void) {
    if (engineCh >= 0) soundKill(engineCh);
    engineCh = -1;
}

// ---------------------------------------------------------------- gfx
int gxClipY0 = 0, gxClipY1 = LK_H;
int gxShakeX = 0, gxShakeY = 0;

static inline u16 dark(u16 d) { return (u16)((((d >> 1) & 0x3DEF) + ((d >> 3) & 0x0C63)) | 0x8000); }

void gx_blit(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int flags) {
    int x0 = 0, y0 = 0, x1 = sw, y1 = sh;
    if (dx < 0) x0 = -dx;
    if (dy < gxClipY0) y0 = gxClipY0 - dy;
    if (dx + sw > LK_W) x1 = LK_W - dx;
    if (dy + sh > gxClipY1) y1 = gxClipY1 - dy;
    if (x0 >= x1 || y0 >= y1) return;
    for (int y = y0; y < y1; y++) {
        int syy = (flags & LK_FLIPY) ? (sy + sh - 1 - y) : (sy + y);
        const u16 *src = img->px + syy * img->w + sx;
        u16 *dst = fb + (dy + y) * LK_W + dx;
        if (flags & LK_FLIPX) {
            for (int x = x0; x < x1; x++) {
                u16 p = src[sw - 1 - x];
                if (p & 0x8000) dst[x] = (p == MAGIC) ? dark(dst[x]) : p;
            }
        } else {
            for (int x = x0; x < x1; x++) {
                u16 p = src[x];
                if (p & 0x8000) dst[x] = (p == MAGIC) ? dark(dst[x]) : p;
            }
        }
    }
}

// DMA copy of whole 256-pixel rows into a (cached) framebuffer. The destination cache lines are
// invalidated first: the rows are completely overwritten, and stale lines must not be written back later.
static void dma_rows(u16 *fb, int y, const u16 *src, int rows) {
    if (rows <= 0) return;
    u16 *dst = fb + y * LK_W;
    DC_InvalidateRange(dst, rows * LK_W * 2);
    dmaCopyWords(3, src, dst, rows * LK_W * 2);
}

void gx_copy_full(u16 *fb, const LkImage *im) { dma_rows(fb, 0, im->px, LK_H); }

void gx_vscroll(u16 *fb, const LkImage *tile, int off, int y0, int y1) {
    int th = tile->h;
    int y = y0;
    while (y < y1) {
        int r = (y - off) % th;
        if (r < 0) r += th;
        int n = th - r;
        if (n > y1 - y) n = y1 - y;
        dma_rows(fb, y, tile->px + r * tile->w, n);
        y += n;
    }
}

void gx_opaque_rows(u16 *fb, const LkImage *im, int y) {
    int r0 = 0, r1 = im->h;
    if (y + r0 < gxClipY0) r0 = gxClipY0 - y;
    if (y + r1 > gxClipY1) r1 = gxClipY1 - y;
    if (r0 >= r1) return;
    dma_rows(fb, y + r0, im->px + r0 * im->w, r1 - r0);
}

void gx_hwrap(u16 *fb, const LkImage *im, int scroll, int y0) {
    int w = im->w;
    scroll %= w;
    if (scroll < 0) scroll += w;
    for (int y = 0; y < im->h; y++) {
        int dy = y0 + y;
        if (dy < 0 || dy >= LK_H) continue;
        const u16 *src = im->px + y * w;
        u16 *dst = fb + dy * LK_W;
        int sx = scroll;
        for (int x = 0; x < LK_W; x++) {
            u16 p = src[sx];
            if (p & 0x8000) dst[x] = (p == MAGIC) ? dark(dst[x]) : p;
            if (++sx >= w) sx = 0;
        }
    }
}

void gx_dim(u16 *fb, int x, int y, int w, int h) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > LK_W) w = LK_W - x;
    if (y + h > LK_H) h = LK_H - y;
    for (int j = 0; j < h; j++) {
        u16 *d = fb + (y + j) * LK_W + x;
        for (int i = 0; i < w; i++) d[i] = (u16)(((d[i] >> 1) & 0x3DEF) | 0x8000);
    }
}

void gx_dim_all(u16 *fb) {
    u32 *d = (u32 *)fb;
    for (int i = 0; i < LK_W * LK_H / 2; i++) d[i] = ((d[i] >> 1) & 0x3DEF3DEF) | 0x80008000;
}

void gx_panel(u16 *fb, int x, int y, int w, int h, u16 border) {
    u16 bg = LK_RGB(14, 30, 22);
    lk_fill(fb, x + 2, y, w - 4, h, bg);
    lk_fill(fb, x, y + 2, 2, h - 4, bg);
    lk_fill(fb, x + w - 2, y + 2, 2, h - 4, bg);
    lk_fill(fb, x + 3, y, w - 6, 1, border);
    lk_fill(fb, x + 3, y + h - 1, w - 6, 1, border);
    lk_fill(fb, x, y + 3, 1, h - 6, border);
    lk_fill(fb, x + w - 1, y + 3, 1, h - 6, border);
    lk_fill(fb, x + 1, y + 1, 2, 2, border);
    lk_fill(fb, x + w - 3, y + 1, 2, 2, border);
    lk_fill(fb, x + 1, y + h - 3, 2, 2, border);
    lk_fill(fb, x + w - 3, y + h - 3, 2, 2, border);
}

void gx_text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 col, u16 ol) {
    lk_text_ol(fb, f, cx, y, s, col, ol);
}

void gx_rands(char *buf, int v) {
    bool neg = v < 0;
    if (neg) v = -v;
    if (v >= 1000) sprintf(buf, "%sR%d %03d", neg ? "-" : "", v / 1000, v % 1000);
    else sprintf(buf, "%sR%d", neg ? "-" : "", v);
}

// ---------------------------------------------------------------- persistence
int hiScore[NSCORES];
char hiName[NSCORES][4];
#define SAVE_MAGIC 0x7A11

void scores_load(void) {
    lk_save_open("taxirush");
    bool ok = lk_save_get(31, 0) == SAVE_MAGIC;
    for (int i = 0; i < NSCORES; i++) {
        hiScore[i] = ok ? lk_save_get(i, 0) : 0;
        int n = ok ? lk_save_get(5 + i, 0) : 0;
        hiName[i][0] = (char)('A' + ((n >> 10) & 31) % 26);
        hiName[i][1] = (char)('A' + ((n >> 5) & 31) % 26);
        hiName[i][2] = (char)('A' + (n & 31) % 26);
        hiName[i][3] = 0;
    }
}

void scores_save(void) {
    for (int i = 0; i < NSCORES; i++) {
        lk_save_set(i, hiScore[i]);
        int n = ((hiName[i][0] - 'A') << 10) | ((hiName[i][1] - 'A') << 5) | (hiName[i][2] - 'A');
        lk_save_set(5 + i, n);
    }
    lk_save_set(31, SAVE_MAGIC);
    lk_save_commit();
}

int scores_rank(int score) {
    if (score <= 0) return -1;
    for (int i = 0; i < NSCORES; i++)
        if (score > hiScore[i]) return i;
    return -1;
}

// ---------------------------------------------------------------- cached text sprites
// Outlined / wrapped text is costly to render every frame, so it is rendered once into a small
// off-screen buffer (rows 0..TC_H) and blitted while the same string stays on screen.
#define TC_H 52
#define TC_N 4
typedef struct {
    bool used;
    const LkFont *f;
    u16 col, ol;
    int wrap;
    char s[100];
    int x0, w, h;
    u32 lru;
    u16 px[LK_W * TC_H];
} TCache;
static TCache tcache[TC_N];
static u32 tcClock = 0;

void tc_draw(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 col, u16 ol, int wrap) {
    TCache *t = NULL;
    tcClock++;
    for (int i = 0; i < TC_N; i++) {
        TCache *c = &tcache[i];
        if (c->used && c->f == f && c->col == col && c->ol == ol && c->wrap == wrap && !strcmp(c->s, s)) { t = c; break; }
    }
    if (!t) {
        t = &tcache[0];
        for (int i = 1; i < TC_N; i++)
            if (!tcache[i].used || (tcache[i].lru < t->lru && t->used)) t = &tcache[i];
        memset(t->px, 0, sizeof(t->px));
        t->used = true;
        t->f = f;
        t->col = col;
        t->ol = ol;
        t->wrap = wrap;
        strncpy(t->s, s, sizeof(t->s) - 1);
        t->s[sizeof(t->s) - 1] = 0;
        if (wrap) {
            t->x0 = 0;
            t->w = wrap;
            t->h = lk_text_wrap(t->px, f, 0, 1, wrap, t->s, col, 15) + 3;
            if (t->h > TC_H) t->h = TC_H;
        } else {
            int w = lk_text_w(f, t->s);
            if (w > LK_W - 4) w = LK_W - 4;
            t->x0 = 128 - w / 2 - 2;
            t->w = w + 4;
            t->h = lk_font_h(f) + 3;
            if (t->h > TC_H) t->h = TC_H;
            if (ol) lk_text_ol(t->px, f, 128, 1, t->s, col, ol);
            else lk_text(t->px, f, 128 - w / 2, 1, t->s, col);
        }
    }
    t->lru = tcClock;
    LkImage im = {LK_W, TC_H, t->px};
    int dx = wrap ? x : x - t->w / 2;
    gx_blit(fb, &im, t->x0, 0, t->w, t->h, dx, y - 1, 0);
}

// ---------------------------------------------------------------- present
// Same double-buffered scheme as lk_present, but the bottom screen is only uploaded when it changed
// (the dashboard is redrawn only when its contents change).
void tr_present(bool bottom) {
    DC_FlushRange(lk_top, LK_W * LK_H * 2);
    if (bottom) DC_FlushRange(lk_bot, LK_W * LK_H * 2);
    swiWaitForVBlank();
    int shown = bgGetMapBase(3);
    int back = shown == 0 ? 8 : 0;
    static bool have = false;
    static int pending = -1;
    static u32 myFrame = 0;
    if (lk_frame != myFrame) pending = -1;   // lk_present ran in between: its buffer is the one on screen
    if (have && pending >= 0) {
        bgSetMapBase(3, pending);
        bgUpdate();
        back = pending == 0 ? 8 : 0;
    }
    if (bottom) dmaCopyWords(3, lk_bot, (void *)BG_BMP_RAM_SUB(0), LK_W * LK_H * 2);
    dmaCopyWords(3, lk_top, (void *)BG_BMP_RAM(back), LK_W * LK_H * 2);
    pending = back;
    have = true;
    lk_frame++;
    myFrame = lk_frame;
}
