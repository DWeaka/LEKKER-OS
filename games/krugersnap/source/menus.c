// Lekker Kruger Snap - title, menus, how to play, album, high scores, results
#include "ks.h"

static void fade_step(int f) {
    if (f <= 12) lk_brightness(-16 + f * 16 / 12);
}

static bool back_pressed(void) { return (lk_down & KEY_B) != 0; }

static void small_button(u16 *fb, int x, int y, int w, int h, const char *label, bool hi) {
    lk_round_rect(fb, x, y, w, h, h / 2, hi ? LK_GREEN : LK_RGB(60, 44, 26), 32);
    lk_round_rect(fb, x + 2, y + 1, w - 4, h / 2 - 1, h / 4, LK_WHITE, 6);
    lk_text_csh(fb, LK_FONT_S, x + w / 2, y + (h - 11) / 2, label, hi ? LK_GOLD_L : LK_WHITE, LK_BLACK);
}

static void title_text(u16 *fb, const char *s) {
    lk_text_ol(fb, LK_FONT_L, 128, 12, s, LK_RGB(250, 240, 210), LK_RGB(70, 46, 20));
}

// fit a sprite into a box (scaled, keeping aspect), optionally as a silhouette
static void sprite_fit(u16 *fb, int sp, int frame, int far, int bx, int by, int bw, int bh, bool sil, int maxScale256) {
    LkImage im = spr(sp, frame, far);
    int s = lk_min(bw * 256 / im.w, bh * 256 / im.h);
    if (s > maxScale256) s = maxScale256;
    int w = im.w * s / 256, h = im.h * s / 256;
    int x = bx + (bw - w) / 2, y = by + bh - h;
    if (sil) blit_sil(fb, &im, 0, 0, im.w, im.h, x, y, w, h, LK_RGB(70, 60, 48));
    else lk_blit_scaled(fb, &im, 0, 0, im.w, im.h, x, y, w, h, 0);
}

// ---------------------------------------------------------------- how to play (animated demos)
static u16 demoPhoto[96 * 80];

static void stage(u16 *t, int cam, int drive) {
    ks_copy(t, &IMG_SKY[drive]);
    layer_wrap_rle(t, &IMG_HILLS[drive == DRIVE_MORNING ? 0 : 1], (cam * 31) >> 8, 66);
    layer_wrap_rle(t, &IMG_TREES, (cam * 90) >> 8, 18);
    ground_rows(t, &IMG_GROUND, cam);
    layer_wrap_rle(t, &IMG_BUSHES, (cam * 179) >> 8, 141 - BUSH_H);
}

static void put(u16 *t, int sp, int fr, int far, int fx, int fy, int flip) {
    LkImage im = spr(sp, fr, far);
    const s16 *m = spr_meta(sp, fr, far);
    int x = flip ? fx - (im.w - 1 - m[0]) : fx - m[0];
    shadow_ellipse(t, fx, fy, im.w * 3 / 8, far ? 1 : 2);
    blit_rle(t, &im, x, fy - m[1], flip);
}

static void icon_btn(u16 *b, int cx, int cy, const char *l, bool pressed, u16 col) {
    int o = pressed ? 2 : 0;
    if (pressed) lk_circle(b, cx, cy + o, 17, LK_GOLD, 32);
    lk_circle(b, cx, cy + 2, 14, LK_RGB(30, 24, 18), 32);
    lk_circle(b, cx, cy + o, 13, pressed ? lk_blend(col, LK_WHITE, 20) : col, 32);
    lk_circle(b, cx - 4, cy - 5 + o, 4, LK_WHITE, 8);
    lk_text_ol(b, LK_FONT_M, cx, cy - 8 + o, l, LK_WHITE, LK_BLACK);
}

static void icon_shoulder(u16 *b, int x, int y, const char *l, bool pressed) {
    lk_round_rect(b, x, y + 2, 40, 18, 7, LK_RGB(30, 24, 18), 32);
    lk_round_rect(b, x, y + (pressed ? 2 : 0), 40, 18, 7, pressed ? LK_GOLD : LK_RGB(120, 120, 128), 32);
    lk_text_ol(b, LK_FONT_M, x + 20, y + (pressed ? 2 : 0), l, LK_WHITE, LK_BLACK);
}

static void icon_dpad(u16 *b, int cx, int cy, int lit) {  // lit: 0 none 1 left 2 right 3 up 4 down
    lk_fill(b, cx - 7, cy - 21, 14, 42, LK_RGB(30, 24, 18));
    lk_fill(b, cx - 21, cy - 7, 42, 14, LK_RGB(30, 24, 18));
    lk_fill(b, cx - 6, cy - 20, 12, 40, LK_RGB(90, 90, 98));
    lk_fill(b, cx - 20, cy - 6, 40, 12, LK_RGB(90, 90, 98));
    u16 g = LK_GOLD;
    if (lit == 1) lk_fill(b, cx - 20, cy - 6, 13, 12, g);
    if (lit == 2) lk_fill(b, cx + 7, cy - 6, 13, 12, g);
    if (lit == 3) lk_fill(b, cx - 6, cy - 20, 12, 13, g);
    if (lit == 4) lk_fill(b, cx - 6, cy + 7, 12, 13, g);
}

static void icon_stylus(u16 *b, int x, int y, bool down) {  // tip at (x,y)
    if (down) { lk_circle(b, x, y, 6, LK_WHITE, 14); lk_circle(b, x, y, 2, LK_WHITE, 32); }
    for (int k = -1; k <= 1; k++) lk_line(b, x + 2 + k, y - 3, x + 22 + k, y - 30, LK_RGB(40, 40, 46));
    lk_line(b, x, y, x + 3, y - 4, LK_RGB(40, 40, 46));
    lk_line(b, x + 13, y - 16, x + 22, y - 29, LK_GOLD);
}

static void flash_region(u16 *t, int rx, int ry, int w, int h, int k) {  // k frames since the snap
    if (k < 3) lk_fill(t, rx, ry, w, h, LK_WHITE);
    else if (k < 10) lk_fill_alpha(t, rx, ry, w, h, LK_WHITE, (10 - k) * 4);
}

