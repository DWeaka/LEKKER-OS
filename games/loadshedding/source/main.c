// Lekker Load Shedding Dash - title, menus, how-to, high scores, results
#include "game.h"
#include "lk_howto.h"
#include <stdio.h>
#include <string.h>

SaveData save;

#define SAVE_MAGIC 0x4C534431   // 'LSD1'

static void save_read(void) {
    lk_save_open("loadshedding");
    memset(&save, 0, sizeof save);
    if (lk_save_get(0, 0) != SAVE_MAGIC) return;
    save.best_dist = lk_save_get(1, 0);
    save.tutorial_done = lk_save_get(2, 0);
    save.runs = lk_save_get(3, 0);
    save.best_stage = lk_save_get(4, 0);
    save.last_initials = lk_save_get(5, 0);
    for (int i = 0; i < 5; i++) {
        save.score[i] = lk_save_get(6 + i, 0);
        save.initials[i] = lk_save_get(11 + i, 0);
        save.stage[i] = lk_save_get(16 + i, 0);
        save.dist[i] = lk_save_get(21 + i, 0);
    }
}

void save_write(void) {
    lk_save_set(0, SAVE_MAGIC);
    lk_save_set(1, save.best_dist);
    lk_save_set(2, save.tutorial_done);
    lk_save_set(3, save.runs);
    lk_save_set(4, save.best_stage);
    lk_save_set(5, save.last_initials);
    for (int i = 0; i < 5; i++) {
        lk_save_set(6 + i, save.score[i]);
        lk_save_set(11 + i, save.initials[i]);
        lk_save_set(16 + i, save.stage[i]);
        lk_save_set(21 + i, save.dist[i]);
    }
    lk_save_commit();
}

static void initials_str(int v, char *out) {
    for (int i = 0; i < 3; i++) {
        int c = (v >> (i * 8)) & 0xFF;
        out[i] = (c >= 'A' && c <= 'Z') ? (char)c : '-';
    }
    out[3] = 0;
}

// ---------------------------------------------------------------- drawing helpers
static void fill_poly(u16 *fb, const int *xs, const int *ys, int n, u16 col) {
    int miny = 999, maxy = -999;
    for (int i = 0; i < n; i++) { if (ys[i] < miny) miny = ys[i]; if (ys[i] > maxy) maxy = ys[i]; }
    for (int y = miny; y <= maxy; y++) {
        int xi[16], k = 0;
        for (int i = 0; i < n && k < 16; i++) {
            int j = (i + 1) % n;
            int y0 = ys[i], y1 = ys[j];
            if ((y0 <= y && y1 > y) || (y1 <= y && y0 > y)) xi[k++] = xs[i] + (y - y0) * (xs[j] - xs[i]) / (y1 - y0);
        }
        for (int a = 0; a < k; a++) for (int b = a + 1; b < k; b++) if (xi[b] < xi[a]) { int t = xi[a]; xi[a] = xi[b]; xi[b] = t; }
        for (int a = 0; a + 1 < k; a += 2) lk_fill(fb, xi[a], y, xi[a + 1] - xi[a] + 1, 1, col);
    }
}

static void star(u16 *fb, int cx, int cy, int r, u16 col, u16 ol) {
    int xs[10], ys[10];
    for (int pass = 0; pass < 2; pass++) {
        int R = pass ? r : r + 2;
        for (int i = 0; i < 10; i++) {
            int a = i * 4096 / 10 - 1024;
            int rr = (i & 1) ? R * 2 / 5 : R;
            xs[i] = cx + (lk_icos(a) * rr >> 12);
            ys[i] = cy + (lk_isin(a) * rr >> 12);
        }
        fill_poly(fb, xs, ys, 10, pass ? col : ol);
    }
}

// title / menu backdrop scene: scrolling street, runner, occasional demo blackout
static int titleCam = 0, titleT = 0;

static void title_scene(bool withRunner, bool allowBlackout) {
    titleCam += 1;
    titleT++;
    int ph = titleT % 900;
    bool dark = allowBlackout && ph > 640 && ph < 820 && !(ph < 660 && (ph & 4));
    g_clip_full();
    int feetY = GROUND_Y;
    int fr = (titleT / 5) & 7;
    if (!dark) {
        scene_draw(lk_top, titleCam, false, titleT);
    } else {
        scene_draw(lk_top, titleCam, true, titleT);
        int tx = 112, ty = feetY - 26, rx = 74, ry = 58;
        gclip.x0 = tx - rx; gclip.x1 = tx + rx; gclip.y0 = ty - ry; gclip.y1 = ty + ry > LK_H ? LK_H : ty + ry;
        scene_draw(litbuf, titleCam, false, titleT);
        g_clip_full();
        g_light_compose(lk_top, litbuf, tx, ty, rx, ry);
    }
    if (withRunner) {
        g_shadow(lk_top, 84, GROUND_Y + 1, 12, 3);
        g_spr(lk_top, &art.runner, fr, RUNNER_W, 66, feetY - 47, 0);
        if (dark && ph < 720) bubble(lk_top, 96, feetY - 46, "Eish!", LK_WHITE, LK_RGB(30, 20, 30));
    }
    if (ph == 641) sfx_vol(SFX_POWERDOWN, 70, 64);
    if (ph == 820) sfx_vol(SFX_FLICKER, 70, 64);
}

