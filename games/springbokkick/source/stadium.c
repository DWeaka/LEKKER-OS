// Stadium view: perspective pitch renderer, posts, ball physics, crowd, fireworks, confetti
#include "game.h"
#include <string.h>
#include "art_gen.h"
#include "pano_bin.h"
#include "balls_bin.h"
#include "teeball_bin.h"
#include "teebg_bin.h"
#include "radar_bin.h"
#include "menubg_bin.h"
#include "emblem_bin.h"
#include "logo_bin.h"
#include "trophy_bin.h"
#include "kicker_bin.h"
#include "judge_bin.h"
#include "cflags_bin.h"
#include "pennant_bin.h"
#include "stylus_bin.h"

LkImage imPano, imBalls, imTeeBall, imTeeBg, imRadar, imMenuBg, imEmblem, imLogo, imTrophy, imKicker, imJudge,
    imCFlags, imPennant, imStylus;
u16 gTopBg[LK_W * LK_H] __attribute__((aligned(32)));
u16 gGround[LK_W * LK_H] __attribute__((aligned(32)));
static u16 gHud[LK_W * LK_H] __attribute__((aligned(32)));
u16 gBotCache[LK_W * LK_H] __attribute__((aligned(32)));

static void sky_init(void);
void art_init(void) {
    imPano = lk_img(pano_bin);
    imBalls = lk_img(balls_bin);
    imTeeBall = lk_img(teeball_bin);
    imTeeBg = lk_img(teebg_bin);
    imRadar = lk_img(radar_bin);
    imMenuBg = lk_img(menubg_bin);
    imEmblem = lk_img(emblem_bin);
    imLogo = lk_img(logo_bin);
    imTrophy = lk_img(trophy_bin);
    imKicker = lk_img(kicker_bin);
    imJudge = lk_img(judge_bin);
    imCFlags = lk_img(cflags_bin);
    imPennant = lk_img(pennant_bin);
    imStylus = lk_img(stylus_bin);
    sky_init();
}

// ------------------------------------------------------------------------------------------ view
void view_setup(View *v, float kx, float ky) {
    v->kx = kx;
    v->ky = ky;
    float L = f_sqrt(kx * kx + ky * ky);
    if (L < 0.1f) L = 0.1f;
    v->fx = -kx / L;
    v->fy = -ky / L;
    v->rx = -v->fy;
    v->ry = v->fx;
    v->cx = kx - v->fx * CAMBACK;
    v->cy = ky - v->fy * CAMBACK;
    float yaw = f_atan2(v->fx, -v->fy);
    v->pano = lk_clamp(192 + (int)(yaw * 240.0f), 0, PANO_W - LK_W);
}

static int curShift = 0;
#define SKY_H 160
static u16 gSky[LK_W * SKY_H] __attribute__((aligned(32)));

static void sky_init(void) {
    u16 top = imPano.px[0];
    int r0 = (top & 31), g0 = (top >> 5) & 31, b0 = (top >> 10) & 31;
    for (int y = 0; y < SKY_H; y++) {
        int t = y * 32 / SKY_H;   // 0 at the very top .. 32 just above the panorama
        u16 c = (u16)((r0 * t / 32) | ((g0 * t / 32) << 5) | (((b0 * t / 32) + (32 - t) / 16) << 10) | 0x8000);
        for (int x = 0; x < LK_W; x++) gSky[y * LK_W + x] = c;
    }
    for (int i = 0; i < 90; i++) {
        int x = lk_rand_range(0, 255), y = lk_rand_range(0, SKY_H - 4);
        gSky[y * LK_W + x] = (i & 3) ? LK_RGB(120, 130, 160) : LK_RGB(230, 230, 255);
    }
    DC_FlushRange(gSky, sizeof gSky);
}

void scene_hud_rect(Scene *s, int x, int y, int w, int h) {
    if (s->nHud >= 6) return;
    if (x < 0) { w += x; x = 0; }
    if (x + w > LK_W) w = LK_W - x;
    s->hud[s->nHud][0] = x;
    s->hud[s->nHud][1] = y;
    s->hud[s->nHud][2] = w;
    s->hud[s->nHud][3] = h;
    s->nHud++;
}