static void grab_photo(int rx, int ry) {
    for (int y = 0; y < 80; y++) memcpy(demoPhoto + y * 96, lk_top + (ry + y) * LK_W + rx, 96 * 2);
}

static void demo_polaroid(u16 *t, int x, int y, int stars, const char *pts) {
    lk_fill(t, x + 3, y + 3, 76, 76, LK_RGB(30, 24, 18));
    lk_fill(t, x, y, 76, 76, LK_RGB(250, 248, 240));
    LkImage im = {96, 80, demoPhoto};
    lk_blit_scaled(t, &im, 0, 0, 96, 80, x + 4, y + 4, 68, 56, 0);
    for (int i = 0; i < 5; i++) {
        LkImage *st = i < stars ? &IMG_STAR_ON : &IMG_STAR_OFF;
        lk_blit_scaled(t, st, 0, 0, st->w, st->h, x + 3 + i * 9, y + 63, 9, 9, 0);
    }
    lk_text(t, LK_FONT_S, x + 49, y + 62, pts, LK_GREEN);
}

static int ease(int t, int n) {
    if (t <= 0) return 0;
    if (t >= n) return 256;
    int u = t * 256 / n;
    return u * u * (768 - 2 * u) >> 16;
}

static void bakkie(u16 *b, int x, int y) {
    lk_round_rect(b, x, y, 34, 12, 3, LK_RGB(0, 100, 60), 32);
    lk_fill(b, x + 4, y - 7, 22, 2, LK_RGB(60, 60, 60));
    lk_fill(b, x + 6, y - 6, 2, 6, LK_RGB(60, 60, 60));
    lk_fill(b, x + 22, y - 6, 2, 6, LK_RGB(60, 60, 60));
    lk_fill(b, x + 26, y + 2, 7, 4, LK_RGB(170, 210, 230));
    lk_circle(b, x + 7, y + 12, 4, LK_BLACK, 32);
    lk_circle(b, x + 27, y + 12, 4, LK_BLACK, 32);
    lk_circle(b, x + 7, y + 12, 1, LK_GREY, 32);
    lk_circle(b, x + 27, y + 12, 1, LK_GREY, 32);
}

