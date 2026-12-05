// Lekker Engine - How to Play kit (see lk_howto.h)
#include "lk_howto.h"
#include <stdio.h>
#include <string.h>

static void ring(u16 *fb, int cx, int cy, int r, u16 col) {
    // 1px circle outline (midpoint)
    int x = r, y = 0, err = 1 - r;
    col |= 0x8000;
    while (x >= y) {
        int pts[8][2] = {{x, y}, {y, x}, {-y, x}, {-x, y}, {-x, -y}, {-y, -x}, {y, -x}, {x, -y}};
        for (int i = 0; i < 8; i++) {
            int px = cx + pts[i][0], py = cy + pts[i][1];
            if (px >= 0 && px < LK_W && py >= 0 && py < LK_H) fb[py * LK_W + px] = col;
        }
        y++;
        if (err < 0) err += 2 * y + 1;
        else { x--; err += 2 * (y - x) + 1; }
    }
}

void lk_hp_button(u16 *fb, int cx, int cy, char label, bool pressed) {
    u16 col = LK_GREY;
    switch (label) {
    case 'A': col = LK_RED; break;
    case 'B': col = LK_GOLD; break;
    case 'X': col = LK_RGB(40, 110, 230); break;
    case 'Y': col = LK_GREEN; break;
    }
    int r = 13, dy = pressed ? 2 : 0;
    if (pressed) {
        lk_circle(fb, cx, cy + 1, r + 5, LK_GOLD_L, 10);
        lk_circle(fb, cx, cy + 1, r + 3, LK_GOLD_L, 14);
    }
    lk_circle(fb, cx, cy + 3, r, LK_BLACK, 32);                 // base / shadow
    lk_circle(fb, cx, cy + dy, r, LK_RGB(20, 20, 20), 32);
    lk_circle(fb, cx, cy + dy, r - 1, col, 32);
    lk_circle(fb, cx - 3, cy - 4 + dy, r - 6, LK_WHITE, 9);       // gloss
    char s[2] = {label, 0};
    lk_text_c(fb, LK_FONT_M, cx + 1, cy - 8 + dy + 1, s, LK_BLACK);
    lk_text_c(fb, LK_FONT_M, cx, cy - 8 + dy, s, LK_WHITE);
}

void lk_hp_shoulder(u16 *fb, int cx, int cy, const char *label, bool pressed) {
    int w = lk_text_w(LK_FONT_S, label) + 16, h = 18, dy = pressed ? 2 : 0;
    int x = cx - w / 2, y = cy - h / 2;
    if (pressed) lk_round_rect(fb, x - 3, y - 3, w + 6, h + 6, 12, LK_GOLD_L, 14);
    lk_round_rect(fb, x, y + 3, w, h, 9, LK_BLACK, 32);
    lk_round_rect(fb, x, y + dy, w, h, 9, LK_RGB(20, 20, 20), 32);
    lk_round_rect(fb, x + 1, y + 1 + dy, w - 2, h - 2, 8, pressed ? LK_RGB(90, 90, 96) : LK_RGB(66, 66, 72), 32);
    lk_text_c(fb, LK_FONT_S, cx, y + 3 + dy, label, LK_WHITE);
}

void lk_hp_dpad(u16 *fb, int cx, int cy, int lit) {
    int a = 9, b = 27;   // arm half-width, half-length
    lk_round_rect(fb, cx - b, cy - a + 3, 2 * b, 2 * a, 4, LK_BLACK, 32);
    lk_round_rect(fb, cx - a, cy - b + 3, 2 * a, 2 * b, 4, LK_BLACK, 32);
    lk_round_rect(fb, cx - b, cy - a, 2 * b, 2 * a, 4, LK_RGB(20, 20, 20), 32);
    lk_round_rect(fb, cx - a, cy - b, 2 * a, 2 * b, 4, LK_RGB(20, 20, 20), 32);
    lk_fill(fb, cx - b + 1, cy - a + 1, 2 * b - 2, 2 * a - 2, LK_RGB(62, 62, 68));
    lk_fill(fb, cx - a + 1, cy - b + 1, 2 * a - 2, 2 * b - 2, LK_RGB(62, 62, 68));
    struct { int bit, x, y, w, h; } arm[4] = {
        {LK_HP_UP, cx - a + 1, cy - b + 1, 2 * a - 2, b - a},
        {LK_HP_DOWN, cx - a + 1, cy + a, 2 * a - 2, b - a - 1},
        {LK_HP_LEFT, cx - b + 1, cy - a + 1, b - a, 2 * a - 2},
        {LK_HP_RIGHT, cx + a, cy - a + 1, b - a - 1, 2 * a - 2}};
    for (int i = 0; i < 4; i++)
        if (lit & arm[i].bit) {
            lk_fill(fb, arm[i].x, arm[i].y, arm[i].w, arm[i].h, LK_GOLD);
            lk_fill_alpha(fb, arm[i].x - 2, arm[i].y - 2, arm[i].w + 4, arm[i].h + 4, LK_GOLD_L, 8);
        }
    // little triangles
    lk_fill(fb, cx - 1, cy - b + 5, 3, 2, LK_WHITE);
    lk_fill(fb, cx - 1, cy + b - 7, 3, 2, LK_WHITE);
    lk_fill(fb, cx - b + 5, cy - 1, 2, 3, LK_WHITE);
    lk_fill(fb, cx + b - 7, cy - 1, 2, 3, LK_WHITE);
}

