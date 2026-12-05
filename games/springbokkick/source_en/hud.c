// HUD / UI drawing helpers + fast full-screen and translucent-panel primitives
#include "game.h"
#include <stdio.h>
#include <string.h>
#include "art_gen.h"

#define FB_BYTES (LK_W * LK_H * 2)

void fast_copy(u16 *dst, const u16 *src) {
    dmaCopyWords(3, src, dst, FB_BYTES);
    DC_InvalidateRange(dst, FB_BYTES);
}

void fast_img(u16 *dst, const LkImage *img) {
    if (img->w == LK_W && img->h >= LK_H) fast_copy(dst, img->px);
    else lk_copy(dst, img);
}

// 50% (mode 1) or 75% (mode 2) blend of a pixel run towards a colour
static void blend_run(u16 *d, int n, u16 col, int mode) {
    if (n <= 0) return;
    u32 c;
    u32 mask;
    int sh;
    if (mode == 1) {
        c = (col >> 1) & 0x3DEF;
        mask = 0x3DEF3DEF;
        sh = 1;
    } else {
        int r = (col & 31) * 3 / 4, g = ((col >> 5) & 31) * 3 / 4, b = ((col >> 10) & 31) * 3 / 4;
        c = r | (g << 5) | (b << 10);
        mask = 0x1CE71CE7;
        sh = 2;
    }
    if (((u32)d & 2)) {
        *d = (u16)((((*d >> sh) & mask) + c) | 0x8000);
        d++;
        n--;
    }
    u32 *w = (u32 *)d;
    u32 cw = c | (c << 16);
    int nw = n >> 1;
    for (int i = 0; i < nw; i++) w[i] = (((w[i] >> sh) & mask) + cw) | 0x80008000;
    if (n & 1) {
        u16 *e = d + nw * 2;
        *e = (u16)((((*e >> sh) & mask) + c) | 0x8000);
    }
}

static void panel(u16 *fb, int x, int y, int w, int h, u16 col, int mode) {
    for (int j = 0; j < h; j++) {
        int yy = y + j;
        if (yy < 0 || yy >= LK_H) continue;
        int in = (j == 0 || j == h - 1) ? 2 : ((j == 1 || j == h - 2) ? 1 : 0);
        int x0 = x + in, x1 = x + w - in;
        if (x0 < 0) x0 = 0;
        if (x1 > LK_W) x1 = LK_W;
        blend_run(fb + yy * LK_W + x0, x1 - x0, col, mode);
    }
}

void fast_panel(u16 *fb, int x, int y, int w, int h, u16 col) { panel(fb, x, y, w, h, col, 1); }
void fast_dim(u16 *fb, int x, int y, int w, int h) { panel(fb, x, y, w, h, LK_BLACK & 0x8000, 1); }

void fast_dark(u16 *fb) {
    u32 *w = (u32 *)fb;
    for (int i = 0; i < LK_W * LK_H / 2; i++) w[i] = ((w[i] >> 2) & 0x1CE71CE7) | 0x80008000;
}

void hud_box(u16 *fb, int x, int y, int w, int h, int alpha) {
    (void)alpha;
    panel(fb, x, y, w, h, LK_RGB(2, 16, 10), 2);
    lk_fill(fb, x + 3, y, w - 6, 1, LK_GOLD);
}

void draw_pill(u16 *fb, int x, int y, int w, int h, u16 col, int alpha) { lk_round_rect(fb, x, y, w, h, h / 2, col, alpha); }

void hud_caption(u16 *fb, const char *s, int age) {
    if (!s || !s[0]) return;
    int off = 16 - age * 2;
    if (off < 0) off = 0;
    int y = 175 + off;
    for (int yy = y + 1; yy < LK_H; yy++) blend_run(fb + yy * LK_W, LK_W, LK_RGB(2, 14, 8), 2);
    lk_fill(fb, 0, y, LK_W, 1, LK_GOLD);
    lk_fill(fb, 0, y + 1, 4, LK_H - y, LK_RGB(0, 140, 80));
    int w = lk_text_w(LK_FONT_S, s);
    int x = 130 - w / 2;
    if (x < 6) x = 6;
    if (w > LK_W - 12) {   // too long for the strip: hold, then scroll left to reveal the end
        int span = w - (LK_W - 12);
        int t = (age - 40) / 2;
        if (t < 0) t = 0;
        if (t > span) t = span;
        x = 6 - t;
    }
    lk_text_sh(fb, LK_FONT_S, x, y + 2, s, LK_WHITE, LK_BLACK);
}

