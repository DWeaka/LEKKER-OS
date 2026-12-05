// Lekker Taxi Rush - title, menus, how to play, scores, results
#include "tr.h"
#include <stdio.h>
#include <string.h>

static bool tutorialDone = false;
static int titleT = 0;
static char lastName[4] = "LEK";

// ---------------------------------------------------------------- shared scenery
static void draw_title_scene(int t, bool logo, int taxiRow) {
    gx_copy_full(lk_top, &imTitleBg);
    gxClipY0 = 0;
    gxClipY1 = LK_H;
    gx_hwrap(lk_top, &imTitleNear, t, 84);
    lk_bg_hscroll(lk_top, &imTitleRoad, t * 3, 152, 40);
    int bob = ((t >> 2) & 1);
    sheet_draw(lk_top, &shTaxiSide, 0, (t >> 2) & 1, 54, 104 + bob, 0);
    (void)taxiRow;
    if (logo) {
        int y = 6;
        if (titleT < 30) {
            int u = 30 - titleT;
            y = 6 - (u * u) / 9;
        } else if (titleT < 42) {
            y = 6 + ((42 - titleT) * (titleT - 30)) / 12;
        }
        gx_spr(lk_top, &imLogo, 8, y);
    }
}

static void draw_menu_bg(const char *title) {
    gx_copy_full(lk_bot, &imMenuBg);
    if (title) lk_text_ol(lk_bot, LK_FONT_L, 128, 8, title, LK_GOLD_L, LK_GREEN_D);
}

static void back_button(bool sel) { lk_button(lk_bot, 78, 160, 100, 24, LK_TR("Back"), sel); }