static void draw_logo(int t) {
    int bob = lk_isin(t * 40) >> 10;
    g_spr(lk_top, &art.logo, 0, art.logo.w, 4, 6 + bob, 0);
}

// ---------------------------------------------------------------- how to play (picture-first, lk_howto kit)
#define HOWTO_PAGES 6
static const char *capA[HOWTO_PAGES] = {"Keep your phone alive!", "Tap JUMP or press A", "Hold SLIDE or press Down",
                                        "Power cut? Stay in the light", "Grab glowing power-ups", "Reach the charge spaza!"};
static const char *capB[HOWTO_PAGES] = {"0% battery = game over", "Tap again in the air: double jump", "Duck under booms & cables",
                                        "Stages 1 to 8 get faster", "Each one saves your run", "One bump = game over!"};

// simulated jump height for a demo: jump at frame 0, optional double jump at frame dj (or -1)
static int demo_jump(int u, int dj) {
    int y = 0, v = 0;
    bool air = false;
    for (int i = 0; i <= u; i++) {
        if (i == 0) { v = 1536; air = true; }
        if (i == dj && dj >= 0) v = 1380;
        if (!air) break;
        y += v; v -= 92;
        if (y <= 0) { y = 0; air = false; }
    }
    return y >> 8;
}

static void howto_top(int page, int t) {
    g_clip_full();
    int L = t % 150;
    char b[48];
    switch (page) {
    case 0: {
        scene_draw(lk_top, 300 + t * 2, false, t);
        int ix = 256 - L * 2;                       // battery item flying in
        int got = ix < 72;
        if (!got) g_spr(lk_top, &art.battery, 0, art.battery.w, ix, GROUND_Y - 30, 0);
        else if (L < 110) lk_text_ol(lk_top, LK_FONT_M, 70, 96 - (L - 92), "+8%", LK_RGB(120, 255, 140), LK_BLACK);
        g_shadow(lk_top, 58, GROUND_Y + 1, 12, 3);
        g_spr(lk_top, &art.runner, (t / 5) & 7, RUNNER_W, 40, GROUND_Y - 47, 0);
        int pct = got ? 26 + 8 - (L - 92) / 12 : 30 - L / 12;
        draw_battery_icon(lk_top, 186, 26, 52, 24, pct, true);
        snprintf(b, sizeof b, "%d%%", pct);
        lk_text_ol(lk_top, LK_FONT_M, 210, 30, b, LK_WHITE, LK_BLACK);
        break;
    }
    case 1: {
        scene_draw(lk_top, 600 + t * 2, false, t);
        int bx = 256 - L * 2;
        int jt = 50, u = L - jt;
        int jy = (u >= 0 && u < 60) ? demo_jump(u, 14) : 0;
        g_shadow(lk_top, bx + 3, GROUND_Y + 1, 15, 3);
        g_spr(lk_top, &art.bin, 0, 22, bx, GROUND_Y - 31, 0);
        g_spr(lk_top, &art.coin, (t >> 3) & 3, 14, bx + 4, GROUND_Y - 110, 0);
        g_shadow(lk_top, 58, GROUND_Y + 1, 12, 3);
        int fr = jy ? (u > 14 && u < 38 ? 11 + ((u - 14) / 6) % 4 : 9) : (t / 5) & 7;
        g_spr(lk_top, &art.runner, fr, RUNNER_W, 40, GROUND_Y - 47 - jy, 0);
        break;
    }
    case 2: {
        scene_draw(lk_top, 900 + t * 2, false, t);
        int bx = 256 - L * 2;
        bool sl = bx < 120 && bx > -40;
        g_spr(lk_top, &art.boom, 0, 76, bx, GROUND_Y - 47, 0);
        g_shadow(lk_top, 58, GROUND_Y + 1, 12, 3);
        g_spr(lk_top, &art.runner, sl ? 15 + ((t >> 3) & 1) : (t / 5) & 7, RUNNER_W, 40, GROUND_Y - 47, 0);
        break;
    }
    case 3: {
        int c = 1300 + t * 2;
        scene_draw(lk_top, c, true, t);
        int tx = 106, ty = GROUND_Y - 26, rx = 72, ry = 58;
        gclip.x0 = tx - rx; gclip.x1 = tx + rx; gclip.y0 = ty - ry; gclip.y1 = LK_H;
        scene_draw(litbuf, c, false, t);
        g_clip_full();
        g_light_compose(lk_top, litbuf, tx, ty, rx, ry);
        g_spr(lk_top, &art.runner, (t / 5) & 7, RUNNER_W, 60, GROUND_Y - 47, 0);
        int st = 1 + (t / 45) % 8;
        lk_round_rect(lk_top, 8, 22, 84, 18, 8, stage_color(st), 32);
        snprintf(b, sizeof b, LK_TR("STAGE %d"), st);
        lk_text_c(lk_top, LK_FONT_M, 50, 23, b, LK_BLACK);
        break;
    }
    case 4: {
        scene_draw(lk_top, 2000 + t * 2, false, t);
        int k = (t / 60) % 4;
        int ix = 256 - (t % 60) * 3;
        int bob = lk_isin(t * 64) >> 11;
        if (ix > 70) {
            g_glow(lk_top, ix + 11, GROUND_Y - 62 + bob, 15, LK_RGB(255, 220, 90));
            g_spr(lk_top, &art.powerups, k, 22, ix, GROUND_Y - 73 + bob, 0);
        }
        int u = (t % 60) - 38;
        int jy = (u >= 0) ? demo_jump(u, -1) : 0;
        if (k == 0 && ix <= 70) g_glow(lk_top, 62, GROUND_Y - 22 - jy, 24, LK_RGB(255, 200, 60));
        g_spr(lk_top, &art.runner, jy ? 9 : (t / 5) & 7, RUNNER_W, 40, GROUND_Y - 47 - jy, 0);
        break;
    }
    default: {
        int c = 2600 + t;
        scene_draw(lk_top, c, false, t);
        int sx = 220 - L;
        g_spr(lk_top, &art.shop, 0, art.shop.w, sx, 162 - art.shop.h, 0);
        if (t & 16) g_glow(lk_top, sx + 54, 162 - art.shop.h + 10, 14, LK_RGB(255, 220, 120));
        g_spr(lk_top, &art.runner, (t / 5) & 7, RUNNER_W, 40, GROUND_Y - 47, 0);
        if (sx + 54 < 62 && sx + 54 > 30) lk_text_ol(lk_top, LK_FONT_M, 70, 80, "+35%", LK_RGB(120, 255, 140), LK_BLACK);
        break;
    }
    }
    lk_hp_header(lk_top, "LOAD SHEDDING DASH", page, HOWTO_PAGES);
    lk_hp_caption(lk_top, 140, capA[page], capB[page]);
}