void thick_line(u16 *fb, int x0, int y0, int x1, int y1, u16 col) {
    lk_line(fb, x0, y0, x1, y1, col);
    lk_line(fb, x0 + 1, y0, x1 + 1, y1, col);
    lk_line(fb, x0, y0 + 1, x1, y1 + 1, col);
}

void draw_arrow(u16 *fb, int cx, int cy, float dx, float dy, int len, u16 col) {
    float L = f_sqrt(dx * dx + dy * dy);
    if (L < 0.001f || len <= 0) {
        lk_circle(fb, cx, cy, 2, col, 32);
        return;
    }
    dx /= L;
    dy /= L;
    int x0 = cx - (int)(dx * len * 0.5f), y0 = cy - (int)(dy * len * 0.5f);
    int x1 = cx + (int)(dx * len * 0.5f), y1 = cy + (int)(dy * len * 0.5f);
    thick_line(fb, x0, y0, x1, y1, col);
    float hx = -dx * 5, hy = -dy * 5;
    for (int k = 0; k < 2; k++) {
        lk_line(fb, x1 + k, y1, x1 + k + (int)(hx - dy * 3.5f), y1 + (int)(hy + dx * 3.5f), col);
        lk_line(fb, x1 + k, y1, x1 + k + (int)(hx + dy * 3.5f), y1 + (int)(hy - dx * 3.5f), col);
    }
}

void hud_text_deg(u16 *fb, int x, int y, const char *s, u16 col) {
    int w = lk_text(fb, LK_FONT_S, x + 1, y + 1, s, LK_BLACK);
    lk_text(fb, LK_FONT_S, x, y, s, col);
    lk_fill(fb, x + w + 1, y + 3, 3, 1, col);
    lk_fill(fb, x + w + 1, y + 5, 3, 1, col);
    lk_fill(fb, x + w + 1, y + 3, 1, 3, col);
    lk_fill(fb, x + w + 3, y + 3, 1, 3, col);
}

#define WBX 196
#define WBY 2
void hud_wind_static(u16 *fb, const View *v, float windX, float windY, float kmh) {
    hud_box(fb, WBX, WBY, 58, 36, 20);
    float wr = windX * v->rx + windY * v->ry;
    float wf = windX * v->fx + windY * v->fy;
    char buf[16];
    snprintf(buf, sizeof buf, "%d km/h", (int)(kmh + 0.5f));
    lk_text_csh(fb, LK_FONT_S, WBX + 22, WBY + 21, buf, kmh > 18 ? LK_RGB(255, 140, 90) : LK_WHITE, LK_BLACK);
    int cx = WBX + 46, cy = WBY + 13;
    lk_circle(fb, cx, cy, 9, LK_RGB(0, 60, 36), 32);
    lk_circle(fb, cx, cy, 8, LK_RGB(0, 30, 18), 32);
    lk_fill(fb, cx, cy - 8, 1, 3, LK_RGB(120, 160, 140));
    if (kmh >= 1) draw_arrow(fb, cx, cy, wr, -wf, 13, LK_GOLD);
    else lk_circle(fb, cx, cy, 2, LK_GOLD, 32);
}

void hud_wind_anim(u16 *fb, const View *v, float windX, float windY, float kmh) {
    float wr = windX * v->rx + windY * v->ry;
    int fr;
    if (kmh < 3) fr = 4;
    else {
        int spd = kmh > 20 ? 3 : (kmh > 10 ? 5 : 8);
        fr = (lk_frame / spd) & 3;
    }
    lk_blit_ex(fb, &imPennant, fr * 24, 0, 24, 18, WBX + 2, WBY + 3, wr < 0 ? LK_FLIPX : 0);
}

void hud_wind(u16 *fb, const View *v, float windX, float windY, float kmh) {
    hud_wind_static(fb, v, windX, windY, kmh);
    hud_wind_anim(fb, v, windX, windY, kmh);
}

static const signed char starPts[20] = {0, -6, 2, -2, 6, -2, 3, 1, 4, 6, 0, 3, -4, 6, -3, 1, -6, -2, -2, -2};

