// Lekker Springbok Kick - title, menus, how to play, high scores
#include "game.h"
#include <stdio.h>
#include <string.h>

static View tView;
static Scene tScene;
static Ball tBall;
static int tTimer;

// ------------------------------------------------------------------------------------------ save
int save_insert_score(int score, int goals) {
    if (score <= 0) return -1;
    int pos = -1;
    for (int i = 0; i < 5; i++) {
        if (score > lk_save_get(SV_SCORE + i, 0)) { pos = i; break; }
    }
    if (pos < 0) return -1;
    for (int i = 4; i > pos; i--) {
        lk_save_set(SV_SCORE + i, lk_save_get(SV_SCORE + i - 1, 0));
        lk_save_set(SV_GOALS + i, lk_save_get(SV_GOALS + i - 1, 0));
    }
    lk_save_set(SV_SCORE + pos, score);
    lk_save_set(SV_GOALS + pos, goals);
    lk_save_commit();
    return pos;
}

// ------------------------------------------------------------------------------------------ title attract scene
static void title_hud(u16 *fb) {
    scene_hud_rect(&tScene, 2, 2, 252, 88);
    scene_hud_rect(&tScene, 0, 177, 256, 15);
    lk_blit(fb, &imLogo, 2, 2);
    hud_box(fb, -4, 177, 264, 20, 0);
    lk_text_csh(fb, LK_FONT_S, 128, 178, LK_TR("Lekker Studios  -  Proudly South African"), LK_GOLD_L, LK_BLACK);
}

static void title_bake(void) { scene_bake(&tView, &tScene, title_hud); }

static void title_setup(void) {
    view_setup(&tView, -7, 27);
    view_render(&tView, gGround);
    scene_reset(&tScene);
    scene_exclude(&tScene, 0, 0, 256, 92);
    tScene.postClip = 92;
    ball_place(&tBall, &tView);
    strcpy(tScene.big, "LEKKER!");
    tTimer = 0;
    fireworks_clear();
    title_bake();
    game_steps();
}

static void title_step(void) {
    int t = tTimer++;
    if (t < 110) {
        tScene.pose = P_IDLE;
    } else if (t < 136) {
        static const u8 poses[26] = {1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4};
        int f = t - 110;
        tScene.pose = poses[f];
        tScene.kx = 92 + f;
        tScene.ky = 191 - f * 13 / 22;
        if (f > 22) { tScene.kx = 114; tScene.ky = 178; }
        if (f == 21) {
            float need = power_needed(&tView, 0, 0);
            ball_launch(&tBall, &tView, need + 18, f_rands() * 1.5f, 0, 0, 0);
        }
        if (f >= 21) ball_step(&tBall);
    } else {
        int ev = ball_step(&tBall);
        if (t == 150) tScene.pose = P_IDLE;
        if (ev == EV_GOAL || ev == EV_GOAL_POST || ev == EV_GOAL_BAR) {
            tScene.judgesUp = true;
            tScene.excite = 150;
            tScene.bigFlash = 1;
            strcpy(tScene.big, LK_TR("GOAL!"));
            title_bake();
            fireworks_spawn(lk_rand_range(40, 216), lk_rand_range(10, 36));
            fireworks_spawn(lk_rand_range(40, 216), lk_rand_range(10, 36));
        }
        if (t == 190) tScene.pose = P_CHEER;
        if (t > 380) {
            ball_place(&tBall, &tView);
            scene_reset(&tScene);
            scene_exclude(&tScene, 0, 0, 256, 92);
            tScene.postClip = 92;
            strcpy(tScene.big, "LEKKER!");
            title_bake();
            tTimer = 0;
        }
    }
}

static void title_tick(void) {
    int n = game_steps();
    for (int i = 0; i < n; i++) title_step();
}

static void draw_title_top(void) { scene_draw(&tView, &tScene, &tBall, lk_top); }

// ------------------------------------------------------------------------------------------ mode select
static const char *modeNames[3] = {"World Cup Final", "Kick Challenge", "Practice"};
static const char *modeSubs[3] = {"5 kicks. The last one wins it all.", "Endless. 3 misses and you're out.",
                                  "Pick any spot, any wind."};