static void howto_bot(int page, int t) {
    int L = t % 150;
    lk_copy(lk_bot, page == 3 ? &art.phone_dark : &art.phone_app);
    phone_status(lk_bot, page == 3, 8700, 600);
    g_clip_full();
    switch (page) {
    case 0: {
        const LkImage *ims[4] = {&art.battery, &art.bank, &art.lamp, &art.coin};
        const char *lb[4] = {"+8%", "+20%", "+12%", "R5"};
        for (int i = 0; i < 4; i++) {
            int x = 34 + i * 52;
            bool hi = ((t / 30) & 3) == i;
            lk_round_rect(lk_bot, x - 10, 56, 44, 64, 10, hi ? LK_GOLD_L : LK_WHITE, 32);
            g_spr(lk_bot, ims[i], i == 3 ? (t >> 3) & 3 : 0, i == 3 ? 14 : ims[i]->w, x + 12 - (i == 3 ? 7 : ims[i]->w / 2), 66, 0);
            lk_text_c(lk_bot, LK_FONT_M, x + 12, 96, lb[i], i == 3 ? LK_RGB(190, 120, 10) : LK_GREEN);
        }
        lk_text_c(lk_bot, LK_FONT_S, 128, 128, LK_TR("Hit anything = game over!"), LK_RGB(150, 40, 40));
        break;
    }
    case 1: {
        bool press = (L >= 48 && L < 56) || (L >= 62 && L < 70);
        g_button(lk_bot, 0, press, 24, 70);
        lk_hp_stylus(lk_bot, 76, press ? 92 : 84, press);
        if (L >= 48 && L < 64) lk_hp_tap(lk_bot, 76, 92, L - 48);
        if (L >= 62 && L < 78) lk_hp_tap(lk_bot, 76, 92, L - 62);
        lk_hp_or(lk_bot, 140, 92);
        lk_hp_button(lk_bot, 170, 78, 'A', press);
        lk_hp_button(lk_bot, 170, 110, 'B', false);
        lk_hp_dpad(lk_bot, 214, 94, press ? LK_HP_UP : 0);
        break;
    }
    case 2: {
        bool held = L >= 68 && L < 128;
        g_button(lk_bot, 1, held, 24, 70);
        lk_hp_stylus(lk_bot, 76, held ? 92 : 84, held);
        lk_hp_or(lk_bot, 144, 92);
        lk_hp_dpad(lk_bot, 196, 88, held ? LK_HP_DOWN : 0);
        lk_hp_shoulder(lk_bot, 196, 128, "R", held);
        break;
    }
    case 3: {
        int st = 1 + (t / 45) % 8;
        lk_round_rect(lk_bot, 24, 56, 70, 60, 10, stage_color(st), 32);
        char b[16];
        snprintf(b, sizeof b, "%d", st);
        lk_text_c(lk_bot, LK_FONT_S, 59, 60, LK_TR("STAGE"), LK_BLACK);
        lk_text_ol(lk_bot, LK_FONT_XL, 59, 74, b, LK_WHITE, LK_BLACK);
        lk_round_rect(lk_bot, 104, 56, 128, 60, 10, LK_RGB(150, 24, 34), 32);
        lk_text_c(lk_bot, LK_FONT_S, 168, 60, LK_TR("POWER BACK IN"), LK_GOLD_L);
        snprintf(b, sizeof b, "0:%02d", 9 - (t / 60) % 10);
        lk_text_c(lk_bot, LK_FONT_L, 168, 78, b, LK_WHITE);
        lk_text_c(lk_bot, LK_FONT_S, 128, 128, LK_TR("Torch on = battery drains faster"), LK_GOLD_L);
        break;
    }
    case 4: {
        const char *nm[4] = {LK_TR("Genny"), LK_TR("Inverter"), LK_TR("Candle"), LK_TR("Solar")};
        const char *ds[4] = {LK_TR("Smash!"), LK_TR("No drain"), LK_TR("Big light"), LK_TR("Charge")};
        int k = (t / 60) % 4;
        for (int i = 0; i < 4; i++) {
            int x = 22 + i * 54;
            lk_round_rect(lk_bot, x, 54, 50, 76, 10, i == k ? LK_GOLD_L : LK_WHITE, 32);
            g_spr(lk_bot, &art.powerups, i, 22, x + 14, 62 + (i == k ? (lk_isin(t * 80) >> 11) : 0), 0);
            lk_text_c(lk_bot, LK_FONT_S, x + 25, 92, nm[i], LK_GREEN_D);
            lk_text_c(lk_bot, LK_FONT_S, x + 25, 108, ds[i], LK_RGB(90, 80, 70));
        }
        break;
    }
    default: {
        lk_round_rect(lk_bot, 20, 54, 216, 18, 8, LK_RGB(214, 240, 220), 32);
        char b[48];
        snprintf(b, sizeof b, LK_TR("CHARGE POINT: %d m"), 160 - L > 0 ? (160 - L) / 2 : 0);
        lk_text(lk_bot, LK_FONT_S, 30, 56, b, LK_GREEN_D);
        const LkImage *ob[4] = {&art.dog, &art.pothole, &art.trolley, &art.hadeda};
        int fw[4] = {36, 42, 34, 32};
        for (int i = 0; i < 4; i++) g_spr(lk_bot, ob[i], 0, fw[i], 26 + i * 54, 88 + (i == 1 ? 14 : 0), 0);
        lk_text_c(lk_bot, LK_FONT_S, 128, 124, LK_TR("Score = metres + Rands + bonuses"), LK_RGB(60, 56, 60));
        break;
    }
    }
    lk_hp_nav(lk_bot, page, HOWTO_PAGES);
    botDirty = true;
}