void lk_hp_stylus(u16 *fb, int x, int y, bool down) {
    if (down) {
        lk_circle(fb, x, y, 6, LK_GOLD_L, 14);
        ring(fb, x, y, 7, LK_GOLD);
    }
    // chunky pen body from the tip up-right: dark outline, white barrel, green cap
    for (int k = -4; k <= 4; k++) {   // outline
        lk_line(fb, x + 3 + k, y - 4 - (k > 0 ? 0 : -k) / 2, x + 26 + k, y - 34 - (k > 0 ? 0 : -k) / 2, LK_BLACK);
    }
    for (int k = -3; k <= 3; k++) {   // barrel with a little shading
        u16 c = k < -1 ? LK_RGB(255, 255, 255) : (k < 2 ? LK_RGB(225, 228, 232) : LK_RGB(170, 174, 182));
        lk_line(fb, x + 4 + k, y - 5, x + 25 + k, y - 33, c);
    }
    for (int k = -3; k <= 3; k++) lk_line(fb, x + 19 + k, y - 25, x + 26 + k, y - 34, LK_GREEN);   // cap
    lk_line(fb, x + 16, y - 24, x + 24, y - 24, LK_GOLD);
    // tip
    lk_line(fb, x, y, x + 4, y - 5, LK_BLACK);
    lk_line(fb, x + 1, y, x + 5, y - 5, LK_BLACK);
    lk_line(fb, x, y - 1, x + 4, y - 6, LK_RGB(90, 90, 96));
    lk_fill(fb, x - 1, y - 1, 3, 3, LK_BLACK);
}

void lk_hp_tap(u16 *fb, int x, int y, int age) {
    if (age < 0 || age > 24) return;
    ring(fb, x, y, 4 + age, LK_GOLD_L);
    if (age > 4) ring(fb, x, y, age - 2, LK_WHITE);
}

void lk_hp_arrow(u16 *fb, int x0, int y0, int x1, int y1, u16 col) {
    int dx = x1 - x0, dy = y1 - y0;
    int len = 0;
    while ((len + 1) * (len + 1) <= dx * dx + dy * dy) len++;
    if (len < 4) return;
    for (int s = 0; s < len - 6; s += 6) {
        int ax = x0 + dx * s / len, ay = y0 + dy * s / len;
        int bx = x0 + dx * (s + 3) / len, by = y0 + dy * (s + 3) / len;
        lk_line(fb, ax, ay, bx, by, col);
        lk_line(fb, ax + 1, ay, bx + 1, by, col);
    }
    // head
    int ux = dx * 256 / len, uy = dy * 256 / len;
    int hx = x1 - (ux * 7 >> 8), hy = y1 - (uy * 7 >> 8);
    int px = -uy * 5 >> 8, py = ux * 5 >> 8;
    lk_line(fb, x1, y1, hx + px, hy + py, col);
    lk_line(fb, x1, y1, hx - px, hy - py, col);
    lk_line(fb, x1 + 1, y1, hx + px + 1, hy + py, col);
    lk_line(fb, x1 + 1, y1, hx - px + 1, hy - py, col);
}

void lk_hp_trail(u16 *fb, const int *xs, const int *ys, int n, u16 col) {
    for (int i = 1; i < n; i++) {
        int a = 8 + (24 * i) / n;
        u16 c = lk_blend(col, LK_BLACK, a);
        lk_line(fb, xs[i - 1], ys[i - 1], xs[i], ys[i], c);
        lk_line(fb, xs[i - 1] + 1, ys[i - 1], xs[i] + 1, ys[i], c);
        if (i > n / 2) lk_line(fb, xs[i - 1], ys[i - 1] + 1, xs[i], ys[i] + 1, c);
    }
}