bool view_project(const View *v, float x, float y, float h, float *sx, float *sy, float *z) {
    float dx = x - v->cx, dy = y - v->cy;
    float zz = dx * v->fx + dy * v->fy;
    if (zz < 0.5f) return false;
    float u = dx * v->rx + dy * v->ry;
    *sx = 128.0f + u * FOC / zz;
    *sy = HOR - (h - CAMH) * FOC / zz + curShift;
    *z = zz;
    return true;
}

#define M(x) ((x) << 16)

static inline void ground_sample(int X, int Y, int hw, u16 pp, int *r, int *g, int *b) {
    if (Y < -M(11) || X > M(38) || X < -M(38)) {
        *r += (pp & 31) << 3;
        *g += ((pp >> 5) & 31) << 3;
        *b += ((pp >> 10) & 31) << 3;
        return;
    }
    int stripe = (int)(((s64)Y * 13107) >> 32) & 1;
    int cr, cg, cb;
    if (stripe) { cr = 36; cg = 132; cb = 58; }
    else { cr = 26; cg = 108; cb = 46; }
    int ax = X < 0 ? -X : X;
    if (Y < 0) { cr -= 4; cg -= 12; cb += 4; }
    if (ax > M(35)) { cr = cr * 3 / 4; cg = cg * 3 / 4; cb = cb * 3 / 4; }
    u32 hsh = ((u32)(X >> 14) * 73856093u) ^ ((u32)(Y >> 14) * 19349663u);
    int n = (int)((hsh >> 9) & 15) - 8;
    cg += n;
    cr += n >> 1;
    bool line = false;
    if (Y > -M(10) - hw) {
        int d;
        if (ax <= M(35) + hw) {
            d = Y; if (d < 0) d = -d;
            if (d < hw) line = true;
            d = Y + M(10); if (d < 0) d = -d;
            if (d < hw) line = true;
            d = Y - M(22); if (d < 0) d = -d;
            if (d < hw) line = true;
            d = Y - M(50); if (d < 0) d = -d;
            if (d < hw) line = true;
            if (ax < M(35)) {
                d = Y - M(5); if (d < 0) d = -d;
                if (d < hw && ((X + M(36)) % M(6)) < M(2)) line = true;
                d = Y - M(40); if (d < 0) d = -d;
                if (d < hw && ((X + M(36)) % M(6)) < M(2)) line = true;
            }
        }
        d = ax - M(35); if (d < 0) d = -d;
        if (d < hw) line = true;
        if (Y > M(2)) {
            d = ax - M(20); if (d < 0) d = -d;
            if (d < hw && (Y % M(6)) < M(2)) line = true;
            d = ax - M(30); if (d < 0) d = -d;
            if (d < hw && (Y % M(6)) < M(2)) line = true;
        }
    }
    if (line) { cr = 226; cg = 232; cb = 224; }
    int xm = X >> 16, ym = (Y >> 16) - 18;
    int lum = 296 - ((xm * xm + ym * ym) >> 3) / 2;
    if (lum < 150) lum = 150;
    *r += (cr * lum) >> 8;
    *g += (cg * lum) >> 8;
    *b += (cb * lum) >> 8;
}

