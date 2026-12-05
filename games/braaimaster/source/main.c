// Lekker Braai Master - menus, title, how to play, scores, results
#include "game.h"
#include <stdio.h>
#include <string.h>

// ---------------------------------------------------------------- small particle system for menus
typedef struct { int x, y, vx, vy, life, kind; u16 col; } MPart;
#define NMP 48
static MPart mp[NMP];

static void mp_spawn(int x, int y, int vx, int vy, int life, int kind, u16 col) {
    for (int i = 0; i < NMP; i++)
        if (mp[i].life <= 0) { mp[i] = (MPart){x << 8, y << 8, vx, vy, life, kind, col}; return; }
}

static void mp_update_draw(u16 *fb, int kindFilter) {
    for (int i = 0; i < NMP; i++) {
        MPart *p = &mp[i];
        if (p->life <= 0 || p->kind != kindFilter) continue;
        p->x += p->vx; p->y += p->vy;
        if (p->kind == 1) p->vy += 12;            // confetti falls
        else p->vx += lk_rand_range(-16, 16);     // embers drift
        p->life--;
        int x = p->x >> 8, y = p->y >> 8;
        if (p->kind == 1) lk_fill(fb, x, y, 3, 2, p->col);
        else lk_fill(fb, x, y, (p->life & 4) ? 2 : 1, (p->life & 4) ? 2 : 1, p->life > 20 ? LK_RGB(255, 210, 90) : LK_RGB(255, 110, 40));
    }
}

static void mp_clear(void) { memset(mp, 0, sizeof mp); }

// ---------------------------------------------------------------- shared backdrop pieces
static void draw_grill_backdrop(int heatLevel, bool decor) {
    copy_bot_with_coals(lk_bot, &imBotDay, heatLevel * 2 + ((lk_frame / 12) & 1));
    if (decor) {
        draw_food(lk_bot, F_WORS, 2, 80, 35);
        draw_food(lk_bot, F_CHOP, 2, 172, 35);
        draw_food(lk_bot, F_MIELIE, 2, 80, 164);
        draw_food(lk_bot, F_SOSATIE, 2, 172, 164);
        for (int t = 0; t < NGRILLFOOD; t++) lk_blit_ex(lk_bot, &imTray, t * 44, 0, 44, 30, TRAY_X + 1, TRAY_Y0 + t * TRAY_H, 0);
        lk_blit_ex(lk_bot, &imPot, 3 * 52, 0, 52, 52, POT_X, POT_Y, 0);
        for (int i = 0; i < 5; i++) {
            static const int lx[5] = {209, 223, 216, 209, 223};
            static const int ly[5] = {176, 176, 166, 156, 156};
            lk_blit_ex(lk_bot, &imLogs, 0, 0, 30, 11, lx[i], ly[i], 0);
        }
        lk_fill(lk_bot, 69, 5, 85, 4, LK_RGB(120, 220, 90));
    }
    if ((lk_frame & 3) == 0) mp_spawn(lk_rand_range(GX + 4, GX + GW - 4), lk_rand_range(GY + 20, GY + GH), lk_rand_range(-60, 60), lk_rand_range(-400, -150), lk_rand_range(30, 60), 0, 0);
    mp_update_draw(lk_bot, 0);
}

// ---------------------------------------------------------------- pause
static u16 pauseSave[170 * 130];
#define PZX 43
#define PZY 32
#define PZW 170
#define PZH 130

int pause_run(void) {
    lk_darken(lk_top, 17);
    lk_darken(lk_bot, 17);
    panel(lk_top, 58, 66, 140, 56, 24);
    lk_text_ol(lk_top, LK_FONT_XL, 128, 68, LK_TR("PAUSED"), LK_GOLD, LK_BLACK);
    lk_text_ol(lk_top, LK_FONT_S, 128, 104, LK_TR("The meat waits for you, boet"), LK_WHITE, LK_BLACK);
    for (int y = 0; y < PZH; y++) memcpy(pauseSave + y * PZW, lk_bot + (PZY + y) * LK_W + PZX, PZW * 2);
    const char *items[] = {LK_TR("Resume"), LK_TR("Restart"), LK_TR("Quit to title")};
    LkMenu m = {0, 3, items, 58, 44, 140, 28, 10};
    lk_ui_select();
    while (1) {
        lk_input();
        int r = lk_menu_update(&m);
        if (lk_down & KEY_B) { lk_ui_back(); r = 0; }
        for (int y = 0; y < PZH; y++) memcpy(lk_bot + (PZY + y) * LK_W + PZX, pauseSave + y * PZW, PZW * 2);
        lk_menu_draw(lk_bot, &m);
        lk_present();
        if (r >= 0) {
            if (r > 0) lk_fade_out(16);
            return r;
        }
    }
}