static void how_to_play(void) {
    int page = 0, t = 0;
    fade_out(12);
    howto_top(0, 0);
    howto_bot(0, 0);
    present();
    fade_in(12);
    u32 lastV = vblanks;
    for (;;) {
        lk_input();
        if (lk_hp_input(&page, HOWTO_PAGES, &t) < 0) break;
        u32 now = vblanks;
        int steps = (int)(now - lastV);
        lastV = now;
        if (steps < 1) steps = 1;
        if (steps > 4) steps = 4;
        t += steps;
        howto_top(page, t);
        howto_bot(page, t);
        botDirty = true; present();
    }
    fade_out(12);
}

// ---------------------------------------------------------------- high scores
static void draw_scores_top(int t, int highlight) {
    title_scene(false, false);
    lk_fill_alpha(lk_top, 16, 10, 224, 172, LK_BLACK, 20);
    lk_text_ol(lk_top, LK_FONT_L, 128, 14, LK_TR("HIGH SCORES"), LK_GOLD, LK_BLACK);
    lk_fill(lk_top, 40, 40, 176, 2, LK_GOLD);
    if (save.score[0] <= 0) {
        lk_text_ol(lk_top, LK_FONT_M, 128, 80, LK_TR("No scores yet!"), LK_WHITE, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_S, 128, 102, LK_TR("Go run before the power goes, bru."), LK_GOLD_L, LK_BLACK);
        return;
    }
    char b[40], ini[4];
    for (int i = 0; i < 5; i++) {
        int y = 50 + i * 25;
        u16 c = i == 0 ? LK_GOLD : LK_WHITE;
        if (i == highlight && (t & 16)) c = LK_RGB(120, 255, 140);
        if (save.score[i] <= 0) { lk_text_sh(lk_top, LK_FONT_M, 30, y, "---", LK_GREY, LK_BLACK); continue; }
        snprintf(b, sizeof b, "%d.", i + 1);
        lk_text_sh(lk_top, LK_FONT_M, 26, y, b, c, LK_BLACK);
        initials_str(save.initials[i], ini);
        lk_text_sh(lk_top, LK_FONT_M, 48, y, ini, c, LK_BLACK);
        snprintf(b, sizeof b, "%d", save.score[i]);
        lk_text_sh(lk_top, LK_FONT_M, 128 - lk_text_w(LK_FONT_M, b) / 2 + 10, y, b, c, LK_BLACK);
        snprintf(b, sizeof b, LK_TR("%dm  St.%d"), save.dist[i], save.stage[i]);
        lk_text_sh(lk_top, LK_FONT_S, 228 - lk_text_w(LK_FONT_S, b), y + 3, b, LK_GOLD_L, LK_BLACK);
    }
}