void view_render(const View *v, u16 *dst) {
    const u16 *pano = imPano.px;
    for (int y = 0; y < HOR; y++) memcpy(dst + y * LK_W, pano + y * PANO_W + v->pano, LK_W * 2);
    const u16 apron = LK_RGB(16, 60, 32);
    for (int y = HOR; y < LK_H; y++) {
        u16 *row = dst + y * LK_W;
        const u16 *prow = (y < PANO_H) ? pano + y * PANO_W + v->pano : NULL;
        int X0[2], Y0[2], dX[2], dY[2], hw[2];
        float zmid = 0;
        for (int s = 0; s < 2; s++) {
            float dy = (y + 0.25f + 0.5f * s) - HOR;
            float z = CAMH * FOC / dy;
            if (z > 3000) z = 3000;
            float ustep = z / FOC;
            float u0 = (0.25f - 128.0f) * ustep;
            float wx = v->cx + v->fx * z + v->rx * u0;
            float wy = v->cy + v->fy * z + v->ry * u0;
            X0[s] = (int)(wx * 65536.0f);
            Y0[s] = (int)(wy * 65536.0f);
            dX[s] = (int)(v->rx * ustep * 65536.0f);
            dY[s] = (int)(v->ry * ustep * 65536.0f);
            float h = 0.07f, a = 0.3f * z * z / (CAMH * FOC), c = 0.45f * z / FOC;
            if (a > h) h = a;
            if (c > h) h = c;
            if (h > 2) h = 2;
            hw[s] = (int)(h * 65536.0f);
            zmid = z;
        }
        int fog = (int)((zmid - 25.0f) * 1.6f);
        fog = lk_clamp(fog, 0, 150);
        for (int x = 0; x < LK_W; x++) {
            int r = 0, g = 0, b = 0;
            u16 pp = prow ? prow[x] : apron;
            for (int s = 0; s < 2; s++) {
                int X = X0[s] + x * dX[s], Y = Y0[s] + x * dY[s];
                ground_sample(X, Y, hw[s], pp, &r, &g, &b);
                ground_sample(X + (dX[s] >> 1), Y + (dY[s] >> 1), hw[s], pp, &r, &g, &b);
            }
            r >>= 2; g >>= 2; b >>= 2;
            bool isPano = prow && (Y0[0] + x * dY[0] < -M(11));
            if (!isPano) {
                r = (r * (256 - fog) + 14 * fog) >> 8;
                g = (g * (256 - fog) + 36 * fog) >> 8;
                b = (b * (256 - fog) + 44 * fog) >> 8;
            }
            if (r > 255) r = 255;
            if (g > 255) g = 255;
            if (b > 255) b = 255;
            row[x] = (u16)((r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) | 0x8000);
        }
    }
    DC_FlushRange(dst, LK_W * LK_H * 2);
}

// ------------------------------------------------------------------------------------------ fireworks
#define NFW 160
static struct { s16 x, y, vx, vy; u8 life, col; } fw[NFW];
static const u16 fwCols[6] = {LK_RGB(255, 214, 90), LK_RGB(255, 184, 28), LK_RGB(80, 230, 140), LK_RGB(255, 255, 255),
                              LK_RGB(40, 200, 110), LK_RGB(255, 240, 180)};

void fireworks_clear(void) { memset(fw, 0, sizeof fw); }

void fireworks_spawn(int x, int y) {
    int n = 0;
    int c0 = lk_rand_range(0, 5);
    for (int i = 0; i < NFW && n < 34; i++) {
        if (fw[i].life) continue;
        int a = lk_rand_range(0, 4095);
        int sp = lk_rand_range(90, 260);
        fw[i].x = x << 4;
        fw[i].y = y << 4;
        fw[i].vx = (lk_icos(a) * sp) >> 12 >> 2;
        fw[i].vy = (lk_isin(a) * sp) >> 12 >> 2;
        fw[i].life = lk_rand_range(30, 50);
        fw[i].col = (n & 1) ? c0 : (c0 + 2) % 6;
        n++;
    }
}

void fireworks_draw(u16 *fb) {
    for (int i = 0; i < NFW; i++) {
        if (!fw[i].life) continue;
        fw[i].life--;
        fw[i].x += fw[i].vx;
        fw[i].y += fw[i].vy;
        fw[i].vy += 1;
        fw[i].vx -= fw[i].vx >> 5;
        int x = fw[i].x >> 4, y = fw[i].y >> 4;
        u16 c = fwCols[fw[i].col];
        if (fw[i].life < 12) c = lk_blend(c, LK_RGB(20, 30, 60), fw[i].life * 2 + 8);
        if (fw[i].life > 20) lk_fill(fb, x, y, 2, 2, c);
        else lk_fill(fb, x, y, 1, 1, c);
    }
}