// ---------------------------------------------------------------- title screen
static int title_screen(void) {
    const char *items[] = {LK_TR("Play"), LK_TR("How to Play"), LK_TR("High Scores"), LK_TR("Exit")};
    static int lastSel = 0;
    LkMenu m = {lastSel, 4, items, 58, 46, 140, 26, 8};
    int t = 0;
    int choice = -1;
    mp_clear();
    bool faded = false;
    while (1) {
        lk_input();
        if (t > 10 && choice < 0) {
            int r = lk_menu_update(&m);
            if (r >= 0) choice = r;
        }
        // top: yard + logo + waving guests
        copy_full(lk_top, &imTopDay);
        static const int gx[3] = {150, 196, 106};
        static const int gk[3] = {0, 4, 1};
        for (int i = 0; i < 3; i++) {
            int fr = (((t + i * 23) / 30) & 1) ? 1 : 0;
            int bob = fr ? -((LK_ABS(lk_isin((t + i * 23) * 70)) * 3) >> 12) : 0;
            lk_blit_ex(lk_top, &imGuests, fr * 36, gk[i] * 62, 36, 62, gx[i] - 18, 124 + bob, 0);
        }
        lk_blit_ex(lk_top, &imDog, 0, (1 + ((t >> 3) & 1)) * 34, 48, 34, 4, 150, 0);
        int ly;
        if (t < 40) {
            int u = 40 - t;
            ly = 14 - (u * u * 110) / 1600;
        } else if (t < 52) {
            ly = 14 - (lk_isin((t - 40) * 170) * 6 >> 12);
        } else ly = 14 + ((lk_isin(t * 30) * 2) >> 12);
        lk_blit(lk_top, &imLogo, 128 - imLogo.w / 2, ly);
        lk_text_ol(lk_top, LK_FONT_S, 210, 178, "Lekker Studios", LK_GOLD_L, LK_GREEN_D);
        // bottom: sizzling braai behind the menu
        draw_grill_backdrop(2, true);
        lk_menu_draw(lk_bot, &m);
        lk_text_ol(lk_bot, LK_FONT_S, 128, 186 - 11, LK_TR("v1.0  -  Proudly South African"), LK_WHITE, LK_BLACK);
        lk_present();
        if (!faded) { lk_fade_in(20); faded = true; }
        t++;
        if (choice >= 0) {
            lastSel = choice;
            return choice;
        }
    }
}

// ---------------------------------------------------------------- how to play (animated, picture-first)
#include "lk_howto.h"

static void hp_heatbar(u16 *fb, int x, int y, int w, int level) {   // level 0..100 marker
    lk_round_rect(fb, x - 2, y - 2, w + 4, 12, 4, LK_RGB(30, 22, 18), 32);
    lk_fill(fb, x, y, w * 30 / 100, 8, LK_RGB(90, 150, 255));
    lk_fill(fb, x + w * 30 / 100, y, w * 40 / 100, 8, LK_RGB(120, 220, 90));
    lk_fill(fb, x + w * 70 / 100, y, w - w * 70 / 100, 8, LK_RGB(255, 90, 50));
    int mx = x + w * lk_clamp(level, 0, 100) / 100;
    lk_fill(fb, mx - 1, y - 4, 3, 16, LK_WHITE);
    lk_text_ol(fb, LK_FONT_S, x + w * 15 / 100, y + 10, LK_TR("LOW"), LK_RGB(160, 200, 255), LK_BLACK);
    lk_text_ol(fb, LK_FONT_S, x + w * 50 / 100, y + 10, LK_TR("GOOD"), LK_RGB(160, 255, 140), LK_BLACK);
    lk_text_ol(fb, LK_FONT_S, x + w * 85 / 100, y + 10, LK_TR("HOT"), LK_RGB(255, 150, 120), LK_BLACK);
}

// doneness bar under a grill item: 0..100 (gold zone 55..80)
static void hp_cookbar(u16 *fb, int cx, int y, int v) {
    lk_fill(fb, cx - 17, y - 1, 34, 6, LK_RGB(20, 14, 12));
    lk_fill(fb, cx - 16, y, 18, 4, LK_RGB(220, 110, 120));
    lk_fill(fb, cx + 2, y, 8, 4, LK_GOLD);
    lk_fill(fb, cx + 10, y, 6, 4, LK_RGB(130, 70, 36));
    int mx = cx - 16 + 32 * lk_clamp(v, 0, 100) / 100;
    lk_fill(fb, mx, y - 3, 2, 10, LK_WHITE);
}

static int stage_of(int v) { return v < 30 ? 0 : v < 55 ? 1 : v < 80 ? 2 : v < 92 ? 3 : 4; }

#define HP_PAGES 7