static void high_scores(void) {
    fade_out(12);
    int t = 0;
    for (;;) {
        lk_input();
        t++;
        bool back = (lk_down & (KEY_B | KEY_A | KEY_START)) || lk_tap_in(70, 146, 116, 28);
        draw_scores_top(t, -1);
        lk_copy(lk_bot, &art.phone_app);
        phone_status(lk_bot, false, 8700, 600);
        char b[64];
        lk_round_rect(lk_bot, 18, 50, 220, 92, 10, LK_WHITE, 32);
        lk_text(lk_bot, LK_FONT_M, 28, 54, LK_TR("Your stats"), LK_GREEN);
        snprintf(b, sizeof b, LK_TR("Best distance: %d m"), save.best_dist);
        lk_text(lk_bot, LK_FONT_S, 28, 76, b, LK_RGB(40, 36, 44));
        snprintf(b, sizeof b, LK_TR("Highest stage survived: %d"), save.best_stage);
        lk_text(lk_bot, LK_FONT_S, 28, 92, b, LK_RGB(40, 36, 44));
        snprintf(b, sizeof b, LK_TR("Runs: %d"), save.runs);
        lk_text(lk_bot, LK_FONT_S, 28, 108, b, LK_RGB(40, 36, 44));
        lk_text(lk_bot, LK_FONT_S, 28, 124, lk_save_ok() ? LK_TR("Scores are saved to SD.") : LK_TR("(No SD card: scores not saved)"), LK_GREY);
        lk_button(lk_bot, 70, 146, 116, 28, LK_TR("Back"), true);
        botDirty = true; present();
        if (t == 1) fade_in(12);
        if (back) { lk_ui_back(); break; }
    }
    fade_out(12);
}