// ------------------------------------------------------------------------------------------ confetti
#define NCF 150
static struct { s16 x, y, vy, ph, col; } cf[NCF];
static int cfN = 0;
static const u16 cfGold[5] = {LK_RGB(255, 214, 90), LK_RGB(255, 184, 28), LK_RGB(230, 150, 20), LK_RGB(255, 240, 170),
                              LK_RGB(0, 150, 80)};
static const u16 cfMix[5] = {LK_RGB(255, 184, 28), LK_RGB(0, 150, 80), LK_RGB(255, 255, 255), LK_RGB(224, 60, 49),
                             LK_RGB(40, 90, 200)};

void confetti_reset(int n) {
    cfN = n > NCF ? NCF : n;
    for (int i = 0; i < cfN; i++) {
        cf[i].x = lk_rand_range(0, 255) << 4;
        cf[i].y = lk_rand_range(-400, 0) << 4;
        cf[i].vy = lk_rand_range(10, 26);
        cf[i].ph = lk_rand_range(0, 4095);
        cf[i].col = lk_rand_range(0, 4);
    }
}

void confetti_draw(u16 *fb, bool gold) {
    for (int i = 0; i < cfN; i++) {
        cf[i].y += cf[i].vy;
        cf[i].ph = (cf[i].ph + 90 + (i & 7) * 6) & 4095;
        int sway = (lk_isin(cf[i].ph) * 3) >> 12;
        if (cf[i].y > (196 << 4)) {
            cf[i].y = -(lk_rand_range(4, 60) << 4);
            cf[i].x = lk_rand_range(0, 255) << 4;
        }
        int x = (cf[i].x >> 4) + sway, y = cf[i].y >> 4;
        u16 c = gold ? cfGold[cf[i].col] : cfMix[cf[i].col];
        int f = (cf[i].ph >> 9) & 3;
        if (f == 0) lk_fill(fb, x, y, 3, 2, c);
        else if (f == 1) lk_fill(fb, x, y, 2, 3, c);
        else if (f == 2) lk_fill(fb, x, y, 1, 3, lk_blend(c, LK_BLACK, 22));
        else lk_fill(fb, x, y, 3, 1, c);
    }
}

// ------------------------------------------------------------------------------------------ scene
void scene_reset(Scene *s) {
    memset(s, 0, sizeof *s);
    s->pose = P_IDLE;
    s->kx = 92;
    s->ky = 191;
    s->show = true;
}

void scene_exclude(Scene *s, int x, int y, int w, int h) {
    if (s->nEx >= 4) return;
    s->ex[s->nEx][0] = x;
    s->ex[s->nEx][1] = y;
    s->ex[s->nEx][2] = x + w;
    s->ex[s->nEx][3] = y + h;
    s->nEx++;
}

static bool excluded(const Scene *s, int x, int y, int w, int h) {
    for (int i = 0; i < s->nEx; i++)
        if (x + w > s->ex[i][0] && x < s->ex[i][2] && y + h > s->ex[i][1] && y < s->ex[i][3]) return true;
    return false;
}

static void shadow_ellipse(u16 *fb, int cx, int cy, int rw, int rh) {
    for (int dy = -rh; dy <= rh; dy++) {
        int w = (int)(rw * f_sqrt((float)(rh * rh - dy * dy)) / rh);
        if (w > 0) fast_dim(fb, cx - w, cy + dy, w * 2, 1);
    }
}