void lk_hp_header(u16 *fb, const char *game, int page, int pages) {
    lk_fill(fb, 0, 0, LK_W, 17, LK_GREEN_D);
    lk_fill(fb, 0, 17, LK_W, 1, LK_GOLD);
    char buf[48];
    snprintf(buf, sizeof buf, LK_TR("HOW TO PLAY  %d/%d"), page + 1, pages);
    int bw = lk_text_w(LK_FONT_S, buf);
    if (lk_text_w(LK_FONT_S, game) + bw + 18 <= LK_W) lk_text(fb, LK_FONT_S, 6, 2, game, LK_GOLD_L);
    lk_text(fb, LK_FONT_S, LK_W - 6 - bw, 2, buf, LK_WHITE);
}

void lk_hp_caption(u16 *fb, int y, const char *l1, const char *l2) {
    int h = l2 && l2[0] ? 44 : 26;
    lk_round_rect(fb, 6, y, LK_W - 12, h, 10, LK_BLACK, 20);
    lk_round_rect(fb, 6, y, LK_W - 12, 1, 0, LK_GOLD, 24);
    lk_text_ol(fb, LK_FONT_M, LK_W / 2, y + 5, l1, LK_GOLD_L, LK_BLACK);
    if (l2 && l2[0]) lk_text_ol(fb, LK_FONT_M, LK_W / 2, y + 24, l2, LK_WHITE, LK_BLACK);
}

void lk_hp_or(u16 *fb, int cx, int cy) {
    lk_round_rect(fb, cx - 11, cy - 8, 22, 16, 8, LK_BLACK, 22);
    lk_text_c(fb, LK_FONT_S, cx, cy - 7, LK_TR("or"), LK_GOLD_L);
}

void lk_hp_nav(u16 *fb, int page, int pages) {
    lk_fill_alpha(fb, 0, 168, LK_W, 24, LK_BLACK, 20);
    lk_fill(fb, 0, 168, LK_W, 1, LK_GOLD);
    if (page > 0) {
        lk_round_rect(fb, 4, 171, 58, 18, 9, LK_GREEN_D, 32);
        lk_text_c(fb, LK_FONT_S, 33, 173, LK_TR("< Prev"), LK_WHITE);
    }
    lk_round_rect(fb, 194, 171, 58, 18, 9, LK_GREEN, 32);
    lk_round_rect(fb, 194, 171, 58, 1, 0, LK_GOLD, 32);
    lk_text_c(fb, LK_FONT_S, 223, 173, page < pages - 1 ? LK_TR("Next >") : LK_TR("Done"), LK_GOLD_L);
    for (int i = 0; i < pages; i++) {
        int x = 128 - pages * 5 + i * 10;
        if (i == page) lk_round_rect(fb, x - 1, 176, 8, 6, 3, LK_GOLD, 32);
        else lk_round_rect(fb, x, 177, 5, 4, 2, LK_GREY, 32);
    }
    lk_text_c(fb, LK_FONT_S, 128, 158, LK_TR("B: back"), LK_RGB(190, 200, 190));
}

int lk_hp_input(int *page, int pages, int *t) {
    bool prev = (lk_down & (KEY_LEFT | KEY_L)) || lk_tap_in(0, 168, 70, 24);
    bool next = (lk_down & (KEY_RIGHT | KEY_R | KEY_A)) || lk_tap_in(186, 168, 70, 24);
    if (lk_down & (KEY_B | KEY_START)) { lk_ui_back(); return -1; }
    if (prev && *page > 0) { (*page)--; *t = 0; lk_ui_move(); }
    else if (next) {
        if (*page < pages - 1) { (*page)++; *t = 0; lk_ui_move(); }
        else { lk_ui_select(); return -1; }
    }
    return 0;
}

int lk_hp_ease(int t, int n) {
    if (t <= 0) return 0;
    if (t >= n) return 256;
    int u = (t << 8) / n;
    return u < 128 ? (2 * u * u) >> 8 : 256 - ((2 * (256 - u) * (256 - u)) >> 8);
}

int lk_hp_lerp(int a, int b, int t256) { return a + ((b - a) * t256 >> 8); }

int lk_hp_phase(int t, int len, int *local) {
    (void)len;
    *local = t;
    return 0;
}