static const char *modeDesc[3] = {
    "The last 20 minutes against the All Blacks. Five kicks from tougher spots - the last one with the clock in the red!",
    "Keep slotting them as the kicks get longer, wider and windier. Streaks score up to x5. Three misses = out.",
    "Free practice. Touch the map or use the d-pad to place the ball, pick the wind with X, kick all day."};

static void mode_icon(u16 *fb, int i, int x, int y) {
    if (i == 0) lk_blit_scaled(fb, &imTrophy, 0, 0, 80, 112, x, y - 2, 20, 28, 0);
    else if (i == 1) lk_blit_scaled(fb, &imBalls, 2 * 32, 0, 32, 32, x - 2, y, 24, 24, 0);
    else {
        lk_fill(fb, x + 3, y + 2, 3, 22, LK_WHITE);
        lk_fill(fb, x + 15, y + 2, 3, 22, LK_WHITE);
        lk_fill(fb, x + 3, y + 14, 15, 2, LK_WHITE);
    }
}

static void mode_draw(int sel) {
    int nh = tScene.nHud;
    tScene.nHud = 0;   // no logo behind the card
    draw_title_top();
    tScene.nHud = nh;
    hud_box(lk_top, 10, 4, 236, 150, 0);
    lk_fill(lk_top, 12, 6, 232, 40, LK_RGB(0, 50, 30));
    mode_icon(lk_top, sel, 20, 14);
    lk_text_ol(lk_top, LK_FONT_L, 132, 12, modeNames[sel], LK_GOLD, LK_BLACK);
    lk_text_wrap(lk_top, LK_FONT_S, 22, 56, 212, modeDesc[sel], LK_WHITE, 15);
    char b[48];
    if (sel == 0) snprintf(b, sizeof b, LK_TR("Trophies won: %d"), lk_save_get(SV_FINALS_WON, 0));
    else if (sel == 1) snprintf(b, sizeof b, LK_TR("Best score: %d"), lk_save_get(SV_SCORE, 0));
    else snprintf(b, sizeof b, LK_TR("Longest goal ever: %dm"), lk_save_get(SV_LONGEST, 0));
    lk_text_csh(lk_top, LK_FONT_S, 128, 130, b, LK_GOLD_L, LK_BLACK);
    fast_img(lk_bot, &imMenuBg);
    lk_text_ol(lk_bot, LK_FONT_M, 128, 4, LK_TR("CHOOSE YOUR MATCH"), LK_GOLD, LK_BLACK);
    for (int i = 0; i < 3; i++) {
        int y = 26 + i * 44;
        bool s = (i == sel);
        if (s) {
            lk_round_rect(lk_bot, 14, y - 2, 228, 42, 10, LK_GOLD, 32);
            lk_round_rect(lk_bot, 16, y, 224, 38, 9, LK_GREEN, 32);
            lk_round_rect(lk_bot, 19, y + 2, 218, 14, 7, LK_RGB(30, 145, 95), 32);
        } else {
            hud_box(lk_bot, 16, y, 224, 38, 0);
        }
        mode_icon(lk_bot, i, 24, y + 6);
        lk_text_sh(lk_bot, LK_FONT_M, 52, y + 3, modeNames[i], s ? LK_GOLD_L : LK_WHITE, LK_BLACK);
        lk_text_sh(lk_bot, LK_FONT_S, 52, y + 21, modeSubs[i], s ? LK_WHITE : LK_RGB(170, 190, 180), LK_BLACK);
    }
    fast_button(lk_bot, 8, 164, 70, 24, LK_TR("Back"), false);
}

static int mode_select(void) {
    int sel = 0, last = -1;
    int res = -2;
    while (res == -2) {
        lk_input();
        if (lk_down & KEY_UP) { sel = (sel + 2) % 3; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 1) % 3; lk_ui_move(); }
        if (lk_down & KEY_A) { lk_ui_select(); res = sel; }
        if ((lk_down & KEY_B) || lk_tap_in(8, 164, 70, 24)) { lk_ui_back(); res = -1; }
        for (int i = 0; i < 3; i++)
            if (lk_tap_in(16, 26 + i * 44, 224, 38)) { sel = i; lk_ui_select(); res = i; }
        if (sel != last) {
            mode_draw(sel);
            last = sel;
        }
        lk_present();
    }
    game_steps();
    return res;
}