static void star(u16 *fb, int cx, int cy, u16 col, int scale) {
    int px[10], py[10];
    for (int i = 0; i < 10; i++) {
        px[i] = cx * 16 + starPts[i * 2] * scale * 16 / 6;
        py[i] = cy * 16 + starPts[i * 2 + 1] * scale * 16 / 6;
    }
    int r = scale + 1;
    for (int y = cy - r; y <= cy + r; y++)
        for (int x = cx - r; x <= cx + r; x++) {
            int X = x * 16 + 8, Y = y * 16 + 8;
            bool in = false;
            for (int i = 0, j = 9; i < 10; j = i++) {
                if (((py[i] > Y) != (py[j] > Y)) && (X < (px[j] - px[i]) * (Y - py[i]) / (py[j] - py[i]) + px[i])) in = !in;
            }
            if (in && x >= 0 && x < LK_W && y >= 0 && y < LK_H) fb[y * LK_W + x] = col;
        }
}

void draw_stars(u16 *fb, int cx, int y, int n, int of) {
    int sp = 26;
    int x0 = cx - (of - 1) * sp / 2;
    for (int i = 0; i < of; i++) {
        star(fb, x0 + i * sp, y, LK_BLACK, 12);
        star(fb, x0 + i * sp, y - 1, i < n ? LK_GOLD : LK_RGB(70, 80, 76), 11);
        if (i < n) star(fb, x0 + i * sp - 2, y - 3, LK_GOLD_L, 4);
    }
}

#define RAD_S 2.5714f
void radar_pos(float X, float Y, int *px, int *py) {
    *px = 38 + (int)((X + 35.0f) * RAD_S);
    *py = 8 + (int)((Y + 10.0f) * RAD_S);
}

void draw_radar(u16 *fb, const View *v, Ball *b, float aimDeg, bool showAim) {
    (void)b;
    fast_img(fb, &imRadar);
    int sx, sy;
    radar_pos(v->kx, v->ky, &sx, &sy);
    if (showAim) {
        float a = aimDeg * F_DEG;
        float c = f_cos(a), s = f_sin(a);
        float dx = v->fx * c + v->rx * s, dy = v->fy * c + v->ry * s;
        float L = f_sqrt(v->kx * v->kx + v->ky * v->ky) + 6;
        for (float t = 3; t < L; t += 2.2f) {
            int px, py;
            radar_pos(v->kx + dx * t, v->ky + dy * t, &px, &py);
            if (px > 37 && px < RAD_X1 - 4) lk_fill(fb, px, py, 1, 1, LK_GOLD_L);
        }
    }
    lk_circle(fb, sx, sy, 4, LK_BLACK, 32);
    lk_circle(fb, sx, sy, 3, LK_GOLD, 32);
    lk_fill(fb, sx - 1, sy - 1, 2, 1, LK_WHITE);
}

// green & gold menu button without per-pixel alpha (fast)
void fast_button(u16 *fb, int x, int y, int w, int h, const char *label, bool selected) {
    if (selected) {
        lk_round_rect(fb, x - 2, y - 2, w + 4, h + 4, h / 2 + 2, LK_GOLD, 32);
        lk_round_rect(fb, x, y, w, h, h / 2, LK_GREEN, 32);
        lk_round_rect(fb, x + 3, y + 2, w - 6, h / 2 - 2, h / 4, LK_RGB(40, 150, 100), 32);
        lk_text_csh(fb, LK_FONT_M, x + w / 2, y + (h - lk_font_h(LK_FONT_M)) / 2 + 1, label, LK_GOLD_L, LK_GREEN_D);
    } else {
        panel(fb, x, y, w, h, LK_RGB(2, 16, 10), 2);
        lk_fill(fb, x + 6, y, w - 12, 1, LK_RGB(150, 120, 30));
        lk_text_csh(fb, LK_FONT_M, x + w / 2, y + (h - lk_font_h(LK_FONT_M)) / 2 + 1, label, LK_WHITE, LK_BLACK);
    }
}

void fast_menu_draw(u16 *fb, LkMenu *m) {
    for (int i = 0; i < m->n; i++) fast_button(fb, m->x, m->y + i * (m->h + m->gap), m->w, m->h, m->items[i], i == m->sel);
}