static void draw_posts(const View *v, u16 *fb, int clipTop) {
    float sx, sy0, sy1, z, py = 0, qx;
    float bx[2], by[2], bz[2];
    for (int i = 0; i < 2; i++) {
        float px = i ? POST_HALF : -POST_HALF;
        if (!view_project(v, px, 0, 0, &sx, &sy0, &z)) return;
        view_project(v, px, 0, POST_TOP, &qx, &sy1, &z);
        int w = (int)(0.24f * FOC / z + 0.5f);
        if (w < 2) w = 2;
        int x0 = (int)sx - w / 2;
        int top = (int)sy1, bot = (int)sy0;
        if (top < clipTop) top = clipTop;
        if (clipTop == 0) fast_dim(fb, x0 + 1, bot, w + 2, 2);
        lk_fill(fb, x0, top, w, bot - top, LK_RGB(246, 246, 240));
        if (w >= 3) lk_fill(fb, x0 + w - 1, top, 1, bot - top, LK_RGB(170, 176, 186));
        lk_fill(fb, x0, top, 1, bot - top, LK_RGB(255, 255, 255));
        view_project(v, px, 0, 1.9f, &qx, &py, &z);
        int pw = (int)(0.7f * FOC / z + 0.5f);
        if (pw < 3) pw = 3;
        int pt = (int)py;
        lk_fill(fb, (int)sx - pw / 2, pt, pw, bot - pt, LK_RGB(0, 120, 70));
        lk_fill(fb, (int)sx - pw / 2, pt, pw, (bot - pt) / 4 + 1, LK_GOLD);
        lk_fill(fb, (int)sx + pw / 2 - 1, pt, 1, bot - pt, LK_RGB(0, 70, 42));
        if (clipTop == 0 && (int)sy1 >= 0) {
            int fwid = (int)(0.9f * FOC / z) + 2;
            int fh = fwid * 2 / 3 + 1;
            lk_fill(fb, x0 + w, (int)sy1, fwid, fh, LK_GOLD);
            lk_fill(fb, x0 + w, (int)sy1 + fh / 2, fwid, 1, LK_RGB(0, 120, 70));
        }
        float cy_ = 0;
        view_project(v, px, 0, BAR_H, &bx[i], &cy_, &bz[i]);
        by[i] = cy_;
    }
    int xa = (int)bx[0], xb = (int)bx[1];
    float ya = by[0], yb = by[1];
    int t = (int)(0.22f * FOC / ((bz[0] + bz[1]) * 0.5f) + 0.5f);
    if (t < 2) t = 2;
    if (xb < xa) { int tt = xa; xa = xb; xb = tt; float ty = ya; ya = yb; yb = ty; }
    for (int x = xa; x <= xb; x++) {
        int y = (int)(ya + (yb - ya) * (x - xa) / (float)(xb - xa ? xb - xa : 1)) - t / 2;
        if (y < clipTop) continue;
        lk_fill(fb, x, y, 1, t, LK_RGB(246, 246, 240));
        if (t >= 3) lk_fill(fb, x, y + t - 1, 1, 1, LK_RGB(170, 176, 186));
    }
}

static void draw_judges(const View *v, Scene *s, u16 *fb) {
    for (int i = 0; i < 2; i++) {
        float sx, sy, z;
        if (!view_project(v, i ? 4.6f : -4.6f, -3.0f, 0, &sx, &sy, &z)) continue;
        int h = (int)(2.0f * FOC / z);
        int w = h * 16 / 28;
        if (h < 6) continue;
        lk_blit_scaled(fb, &imJudge, s->judgesUp ? 16 : 0, 0, 16, 28, (int)sx - w / 2, (int)sy - h, w, h,
                       i ? 0 : LK_FLIPX);
    }
}