static void howto(void) {
    int page = 0, f = 0, t = 0, camd = 0;
    const int N = 7;
    const char *TITLES[7] = {LK_TR("THE GOAL"), LK_TR("AIM"), "SNAP!", LK_TR("DRIVE"), LK_TR("SCORE BIG"), LK_TR("NIGHT DRIVE"), LK_TR("RANGER TIPS")};
    const char *L1[7] = {LK_TR("Snap lekker animal photos"), LK_TR("Drag on the viewfinder"), LK_TR("Tap SNAP or press A"), LK_TR("L / R or tap the gears"),
                                LK_TR("Big, centred, in action!"), LK_TR("The spotlight follows you"), LK_TR("Find all 15 species")};
    const char *L2[7] = {LK_TR("24 shots - best photos win"), LK_TR("or use the D-pad to aim"), LK_TR("B zooms in: 2x or 3x"), LK_TR("STOP for sharp photos"),
                                LK_TR("Rare animals score most"), LK_TR("Look for glowing eyes!"), LK_TR("Big Five = a badge!")};
    u32 lastV = ks_vbl;
    bool flashed = false;
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        u32 now = ks_vbl;
        int steps = lk_clamp((int)(now - lastV), 1, 3);
        lastV = now;
        t += steps;
        int op = page;
        if ((lk_down & (KEY_RIGHT | KEY_R | KEY_A)) || lk_tap_in(176, 162, 72, 24)) {
            if (page < N - 1) page++;
            else { lk_ui_back(); break; }
        }
        if ((lk_down & (KEY_LEFT | KEY_L)) || lk_tap_in(8, 162, 72, 24)) { if (page > 0) page--; }
        if (back_pressed() || lk_tap_in(92, 162, 72, 24)) { lk_ui_back(); break; }
        if (op != page) { lk_ui_move(); t = 0; flashed = false; }
        u16 *T = lk_top, *B = lk_bot;
        ks_copy(B, &IMG_MENUBG);
        int cyc;
        switch (page) {
        case 0: {  // goal: impala walks in, reticle locks, snap, polaroid result
            cyc = t % 240;
            stage(T, 900, DRIVE_AFTERNOON);
            int ix = 60 + cyc / 3;
            put(T, SP_ZEBRA, 0, 1, 200, 128, 1);
            put(T, SP_IMPALA, (cyc / 11) & 1, 0, ix, 172, 0);
            layer_wrap_rle(T, &IMG_GRASS, 1125, 192 - IMG_GRASS.h);
            int rx = lk_clamp(ix - 48, 0, 160), ry = 104;
            if (cyc >= 100 && !flashed) { grab_photo(rx, ry); flashed = true; play(S_SHUTTER); }
            if (cyc < 100) flashed = false;
            bracket(T, rx, ry, 96, 80, 9, cyc > 70 ? LK_RGB(90, 240, 120) : LK_WHITE);
            if (cyc >= 100) flash_region(T, rx, ry, 96, 80, cyc - 100);
            if (cyc > 115) demo_polaroid(T, 256 - lk_min(90, (cyc - 115) * 6), 30, lk_clamp((cyc - 125) / 8, 0, 4), "+180");
            lk_round_rect(B, 24, 54, 70, 88, 8, LK_RGB(170, 190, 120), 32);
            lk_text_c(B, LK_FONT_S, 59, 58, "FILM", LK_RGB(50, 70, 30));
            lk_text_c(B, LK_FONT_XL, 59, 80, "24", LK_RGB(30, 50, 24));
            draw_stars(B, 112, 62, lk_clamp(cyc / 30, 0, 5), 5);
            lk_text(B, LK_FONT_M, 120, 82, LK_TR("= points!"), LK_RGB(60, 40, 20));
            lk_blit(B, &IMG_BADGE, 150, 104);
            break;
        }
        case 1: {  // aim: stylus drags the reticle onto a lion, d-pad lights in sync
            cyc = t % 200;
            stage(T, 300, DRIVE_AFTERNOON);
            put(T, SP_LION, 0, 0, 184, 172, 1);
            layer_wrap_rle(T, &IMG_GRASS, 375, 192 - IMG_GRASS.h);
            int e = ease(cyc - 30, 90);
            int rcx = 60 + (124 * e >> 8), rcy = 148 - (6 * e >> 8);
            int rx = lk_clamp(rcx - 48, 0, 160), ry = lk_clamp(rcy - 40, 22, 112);
            LkImage top = {LK_W, LK_H, lk_top};
            lk_fill(B, 18, 48, 132, 108, LK_RGB(30, 24, 18));
            lk_blit_scaled(B, &top, rx, ry, 96, 80, 20, 50, 128, 104, 0);
            bracket(B, 66, 84, 36, 34, 6, e >= 256 ? LK_RGB(90, 240, 120) : LK_WHITE);
            bool drag = cyc > 30 && cyc < 120;
            icon_stylus(B, drag ? 110 - (60 * e >> 8) : 110, 128, drag);
            icon_dpad(B, 204, 100, drag ? 2 : 0);
            bracket(T, rx, ry, 96, 80, 9, e >= 256 ? LK_RGB(90, 240, 120) : LK_WHITE);
            break;
        }
        case 2: {  // snap: elephant locked, shutter + A pulse, flash, polaroid
            cyc = t % 180;
            stage(T, 1500, DRIVE_MORNING);
            put(T, SP_ELEPHANT, cyc > 60 && cyc < 130 ? 2 : 0, 0, 128, 172, 0);
            layer_wrap_rle(T, &IMG_GRASS, 1875, 192 - IMG_GRASS.h);
            int rx = 80, ry = 104;
            if (cyc >= 80 && !flashed) { grab_photo(rx, ry); flashed = true; play(S_SHUTTER); }
            if (cyc < 80) flashed = false;
            bracket(T, rx, ry, 96, 80, 9, LK_RGB(90, 240, 120));
            if (cyc >= 80) flash_region(T, rx, ry, 96, 80, cyc - 80);
            if (cyc > 95) demo_polaroid(T, 256 - lk_min(86, (cyc - 95) * 6), 28, 5, "+330");
            bool pr = cyc >= 76 && cyc < 90;
            int o = pr ? 2 : 0;
            lk_circle(B, 64, 100, 30, LK_RGB(200, 200, 206), 32);
            lk_circle(B, 64, 100 + o, 25, pr ? LK_RGB(150, 20, 20) : LK_RGB(210, 44, 40), 32);
            lk_text_ol(B, LK_FONT_M, 64, 92 + o, "SNAP", LK_WHITE, LK_RGB(110, 20, 20));
            lk_text(B, LK_FONT_M, 106, 92, LK_TR("or"), LK_RGB(60, 40, 20));
            icon_btn(B, 154, 100, "A", pr, LK_RGB(200, 60, 50));
            bool zb = (cyc % 90) > 40 && (cyc % 90) < 52;
            icon_btn(B, 210, 100, "B", zb, LK_RGB(80, 80, 90));
            lk_text_c(B, LK_FONT_S, 210, 120, LK_TR("zoom"), LK_RGB(60, 40, 20));
            break;
        }
        case 3: {  // drive: gears cycle, the scene scrolls, the bakkie moves
            cyc = t % 400;
            int g = cyc < 100 ? 1 : (cyc < 200 ? 2 : (cyc < 300 ? 3 : 0));
            static const int sp[4] = {0, 1, 3, 6};
            camd += sp[g] * steps;
            stage(T, camd, DRIVE_AFTERNOON);
            put(T, SP_GIRAFFE, (camd / 12) & 1, 1, 560 - ((camd * 150 / 256) % 700), 128, 0);
            put(T, SP_WARTHOG, (t / 7) & 1, 0, 520 - (camd % 640), 172, 1);
            layer_wrap_rle(T, &IMG_GRASS, camd * 5 / 4, 192 - IMG_GRASS.h);
            const char *GL[4] = {"STOP", LK_TR("SLOW"), LK_TR("DRIVE"), LK_TR("FAST")};
            for (int i = 0; i < 4; i++) {
                int x = 24 + i * 52;
                lk_round_rect(B, x, 52, 48, 22, 8, i == g ? LK_GOLD : LK_RGB(40, 40, 44), 32);
                lk_text_c(B, LK_FONT_M, x + 24, 54, GL[i], i == g ? LK_GREEN_D : LK_GREY);
            }
            lk_fill(B, 20, 126, 216, 2, LK_RGB(120, 90, 50));
            for (int k = 0; k < 9; k++) lk_fill(B, 20 + ((k * 27 - camd / 2) % 216 + 216) % 216, 131, 10, 2, LK_RGB(150, 120, 70));
            bakkie(B, 111, 110 - (g == 3 ? (t & 2) / 2 : 0));
            int chg = cyc % 100;
            icon_shoulder(B, 22, 88, "L", g == 0 && chg < 14);
            icon_shoulder(B, 194, 88, "R", g != 0 && chg < 14);
            if (g >= 2) lk_text_ol(B, LK_FONT_S, 128, 84, g == 3 ? LK_TR("SHAKY = blurry!") : LK_TR("a bit shaky"), LK_RGB(255, 120, 90), LK_BLACK);
            else lk_text_ol(B, LK_FONT_S, 128, 84, LK_TR("steady = sharp"), LK_RGB(140, 255, 160), LK_BLACK);
            break;
        }
        case 4: {  // score: leaping impala with bonus pop-ups + species values
            cyc = t % 200;
            stage(T, 2200, DRIVE_AFTERNOON);
            int ph = cyc % 50;
            int yoff = ph < 32 ? -(lk_isin(ph * 64) * 14) / 4096 : 0;
            put(T, SP_IMPALA, ph < 30 ? 2 : 0, 0, 128, 172 + yoff, 0);
            layer_wrap_rle(T, &IMG_GRASS, 2750, 192 - IMG_GRASS.h);
            bracket(T, 80, 104, 96, 80, 9, LK_RGB(90, 240, 120));
            if (cyc > 40) lk_text_ol(T, LK_FONT_M, 128, 32, LK_TR("Leaping!  x1.6"), LK_GOLD_L, LK_BLACK);
            if (cyc > 80) lk_text_ol(T, LK_FONT_M, 128, 52, LK_TR("Spotted first!  x1.5"), LK_GOLD_L, LK_BLACK);
            if (cyc > 120) lk_text_ol(T, LK_FONT_L, 128, 72, "+190", LK_RGB(140, 255, 160), LK_BLACK);
            static const int SL[3] = {SP_LEOPARD, SP_RHINO, SP_IMPALA};
            for (int i = 0; i < 3; i++) {
                int x = 22 + i * 76;
                bool hi = (t / 50) % 3 == i;
                lk_round_rect(B, x - 2, 50, 72, 92, 8, hi ? LK_GOLD : LK_RGB(250, 246, 232), 32);
                lk_round_rect(B, x, 52, 68, 88, 7, LK_RGB(250, 246, 232), 32);
                sprite_fit(B, SL[i], 0, 0, x + 4, 56, 60, 44, false, 256);
                char b[12];
                snprintf(b, sizeof b, "%d", SPECIES[SL[i]].value);
                lk_text_c(B, LK_FONT_M, x + 34, 104, b, LK_GREEN);
                lk_text_c(B, LK_FONT_S, x + 34, 122, SPECIES[SL[i]].rare ? LK_TR("RARE!") : LK_TR("common"), SPECIES[SL[i]].rare ? LK_RED : LK_RGB(100, 90, 80));
            }
            break;
        }
        case 5: {  // night: the spotlight sweeps across and finds the leopard's eyes
            cyc = t % 240;
            memset(T, 0, LK_W * 112 * 2);
            layer_wrap_rle(T, &IMG_HILLS[1], 70, 66);
            layer_wrap_rle(T, &IMG_TREES, 200, 18);
            ground_rows(T, &IMG_GROUND, 600);
            layer_wrap_rle(T, &IMG_BUSHES, 400, 141 - BUSH_H);
            put(T, SP_KUDU, 0, 1, 60, 128, 0);
            put(T, SP_LEOPARD, 2, 0, 190, 172, 1);
            layer_wrap_rle(T, &IMG_GRASS, 750, 192 - IMG_GRASS.h);
            int e = ease(cyc - 20, 120);
            int sx = 50 + (140 * e >> 8), sy = 140;
            night_pass(T, &IMG_SKY[2], sx, sy, 56);
            if (e < 200 && (t % 90) >= 6) {
                const s16 *m = spr_meta(SP_LEOPARD, 2, 0);
                LkImage li = spr(SP_LEOPARD, 2, 0);
                int ex = 190 - (li.w - 1 - m[0]) + (li.w - 1 - m[2]), ey = 172 - m[1] + m[3];
                lk_fill(T, ex - 1, ey, 3, 1, LK_RGB(120, 160, 60));
                lk_fill(T, ex, ey, 1, 1, LK_RGB(230, 255, 170));
                lk_fill(T, 70, 110, 2, 1, LK_RGB(230, 255, 170));
            }
            if (e >= 256) bracket(T, sx - 48, sy - 40, 96, 80, 9, LK_RGB(90, 240, 120));
            lk_fill(B, 30, 50, 196, 96, LK_RGB(10, 14, 34));
            int bx = 50 + (156 * e >> 8);
            lk_circle(B, bx, 98, 26, LK_RGB(90, 84, 60), 32);
            if (e < 200) { lk_fill(B, 196, 104, 3, 2, LK_RGB(230, 255, 170)); lk_fill(B, 70, 78, 3, 2, LK_RGB(230, 255, 170)); }
            icon_stylus(B, bx + 4, 124, cyc > 20 && cyc < 140);
            break;
        }
        default: {  // tips: album fills up, Big Five badge
            cyc = t % 300;
            ks_copy(T, &IMG_JOURNAL);
            title_text(T, LK_TR("SIGHTINGS ALBUM"));
            for (int i = 0; i < 10; i++) {
                int x = 22 + (i % 5) * 44, y = 42 + (i / 5) * 52;
                bool got = i < cyc / 20;
                lk_round_rect(T, x, y, 40, 48, 5, got ? LK_RGB(250, 246, 232) : LK_RGB(190, 176, 140), 32);
                sprite_fit(T, i, 0, 1, x + 2, y + 4, 36, 26, !got, 256);
                if (got) lk_blit(T, &IMG_TICK, x + 25, y + 32);
            }
            if (cyc > 200 && (t & 16)) lk_blit(T, &IMG_BADGE, 106, 146);
            lk_blit(B, &IMG_RANGER, 30, 76);
            lk_round_rect(B, 70, 58, 166, 62, 10, LK_RGB(255, 250, 235), 32);
            lk_text_c(B, LK_FONT_M, 153, 66, LK_TR("Stop the bakkie and"), LK_RGB(60, 40, 20));
            lk_text_c(B, LK_FONT_M, 153, 88, LK_TR("wait - they come!"), LK_RGB(60, 40, 20));
            break;
        }
        }
        if (page != 6) {
            int tw = lk_text_w(LK_FONT_M, TITLES[page]) + 24;
            lk_round_rect(T, 128 - tw / 2, 3, tw, 20, 9, LK_RGB(22, 28, 20), 32);
            lk_text_ol(T, LK_FONT_M, 128, 4, TITLES[page], LK_GOLD_L, LK_BLACK);
        }
        lk_text_csh(B, LK_FONT_M, 128, 8, L1[page], LK_RGB(60, 36, 14), LK_RGB(230, 210, 170));
        lk_text_csh(B, LK_FONT_M, 128, 27, L2[page], LK_RGB(0, 90, 50), LK_RGB(230, 210, 170));
        for (int i = 0; i < N; i++) lk_circle(B, 98 + i * 10, 153, 3, i == page ? LK_GREEN : LK_RGB(150, 126, 84), 32);
        small_button(B, 8, 162, 72, 24, LK_TR("< Prev"), page > 0);
        small_button(B, 92, 162, 72, 24, LK_TR("Back"), false);
        small_button(B, 176, 162, 72, 24, page < N - 1 ? LK_TR("Next >") : LK_TR("Done"), true);
        lk_present();
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- album
static void album(void) {
    int sel = 0, f = 0;
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        if (lk_down & KEY_RIGHT) { sel = (sel + 1) % NSPECIES; lk_ui_move(); }
        if (lk_down & KEY_LEFT) { sel = (sel + NSPECIES - 1) % NSPECIES; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 5) % NSPECIES; lk_ui_move(); }
        if (lk_down & KEY_UP) { sel = (sel + NSPECIES - 5) % NSPECIES; lk_ui_move(); }
        for (int i = 0; i < NSPECIES; i++) {
            int x = 6 + (i % 5) * 49, y = 21 + (i / 5) * 49;
            if (lk_tap_in(x, y, 48, 46)) { sel = i; lk_ui_move(); }
        }
        if (back_pressed() || lk_tap_in(176, 168, 72, 18)) { lk_ui_back(); break; }
        const Species *s = &SPECIES[sel];
        bool got = save.best[sel] > 0;
        bool seen = (save.seenMask >> sel) & 1;
        // top: field journal page for the species
        u16 *t = lk_top;
        ks_copy(t, &IMG_JOURNAL);
        lk_fill(t, 16, 16, 124, 96, LK_RGB(250, 248, 240));
        lk_fill(t, 20, 20, 116, 76, got ? LK_RGB(214, 190, 130) : LK_RGB(190, 180, 160));
        if (got) lk_fill(t, 20, 20, 116, 30, LK_RGB(150, 186, 216));
        sprite_fit(t, sel, 0, 0, 22, 22, 112, 72, !got, 256);
        lk_text(t, LK_FONT_S, 20, 98, got ? LK_TR("Best photo") : (seen ? LK_TR("Seen - no photo yet") : LK_TR("Not yet spotted")), LK_RGB(90, 80, 70));
        lk_text_sh(t, LK_FONT_M, 146, 18, got || seen ? s->shortName : "???", LK_RGB(60, 40, 20), LK_RGB(220, 200, 160));
        if (s->bigFive) lk_text(t, LK_FONT_S, 146, 36, LK_TR("BIG FIVE"), LK_RED);
        else if (s->rare) lk_text(t, LK_FONT_S, 146, 36, LK_TR("RARE SIGHTING"), LK_RED);
        char b[64];
        snprintf(b, sizeof b, LK_TR("Value: %d"), s->value);
        lk_text(t, LK_FONT_S, 146, 50, b, LK_RGB(60, 50, 40));
        if (got) {
            snprintf(b, sizeof b, LK_TR("Best: %d pts"), save.best[sel]);
            lk_text(t, LK_FONT_S, 146, 64, b, LK_GREEN_D);
            for (int i = 0; i < 5; i++) lk_blit(t, i < save.stars[sel] ? &IMG_STAR_ON : &IMG_STAR_OFF, 146 + i * 13, 80);
        }
        lk_text_wrap(t, LK_FONT_S, 20, 116, 220, got ? s->fact : LK_TR("Photograph this animal on a game drive to unlock its page."), LK_RGB(50, 40, 30), 13);
        // Big Five strip
        int bx = 20;
        for (int i = 0; i < NSPECIES; i++) {
            if (!SPECIES[i].bigFive) continue;
            bool g = save.best[i] > 0;
            sprite_fit(t, i, 0, 1, bx, 152, 30, 22, !g, 200);
            if (g) lk_blit(t, &IMG_TICK, bx + 20, 168);
            bx += 36;
        }
        if (big5_done()) lk_blit(t, &IMG_BADGE, 200, 140);
        else lk_text(t, LK_FONT_S, 198, 164, LK_TR("Big Five"), LK_RGB(120, 100, 80));
        // bottom: grid
        u16 *bt = lk_bot;
        ks_copy(bt, &IMG_MENUBG);
        snprintf(b, sizeof b, LK_TR("SIGHTINGS ALBUM  %d/%d"), album_count(), NSPECIES);
        lk_text_csh(bt, LK_FONT_M, 128, 4, b, LK_RGB(60, 40, 20), LK_RGB(230, 210, 170));
        for (int i = 0; i < NSPECIES; i++) {
            int x = 6 + (i % 5) * 49, y = 21 + (i / 5) * 49;
            bool g = save.best[i] > 0;
            if (i == sel) lk_round_rect(bt, x - 2, y - 2, 52, 50, 6, LK_GOLD, 32);
            lk_round_rect(bt, x, y, 48, 46, 5, g ? LK_RGB(250, 246, 232) : LK_RGB(170, 150, 112), 32);
            if (SPECIES[i].bigFive) lk_fill(bt, x + 3, y + 3, 6, 6, LK_RED);
            sprite_fit(bt, i, 0, 1, x + 3, y + 3, 42, 27, !g, 256);
            lk_text_c(bt, LK_FONT_S, x + 24, y + 32, g || ((save.seenMask >> i) & 1) ? SPECIES[i].shortName : "???", LK_RGB(50, 40, 30));
            if (g) lk_blit(bt, &IMG_TICK, x + 33, y + 2);
        }
        small_button(bt, 176, 168, 72, 18, LK_TR("Back (B)"), false);
        lk_fill(bt, 12, 173, 6, 6, LK_RED);
        lk_text(bt, LK_FONT_S, 22, 170, LK_TR("= Big Five"), LK_RGB(90, 60, 30));
        lk_present();
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- high scores
static void scores(void) {
    int f = 0;
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        if (back_pressed() || (lk_down & KEY_A) || lk_tap_in(80, 160, 96, 24)) { lk_ui_back(); break; }
        u16 *t = lk_top;
        ks_copy(t, &IMG_JOURNAL);
        title_text(t, LK_TR("HIGH SCORES"));
        if (save.top[0] <= 0) {
            lk_text_c(t, LK_FONT_M, 128, 80, LK_TR("No scores yet!"), LK_RGB(90, 60, 30));
            lk_text_c(t, LK_FONT_S, 128, 104, LK_TR("Go snap some animals, ranger!"), LK_RGB(90, 80, 70));
        } else {
            for (int i = 0; i < 5; i++) {
                int y = 44 + i * 26;
                char b[24], ini[4];
                snprintf(b, sizeof b, "%d.", i + 1);
                lk_text(t, LK_FONT_M, 36, y, b, i == 0 ? LK_RGB(200, 130, 10) : LK_RGB(80, 60, 40));
                if (save.top[i] <= 0) { lk_text(t, LK_FONT_M, 70, y, "---", LK_RGB(160, 150, 130)); continue; }
                unpack_ini(save.topMeta[i], ini);
                lk_text(t, LK_FONT_M, 70, y, ini, LK_RGB(50, 40, 30));
                snprintf(b, sizeof b, "%d", save.top[i]);
                lk_text(t, LK_FONT_M, 196 - lk_text_w(LK_FONT_M, b), y, b, LK_GREEN_D);
                lk_blit(t, &IMG_DRIVEIC[lk_clamp(save.topMeta[i] >> 16, 0, 2)], 206, y - 1);
            }
        }
        u16 *b = lk_bot;
        ks_copy(b, &IMG_MENUBG);
        lk_text_csh(b, LK_FONT_M, 128, 14, LK_TR("RANGER'S LOGBOOK"), LK_RGB(60, 40, 20), LK_RGB(230, 210, 170));
        char s[64];
        snprintf(s, sizeof s, LK_TR("Game drives: %d"), save.drives);
        lk_text(b, LK_FONT_S, 40, 44, s, LK_RGB(50, 40, 30));
        snprintf(s, sizeof s, LK_TR("Photos taken: %d"), save.photos);
        lk_text(b, LK_FONT_S, 40, 62, s, LK_RGB(50, 40, 30));
        snprintf(s, sizeof s, LK_TR("Album: %d of %d species"), album_count(), NSPECIES);
        lk_text(b, LK_FONT_S, 40, 80, s, LK_RGB(50, 40, 30));
        lk_text(b, LK_FONT_S, 40, 98, big5_done() ? LK_TR("Big Five: COMPLETE!") : LK_TR("Big Five: still searching..."), big5_done() ? LK_GREEN_D : LK_RGB(50, 40, 30));
        if (big5_done()) lk_blit(b, &IMG_BADGE, 190, 50);
        small_button(b, 80, 160, 96, 24, LK_TR("Back"), true);
        lk_present();
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- drive select (-1 = back)
static int drive_select(void) {
    static int sel = 1;
    int f = 0;
    const char *DESC[3] = {LK_TR("06:00  Easy - lots of grazers"),
                                  LK_TR("15:30  Golden light, rare cats"),
                                  LK_TR("19:30  Spotlight only - hard!")};
    world_reset(sel, true);
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        int old = sel;
        if (lk_down & KEY_UP) sel = (sel + 2) % 3;
        if (lk_down & KEY_DOWN) sel = (sel + 1) % 3;
        int chosen = -1;
        for (int i = 0; i < 3; i++)
            if (lk_tap_in(12, 18 + i * 48, 232, 44)) { if (sel == i) chosen = i; sel = i; }
        if (lk_down & KEY_A) chosen = sel;
        if (back_pressed() || lk_tap_in(80, 166, 96, 22)) { lk_ui_back(); lk_fade_out(10); return -1; }
        if (old != sel) { lk_ui_move(); world_reset(sel, true); }
        if (chosen >= 0) { lk_ui_select(); lk_fade_out(14); return chosen; }
        world_tick();
        world_render_top();
        u16 *t = lk_top;
        lk_round_rect(t, 28, 6, 200, 30, 10, LK_BLACK, 18);
        lk_text_ol(t, LK_FONT_L, 128, 8, DRIVE_NAMES[sel], LK_GOLD_L, LK_BLACK);
        int bestd = 0;
        for (int i = 0; i < 5; i++) if ((save.topMeta[i] >> 16) == sel && save.top[i] > bestd) bestd = save.top[i];
        char b[64];
        if (bestd) snprintf(b, sizeof b, LK_TR("Best score: %d"), bestd);
        else snprintf(b, sizeof b, LK_TR("No score yet - be the first!"));
        lk_text_ol(t, LK_FONT_S, 128, 40, b, LK_WHITE, LK_BLACK);
        u16 *bt = lk_bot;
        ks_copy(bt, &IMG_MENUBG);
        lk_text_csh(bt, LK_FONT_S, 128, 3, LK_TR("CHOOSE YOUR GAME DRIVE"), LK_RGB(60, 40, 20), LK_RGB(230, 210, 170));
        for (int i = 0; i < 3; i++) {
            int y = 18 + i * 48;
            bool s = i == sel;
            if (s) lk_round_rect(bt, 10, y - 2, 236, 48, 9, LK_GOLD, 32);
            lk_round_rect(bt, 12, y, 232, 44, 8, s ? LK_GREEN : LK_RGB(70, 52, 30), 32);
            lk_blit(bt, &IMG_DRIVEIC[i], 20, y + 5);
            lk_text_sh(bt, LK_FONT_M, 46, y + 4, DRIVE_NAMES[i], s ? LK_GOLD_L : LK_WHITE, LK_BLACK);
            lk_text_sh(bt, LK_FONT_S, 20, y + 27, DESC[i], LK_WHITE, LK_BLACK);
        }
        small_button(bt, 80, 166, 96, 22, LK_TR("Back"), false);
        lk_present();
    }
}

// ---------------------------------------------------------------- initials entry
static char lastIni[4] = "LEK";

static void initials(int score, int rank) {
    char ini[4];
    memcpy(ini, lastIni, 4);
    int slot = 0, f = 0;
    play(S_NEWSP);
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        if (lk_down & KEY_LEFT) { slot = (slot + 2) % 3; lk_ui_move(); }
        if (lk_down & KEY_RIGHT) { slot = (slot + 1) % 3; lk_ui_move(); }
        if (lk_down & KEY_UP) { ini[slot] = ini[slot] == 'Z' ? 'A' : ini[slot] + 1; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { ini[slot] = ini[slot] == 'A' ? 'Z' : ini[slot] - 1; lk_ui_move(); }
        for (int i = 0; i < 3; i++) {
            int x = 52 + i * 56;
            if (lk_tap_in(x, 40, 44, 28)) { slot = i; ini[i] = ini[i] == 'Z' ? 'A' : ini[i] + 1; lk_ui_move(); }
            if (lk_tap_in(x, 118, 44, 28)) { slot = i; ini[i] = ini[i] == 'A' ? 'Z' : ini[i] - 1; lk_ui_move(); }
            if (lk_tap_in(x, 70, 44, 46)) { slot = i; }
        }
        bool done = lk_tap_in(80, 158, 96, 26) || (lk_down & KEY_START) || ((lk_down & KEY_A) && slot == 2);
        if ((lk_down & KEY_A) && slot < 2 && !done) { slot++; lk_ui_move(); }
        if (done) { lk_ui_select(); break; }
        u16 *t = lk_top;
        ks_copy(t, &IMG_JOURNAL);
        int bounce = (lk_isin(f * 80) * 4) / 4096;
        lk_text_ol(t, LK_FONT_L, 128, 36 + bounce, LK_TR("NEW HIGH SCORE!"), LK_GOLD, LK_RGB(60, 30, 0));
        char b[48];
        snprintf(b, sizeof b, LK_TR("%d points"), score);
        lk_text_c(t, LK_FONT_L, 128, 82, b, LK_GREEN_D);
        snprintf(b, sizeof b, LK_TR("Rank #%d of 5"), rank + 1);
        lk_text_c(t, LK_FONT_M, 128, 112, b, LK_RGB(90, 60, 30));
        lk_text_c(t, LK_FONT_S, 128, 140, LK_TR("Enter your initials, ranger!"), LK_RGB(90, 80, 70));
        for (int i = 0; i < 24; i++) {  // confetti
            int x = (i * 53 + f * (1 + i % 3)) % 256, y = (i * 29 + f * (2 + i % 2)) % 192;
            static const u16 cc[4] = {LK_GREEN, LK_GOLD, LK_RED, LK_BLUE};
            lk_fill(t, x, y, 3, 2, cc[i & 3]);
        }
        u16 *bt = lk_bot;
        ks_copy(bt, &IMG_MENUBG);
        lk_text_csh(bt, LK_FONT_M, 128, 14, LK_TR("YOUR INITIALS"), LK_RGB(60, 40, 20), LK_RGB(230, 210, 170));
        for (int i = 0; i < 3; i++) {
            int x = 52 + i * 56;
            bool s = i == slot;
            small_button(bt, x, 42, 44, 24, "+", s);
            lk_round_rect(bt, x, 72, 44, 42, 6, s ? LK_GREEN : LK_RGB(70, 52, 30), 32);
            char c[2] = {ini[i], 0};
            lk_text_csh(bt, LK_FONT_XL, x + 22, 74, c, s ? LK_GOLD_L : LK_WHITE, LK_BLACK);
            small_button(bt, x, 120, 44, 24, "-", s);
        }
        small_button(bt, 80, 158, 96, 26, "OK", true);
        lk_present();
    }
    memcpy(lastIni, ini, 4);
    save_insert_score(score, result.drive, ini);
    save_write();
    lk_fade_out(10);
}

// ---------------------------------------------------------------- results (0 = drive again, 1 = album, 2 = title)
static int rating(int score) {
    static const int th[5] = {150, 600, 1300, 2300, 3600};
    int s = 0;
    for (int i = 0; i < 5; i++) if (score >= th[i]) s = i + 1;
    return s;
}

static void mini_polaroid(u16 *fb, const Photo *p, int x, int y) {
    lk_fill_alpha(fb, x + 3, y + 3, 80, 100, LK_BLACK, 12);
    lk_fill(fb, x, y, 80, 100, LK_RGB(250, 248, 240));
    LkImage im = {p->w, p->h, p->px};
    lk_blit_scaled(fb, &im, 0, 0, p->w, p->h, x + 4, y + 4, 72, 60, 0);
    lk_text_c(fb, LK_FONT_S, x + 40, y + 66, SPECIES[p->species].shortName, LK_RGB(40, 40, 60));
    for (int i = 0; i < 5; i++) {
        LkImage *st = i < p->stars ? &IMG_STAR_ON : &IMG_STAR_OFF;
        lk_blit_scaled(fb, st, 0, 0, st->w, st->h, x + 8 + i * 13, y + 80, 11, 11, 0);
    }
}

static int results_flow(void) {
    int f = 0;
    int rank = save_rank_for(result.score);
    bool hs = rank >= 0;
    int stars = rating(result.score);
    const char *items[] = {LK_TR("Again"), LK_TR("Album"), LK_TR("Title")};
    LkMenu m = {0, 3, items, 6, 164, 78, 24, 6};
    play(S_RESULTS);
    music_title();
    int shown = 0;
    while (1) {
        lk_input();
        f++;
        fade_step(f);
        // menu laid out horizontally
        int choice = -1;
        if (f > 40) {
            if (lk_down & KEY_LEFT) { m.sel = (m.sel + 2) % 3; lk_ui_move(); }
            if (lk_down & KEY_RIGHT) { m.sel = (m.sel + 1) % 3; lk_ui_move(); }
            if (lk_down & KEY_A) { choice = m.sel; lk_ui_select(); }
            for (int i = 0; i < 3; i++) if (lk_tap_in(6 + i * 84, 164, 78, 24)) { choice = i; lk_ui_select(); }
        }
        if (choice >= 0) {
            lk_fade_out(12);
            if (hs) initials(result.score, rank);
            return choice;
        }
        int target = result.score;
        if (shown < target) shown = lk_min(target, shown + lk_max(7, target / 70));
        u16 *t = lk_top;
        ks_copy(t, &IMG_JOURNAL);
        title_text(t, result.outOfFilm ? LK_TR("OUT OF FILM!") : LK_TR("DRIVE COMPLETE"));
        lk_blit(t, &IMG_DRIVEIC[result.drive], 22, 40);
        lk_text(t, LK_FONT_M, 46, 41, DRIVE_NAMES[result.drive], LK_RGB(60, 40, 20));
        char b[64];
        int y = 66;
        snprintf(b, sizeof b, LK_TR("Photos: %d"), result.photosTaken);
        lk_text(t, LK_FONT_S, 30, y, b, LK_RGB(50, 40, 30));
        int nsp = 0;
        for (int i = 0; i < NSPECIES; i++) if (result.speciesMask & (1 << i)) nsp++;
        snprintf(b, sizeof b, LK_TR("Species: %d x 50 = +%d"), nsp, result.varietyBonus);
        lk_text(t, LK_FONT_S, 30, y + 14, b, LK_RGB(50, 40, 30));
        if (result.big5Bonus) lk_text(t, LK_FONT_S, 30, y + 28, LK_TR("BIG FIVE DRIVE: +1000!"), LK_RED);
        else lk_text(t, LK_FONT_S, 30, y + 28, LK_TR("Big Five drive: -"), LK_RGB(120, 110, 100));
        int newc = 0;
        for (int i = 0; i < NSPECIES; i++) if (result.newSpeciesMask & (1 << i)) newc++;
        snprintf(b, sizeof b, LK_TR("New in album: %d"), newc);
        lk_text(t, LK_FONT_S, 30, y + 42, b, newc ? LK_GREEN_D : LK_RGB(50, 40, 30));
        snprintf(b, sizeof b, "%d", shown);
        lk_text(t, LK_FONT_M, 30, 128, LK_TR("TOTAL"), LK_RGB(90, 60, 30));
        lk_text_sh(t, LK_FONT_XL, 90, 118, b, LK_GREEN_D, LK_RGB(200, 190, 160));
        int sv = shown >= target ? stars : 0;
        for (int i = 0; i < 5; i++) lk_blit(t, i < sv ? &IMG_STAR_ON : &IMG_STAR_OFF, 172 + i * 14, 40);
        const char *R[6] = {LK_TR("Eish, tough day"), LK_TR("Keep at it!"), LK_TR("Not bad!"), LK_TR("Lekker drive!"), LK_TR("Ayoba ranger!"), LK_TR("BUSH LEGEND!")};
        if (shown >= target) lk_text_c(t, LK_FONT_S, 206, 55, R[sv], LK_RGB(90, 60, 30));
        if (hs && shown >= target) {
            if ((f >> 4) & 1) lk_text_ol(t, LK_FONT_L, 128, 160, LK_TR("NEW HIGH SCORE!"), LK_GOLD, LK_RGB(60, 30, 0));
            for (int i = 0; i < 20; i++) {
                int x = (i * 61 + f * (1 + i % 3)) % 256, yy = (i * 37 + f * (2 + i % 2)) % 192;
                static const u16 cc[4] = {LK_GREEN, LK_GOLD, LK_RED, LK_BLUE};
                lk_fill(t, x, yy, 3, 2, cc[i & 3]);
            }
        }
        u16 *bt = lk_bot;
        ks_copy(bt, &IMG_MENUBG);
        if (result.nBest == 0) {
            lk_text_c(bt, LK_FONT_M, 128, 60, LK_TR("No animal photos this time."), LK_RGB(70, 50, 30));
            lk_text_c(bt, LK_FONT_S, 128, 84, LK_TR("Tip: stop the bakkie and fill the frame!"), LK_RGB(70, 50, 30));
        } else {
            lk_text_csh(bt, LK_FONT_S, 128, 6, LK_TR("BEST SHOTS OF THE DRIVE"), LK_RGB(60, 40, 20), LK_RGB(230, 210, 170));
            int n = result.nBest;
            for (int i = 0; i < n; i++) mini_polaroid(bt, &result.best[i], 128 - n * 42 + i * 84 + 2, 26 + (i & 1) * 6);
        }
        if (f > 40) {
            for (int i = 0; i < 3; i++) lk_button(bt, 6 + i * 84, 164, 78, 24, items[i], i == m.sel);
        }
        lk_present();
    }
}

// ---------------------------------------------------------------- title
static void draw_title(int f, LkMenu *m) {
    world_tick();
    world_render_top();
    u16 *t = lk_top;
    int bob = (lk_isin(f * 24) * 2) / 4096;
    lk_blit(t, &IMG_LOGO, 128 - IMG_LOGO.w / 2, 4 + bob);
    lk_text_ol(t, LK_FONT_S, 128, 92, LK_TR("a Lekker Studios game"), LK_GOLD_L, LK_BLACK);
    u16 *b = lk_bot;
    ks_copy(b, &IMG_MENUBG);
    lk_menu_draw(b, m);
    lk_text_c(b, LK_FONT_S, 128, 167, LK_TR("Proudly South African"), LK_RGB(80, 56, 30));
}



int main(void) {
    lk_init();
    gfx_init();
    snd_init();
    save_load();
    lk_studio_intro();
    const char *items[] = {LK_TR("Play"), LK_TR("How to Play"), LK_TR("Album"), LK_TR("High Scores"), LK_TR("Exit")};
    LkMenu m = {0, 5, items, 48, 12, 160, 25, 6};
    bool restartMusic = true;
    while (1) {
        if (restartMusic) { music_title(); restartMusic = false; }
        world_reset(DRIVE_AFTERNOON, true);
        int choice = -1;
        for (int f = 0; choice < 0; f++) {
            lk_input();
            fade_step(f);
            choice = lk_menu_update(&m);
            draw_title(f, &m);
            lk_present();
        }
        lk_fade_out(12);
        if (choice == 0) {
            int d = drive_select();
            if (d < 0) continue;
            while (1) {
                int r = drive_run(d);
                restartMusic = true;
                if (r == 1) continue;           // restart
                if (r == 2) break;              // quit to title
                int c = results_flow();
                if (c == 0) continue;           // drive again
                if (c == 1) { album(); }
                break;
            }
            music_title();
            restartMusic = false;
        } else if (choice == 1) howto();
        else if (choice == 2) album();
        else if (choice == 3) scores();
        else break;
    }
    lk_music_stop();
    lk_brightness(-16);
    return 0;
}