// ------------------------------------------------------------------------------------------ how to play
// Picture-first: top = live stadium / pictures, bottom (touch screen) = the hands-on demo + 2-line caption.
#include "lk_howto.h"
#define HOWTO_PAGES 5

static View hView;
static Ball hBall;
static Scene hScene;

// live kick on the top screen (loops every 200 steps)
static void howto_kick_step(int t, float wind, float aim) {
    if (t % 200 == 0) {
        ball_place(&hBall, &hView);
        ball_launch(&hBall, &hView, power_needed(&hView, wind, 0) + 12, aim, 0, wind, 0);
        if (hScene.judgesUp) { hScene.judgesUp = false; scene_bake(&hView, &hScene, NULL); }
    }
    if (t % 200 > 30) {
        int ev = ball_step(&hBall);
        if (ev == EV_GOAL || ev == EV_GOAL_POST || ev == EV_GOAL_BAR) {
            hScene.judgesUp = true;
            scene_bake(&hView, &hScene, NULL);
        }
    }
    hScene.pose = (t % 200) < 30 ? P_IDLE : P_FOLLOW;
}

static void howto_top(int page, int t) {
    if (page <= 1 || page == 2) {
        scene_draw(&hView, &hScene, &hBall, lk_top);
        if (page == 2) hud_wind(lk_top, &hView, 3.5f, 0, 12.6f);
        if (hScene.judgesUp) lk_text_ol(lk_top, LK_FONT_XL, 128, 60, LK_TR("GOAL!"), LK_GOLD, LK_BLACK);
    } else if (page == 3) {
        fast_img(lk_top, &imMenuBg);
        lk_text_ol(lk_top, LK_FONT_L, 128, 28, LK_TR("Between the posts"), LK_GOLD, LK_BLACK);
        // simple goal-post diagram with a ball sailing through / hitting the post
        int px0 = 88, px1 = 168, bar = 110;
        lk_fill(lk_top, px0 - 2, 60, 5, 120, LK_WHITE);
        lk_fill(lk_top, px1 - 2, 60, 5, 120, LK_WHITE);
        lk_fill(lk_top, px0, bar, px1 - px0, 4, LK_WHITE);
        int L = t % 180;
        bool inGoal = L < 90;
        int k = (L % 90);
        int bx = inGoal ? 128 + (k - 45) / 6 : lk_hp_lerp(200, px1 + 4, lk_hp_ease(k, 40));
        int by = inGoal ? 176 - k * 13 / 10 : lk_hp_lerp(176, 84, lk_hp_ease(k, 40));
        if (!inGoal && k > 40) { bx = px1 + 4 + (k - 40); by = 84 + (k - 40) * 2; }
        lk_circle(lk_top, bx, by, 5, LK_RGB(240, 230, 200), 32);
        lk_circle(lk_top, bx - 1, by - 2, 2, LK_WHITE, 32);
        if (inGoal && k > 50) lk_text_ol(lk_top, LK_FONT_L, 128, 70, LK_TR("3 POINTS!"), LK_GOLD, LK_BLACK);
        if (!inGoal && k > 40 && k < 70) lk_text_ol(lk_top, LK_FONT_L, 210, 70, "DOINK!", LK_RED, LK_BLACK);
    } else {
        fast_img(lk_top, &imMenuBg);
        lk_blit(lk_top, &imLogo, 2, 22);
        lk_blit(lk_top, &imTrophy, 170, 78);
    }
    lk_hp_header(lk_top, "SPRINGBOK KICK", page, HOWTO_PAGES);
}