static void draw_ball(const View *v, Ball *b, u16 *fb) {
    float sx, sy, z;
    if (b->onTee) {
        if (view_project(v, b->x, b->y, 0, &sx, &sy, &z)) {
            int tw = (int)(0.5f * FOC / z);
            fast_dim(fb, (int)sx - tw / 2 + 2, (int)sy - 1, tw, 3);
            lk_fill(fb, (int)sx - tw / 4, (int)sy - 3, tw / 2, 3, LK_RGB(255, 160, 20));
            lk_fill(fb, (int)sx - tw / 4, (int)sy - 3, tw / 2, 1, LK_RGB(255, 214, 110));
        }
    } else if (view_project(v, b->x, b->y, 0, &sx, &sy, &z) && b->h < 18) {
        int w = (int)(0.32f * FOC / z) + 1;
        shadow_ellipse(fb, (int)sx, (int)sy, w, w / 3 + 1);
    }
    if (!view_project(v, b->x, b->y, b->h, &sx, &sy, &z)) return;
    int d = (int)(1.0f * FOC / z + 0.5f);
    if (b->onTee) d = (int)(0.48f * FOC / z + 0.5f);
    if (d < 6) d = 6;
    if (d > 40) d = 40;
    if (!b->onTee) {
        for (int i = b->trailN - 1; i >= 1; i--) {
            int r = (d * (b->trailN - i)) / (b->trailN * 3) + 1;
            lk_circle(fb, b->tx[i], b->ty[i], r, i < 3 ? LK_RGB(255, 250, 220) : LK_RGB(200, 200, 190), 32);
        }
    }
    int fr = ((int)b->frame) & 7;
    int y0 = (int)sy - d / 2;
    if (b->onTee) y0 = (int)sy - d / 2 - 1;
    lk_blit_scaled(fb, &imBalls, fr * 32, 0, 32, 32, (int)sx - d / 2, y0, d, d, 0);
}

static void trail_push(const View *v, Ball *b) {
    float sx, sy, z;
    if (!b->active || b->onTee) { b->trailN = 0; return; }
    if (!view_project(v, b->x, b->y, b->h, &sx, &sy, &z)) return;
    for (int i = 9; i > 0; i--) { b->tx[i] = b->tx[i - 1]; b->ty[i] = b->ty[i - 1]; }
    b->tx[0] = (short)sx;
    b->ty[0] = (short)sy;
    if (b->trailN < 5) b->trailN++;
}

static const u8 kickerShadowW[7] = {16, 18, 20, 18, 16, 15, 14};

void scene_bake(const View *v, Scene *s, void (*hud)(u16 *fb)) {
    curShift = 0;
    s->nHud = 0;
    fast_copy(gTopBg, gGround);
    draw_judges(v, s, gTopBg);
    draw_posts(v, gTopBg, 0);
    DC_FlushRange(gTopBg, sizeof gTopBg);
    if (hud) {
        fast_copy(gHud, gTopBg);
        hud(gHud);
    }
}