static void howto_page(int page, int t) {
    u16 *top = lk_top, *bot = lk_bot;
    const char *c1 = "", *c2 = "";
    switch (page) {
    case 0: {   // GOAL
        copy_full(top, &imTopDay);
        static const int kinds[3] = {0, 3, 5};
        static const u8 ords[3][2] = {{F_WORS, F_CHOP}, {F_MIELIE, 255}, {F_SOSATIE, F_PAP}};
        for (int i = 0; i < 3; i++) {
            int x = 70 + i * 58;
            int happy = ((t / 50) % 3) == i;
            lk_blit_ex(top, &imGuests, happy ? 36 : 0, kinds[i] * 62, 36, 62, x - 18, 70 + (happy ? -2 : 0), 0);
            int n = ords[i][1] == 255 ? 1 : 2, th = n * 22 + 8;
            ticket(top, x - 14, 64 - th, 28, th);
            for (int k = 0; k < n; k++) draw_food_icon(top, ords[i][k], x - 11, 64 - th + 5 + k * 22);
            int pw = 26 - ((t + i * 40) % 150) * 26 / 150;
            lk_fill(top, x - 13, 133, 26, 4, LK_RGB(40, 30, 24));
            lk_fill(top, x - 13, 134, pw, 2, pw < 9 ? LK_RED : LK_RGB(60, 200, 80));
        }
        c1 = LK_TR("Serve every hungry guest");
        c2 = LK_TR("before they lose patience");
        // bottom: money climbing to the target, stars popping
        draw_grill_backdrop(2, false);
        panel(bot, 38, 30, 180, 108, 26);
        lk_text_ol(bot, LK_FONT_M, 128, 36, LK_TR("Beat the day's target"), LK_WHITE, LK_BLACK);
        int money = lk_clamp((t % 240) * 3, 0, 420);
        char buf[24];
        snprintf(buf, sizeof buf, "R%d / R200", money);
        lk_text_ol(bot, LK_FONT_L, 128, 60, buf, money >= 200 ? LK_GOLD : LK_WHITE, LK_BLACK);
        for (int s = 0; s < 3; s++) draw_star_big(bot, money >= 200 + s * 100, 74 + s * 40, 98);
        break;
    }
    case 1: {   // GRILL: drag meat onto the grill
        copy_full(top, &imTopDay);
        lk_darken(top, 14);
        c1 = LK_TR("Drag meat onto the grill");
        c2 = LK_TR("from the tray on the left");
        int L = t % 150;
        bool pressA = L >= 30 && L < 40, pressL = L >= 10 && L < 20;
        lk_hp_stylus(top, 70, 118, L >= 30 && L < 80);
        lk_hp_or(top, 128, 110);
        lk_hp_shoulder(top, 166, 110, "L", pressL);
        lk_hp_shoulder(top, 196, 110, "R", false);
        lk_hp_button(top, 228, 110, 'A', pressA);
        lk_text_ol(top, LK_FONT_S, 196, 126, LK_TR("pick + place"), LK_WHITE, LK_BLACK);
        draw_grill_backdrop(2, false);
        for (int f = 0; f < NGRILLFOOD; f++) lk_blit_ex(bot, &imTray, f * 44, 0, 44, 30, TRAY_X + 1, TRAY_Y0 + f * TRAY_H, 0);
        int sx = TRAY_X + 23, sy = TRAY_Y0 + 15, ex = 118, ey = 86;
        if (L < 30) {
            int u = lk_hp_ease(L, 30);
            lk_hp_stylus(bot, lk_hp_lerp(150, sx, u), lk_hp_lerp(140, sy, u), false);
        } else if (L < 80) {
            int u = lk_hp_ease(L - 30, 50);
            int x = lk_hp_lerp(sx, ex, u), y = lk_hp_lerp(sy, ey, u);
            lk_hp_arrow(bot, sx + 10, sy, ex, ey, LK_GOLD_L);
            draw_food(bot, F_WORS, 0, x, y);
            lk_hp_stylus(bot, x + 4, y + 4, true);
        } else {
            draw_food(bot, F_WORS, 0, ex, ey);
            hp_cookbar(bot, ex, ey + 18, (L - 80) / 2);
            lk_hp_tap(bot, ex, ey, L - 80);
            lk_hp_stylus(bot, ex + 20 + (L - 80) / 2, ey + 30 + (L - 80) / 3, false);
        }
        break;
    }
    case 2: {   // FLIP
        copy_full(top, &imBotDay);
        blit_rect(top, &imCoals, 0, 2 * GH, GW, GH, GX, GY);
        lk_darken(top, 12);
        const char *lab[5] = {LK_TR("Raw"), LK_TR("Rare"), LK_TR("GOLD!"), LK_TR("Over"), LK_TR("Burnt")};
        for (int s = 0; s < 5; s++) {
            int x = 28 + s * 50;
            if (s == 2) lk_round_rect(top, x - 22, 34, 44, 62, 8, LK_GOLD, 12);
            draw_food(top, F_WORS, s, x, 58);
            lk_text_ol(top, LK_FONT_S, x, 80, lab[s], s == 2 ? LK_GOLD : LK_WHITE, LK_BLACK);
        }
        c1 = LK_TR("Tap to flip when GOLD");
        c2 = LK_TR("Both sides gold = PERFECT!");
        int L = t % 210;
        bool tapNow = (L >= 70 && L < 80) || (L >= 150 && L < 160);
        lk_hp_stylus(top, 92, 120, tapNow);
        lk_hp_or(top, 128, 112);
        lk_hp_button(top, 164, 112, 'A', tapNow);
        lk_text_ol(top, LK_FONT_S, 164, 126, LK_TR("flip"), LK_WHITE, LK_BLACK);
        draw_grill_backdrop(2, false);
        int cx = 126, cy = 84, v, side = L < 75 ? 0 : 1;
        v = side == 0 ? lk_clamp(L, 0, 70) : lk_clamp(L - 85, 0, 70);
        int st = stage_of(v);
        draw_food(bot, F_WORS, st, cx, cy);
        hp_cookbar(bot, cx, cy + 18, v);
        lk_text_ol(bot, LK_FONT_S, cx, cy + 26, side ? LK_TR("side 2") : LK_TR("side 1"), LK_WHITE, LK_BLACK);
        if (v >= 55 && L < 160 && ((L >> 3) & 1)) lk_text_ol(bot, LK_FONT_M, cx, cy - 36, LK_TR("FLIP!"), LK_GOLD, LK_BLACK);
        if (L >= 70 && L < 95) lk_hp_tap(bot, cx, cy, L - 70);
        if (L >= 150 && L < 175) lk_hp_tap(bot, cx, cy, L - 150);
        if (L >= 158) {
            lk_text_ol(bot, LK_FONT_L, cx, cy - 44, LK_TR("PERFECT!"), LK_GOLD, LK_BLACK);
            lk_blit(bot, &imSparkle, cx + 14, cy - 18);
        }
        lk_hp_stylus(bot, cx + (tapNow ? 2 : 18), cy + (tapNow ? 2 : 22), tapNow);
        break;
    }
    case 3: {   // SERVE
        copy_full(top, &imTopDay);
        int L = t % 170;
        bool served = L >= 80;
        lk_blit_ex(top, &imGuests, served ? 36 : 0, 4 * 62, 36, 62, 128 - 18, 64, 0);
        if (!served) {
            ticket(top, 128 - 14, 34, 28, 30);
            draw_food_icon(top, F_CHOP, 128 - 11, 38);
        } else {
            lk_round_rect(top, 150, 58, 70, 22, 10, LK_WHITE, 32);
            lk_text_c(top, LK_FONT_M, 185, 60, "Lekker!", LK_GREEN_D);
            lk_text_ol(top, LK_FONT_L, 82, 70 - lk_clamp((L - 80) / 3, 0, 14), "+R38", LK_GOLD, LK_BLACK);
        }
        c1 = LK_TR("Drag cooked food to SERVE");
        c2 = LK_TR("Burnt? Feed it to the dog");
        lk_hp_stylus(top, 92, 160 - 26, L >= 20 && L < 80);
        lk_hp_or(top, 128, 128);
        lk_hp_button(top, 164, 128, 'B', L >= 70 && L < 80);
        draw_grill_backdrop(2, false);
        int sx = 112, sy = 86, ex = BOARD_X + 24, ey = BOARD_Y + 40;
        lk_round_rect(bot, BOARD_X - 2, BOARD_Y - 2, BOARD_W + 4, BOARD_H + 4, 6, LK_GOLD, (L >> 3) & 1 ? 10 : 4);
        if (L < 20) { draw_food(bot, F_CHOP, 2, sx, sy); lk_hp_stylus(bot, sx + 22, sy + 30, false); }
        else if (L < 80) {
            int u = lk_hp_ease(L - 20, 60);
            int x = lk_hp_lerp(sx, ex, u), y = lk_hp_lerp(sy, ey, u);
            lk_hp_arrow(bot, sx + 12, sy, ex - 8, ey, LK_GOLD_L);
            draw_food(bot, F_CHOP, 2, x, y);
            lk_hp_stylus(bot, x + 4, y + 4, true);
        } else {
            lk_hp_tap(bot, ex, ey, L - 80);
            lk_text_ol(bot, LK_FONT_M, ex - 4, ey - 30 - lk_clamp((L - 80) / 4, 0, 10), "+R38", LK_GOLD, LK_BLACK);
        }
        break;
    }
    case 4: {   // FIRE
        int L = t % 230;
        int heat = L < 60 ? 22 : L < 110 ? lk_clamp(22 + (L - 60), 22, 70) : L < 200 ? lk_clamp(50 + (L - 110) / 3, 50, 78) : 60;
        int lvl = heat < 30 ? 0 : heat < 70 ? 1 : 2;
        copy_full(top, &imBotDay);
        blit_rect(top, &imCoals, 0, (lvl * 2 + ((t / 12) & 1)) * GH, GW, GH, GX, GY);
        lk_darken(top, 14);
        hp_heatbar(top, 40, 36, 176, heat);
        c1 = LK_TR("Fire low? Drag a log on");
        c2 = LK_TR("or rub the coals fast");
        lk_hp_button(top, 80, 92, 'X', L >= 20 && L < 60);
        lk_text_ol(top, LK_FONT_S, 80, 106, LK_TR("log"), LK_WHITE, LK_BLACK);
        lk_hp_or(top, 128, 92);
        lk_hp_stylus(top, 166 + ((L >> 2) & 1) * 8, 100, L >= 110 && L < 200);
        lk_text_ol(top, LK_FONT_S, 180, 106, LK_TR("rub"), LK_WHITE, LK_BLACK);
        copy_bot_with_coals(bot, &imBotDay, lvl * 2 + ((t / 12) & 1));
        for (int i = 0; i < 4; i++) {
            static const int lx[4] = {209, 223, 216, 209};
            static const int ly[4] = {176, 176, 166, 156};
            lk_blit_ex(bot, &imLogs, 0, 0, 30, 11, lx[i], ly[i], 0);
        }
        int lx0 = LOGS_X + 12, ly0 = LOGS_Y + 8, lx1 = 126, ly1 = 100;
        if (L < 20) lk_hp_stylus(bot, lk_hp_lerp(160, lx0, lk_hp_ease(L, 20)), lk_hp_lerp(60, ly0, lk_hp_ease(L, 20)), false);
        else if (L < 60) {
            int u = lk_hp_ease(L - 20, 40);
            int x = lk_hp_lerp(lx0, lx1, u), y = lk_hp_lerp(ly0, ly1, u);
            lk_hp_arrow(bot, lx0, ly0, lx1, ly1, LK_GOLD_L);
            lk_blit_ex(bot, &imLogs, 0, 0, 30, 11, x - 15, y - 5, 0);
            lk_hp_stylus(bot, x + 4, y + 2, true);
        } else if (L < 110) {
            int f = (t >> 2) % 3;
            lk_blit_ex(bot, &imLogs, 0, 11, 30, 11, lx1 - 15, ly1 - 5, 0);
            lk_blit_ex(bot, &imFlames, f * 20, 0, 20, 28, lx1 - 14, ly1 - 30, 0);
            lk_blit_ex(bot, &imFlames, ((f + 1) % 3) * 20, 0, 20, 28, lx1 - 2, ly1 - 32, LK_FLIPX);
            lk_text_ol(bot, LK_FONT_M, lx1, 40, LK_TR("WHOOSH!"), LK_GOLD, LK_BLACK);
        } else if (L < 200) {
            int zx = 100 + (((L - 110) * 6) % 80 < 40 ? ((L - 110) * 6) % 40 : 40 - ((L - 110) * 6) % 40) * 1;
            lk_hp_stylus(bot, zx + 10, 120 + ((L >> 1) & 3), true);
            lk_hp_arrow(bot, 100, 136, 150, 136, LK_GOLD_L);
            lk_hp_arrow(bot, 150, 140, 100, 140, LK_GOLD_L);
            lk_text_ol(bot, LK_FONT_M, 126, 40, LK_TR("rub rub rub!"), LK_GOLD, LK_BLACK);
        }
        break;
    }
    case 5: {   // MIELIES & PAP
        copy_full(top, &imBotDay);
        blit_rect(top, &imCoals, 0, 2 * GH, GW, GH, GX, GY);
        lk_darken(top, 14);
        int L = t % 240;
        int turn = (L / 40) % 4;
        for (int s = 0; s < 4; s++) {
            int x = 40 + s * 58;
            draw_food(top, F_MIELIE, s <= turn ? 2 : 0, x, 60);
            if (s == turn) lk_round_rect(top, x - 22, 38, 44, 46, 8, LK_GOLD, 10);
        }
        lk_text_ol(top, LK_FONT_S, 128, 86, LK_TR("side 1 > 2 > 3 > 4"), LK_WHITE, LK_BLACK);
        c1 = LK_TR("Mielies: turn all 4 sides");
        c2 = LK_TR("Pap: rub the pot to stir");
        lk_hp_button(top, 112, 112, 'Y', ((L >> 4) & 1));
        lk_text_ol(top, LK_FONT_S, 112, 126, LK_TR("stir"), LK_WHITE, LK_BLACK);
        lk_hp_or(top, 144, 112);
        lk_hp_stylus(top, 168, 120, ((L >> 4) & 1));
        draw_grill_backdrop(2, false);
        int pot = lk_clamp(1 + L / 80, 1, 3);
        lk_blit_ex(bot, &imPot, pot * 52, 0, 52, 52, 102, 54, 0);
        int a = (L * 160) & 4095;
        int px = 128 + (lk_icos(a) * 18 >> 12), py = 82 + (lk_isin(a) * 9 >> 12);
        lk_hp_stylus(bot, px, py, true);
        lk_text_ol(bot, LK_FONT_M, 128, 120, pot < 3 ? LK_TR("stirring...") : LK_TR("PAP READY! 3 portions"), pot < 3 ? LK_WHITE : LK_GOLD, LK_BLACK);
        break;
    }
    default: {  // WATCH OUT
        int L = t % 240;
        bool dark = L >= 120;
        copy_full(top, dark ? &imTopDark : &imTopDay);
        if (!dark) {
            for (int i = 0; i < 26; i++) {
                int x = (i * 37 + t * 2) % 256, y = (i * 53 + t * 9) % 120 + 20;
                lk_line(top, x, y, x - 1, y + 6, LK_RGB(190, 210, 240));
            }
            lk_text_ol(top, LK_FONT_M, 128, 40, LK_TR("Rain cools the fire"), LK_RGB(170, 210, 255), LK_BLACK);
        } else {
            lk_text_ol(top, LK_FONT_M, 128, 40, LK_TR("LOAD SHEDDING!"), LK_RGB(255, 190, 90), LK_BLACK);
            lk_text_ol(top, LK_FONT_S, 128, 60, LK_TR("cook by the glow of the coals"), LK_WHITE, LK_BLACK);
        }
        c1 = LK_TR("Tap the dog to shoo him!");
        c2 = LK_TR("He steals your meat!");
        lk_hp_stylus(top, 98, 128, (L % 120) >= 50 && (L % 120) < 60);
        lk_hp_or(top, 128, 120);
        lk_hp_shoulder(top, 172, 120, "SELECT", (L % 120) >= 50 && (L % 120) < 60);
        if (dark) copy_bot_with_coals(bot, &imBotDark, 2 + ((t / 12) & 1));
        else draw_grill_backdrop(1, false);
        int l = L % 120;
        int dx = l < 50 ? lk_hp_lerp(-40, 14, lk_hp_ease(l, 30)) : lk_hp_lerp(14, -60, lk_hp_ease(l - 56, 30));
        lk_blit_ex(bot, &imDogPeek, 0, 0, 48, 40, dx, 118, 0);
        draw_food(bot, F_WORS, 2, 30, 30);
        if (l >= 50 && l < 75) { lk_hp_tap(bot, dx + 24, 136, l - 50); lk_text_ol(bot, LK_FONT_M, 90, 100, "Voetsek!", LK_GOLD, LK_BLACK); }
        lk_hp_stylus(bot, dx + 24 + (l >= 50 && l < 60 ? 0 : 16), 136 + (l >= 50 && l < 60 ? 0 : 18), l >= 50 && l < 60);
        break;
    }
    }
    lk_hp_header(top, "LEKKER BRAAI MASTER", page, HP_PAGES);
    lk_hp_caption(top, 142, c1, c2);
    lk_hp_nav(bot, page, HP_PAGES);
}