static void howto_bottom(int page, int t) {
    const char *c1 = "", *c2 = "";
    switch (page) {
    case 0: {   // swipe
        fast_img(lk_bot, &imTeeBg);
        lk_blit(lk_bot, &imTeeBall, 96, 74);
        int c = t % 110;
        int xs[24], ys[24], n = 0;
        int steps = c < 50 ? c : 50;
        for (int k = 0; k <= steps && n < 24; k += 3) { xs[n] = 128 + (k * k) / 140; ys[n] = 160 - k * 26 / 10; n++; }
        if (n > 1) lk_hp_trail(lk_bot, xs, ys, n, LK_GOLD);
        if (c < 60) lk_hp_stylus(lk_bot, xs[n - 1], ys[n - 1], c < 50);
        else lk_text_ol(lk_bot, LK_FONT_L, 128, 120, LK_TR("KICK!"), LK_GOLD, LK_BLACK);
        c1 = LK_TR("Swipe UP through the ball");
        c2 = LK_TR("Longer swipe = more power");
        break;
    }
    case 1: {   // buttons
        fast_img(lk_bot, &imTeeBg);
        lk_blit(lk_bot, &imTeeBall, 96, 74);
        int L = t % 160;
        int dir = L < 40 ? LK_HP_LEFT : L < 80 ? LK_HP_RIGHT : 0;
        int aim = L < 40 ? -(L / 2) : L < 80 ? -20 + (L - 40) : 20 - (L - 80) / 4;
        lk_hp_arrow(lk_bot, 128, 100, 128 + aim, 56, LK_GOLD_L);
        lk_hp_dpad(lk_bot, 38, 128, dir);
        bool holdA = L >= 80 && L < 140;
        lk_hp_button(lk_bot, 218, 128, 'A', holdA);
        // power meter
        int p = holdA ? ((L - 80) % 40 < 20 ? (L - 80) % 40 * 5 : (40 - (L - 80) % 40) * 5) : 0;
        lk_round_rect(lk_bot, 236, 70, 14, 84, 5, LK_BLACK, 32);
        lk_fill(lk_bot, 238, 152 - p * 80 / 100, 10, p * 80 / 100, p > 90 ? LK_RED : (p > 60 ? LK_GOLD : LK_GREEN));
        lk_text_ol(lk_bot, LK_FONT_S, 38, 158, LK_TR("aim"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_S, 210, 158, holdA ? LK_TR("hold...") : LK_TR("let go!"), LK_WHITE, LK_BLACK);
        c1 = LK_TR("D-pad aims, hold A for power");
        c2 = LK_TR("Let go of A to kick!");
        break;
    }
    case 2: {   // wind
        fast_img(lk_bot, &imMenuBg);
        int L = t % 120;
        // wind arrow sweeping right, ball path curving with it
        for (int i = 0; i < 3; i++) {
            int x = 40 + ((L * 3 + i * 60) % 180);
            draw_arrow(lk_bot, x, 76 + i * 12, 1.0f, 0, 14, LK_RGB(170, 220, 255));
        }
        lk_text_ol(lk_bot, LK_FONT_M, 128, 56, "WIND  ->", LK_RGB(170, 220, 255), LK_BLACK);
        int xs[20], ys[20];
        for (int k = 0; k < 20; k++) { xs[k] = 96 + k * k / 10 + k; ys[k] = 160 - k * 4; }
        lk_hp_trail(lk_bot, xs, ys, 20, LK_GOLD);
        lk_hp_arrow(lk_bot, 128, 160, 92, 112, LK_GREEN);
        lk_text_ol(lk_bot, LK_FONT_S, 70, 120, LK_TR("aim here"), LK_GREEN, LK_BLACK);
        c1 = LK_TR("The wind pushes the ball");
        c2 = LK_TR("Aim INTO the wind!");
        break;
    }
    case 3: {   // posts / scoring
        fast_img(lk_bot, &imMenuBg);
        lk_text_ol(lk_bot, LK_FONT_M, 128, 62, LK_TR("Over the bar = GOAL"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_M, 128, 84, LK_TR("Off the post? 50/50!"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_M, 128, 106, LK_TR("START = pause"), LK_GOLD_L, LK_BLACK);
        lk_hp_shoulder(lk_bot, 128, 136, "START", ((t >> 5) & 1));
        c1 = LK_TR("Clear the crossbar");
        c2 = LK_TR("and go between the uprights");
        break;
    }
    default: {  // modes
        fast_img(lk_bot, &imMenuBg);
        const char *sub[3] = {LK_TR("5 kicks to win the cup"), LK_TR("Endless - 3 misses out"), LK_TR("Any spot, any wind")};
        for (int i = 0; i < 3; i++) {
            int y = 56 + i * 34;
            bool s = ((t / 50) % 3) == i;
            hud_box(lk_bot, 10, y - 2, 236, 30, s ? 1 : 0);
            mode_icon(lk_bot, i, 18, y + 2);
            lk_text_sh(lk_bot, LK_FONT_M, 50, y, modeNames[i], s ? LK_GOLD : LK_WHITE, LK_BLACK);
            lk_text_sh(lk_bot, LK_FONT_S, 50, y + 15, sub[i], LK_WHITE, LK_BLACK);
        }
        c1 = LK_TR("Three ways to play");
        c2 = "";
        break;
    }
    }
    lk_hp_caption(lk_bot, 4, c1, c2);
    lk_hp_nav(lk_bot, page, HOWTO_PAGES);
}

static void howto(void) {
    int page = 0;
    lk_fade_out(10);
    view_setup(&hView, 0, 30);
    view_render(&hView, gGround);
    scene_reset(&hScene);
    scene_exclude(&hScene, 0, 0, 256, 20);
    hScene.maxShift = 120;
    scene_bake(&hView, &hScene, NULL);
    ball_place(&hBall, &hView);
    int t = 0;
    game_steps();
    for (int f = 0;; f++) {
        lk_input();
        int op = page;
        if (lk_hp_input(&page, HOWTO_PAGES, &t) < 0) break;
        if (page != op) {
            ball_place(&hBall, &hView);
            if (hScene.judgesUp) { hScene.judgesUp = false; scene_bake(&hView, &hScene, NULL); }
        }
        int n = game_steps();
        for (int i = 0; i < n; i++) {
            if (page <= 1) howto_kick_step(t, 0.0f, 0.0f);
            else if (page == 2) howto_kick_step(t, 3.5f, -5.5f);
            t++;
        }
        howto_top(page, t);
        howto_bottom(page, t);
        if (f == 0) lk_fade_in(10);
        else lk_present();
    }
    lk_fade_out(10);
    title_setup();
}

// ------------------------------------------------------------------------------------------ high scores
static void high_scores(void) {
    lk_fade_out(10);
    fast_copy(lk_top, gTopBg);
    fast_dark(lk_top);
    lk_text_ol(lk_top, LK_FONT_XL, 128, 10, LK_TR("HALL OF FAME"), LK_GOLD, LK_BLACK);
    int won = lk_save_get(SV_FINALS_WON, 0), played = lk_save_get(SV_FINALS_PLAYED, 0);
    char b[48];
    hud_box(lk_top, 24, 56, 208, 110, 0);
    int nt = won > 6 ? 6 : won;
    if (nt == 0) {
        lk_blit_scaled(lk_top, &imTrophy, 0, 0, 80, 112, 112, 62, 32, 44, 0);
        fast_dim(lk_top, 112, 62, 32, 44);
        lk_text_csh(lk_top, LK_FONT_S, 128, 110, LK_TR("World Cup not won yet"), LK_WHITE, LK_BLACK);
    } else {
        for (int i = 0; i < nt; i++) lk_blit_scaled(lk_top, &imTrophy, 0, 0, 80, 112, 128 - nt * 17 + i * 34, 62, 32, 44, 0);
        snprintf(b, sizeof b, LK_TR("World Cups won: %d"), won);
        lk_text_csh(lk_top, LK_FONT_M, 128, 108, b, LK_GOLD, LK_BLACK);
    }
    snprintf(b, sizeof b, LK_TR("Finals played: %d"), played);
    lk_text_csh(lk_top, LK_FONT_S, 128, 128, b, LK_WHITE, LK_BLACK);
    snprintf(b, sizeof b, LK_TR("Best streak: %d   Longest goal: %dm"), lk_save_get(SV_BEST_STREAK, 0), lk_save_get(SV_LONGEST, 0));
    lk_text_csh(lk_top, LK_FONT_S, 128, 144, b, LK_GOLD_L, LK_BLACK);
    fast_img(lk_bot, &imMenuBg);
    lk_text_ol(lk_bot, LK_FONT_M, 128, 6, LK_TR("KICK CHALLENGE - TOP 5"), LK_GOLD, LK_BLACK);
    if (lk_save_get(SV_SCORE, 0) <= 0) {
        hud_box(lk_bot, 20, 50, 216, 70, 0);
        lk_text_csh(lk_bot, LK_FONT_M, 128, 62, LK_TR("No scores yet!"), LK_WHITE, LK_BLACK);
        lk_text_csh(lk_bot, LK_FONT_S, 128, 88, LK_TR("Get out there and start kicking, bru."), LK_GOLD_L, LK_BLACK);
    } else {
        for (int i = 0; i < 5; i++) {
            int sc = lk_save_get(SV_SCORE + i, 0);
            int y = 30 + i * 26;
            if (i == 0) lk_round_rect(lk_bot, 20, y, 216, 22, 8, LK_RGB(0, 100, 60), 32);
            else hud_box(lk_bot, 20, y, 216, 22, 0);
            snprintf(b, sizeof b, "#%d", i + 1);
            lk_text_sh(lk_bot, LK_FONT_M, 30, y + 3, b, i == 0 ? LK_GOLD : LK_GOLD_L, LK_BLACK);
            if (sc > 0) {
                snprintf(b, sizeof b, "%d", sc);
                lk_text_sh(lk_bot, LK_FONT_M, 70, y + 3, b, LK_WHITE, LK_BLACK);
                snprintf(b, sizeof b, LK_TR("%d goal%s"), lk_save_get(SV_GOALS + i, 0), lk_save_get(SV_GOALS + i, 0) == 1 ? "" : LK_TR("s"));
                lk_text_sh(lk_bot, LK_FONT_S, 228 - lk_text_w(LK_FONT_S, b), y + 5, b, LK_RGB(170, 200, 185), LK_BLACK);
            } else {
                lk_text_sh(lk_bot, LK_FONT_M, 70, y + 3, "---", LK_GREY, LK_BLACK);
            }
        }
    }
    fast_button(lk_bot, 88, 164, 80, 24, LK_TR("Back"), true);
    lk_fade_in(10);
    for (;;) {
        lk_input();
        if ((lk_down & (KEY_B | KEY_A)) || lk_tap_in(88, 164, 80, 24)) { lk_ui_back(); break; }
        lk_present();
    }
    lk_fade_out(10);
    game_steps();
}

void transition_out(void) { lk_fade_out(12); }

// ------------------------------------------------------------------------------------------ main
static void title_bottom(LkMenu *m) {
    fast_img(lk_bot, &imMenuBg);
    lk_text_ol(lk_bot, LK_FONT_M, 128, 8, LK_TR("HOWZIT, KICKER!"), LK_GOLD, LK_BLACK);
    fast_menu_draw(lk_bot, m);
    lk_text_csh(lk_bot, LK_FONT_S, 128, 176, "(c) Lekker Studios", LK_RGB(150, 190, 170), LK_BLACK);
}

int main(void) {
    lk_init();
    timing_init();
    art_init();
    lk_save_open("springbokkick");
    lk_studio_intro();
    title_setup();
    snd_anthem();
    const char *items[] = {LK_TR("Play"), LK_TR("How to Play"), LK_TR("High Scores"), LK_TR("Exit")};
    LkMenu menu = {0, 4, items, 48, 36, 160, 28, 8};
    bool fadeIn = true;
    int lastSel = -1;
    for (;;) {
        lk_input();
        title_tick();
        int r = lk_menu_update(&menu);
        draw_title_top();
        if (menu.sel != lastSel || fadeIn) {
            title_bottom(&menu);
            lastSel = menu.sel;
        }
        if (fadeIn) {
            lk_fade_in(16);
            fadeIn = false;
        } else {
            lk_present();
        }
        if (r == 0) {
            int m = mode_select();
            if (m >= 0) {
                int out;
                do {
                    out = play_session(m);
                } while (out == OUT_RETRY);
                title_setup();
                snd_anthem();
                snd_music_vol(100);
                fadeIn = true;
            } else {
                lastSel = -1;
            }
        } else if (r == 1) {
            howto();
            fadeIn = true;
        } else if (r == 2) {
            high_scores();
            fadeIn = true;
        } else if (r == 3) {
            lk_fade_out(20);
            snd_music_stop();
            return 0;
        }
    }
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_main_c(void) {
    for (unsigned i = 0; i < sizeof(modeNames) / sizeof(modeNames[0]); i++) modeNames[i] = lk_tr(modeNames[i]);
    for (unsigned i = 0; i < sizeof(modeSubs) / sizeof(modeSubs[0]); i++) modeSubs[i] = lk_tr(modeSubs[i]);
    for (unsigned i = 0; i < sizeof(modeDesc) / sizeof(modeDesc[0]); i++) modeDesc[i] = lk_tr(modeDesc[i]);
}