void scene_draw(const View *v, Scene *s, Ball *b, u16 *fb) {
    // camera tilt follows a high ball like a TV camera
    int target = 0;
    if (b && b->active && !b->onTee) {
        float sx, sy, z;
        curShift = 0;
        if (view_project(v, b->x, b->y, b->h, &sx, &sy, &z)) target = 66 - (int)sy;
    }
    target = lk_clamp(target, 0, s->maxShift);
    s->shift += (target - s->shift) / 5;
    if (LK_ABS(target - s->shift) < 5) s->shift = target;
    int sh = lk_clamp(s->shift, 0, SKY_H);
    curShift = sh;
    if (sh <= 0) {
        fast_copy(fb, gTopBg);
    } else {
        dmaCopyWords(3, gTopBg, fb + sh * LK_W, (LK_H - sh) * LK_W * 2);
        dmaCopyWords(3, gSky + (SKY_H - sh) * LK_W, fb, sh * LK_W * 2);
        DC_InvalidateRange(fb, LK_W * LK_H * 2);
    }
    for (int i = 0; i < s->nHud; i++)
        for (int y = s->hud[i][1]; y < s->hud[i][1] + s->hud[i][3]; y++)
            memcpy(fb + y * LK_W + s->hud[i][0], gHud + y * LK_W + s->hud[i][0], s->hud[i][2] * 2);
    int spd = s->excite ? 3 : 8;
    for (int i = 0; i < N_CROWD_FLAGS; i++) {
        int sx = crowdFlags[i][0] - v->pano;
        if (sx < -10 || sx >= LK_W) continue;
        int yy = crowdFlags[i][1] - 5 + sh;
        if (s->excite) yy += (lk_isin((lk_frame * 160 + i * 900) & 4095) * 3) >> 12;
        if (excluded(s, sx, yy - 3, 10, 13)) continue;
        int fr = ((lk_frame / spd) + crowdFlags[i][3]) & 3;
        lk_blit_ex(fb, &imCFlags, fr * 10, crowdFlags[i][2] * 10, 10, 10, sx, yy, 0);
    }
    int nfl = s->excite ? 5 : ((lk_rand() & 7) == 0);
    int bsx = BIGSCREEN_X - v->pano;
    for (int k = 0; k < nfl; k++) {
        int x = lk_rand_range(0, 254), y = lk_rand_range(20, 78) + sh;
        if (y >= LK_H) continue;
        if (x >= bsx - 2 && x < bsx + BIGSCREEN_W + 2 && y < BIGSCREEN_Y + BIGSCREEN_H + 2 + sh) continue;
        if (excluded(s, x, y, 2, 1)) continue;
        fb[y * LK_W + x] = LK_WHITE;
        fb[y * LK_W + x + 1] = LK_RGB(200, 210, 255);
    }
    if (s->big[0] && bsx >= 0 && bsx + BIGSCREEN_W <= LK_W && !excluded(s, bsx, BIGSCREEN_Y + sh, BIGSCREEN_W, BIGSCREEN_H)) {
        u16 c = LK_GOLD_L;
        if (s->bigFlash && ((lk_frame >> 3) & 1)) c = LK_RGB(90, 240, 150);
        int tw = lk_text_w(LK_FONT_S, s->big);
        if (tw <= BIGSCREEN_W) lk_text(fb, LK_FONT_S, bsx + (BIGSCREEN_W - tw) / 2, BIGSCREEN_Y + 1 + sh, s->big, c);
    }
    fireworks_draw(fb);
    if (b) trail_push(v, b);
    bool behind = b && b->active && b->y < -0.3f;
    if (b && (b->active || b->onTee)) draw_ball(v, b, fb);
    if (behind) draw_posts(v, fb, s->postClip);
    if (s->show) {
        int p = lk_clamp(s->pose, 0, 6);
        if (s->ky + sh < LK_H + 4) shadow_ellipse(fb, s->kx + 2, s->ky - 2 + sh, kickerShadowW[p], 3);
        lk_blit_ex(fb, &imKicker, p * 44, 0, 44, 76, s->kx - 22, s->ky - 74 + sh, 0);
    }
    if (s->excite > 0) s->excite--;
}

// ------------------------------------------------------------------------------------------ physics
void ball_place(Ball *b, const View *v) {
    memset(b, 0, sizeof *b);
    b->x = v->kx;
    b->y = v->ky;
    b->h = 0.3f;
    b->onTee = true;
}

#define ELEV (36.0f * F_DEG)

void ball_launch(Ball *b, const View *v, float power, float aimDeg, float spin, float windX, float windY) {
    float a = aimDeg * F_DEG;
    float c = f_cos(a), s = f_sin(a);
    float dx = v->fx * c + v->rx * s, dy = v->fy * c + v->ry * s;
    float spd = 10.0f + 21.0f * f_clamp(power, 0, 100) / 100.0f;
    float ce = f_cos(ELEV), se = f_sin(ELEV);
    b->vx = dx * spd * ce;
    b->vy = dy * spd * ce;
    b->vh = spd * se;
    b->dirX = dx;
    b->dirY = dy;
    b->spin = spin * 0.9f;
    b->windX = windX * 0.22f;
    b->windY = windY * 0.22f;
    b->active = true;
    b->onTee = false;
    b->crossed = false;
    b->frameRate = 0.22f + power * 0.003f;
    b->trailN = 0;
}