static void howto_screen(void) {
    int page = 0, t = 0;
    lk_fade_out(10);
    bool first = true;
    mp_clear();
    while (1) {
        lk_input();
        if (lk_hp_input(&page, HP_PAGES, &t) < 0) break;
        howto_page(page, t);
        lk_present();
        if (first) { lk_fade_in(10); first = false; }
        t++;
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- high scores
static void mode_label(int m, char *buf, int n) {
    if (m <= 0) snprintf(buf, n, "-");
    else if (m - 1 == MODE_PARTY) snprintf(buf, n, LK_TR("Party mode"));
    else snprintf(buf, n, LK_TR("Day %d"), m);
}

static void scores_screen(int highlight) {
    lk_fade_out(10);
    bool first = true;
    int t = 0;
    mp_clear();
    while (1) {
        lk_input();
        if ((lk_down & (KEY_B | KEY_A | KEY_START)) || (t > 10 && lk_tapped)) { lk_ui_back(); break; }
        copy_full(lk_top, &imTopNight);
        lk_blit(lk_top, &imLogo, 128 - imLogo.w / 2, 30 + ((lk_isin(t * 30) * 2) >> 12));
        lk_text_ol(lk_top, LK_FONT_L, 128, 140, LK_TR("HIGH SCORES"), LK_GOLD, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_S, 128, 166, LK_TR("Top 5 braai masters"), LK_WHITE, LK_BLACK);
        draw_grill_backdrop(1, false);
        lk_fill_alpha(lk_bot, 20, 8, 216, 150, LK_RGB(10, 20, 14), 24);
        lk_fill(lk_bot, 20, 8, 216, 1, LK_GOLD);
        bool any = false;
        for (int i = 0; i < 5; i++) {
            int s = hs_score(i);
            int y = 16 + i * 28;
            char buf[32], lab[20];
            if (s <= 0) {
                lk_text_ol(lk_bot, LK_FONT_M, 40, y, i == 0 ? "" : "", LK_GREY, LK_BLACK);
                continue;
            }
            any = true;
            bool hl = (i == highlight) && (t & 16);
            snprintf(buf, sizeof buf, "%d.", i + 1);
            lk_text_sh(lk_bot, LK_FONT_M, 32, y, buf, i == 0 ? LK_GOLD : LK_WHITE, LK_BLACK);
            snprintf(buf, sizeof buf, "R%d", s);
            lk_text_sh(lk_bot, LK_FONT_L, 60, y - 4, buf, hl ? LK_WHITE : LK_GOLD_L, LK_BLACK);
            mode_label(hs_mode(i), lab, sizeof lab);
            lk_text_sh(lk_bot, LK_FONT_S, 226 - lk_text_w(LK_FONT_S, lab), y + 4, lab, LK_RGB(190, 230, 190), LK_BLACK);
        }
        if (!any) {
            lk_text_ol(lk_bot, LK_FONT_M, 128, 60, LK_TR("No scores yet!"), LK_GOLD_L, LK_BLACK);
            lk_text_ol(lk_bot, LK_FONT_S, 128, 84, LK_TR("Fire up the braai and set one."), LK_WHITE, LK_BLACK);
        }
        lk_button(lk_bot, 78, 162, 100, 24, LK_TR("Back"), true);
        lk_present();
        if (first) { lk_fade_in(10); first = false; }
        t++;
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- day select
static int dayselect_screen(void) {
    static int sel = 0;
    int unlocked = unlocked_get();          // highest playable day index
#ifdef DEBUG_TEST
    unlocked = NDAYS - 1;
#endif
    bool party = unlocked >= 3;
    int n = NDAYS + 1;
    if (sel > unlocked && sel != NDAYS) sel = unlocked;
    lk_fade_out(10);
    bool first = true;
    int t = 0;
    int result = -2;
    while (result == -2) {
        lk_input();
        if (lk_down & KEY_UP) { sel = (sel + n - 1) % n; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 1) % n; lk_ui_move(); }
        bool go = (lk_down & (KEY_A | KEY_START)) != 0;
        if (lk_down & KEY_B) { lk_ui_back(); result = -1; }
        if (lk_tap_in(4, 168, 60, 22)) { lk_ui_back(); result = -1; }
        for (int i = 0; i < n; i++) {
            if (lk_tap_in(16, 4 + i * 27, 224, 25)) {
                if (sel == i) go = true;
                else { sel = i; lk_ui_move(); }
            }
        }
        bool locked = (sel < NDAYS) ? sel > unlocked : !party;
        if (go) {
            if (locked) snd(SND_REFUSE);
            else { lk_ui_select(); result = sel; }
        }
        // top: preview
        bool night = sel < NDAYS ? DAYS[sel].night : false;
        copy_full(lk_top, night ? &imTopNight : &imTopDay);
        panel(lk_top, 12, 22, 232, 140, 24);
        if (sel < NDAYS) {
            const DayCfg *c = &DAYS[sel];
            char buf[48];
            lk_text_ol(lk_top, LK_FONT_S, 128, 26, c->sub, LK_GOLD_L, LK_BLACK);
            lk_text_ol(lk_top, LK_FONT_L, 128, 38, c->name, LK_WHITE, LK_BLACK);
            snprintf(buf, sizeof buf, LK_TR("Target R%d   -   %d:%02d"), c->target, c->timeSec / 60, c->timeSec % 60);
            lk_text_ol(lk_top, LK_FONT_S, 128, 64, buf, LK_GOLD, LK_BLACK);
            int nf = 0;
            for (int f = 0; f < NFOOD; f++) if ((c->foods >> f) & 1) nf++;
            int x = 128 - nf * 13;
            for (int f = 0; f < NFOOD; f++) if ((c->foods >> f) & 1) { draw_food_icon(lk_top, f, x + 2, 80); x += 26; }
            lk_text_wrap(lk_top, LK_FONT_S, 24, 108, 210, c->tip, LK_WHITE, 12);
            for (int s = 0; s < 3; s++) draw_star_small(lk_top, s < stars_get(sel), 108 + s * 14, 140);
            if (locked) lk_text_ol(lk_top, LK_FONT_M, 128, 166, LK_TR("Earn a star on the day before!"), LK_RGB(255, 160, 140), LK_BLACK);
        } else {
            lk_text_ol(lk_top, LK_FONT_S, 128, 26, LK_TR("Endless"), LK_GOLD_L, LK_BLACK);
            lk_text_ol(lk_top, LK_FONT_L, 128, 38, LK_TR("Party Mode"), LK_WHITE, LK_BLACK);
            lk_text_wrap(lk_top, LK_FONT_S, 24, 70, 210, LK_TR("No clock - the party keeps going! Day turns to night, rain and load shedding come and go. Lose 3 guests and the party's over."), LK_WHITE, 13);
            if (locked) lk_text_ol(lk_top, LK_FONT_M, 128, 166, LK_TR("Unlock: earn a star on Day 3"), LK_RGB(255, 160, 140), LK_BLACK);
        }
        lk_fill(lk_top, 0, 0, 256, 16, LK_GREEN_D);
        lk_fill(lk_top, 0, 16, 256, 1, LK_GOLD);
        lk_text_c(lk_top, LK_FONT_S, 128, 2, LK_TR("CHOOSE YOUR BRAAI"), LK_GOLD_L);
        // bottom: list
        draw_grill_backdrop(1, false);
        for (int i = 0; i < n; i++) {
            int y = 4 + i * 27;
            bool lk = (i < NDAYS) ? i > unlocked : !party;
            bool s = (i == sel);
            if (s) lk_round_rect(lk_bot, 14, y - 2, 228, 29, 8, LK_GOLD, 32);
            lk_round_rect(lk_bot, 16, y, 224, 25, 7, s ? LK_GREEN : LK_RGB(16, 24, 18), s ? 32 : 26);
            char buf[40];
            if (i < NDAYS) snprintf(buf, sizeof buf, "%d. %s", i + 1, DAYS[i].name);
            else snprintf(buf, sizeof buf, LK_TR("Party Mode"));
            lk_text_sh(lk_bot, LK_FONT_M, 24, y + 4, buf, lk ? LK_GREY : (s ? LK_GOLD_L : LK_WHITE), LK_BLACK);
            if (lk) lk_blit(lk_bot, &imLock, 220, y + 5);
            else if (i < NDAYS)
                for (int k = 0; k < 3; k++) draw_star_small(lk_bot, k < stars_get(i), 194 + k * 13, y + 7);
            else {
                char b2[16];
                snprintf(b2, sizeof b2, "%s", LK_TR("Endless"));
                lk_text_sh(lk_bot, LK_FONT_S, 180, y + 7, b2, LK_GOLD_L, LK_BLACK);
            }
        }
        lk_button(lk_bot, 4, 168, 60, 22, LK_TR("Back"), false);
        lk_present();
        if (first) { lk_fade_in(10); first = false; }
        t++;
    }
    lk_fade_out(12);
    return result;
}

// ---------------------------------------------------------------- results
static int results_screen(const RunResult *r, int rank) {
    // returns 0 next day, 1 retry, 2 title
    bool canNext = r->mode < NDAYS - 1 && !r->failed && r->mode != MODE_PARTY;
    const char *items3[] = {LK_TR("Next Day"), LK_TR("Play Again"), LK_TR("Main Menu")};
    const char *items2[] = {LK_TR("Play Again"), LK_TR("Main Menu")};
    LkMenu m;
    if (canNext) m = (LkMenu){0, 3, items3, 58, 92, 140, 26, 6};
    else m = (LkMenu){0, 2, items2, 58, 104, 140, 26, 8};
    music_title();
    int t = 0, starsShown = 0;
    mp_clear();
    bool first = true;
    if (rank >= 0) snd(SND_FANFARE);
    while (1) {
        lk_input();
        int c = -1;
        if (t > 20) c = lk_menu_update(&m);
        bool night = r->mode < NDAYS ? DAYS[r->mode].night : false;
        copy_full(lk_top, night ? &imTopNight : &imTopDay);
        panel(lk_top, 16, 6, 224, 180, 26);
        char buf[64];
        const char *head;
        if (r->mode == MODE_PARTY) head = LK_TR("Party's over!");
        else if (r->failed) head = LK_TR("Eish! Not quite...");
        else head = LK_TR("Day complete!");
        lk_text_ol(lk_top, LK_FONT_L, 128, 10, head, r->failed && r->mode != MODE_PARTY ? LK_RGB(255, 150, 130) : LK_GOLD, LK_BLACK);
        if (r->mode == MODE_PARTY) snprintf(buf, sizeof buf, LK_TR("Party lasted %d:%02d"), r->timeSurvived / 60, r->timeSurvived % 60);
        else snprintf(buf, sizeof buf, LK_TR("%s - target R%d"), DAYS[r->mode].name, DAYS[r->mode].target);
        lk_text_ol(lk_top, LK_FONT_S, 128, 38, buf, LK_WHITE, LK_BLACK);
        if (r->mode != MODE_PARTY) {
            for (int s = 0; s < 3; s++) {
                int appear = 30 + s * 22;
                bool full = s < r->stars && t >= appear;
                if (s < r->stars && t == appear) { snd(SND_STAR); starsShown++; }
                int bob = (full && t - appear < 10) ? -(10 - (t - appear)) / 2 : 0;
                draw_star_big(lk_top, full, 78 + s * 34, 54 + bob);
            }
        }
        int my = r->mode == MODE_PARTY ? 58 : 88;
        snprintf(buf, sizeof buf, "R%d", t < 30 ? r->money * t / 30 : r->money);
        lk_text_ol(lk_top, LK_FONT_XL, 128, my, buf, LK_GOLD_L, LK_BLACK);
        snprintf(buf, sizeof buf, LK_TR("Guests served: %d"), r->served);
        lk_text_ol(lk_top, LK_FONT_S, 128, my + 38, buf, LK_WHITE, LK_BLACK);
        snprintf(buf, sizeof buf, LK_TR("Perfect items: %d    Tips: R%d"), r->perfect, r->tips);
        lk_text_ol(lk_top, LK_FONT_S, 128, my + 51, buf, LK_WHITE, LK_BLACK);
        snprintf(buf, sizeof buf, LK_TR("Angry guests: %d"), r->angry);
        lk_text_ol(lk_top, LK_FONT_S, 128, my + 64, buf, r->angry ? LK_RGB(255, 170, 150) : LK_WHITE, LK_BLACK);
        if (rank >= 0) {
            if ((t & 31) < 22) lk_text_ol(lk_top, LK_FONT_M, 128, 166, LK_TR("NEW HIGH SCORE!"), LK_RGB(255, 255, 140), LK_RGB(150, 40, 20));
            if ((t & 1) == 0) {
                static const u16 cc[5] = {LK_GREEN, LK_GOLD, LK_RED, LK_WHITE, LK_BLUE};
                mp_spawn(lk_rand_range(0, 255), -2, lk_rand_range(-120, 120), lk_rand_range(60, 200), 120, 1, cc[lk_rand_range(0, 4)]);
            }
        }
        mp_update_draw(lk_top, 1);
        // bottom
        draw_grill_backdrop(r->failed ? 0 : 2, true);
        lk_fill_alpha(lk_bot, 40, 70, 176, 118, LK_BLACK, 14);
        if (r->mode != MODE_PARTY && !r->failed) {
            const char *praise[4] = {"", "Lekker braai!", LK_TR("Ayoba! Great braai!"), LK_TR("Braai Master! Sharp sharp!")};
            lk_text_ol(lk_bot, LK_FONT_M, 128, 74, praise[r->stars], LK_GOLD_L, LK_BLACK);
        } else if (r->mode != MODE_PARTY) {
            lk_text_ol(lk_bot, LK_FONT_M, 128, 74, LK_TR("Try again, you've got this!"), LK_WHITE, LK_BLACK);
        } else {
            lk_text_ol(lk_bot, LK_FONT_M, 128, 74, LK_TR("What a jol!"), LK_GOLD_L, LK_BLACK);
        }
        lk_menu_draw(lk_bot, &m);
        lk_present();
        if (first) { lk_fade_in(16); first = false; }
        t++;
        if (c >= 0) {
            lk_fade_out(14);
            if (canNext) return c;
            return c + 1;
        }
    }
}

// ---------------------------------------------------------------- main
int main(void) {
    lk_init();
    assets_init();
    timing_init();
    save_load();
    lk_studio_intro();
    music_title();
    while (1) {
        int c = title_screen();
        if (c == 0) {
            int d = dayselect_screen();
            while (d >= 0) {
                RunResult r = game_run(d);
                if (r.mode == RES_RESTART) continue;
                if (r.mode == RES_QUIT) { d = -1; break; }
                int rank = hs_insert(r.money, d);
                if (d < NDAYS) {
                    stars_set(d, r.stars);
                    if (r.stars > 0 && d + 1 < NDAYS) unlocked_set(d + 1);
                    if (r.stars > 0 && d == NDAYS - 1) unlocked_set(NDAYS - 1);
                }
                int a = results_screen(&r, rank);
                if (a == 0) d = d + 1;
                else if (a == 1) { /* same day */ }
                else d = -1;
            }
            music_title();
            if (d < 0) lk_fade_out(1);
        } else if (c == 1) {
            howto_screen();
        } else if (c == 2) {
            scores_screen(-1);
        } else {
            lk_fade_out(20);
            lk_music_stop();
            return 0;
        }
    }
}