// ---------------------------------------------------------------- initials entry
static int enter_initials(int score) {
    int v = save.last_initials ? save.last_initials : ('L' | ('E' << 8) | ('K' << 16));
    char c[3];
    for (int i = 0; i < 3; i++) { c[i] = (char)((v >> (i * 8)) & 0xFF); if (c[i] < 'A' || c[i] > 'Z') c[i] = 'A'; }
    int pos = 0, t = 0;
    for (;;) {
        lk_input();
        t++;
        if (lk_down & KEY_LEFT) { pos = (pos + 2) % 3; lk_ui_move(); }
        if (lk_down & KEY_RIGHT) { pos = (pos + 1) % 3; lk_ui_move(); }
        if (lk_down & KEY_UP) { c[pos] = c[pos] == 'Z' ? 'A' : c[pos] + 1; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { c[pos] = c[pos] == 'A' ? 'Z' : c[pos] - 1; lk_ui_move(); }
        for (int i = 0; i < 3; i++) {
            int x = 58 + i * 50;
            if (lk_tap_in(x, 52, 40, 24)) { pos = i; c[i] = c[i] == 'Z' ? 'A' : c[i] + 1; lk_ui_move(); }
            if (lk_tap_in(x, 118, 40, 24)) { pos = i; c[i] = c[i] == 'A' ? 'Z' : c[i] - 1; lk_ui_move(); }
            if (lk_tap_in(x, 78, 40, 38)) { pos = i; lk_ui_move(); }
        }
        bool ok = (lk_down & (KEY_A | KEY_START)) || lk_tap_in(70, 148, 116, 28);
        if (ok && (lk_down & KEY_A) && pos < 2) { pos++; lk_ui_select(); ok = false; }
        // top
        title_scene(true, false);
        lk_fill_alpha(lk_top, 20, 40, 216, 90, LK_BLACK, 18);
        lk_text_ol(lk_top, LK_FONT_L, 128, 48, LK_TR("TOP 5 SCORE!"), (t & 16) ? LK_GOLD : LK_GOLD_L, LK_BLACK);
        char b[48];
        snprintf(b, sizeof b, "%d", score);
        lk_text_ol(lk_top, LK_FONT_XL, 128, 76, b, LK_WHITE, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_S, 128, 114, LK_TR("Enter your initials"), LK_WHITE, LK_BLACK);
        // bottom
        lk_copy(lk_bot, &art.phone_app);
        phone_status(lk_bot, false, 500, 1200);
        for (int i = 0; i < 3; i++) {
            int x = 58 + i * 50;
            lk_round_rect(lk_bot, x, 52, 40, 22, 8, LK_GREEN, 32);
            lk_text_c(lk_bot, LK_FONT_M, x + 20, 55, "^", LK_GOLD_L);
            lk_round_rect(lk_bot, x, 78, 40, 38, 8, i == pos ? LK_GOLD : LK_WHITE, 32);
            lk_round_rect(lk_bot, x, 78, 40, 38, 8, LK_BLACK, i == pos ? 0 : 4);
            char s[2] = {c[i], 0};
            lk_text_c(lk_bot, LK_FONT_L, x + 20, 84, s, LK_RGB(30, 30, 40));
            lk_round_rect(lk_bot, x, 120, 40, 22, 8, LK_GREEN, 32);
            lk_text_c(lk_bot, LK_FONT_M, x + 20, 122, "v", LK_GOLD_L);
        }
        lk_button(lk_bot, 70, 148, 116, 28, "OK", true);
        botDirty = true; present();
        if (ok) {
            lk_ui_select();
            return c[0] | (c[1] << 8) | (c[2] << 16);
        }
    }
}

// ---------------------------------------------------------------- results
static int results(const RunResult *r, bool *newBest, int rank) {
    int stars = 1;
    if (r->score >= 1500 || r->maxStage >= 3) stars = 2;
    if (r->score >= 4000 || r->maxStage >= 5) stars = 3;
    char ach[2][64];
    int na = 0;
    int survived = r->blackouts > 0 ? r->maxStage - (r->stage == r->maxStage && r->blackouts < r->maxStage ? 1 : 0) : 0;
    if (r->maxStage > 1) survived = r->maxStage - 1;
    if (r->maxStage >= 8 && r->blackouts >= 8) snprintf(ach[na++], 64, LK_TR("Survived Stage 8! Absolute legend!"));
    else if (survived >= 1) snprintf(ach[na++], 64, LK_TR("Survived Stage %d!"), survived);
    if (na < 2 && r->charges >= 2) snprintf(ach[na++], 64, LK_TR("Charge-point champion (%dx)!"), r->charges);
    if (na < 2 && r->hits == 0 && r->dist > 150) snprintf(ach[na++], 64, LK_TR("Not a scratch!"));
    if (na < 2 && r->coins >= 40) snprintf(ach[na++], 64, LK_TR("Rich! R%d in your pocket"), r->coins * 5);
    if (na < 2 && r->powerups >= 3) snprintf(ach[na++], 64, LK_TR("Power-up collector!"));
    if (na < 2 && r->blackouts >= 1) snprintf(ach[na++], 64, LK_TR("Ran through %d blackout%s"), r->blackouts, r->blackouts > 1 ? LK_TR("s") : "");
    if (na == 0) snprintf(ach[na++], 64, r->crashed ? LK_TR("Eish, one bump and it's over!") : LK_TR("Eish, the phone died early. Again!"));
    const char *it[2] = {LK_TR("Run again"), LK_TR("Title")};
    LkMenu m = {0, 2, it, 22, 146, 104, 30, 0};
    int t = 0;
    if (*newBest) sfx(SFX_FANFARE);
    static struct { int x, y, vx, vy; u16 c; } conf[40];
    static const u16 cc[6] = {LK_GREEN, LK_GOLD, LK_RED, LK_BLUE, LK_WHITE, LK_BLACK};
    for (int i = 0; i < 40; i++) { conf[i].x = lk_rand_range(0, 255) << 8; conf[i].y = -(lk_rand_range(0, 190) << 8); conf[i].vx = lk_rand_range(-80, 80); conf[i].vy = lk_rand_range(150, 380); conf[i].c = cc[i % 6]; }
    mus_start(MUS_DARK);
    for (;;) {
        lk_input();
        t++;
        int sel = -1;
        if (lk_down & KEY_LEFT) { m.sel = 0; lk_ui_move(); }
        if (lk_down & KEY_RIGHT) { m.sel = 1; lk_ui_move(); }
        if (lk_down & (KEY_A | KEY_START)) { sel = m.sel; lk_ui_select(); }
        if (lk_tap_in(22, 146, 104, 30)) { sel = 0; lk_ui_select(); }
        if (lk_tap_in(130, 146, 104, 30)) { sel = 1; lk_ui_select(); }
        if (lk_down & KEY_B) { sel = 1; lk_ui_back(); }
        // ---- top: sad runner on the kerb at dusk + stats
        g_clip_full();
        scene_draw(lk_top, 1100, true, t);
        g_glow(lk_top, 58, 142, 30, LK_RGB(255, 200, 120));
        g_spr(lk_top, &art.runner_sad, 0, art.runner_sad.w, 12, 182 - art.runner_sad.h, 0);
        lk_round_rect(lk_top, 112, 22, 136, 128, 12, LK_BLACK, 20);
        lk_text_ol(lk_top, LK_FONT_L, 128, 2, *newBest ? LK_TR("NEW HIGH SCORE!") : (r->crashed ? LK_TR("GAME OVER!") : LK_TR("PHONE DIED!")), *newBest && (t & 16) ? LK_GOLD : LK_WHITE, LK_BLACK);
        char b[48];
        snprintf(b, sizeof b, "%d", r->score);
        lk_text_ol(lk_top, LK_FONT_XL, 180, 26, b, LK_GOLD_L, LK_BLACK);
        for (int s = 0; s < 3; s++) {
            bool on = s < stars && t > 20 + s * 12;
            star(lk_top, 154 + s * 26, 76, on ? 10 + (t < 32 + s * 12 ? 3 : 0) : 9, on ? LK_GOLD : LK_RGB(70, 70, 80), LK_BLACK);
            if (on && t == 21 + s * 12) sfx_vol(SFX_COIN, 100, 64);
        }
        snprintf(b, sizeof b, LK_TR("Distance  %d m"), r->dist);
        lk_text_sh(lk_top, LK_FONT_S, 122, 92, b, LK_WHITE, LK_BLACK);
        snprintf(b, sizeof b, LK_TR("Rands  R%d"), r->coins * 5);
        lk_text_sh(lk_top, LK_FONT_S, 122, 105, b, LK_WHITE, LK_BLACK);
        snprintf(b, sizeof b, LK_TR("Reached  Stage %d"), r->maxStage);
        lk_text_sh(lk_top, LK_FONT_S, 122, 118, b, LK_WHITE, LK_BLACK);
        snprintf(b, sizeof b, LK_TR("Best  %d m"), save.best_dist);
        lk_text_sh(lk_top, LK_FONT_S, 122, 131, b, LK_GOLD_L, LK_BLACK);
        if (*newBest) {
            for (int i = 0; i < 40; i++) {
                conf[i].x += conf[i].vx; conf[i].y += conf[i].vy;
                if (conf[i].y > (192 << 8)) { conf[i].y = -(4 << 8); conf[i].x = lk_rand_range(0, 255) << 8; }
                lk_fill(lk_top, conf[i].x >> 8, conf[i].y >> 8, 2 + (t + i) % 2, 2, conf[i].c);
            }
        }
        // ---- bottom: phone back on (power bank!) with summary
        lk_copy(lk_bot, &art.phone_app);
        phone_status(lk_bot, false, 300, 2400 + t);
        lk_round_rect(lk_bot, 18, 49, 220, 92, 10, LK_WHITE, 32);
        lk_text(lk_bot, LK_FONT_M, 26, 52, LK_TR("Run summary"), LK_GREEN);
        if (rank >= 0) {
            snprintf(b, sizeof b, "#%d", rank + 1);
            lk_round_rect(lk_bot, 196, 52, 36, 16, 7, LK_GOLD, 32);
            lk_text_c(lk_bot, LK_FONT_S, 214, 53, b, LK_BLACK);
        }
        for (int i = 0; i < na; i++) {
            lk_text(lk_bot, LK_FONT_S, 28, 72 + i * 13, "*", LK_GOLD);
            lk_text(lk_bot, LK_FONT_S, 38, 72 + i * 13, ach[i], LK_RGB(40, 36, 44));
        }
        snprintf(b, sizeof b, LK_TR("Charge points: %d   Hits: %d"), r->charges, r->hits);
        lk_text(lk_bot, LK_FONT_S, 28, 102, b, LK_RGB(100, 96, 90));
        snprintf(b, sizeof b, LK_TR("Power-ups: %d   Blackouts: %d"), r->powerups, r->blackouts);
        lk_text(lk_bot, LK_FONT_S, 28, 116, b, LK_RGB(100, 96, 90));
        lk_button(lk_bot, 22, 146, 104, 30, it[0], m.sel == 0);
        lk_button(lk_bot, 130, 146, 104, 30, it[1], m.sel == 1);
        botDirty = true; present();
        if (t == 1) fade_in(20);
        if (sel >= 0) { fade_out(16); return sel; }
    }
}

static int record_score(const RunResult *r, bool *newBest) {
    *newBest = r->score > save.score[0] && r->score > 0;
    save.runs++;
    if (r->dist > save.best_dist) save.best_dist = r->dist;
    int survived = r->maxStage - 1;
    if (survived > save.best_stage) save.best_stage = survived;
    int rank = -1;
    for (int i = 0; i < 5; i++) if (r->score > save.score[i]) { rank = i; break; }
    if (rank >= 0) {
        for (int i = 4; i > rank; i--) {
            save.score[i] = save.score[i - 1]; save.initials[i] = save.initials[i - 1];
            save.stage[i] = save.stage[i - 1]; save.dist[i] = save.dist[i - 1];
        }
        save.score[rank] = r->score;
        save.stage[rank] = r->maxStage;
        save.dist[rank] = r->dist;
        save.initials[rank] = save.last_initials;
    }
    save_write();
    return rank;
}

// ---------------------------------------------------------------- title
static int title_menu(void) {
    const char *items[4] = {LK_TR("Play"), LK_TR("How to Play"), LK_TR("High Scores"), LK_TR("Exit")};
    static int lastSel = 0;
    LkMenu m = {lastSel, 4, items, 52, 46, 152, 26, 6};
    int t = 0;
    for (;;) {
        lk_input();
        t++;
        int r = lk_menu_update(&m);
        title_scene(true, true);
        draw_logo(t);
        lk_text_sh(lk_top, LK_FONT_S, 6, 180, "Lekker Studios", LK_GOLD_L, LK_BLACK);
        if (save.score[0] > 0) {
            char b[32];
            snprintf(b, sizeof b, LK_TR("BEST %d"), save.score[0]);
            lk_text_sh(lk_top, LK_FONT_S, 250 - lk_text_w(LK_FONT_S, b), 180, b, LK_WHITE, LK_BLACK);
        }
        lk_copy(lk_bot, &art.phone_home);
        char clk[8];
        phone_clock(clk, t);
        lk_text(lk_bot, LK_FONT_S, 24, 12, clk, LK_WHITE);
        lk_text(lk_bot, LK_FONT_S, 144, 12, "100%", LK_WHITE);
        lk_fill(lk_bot, 208, 16, 20, 5, LK_RGB(40, 190, 90));
        lk_text_c(lk_bot, LK_FONT_S, 128, 28, "LEKKER LOAD SHEDDING DASH", LK_GOLD_L);
        lk_menu_draw(lk_bot, &m);
        botDirty = true; present();
        if (t == 1) fade_in(24);
        if (r >= 0) { lastSel = r; return r; }
    }
}

int main(void) {
    lk_init();
    lk_studio_intro();
    art_load();
    vbl_init();
    g_top_init();
    save_read();
    mus_start(MUS_MAIN);
    for (;;) {
        int c = title_menu();
        if (c == 0) {
            fade_out(16);
            bool again = true;
            while (again) {
                again = false;
                bool tut = !save.tutorial_done;
                RunResult r = game_run(tut);
                if (r.quit) { mus_start(MUS_MAIN); break; }
                if (r.restart) { again = true; continue; }
                if (tut && r.dist > 80) { save.tutorial_done = 1; }
                bool nb;
                int rank = record_score(&r, &nb);
                if (rank >= 0) {
                    mus_start(MUS_MAIN);
                    fade_in(1);
                    int ini = enter_initials(r.score);
                    save.initials[rank] = ini;
                    save.last_initials = ini;
                    save_write();
                    fade_out(12);
                }
                int sel = results(&r, &nb, rank);
                if (sel == 0) again = true;
                else mus_start(MUS_MAIN);
            }
        } else if (c == 1) {
            how_to_play();
        } else if (c == 2) {
            high_scores();
        } else {
            fade_out(20);
            mus_stop();
            return 0;
        }
    }
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_main_c(void) {
    for (unsigned i = 0; i < sizeof(capA) / sizeof(capA[0]); i++) capA[i] = lk_tr(capA[i]);
    for (unsigned i = 0; i < sizeof(capB) / sizeof(capB[0]); i++) capB[i] = lk_tr(capB[i]);
}