static int judge_cross(Ball *b, float cx, float ch) {
    float ax = f_abs(cx);
    float sg = cx < 0 ? -1.0f : 1.0f;
    if (ch > POST_TOP + 0.3f) return ax < POST_HALF ? EV_GOAL : (cx < 0 ? EV_WIDE_L : EV_WIDE_R);
    if (f_abs(ax - POST_HALF) < BALL_R + 0.1f) {
        if (ax < POST_HALF && ch > BAR_H + 0.2f) {
            b->vx = -sg * (f_abs(b->vx) * 0.4f + 1.6f);
            b->vy *= 0.55f;
            b->x = cx - sg * 0.1f;
            b->y = -0.05f;
            b->spin = 0;
            return EV_GOAL_POST;
        }
        b->vx = sg * (f_abs(b->vx) * 0.5f + 2.2f);
        b->vy = -b->vy * 0.35f;
        b->x = cx + sg * 0.05f;
        b->y = 0.08f;
        b->spin = 0;
        return EV_POST_OUT;
    }
    if (ax < POST_HALF) {
        if (f_abs(ch - BAR_H) < BALL_R + 0.08f) {
            if (ch >= BAR_H) {
                b->vh = f_abs(b->vh) * 0.6f + 2.5f;
                b->vy *= 0.5f;
                return EV_GOAL_BAR;
            }
            b->vy = -b->vy * 0.3f;
            b->y = 0.08f;
            b->vh = f_abs(b->vh) * 0.3f;
            b->spin = 0;
            return EV_BAR_OUT;
        }
        return ch > BAR_H ? EV_GOAL : EV_UNDER;
    }
    return cx < 0 ? EV_WIDE_L : EV_WIDE_R;
}

int ball_step(Ball *b) {
    if (!b->active) return EV_NONE;
    float px = b->x, py = b->y, ph = b->h;
    float ax = b->windX, ay = b->windY, ah = -GRAV;
    if (b->bounces == 0) {
        float hv = f_sqrt(b->vx * b->vx + b->vy * b->vy);
        if (hv > 0.5f) {
            ax += (-b->vy / hv) * b->spin;
            ay += (b->vx / hv) * b->spin;
        }
    } else {
        ax = ay = 0;
    }
    float sp = f_sqrt(b->vx * b->vx + b->vy * b->vy + b->vh * b->vh);
    float k = 0.0025f * sp;
    ax -= k * b->vx;
    ay -= k * b->vy;
    ah -= k * b->vh;
    b->vx += ax * DT;
    b->vy += ay * DT;
    b->vh += ah * DT;
    b->x += b->vx * DT;
    b->y += b->vy * DT;
    b->h += b->vh * DT;
    if (b->bounces == 0 || f_abs(b->vh) > 1) b->frame += b->frameRate;
    int ev = EV_NONE;
    if (!b->crossed && py > 0 && b->y <= 0) {
        float t = py / (py - b->y);
        float cx = px + (b->x - px) * t, ch = ph + (b->h - ph) * t;
        b->crossed = true;
        b->crossX = cx;
        b->crossH = ch;
        if (ch > 0) ev = judge_cross(b, cx, ch);
    }
    if (b->h < BALL_R) {
        if (!b->crossed) {
            b->crossed = true;
            b->crossH = -1;
            ev = EV_SHORT;
        }
        b->h = BALL_R;
        if (b->vh < 0) b->vh = -b->vh * 0.42f;
        b->vx = b->vx * 0.55f + f_rands() * 1.2f;
        b->vy *= 0.55f;
        b->bounces++;
        if (b->vh < 1.0f) b->vh = 0;
        b->frameRate *= 0.7f;
    }
    return ev;
}

float power_needed(const View *v, float windX, float windY) {
    float lo = 0, hi = 100;
    Ball t;
    for (int it = 0; it < 7; it++) {
        float mid = (lo + hi) * 0.5f;
        ball_place(&t, v);
        ball_launch(&t, v, mid, 0, 0, windX, windY);
        bool ok = false;
        for (int s = 0; s < 600; s++) {
            int ev = ball_step(&t);
            if (t.crossed) {
                ok = (ev != EV_SHORT) && t.crossH > BAR_H + 0.7f;
                break;
            }
        }
        if (ok) hi = mid;
        else lo = mid;
    }
    return hi;
}