// ---------------------------------------------------------------- how to play (picture-first)
#include "lk_howto.h"
#define HOW_PAGES 6
static void howto_top(int page, int t) {
    gxClipY0 = 0;
    gxClipY1 = LK_H;
    if (page == 1) {
        gx_copy_full(lk_top, &imMenuBg);
        lk_text_ol(lk_top, LK_FONT_L, 128, 20, LK_TR("TAXI HAND SIGNS"), LK_GOLD_L, LK_GREEN_D);
        static const char *nm[3] = {"TOWN", "LOCAL", "BLOCK"};
        const char *ds[3] = {LK_TR("point up"), LK_TR("point down"), LK_TR("twirl")};
        for (int k = 0; k < 3; k++) {
            int x = 20 + k * 78;
            int bob = (lk_isin(t * 60 + k * 1300) * 3) >> 12;
            lk_blit_scaled(lk_top, &shBubble.im, k * shBubble.fw, 0, shBubble.fw, shBubble.fh, x + 3, 40 + bob, 52, 56, 0);
            lk_text_ol(lk_top, LK_FONT_M, x + 29, 100, nm[k], LK_WHITE, LK_BLACK);
            lk_text_c(lk_top, LK_FONT_S, x + 29, 118, ds[k], LK_GOLD_L);
        }
        sheet_draw(lk_top, &shBoards, 0, (t / 90) % 3, 128, 140, 0);
        lk_text_ol(lk_top, LK_FONT_S, 72, 147, LK_TR("Your ROUTE"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_S, 72, 161, LK_TR("board shows:"), LK_WHITE, LK_BLACK);
        return;
    }
    // road scene
    int scroll = page == 0 ? t * 2 : t / 2;
    gx_vscroll(lk_top, &imRoad, scroll, SKY_H, LK_H);
    lk_bg_hscroll(lk_top, &imSky[1], t / 24, 0, SKY_H);
    gx_hwrap(lk_top, &imFar[1], 40, 0);
    gx_hwrap(lk_top, &imNear[1], 10, 0);
    gxClipY0 = SKY_H;
    if (page == 0) {
        int lane = (t / 60) % 3;
        int lx = LANE_X(lane == 2 ? 1 : lane);
        gx_spr(lk_top, &imCar[1], LANE_X(2) - 13, 40 + ((t * 1) % 200) - 60);
        gx_spr(lk_top, &imCar[5], LANE_X(0) - 13, 30 + ((t / 2 + 80) % 200) - 60);
        sheet_draw(lk_top, &shTaxi, 1, 0, lx - 20, TAXI_CY - 31, 0);
        gxClipY0 = 0;
    } else if (page == 2) {
        sheet_draw(lk_top, &shPeople, ((t >> 4) & 1), 1, 32, 128, 0);
        sheet_draw(lk_top, &shBubble, 0, 0, 25, 101 + ((lk_isin(t * 80) * 2) >> 12), 0);
        sheet_draw(lk_top, &shPeople, 1, 3, 216 - 8, 70, 0);
        sheet_draw(lk_top, &shBubble, 1, 0, 196, 43, 0);
        sheet_draw(lk_top, &shTaxi, 1, 0, LANE_X(0) - 20, TAXI_CY - 31, 0);
        gxClipY0 = 0;
        lk_text_ol(lk_top, LK_FONT_M, 150, 120, LK_TR("SLOW DOWN"), LK_GOLD_L, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_M, 150, 138, LK_TR("next to them!"), LK_WHITE, LK_BLACK);
        if ((t >> 4) & 1) lk_text_ol(lk_top, LK_FONT_M, 160, 40, LK_TR("HOOT HOOT!"), LK_GOLD, LK_BLACK);
    } else if (page == 3) {
        int px = 60 - ((t % 80) / 2);
        sheet_draw(lk_top, &shPeople, 2 + ((t >> 3) & 1), 4, px, 132, 0);
        sheet_draw(lk_top, &shTaxi, 1, 0, LANE_X(0) - 20, TAXI_CY - 31, 0);
        gxClipY0 = 0;
        lk_round_rect(lk_top, 40, 98, 84, 18, 7, LK_BLACK, 32);
        lk_round_rect(lk_top, 41, 99, 82, 16, 6, LK_WHITE, 32);
        lk_text_c(lk_top, LK_FONT_S, 82, 101, LK_TR("Short left!"), LK_BLACK);
        lk_blit_ex(lk_top, &shDrop.im, shDrop.fw, 0, shDrop.fw, shDrop.fh, 170, 110, 0);
        lk_text_ol(lk_top, LK_FONT_M, 200, 86, LK_TR("press X"), LK_GOLD_L, LK_BLACK);
    } else {
        gx_opaque_rows(lk_top, &imInter, 40);
        sheet_draw(lk_top, &shRobot, 0, 0, 38, 82, 0);
        sheet_draw(lk_top, &shRobot, 0, 0, 206, 82, 0);
        gx_spr(lk_top, &imHole[0], LANE_X(1) - 11, 140);
        sheet_draw(lk_top, &shGoat, (t >> 4) & 1, 0, 150 + ((t / 3) % 40), 150, 0);
        gx_spr(lk_top, &imXCar[0], (t * 3) % 300 - 40, 64 - 11);
        sheet_draw(lk_top, &shTaxi, 1, (t / 80) % 3, LANE_X(0) - 20, TAXI_CY - 31 + 10, 0);
        gxClipY0 = 0;
        lk_text_ol(lk_top, LK_FONT_M, 128, 24, LK_TR("STOP at red robots!"), LK_RED, LK_BLACK);
    }
    gxClipY0 = 0;
}

static void howto_bottom(int page, int t) {
    gx_copy_full(lk_bot, &imMenuBg);
    const char *c1 = "", *c2 = "";
    switch (page) {
    case 0: {   // goal
        int fare = (t * 3) % 900;
        char b[40];
        gx_rands(b, fare);
        lk_round_rect(lk_bot, 40, 64, 176, 56, 12, LK_BLACK, 20);
        lk_text_ol(lk_bot, LK_FONT_S, 128, 68, LK_TR("FARE"), LK_GOLD_L, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_XL, 128, 80, b, LK_GOLD, LK_BLACK);
        char clk[16];
        int hh = 6 + (t / 40) % 14;
        sprintf(clk, "%02d:00", hh);
        lk_text_ol(lk_bot, LK_FONT_M, 128, 130, clk, LK_WHITE, LK_BLACK);
        c1 = LK_TR("Drive the taxi, earn Rands");
        c2 = LK_TR("The shift ends at 20:00");
        break;
    }
    case 1: {   // driving
        int L = t % 60;
        int lane = (t / 60) % 3, prev = ((t / 60) + 2) % 3;
        int dir = L < 14 ? (lane > prev ? LK_HP_RIGHT : LK_HP_LEFT) : (L > 40 ? LK_HP_UP : 0);
        lk_hp_dpad(lk_bot, 64, 108, dir);
        lk_text_ol(lk_bot, LK_FONT_S, 64, 140, LK_TR("lanes / speed"), LK_WHITE, LK_BLACK);
        lk_hp_shoulder(lk_bot, 184, 96, "START", false);
        lk_text_ol(lk_bot, LK_FONT_S, 184, 110, LK_TR("pause"), LK_WHITE, LK_BLACK);
        c1 = LK_TR("D-pad left/right: change lane");
        c2 = LK_TR("UP = faster, DOWN = brake");
        break;
    }
    case 2: {   // hand signs
        int k = (t / 90) % 3;
        sheet_draw(lk_bot, &shBoards, 0, k, 64 - shBoards.fw / 2, 74, 0);
        lk_text_ol(lk_bot, LK_FONT_S, 64, 76 + shBoards.fh, LK_TR("your ROUTE"), LK_WHITE, LK_BLACK);
        lk_blit_scaled(lk_bot, &shBubble.im, k * shBubble.fw, 0, shBubble.fw, shBubble.fh, 168, 62, 48, 52, 0);
        lk_text_ol(lk_bot, LK_FONT_S, 192, 118, LK_TR("passenger"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_L, 128, 80, "=", LK_GOLD, LK_BLACK);
        if ((t >> 4) & 1) lk_text_ol(lk_bot, LK_FONT_M, 128, 138, LK_TR("MATCH! Pick up"), LK_GOLD, LK_BLACK);
        c1 = LK_TR("Pick up matching hand signs");
        c2 = LK_TR("Check your ROUTE board");
        break;
    }
    case 3: {   // picking up
        int L = t % 120;
        lk_hp_dpad(lk_bot, 64, 108, L < 60 ? LK_HP_DOWN : 0);
        lk_text_ol(lk_bot, LK_FONT_S, 64, 140, LK_TR("slow down"), LK_WHITE, LK_BLACK);
        lk_hp_button(lk_bot, 184, 100, 'A', L >= 60 && L < 76);
        lk_text_ol(lk_bot, LK_FONT_S, 184, 120, LK_TR("HOOT!"), LK_WHITE, LK_BLACK);
        c1 = LK_TR("Kerb lane, then slow down");
        c2 = LK_TR("Hoot with A to call them");
        break;
    }
    case 4: {   // dropping off
        int L = t % 100;
        bool press = L >= 50 && L < 62;
        lk_hp_button(lk_bot, 70, 104, 'X', press);
        lk_hp_or(lk_bot, 128, 104);
        lk_blit_ex(lk_bot, &shDrop.im, press ? shDrop.fw : 0, 0, shDrop.fw, shDrop.fh, 186 - shDrop.fw / 2, 104 - shDrop.fh / 2, 0);
        if (press || (L >= 62 && L < 80)) lk_hp_tap(lk_bot, 186, 104, L - 50);
        lk_hp_stylus(lk_bot, 190 + (press ? 0 : 12), 108 + (press ? 0 : 16), press);
        c1 = LK_TR("\"Short left!\"  Pull over left");
        c2 = LK_TR("Press X or tap DROP OFF");
        break;
    }
    default: {  // danger
        sheet_draw(lk_bot, &shRobot, 0, (t / 40) % 3, 40, 60, 0);
        lk_text_ol(lk_bot, LK_FONT_M, 160, 70, LK_TR("Red = STOP"), LK_RED, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_S, 160, 90, LK_TR("or pay a R50 fine"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_M, 160, 116, LK_TR("3 dents = KLAAR"), LK_GOLD_L, LK_BLACK);
        c1 = LK_TR("Stop at red robots!");
        c2 = LK_TR("Dodge potholes, cars, goats");
        break;
    }
    }
    lk_hp_caption(lk_bot, 4, c1, c2);
    lk_hp_nav(lk_bot, page, HOW_PAGES);
}

static void how_to_play(void) {
    static const int topOf[HOW_PAGES] = {0, 0, 1, 2, 3, 4};
    int page = 0, t = 0;
    howto_top(0, 0);
    lk_hp_header(lk_top, "LEKKER TAXI RUSH", 0, HOW_PAGES);
    howto_bottom(0, 0);
    lk_fade_in(10);
    while (1) {
        lk_input();
        t++;
        if (lk_hp_input(&page, HOW_PAGES, &t) < 0) break;
        howto_top(topOf[page], t);
        lk_hp_header(lk_top, "LEKKER TAXI RUSH", page, HOW_PAGES);
        howto_bottom(page, t);
        lk_present();
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- high scores
static void draw_scores(int highlight, int t) {
    draw_menu_bg(LK_TR("HIGH SCORES"));
    if (hiScore[0] <= 0) {
        lk_text_c(lk_bot, LK_FONT_M, 128, 66, LK_TR("No scores yet!"), LK_WHITE);
        lk_text_csh(lk_bot, LK_FONT_S, 128, 90, LK_TR("Go earn some Rands, driver."), LK_GOLD_L, LK_BLACK);
        return;
    }
    for (int i = 0; i < NSCORES; i++) {
        int y = 40 + i * 23;
        bool hl = i == highlight && ((t >> 3) & 1);
        lk_round_rect(lk_bot, 24, y, 208, 20, 8, hl ? LK_GOLD : LK_BLACK, hl ? 32 : 14);
        char b[40];
        sprintf(b, "%d.", i + 1);
        u16 c = hl ? LK_GREEN_D : (i == 0 ? LK_GOLD_L : LK_WHITE);
        lk_text(lk_bot, LK_FONT_M, 34, y + 2, b, c);
        if (hiScore[i] > 0) {
            lk_text(lk_bot, LK_FONT_M, 64, y + 2, hiName[i], c);
            gx_rands(b, hiScore[i]);
            lk_text(lk_bot, LK_FONT_M, 222 - lk_text_w(LK_FONT_M, b), y + 2, b, c);
        } else {
            lk_text(lk_bot, LK_FONT_M, 64, y + 2, "---", LK_GREY);
        }
    }
}

static void high_scores(void) {
    int t = 0;
    draw_title_scene(0, false, 0);
    draw_scores(-1, 0);
    lk_fade_in(10);
    while (1) {
        lk_input();
        t++;
        titleT = 99;
        draw_title_scene(t, false, 0);
        gx_panel(lk_top, 40, 20, 176, 54, LK_GOLD);
        lk_text_ol(lk_top, LK_FONT_L, 128, 24, LK_TR("TOP DRIVERS"), LK_GOLD_L, LK_BLACK);
        lk_text_c(lk_top, LK_FONT_S, 128, 52, LK_TR("Lekker Lines Hall of Fame"), LK_WHITE);
        draw_scores(-1, t);
        back_button(true);
        lk_present();
        if ((lk_down & (KEY_B | KEY_A | KEY_START)) || lk_tap_in(78, 160, 100, 24)) { lk_ui_back(); break; }
    }
    lk_fade_out(10);
}

// ---------------------------------------------------------------- name entry
static void enter_name(char *name) {
    static const char keys[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    int slot = 0, t = 0;
    lk_input();
    while (1) {
        lk_input();
        t++;
        if (lk_down & KEY_UP) { name[slot] = name[slot] == 'Z' ? 'A' : name[slot] + 1; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { name[slot] = name[slot] == 'A' ? 'Z' : name[slot] - 1; lk_ui_move(); }
        if (lk_down & KEY_RIGHT) { slot = (slot + 1) % 3; lk_ui_move(); }
        if (lk_down & KEY_LEFT) { slot = (slot + 2) % 3; lk_ui_move(); }
        if (lk_down & KEY_B) { slot = (slot + 2) % 3; lk_ui_back(); }
        bool done = false;
        if (lk_down & (KEY_A | KEY_START)) {
            lk_ui_select();
            if (slot == 2 || (lk_down & KEY_START)) done = true;
            else slot++;
        }
        for (int i = 0; i < 26; i++) {
            int x = 14 + (i % 9) * 26, y = 84 + (i / 9) * 26;
            if (lk_tap_in(x, y, 24, 24)) {
                name[slot] = keys[i];
                lk_ui_move();
                if (slot < 2) slot++;
            }
        }
        if (lk_tap_in(14 + 8 * 26, 84 + 2 * 26, 24, 24)) { slot = (slot + 2) % 3; lk_ui_back(); }
        if (lk_tap_in(170, 160, 80, 26)) { lk_ui_select(); done = true; }
        for (int i = 0; i < 3; i++)
            if (lk_tap_in(80 + i * 34, 36, 30, 34)) { slot = i; lk_ui_move(); }
        // draw
        draw_menu_bg(LK_TR("YOUR NAME, DRIVER?"));
        for (int i = 0; i < 3; i++) {
            int x = 80 + i * 34;
            bool s = i == slot;
            lk_round_rect(lk_bot, x, 36, 30, 36, 6, s ? LK_GOLD : LK_BLACK, s ? 32 : 18);
            char b[2] = {name[i], 0};
            lk_text_c(lk_bot, LK_FONT_L, x + 15, 42, b, s ? LK_GREEN_D : LK_WHITE);
            if (s && ((t >> 4) & 1)) lk_fill(lk_bot, x + 6, 68, 18, 2, LK_GREEN_D);
        }
        for (int i = 0; i < 27; i++) {
            int x = 14 + (i % 9) * 26, y = 84 + (i / 9) * 26;
            bool del = i == 26;
            lk_round_rect(lk_bot, x, y, 24, 24, 6, del ? LK_RED : LK_GREEN_D, 32);
            lk_round_rect(lk_bot, x, y, 24, 1, 0, LK_GOLD, 32);
            char b[4] = {keys[i < 26 ? i : 0], 0};
            if (del) strcpy(b, "<");
            lk_text_c(lk_bot, LK_FONT_M, x + 12, y + 4, b, LK_WHITE);
        }
        lk_button(lk_bot, 170, 162, 80, 24, "OK", true);
        lk_text(lk_bot, LK_FONT_S, 10, 168, LK_TR("D-pad + A, or tap"), LK_GOLD_L);
        lk_present();
        if (done) break;
    }
}

// ---------------------------------------------------------------- results
static int results(GameResult *r) {
    int rank = scores_rank(r->score);
    static const int starAt[5] = {150, 400, 750, 1100, 1500};
    int stars = 0;
    for (int i = 0; i < 5; i++) if (r->score >= starAt[i]) stars = i + 1;
    if (stars == 0) stars = 1;
    music_title();
    snd(rank >= 0 ? S_CHEER : S_OVER);
    int t = 0;
    int shown = 0;
    // confetti state for new high score
    int cx[40], cy[40], cv[40];
    static const u16 cc[5] = {LK_GREEN, LK_GOLD, LK_RED, LK_WHITE, LK_BLUE};
    for (int i = 0; i < 40; i++) { cx[i] = lk_rand_range(0, 255); cy[i] = lk_rand_range(-190, 0); cv[i] = lk_rand_range(1, 3); }
    int sel = 0;
    bool first = true;
    while (1) {
        lk_input();
        t++;
        titleT = 99;
        // top: scene + headline + stars
        draw_title_scene(r->wrecked ? 0 : t, false, 0);
        gx_panel(lk_top, 20, 8, 216, 82, LK_GOLD);
        lk_text_ol(lk_top, LK_FONT_L, 128, 12, r->wrecked ? "TAXI'S KLAAR!" : LK_TR("SHIFT OVER!"), r->wrecked ? LK_RED : LK_GOLD_L, LK_BLACK);
        lk_text_c(lk_top, LK_FONT_S, 128, 38, r->wrecked ? LK_TR("Eish, three dents. Back to the rank.") : LK_TR("Lekker driving! Clocking out at 20:00."), LK_WHITE);
        for (int i = 0; i < 5; i++) {
            int on = i < stars && t > 20 + i * 12;
            int s = on ? 22 + (t < 32 + i * 12 ? (32 + i * 12 - t) : 0) : 18;
            lk_blit_scaled(lk_top, &shIcons.im, (on ? 0 : 1) * shIcons.fw, 0, 12, 12, 128 - 62 + i * 26 - s / 2 + 9, 66 - s / 2, s, s, 0);
        }
        if (rank >= 0) {
            for (int i = 0; i < 40; i++) {
                cy[i] += cv[i];
                if (cy[i] > 192) cy[i] = -4;
                lk_fill(lk_top, cx[i] + ((lk_isin(t * 50 + i * 400) * 4) >> 12), cy[i], 3, 3, cc[i % 5]);
            }
            if ((t >> 4) & 1) lk_text_ol(lk_top, LK_FONT_L, 128, 98, LK_TR("NEW HIGH SCORE!"), LK_GOLD, LK_GREEN_D);
        }
        // bottom: breakdown with count-up
        draw_menu_bg(LK_TR("TODAY'S TAKINGS"));
        if (shown < r->score) { shown += 1 + r->score / 90; if (shown > r->score) shown = r->score; if ((t & 3) == 0) snd_vol(S_TICK, 50, 64); }
        char b[80], v[20];
        int y = 38;
        gx_rands(v, r->fare); sprintf(b, LK_TR("Fares & tips")); lk_text_sh(lk_bot, LK_FONT_S, 20, y, b, LK_WHITE, LK_BLACK); lk_text_sh(lk_bot, LK_FONT_S, 236 - lk_text_w(LK_FONT_S, v), y, v, LK_WHITE, LK_BLACK); y += 14;
        gx_rands(v, r->bonusRep); sprintf(b, LK_TR("Rep bonus (%d stars)"), r->rep); lk_text_sh(lk_bot, LK_FONT_S, 20, y, b, LK_WHITE, LK_BLACK); lk_text_sh(lk_bot, LK_FONT_S, 236 - lk_text_w(LK_FONT_S, v), y, v, LK_WHITE, LK_BLACK); y += 14;
        gx_rands(v, r->bonusShift); lk_text_sh(lk_bot, LK_FONT_S, 20, y, LK_TR("Full shift bonus"), LK_WHITE, LK_BLACK); lk_text_sh(lk_bot, LK_FONT_S, 236 - lk_text_w(LK_FONT_S, v), y, v, LK_WHITE, LK_BLACK); y += 14;
        lk_fill(lk_bot, 20, y + 1, 216, 1, LK_GOLD);
        y += 4;
        gx_rands(v, shown);
        lk_text_sh(lk_bot, LK_FONT_M, 20, y, LK_TR("TOTAL"), LK_GOLD_L, LK_BLACK);
        lk_text_sh(lk_bot, LK_FONT_L, 236 - lk_text_w(LK_FONT_L, v), y - 4, v, LK_GOLD_L, LK_BLACK);
        y += 24;
        sprintf(b, LK_TR("Passengers %d   Drop-offs %d   Full taxis %d"), r->passengers, r->drops, r->fulls);
        lk_text_csh(lk_bot, LK_FONT_S, 128, y, b, LK_RGB(210, 230, 210), LK_BLACK); y += 13;
        sprintf(b, LK_TR("Best combo x%d   Fines %d   Crashes %d"), r->maxCombo, r->fines, r->crashes);
        lk_text_csh(lk_bot, LK_FONT_S, 128, y, b, LK_RGB(210, 230, 210), LK_BLACK);
        lk_button(lk_bot, 14, 158, 110, 26, LK_TR("Drive again"), sel == 0);
        lk_button(lk_bot, 132, 158, 110, 26, LK_TR("Title"), sel == 1);
        if (first) { lk_fade_in(16); first = false; }
        else lk_present();
        if (t > 30) {
            if (lk_down & (KEY_LEFT | KEY_RIGHT)) { sel ^= 1; lk_ui_move(); }
            int choice = -1;
            if (lk_down & KEY_A) choice = sel;
            if (lk_tap_in(14, 158, 110, 26)) choice = 0;
            if (lk_tap_in(132, 158, 110, 26)) choice = 1;
            if (lk_down & KEY_B) choice = 1;
            if (choice >= 0) {
                lk_ui_select();
                if (rank >= 0) {
                    shown = r->score;
                    char name[4];
                    memcpy(name, lastName, 4);
                    enter_name(name);
                    memcpy(lastName, name, 4);
                    for (int i = NSCORES - 1; i > rank; i--) { hiScore[i] = hiScore[i - 1]; memcpy(hiName[i], hiName[i - 1], 4); }
                    hiScore[rank] = r->score;
                    memcpy(hiName[rank], name, 4);
                    lk_save_set(10, 1);
                    scores_save();
                    // show where we landed
                    for (int k = 0; k < 150; k++) {
                        lk_input();
                        draw_title_scene(k, false, 0);
                        gx_panel(lk_top, 40, 20, 176, 40, LK_GOLD);
                        lk_text_ol(lk_top, LK_FONT_L, 128, 26, "SHARP SHARP!", LK_GOLD_L, LK_BLACK);
                        draw_scores(rank, k);
                        lk_text_c(lk_bot, LK_FONT_S, 128, 170, LK_TR("A: continue"), LK_GOLD_L);
                        lk_present();
                        if (k > 20 && (lk_down & (KEY_A | KEY_B | KEY_START) || lk_tapped)) break;
                    }
                    rank = -1;
                } else {
                    lk_save_set(10, 1);
                    scores_save();
                }
                lk_fade_out(14);
                return choice;
            }
        }
    }
}

// ---------------------------------------------------------------- main
int main(void) {
    lk_init();
    assets_init();
    scores_load();
    tutorialDone = lk_save_get(10, 0) != 0;
    lk_studio_intro();
    const char *items[] = {LK_TR("Play"), LK_TR("How to Play"), LK_TR("High Scores"), LK_TR("Exit")};
    LkMenu menu = {0, 4, items, 48, 34, 160, 26, 8};
    bool fadeIn = true;
    music_title();
    titleT = 0;
    while (1) {
        lk_input();
        titleT++;
        int r = fadeIn ? -1 : lk_menu_update(&menu);
        draw_title_scene(titleT, true, 0);
        draw_menu_bg(NULL);
        char b[32], v[20];
        if (hiScore[0] > 0) { gx_rands(v, hiScore[0]); sprintf(b, LK_TR("BEST: %s (%s)"), v, hiName[0]); }
        else strcpy(b, LK_TR("Howzit! Ready to drive?"));
        lk_text_csh(lk_bot, LK_FONT_S, 128, 12, b, LK_GOLD_L, LK_BLACK);
        lk_menu_draw(lk_bot, &menu);
        lk_text_csh(lk_bot, LK_FONT_S, 128, 172, LK_TR("Lekker Studios - Proudly South African"), LK_WHITE, LK_BLACK);
        if (fadeIn) { lk_fade_in(20); fadeIn = false; continue; }
        lk_present();
        if (r < 0) continue;
        lk_fade_out(14);
        if (r == 0) {
            while (1) {
                GameResult res;
                if (game_run(&res, !tutorialDone) != 0) break;
                tutorialDone = true;
                if (results(&res) != 0) break;
            }
            music_title();
        } else if (r == 1) {
            how_to_play();
        } else if (r == 2) {
            high_scores();
        } else {
            lk_music_stop();
            return 0;
        }
        fadeIn = true;
    }
}
