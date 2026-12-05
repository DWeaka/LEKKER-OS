// Gameplay: kicking, World Cup Final / Kick Challenge / Practice, pause, results, trophy
#include "game.h"
#include <stdio.h>
#include <string.h>
#include "art_gen.h"

typedef struct {
    int mode;
    int kickNo;
    // final
    int bok, sto, stage, sdRound, kicksMade;
    // challenge
    int score, streak, bestStreak, misses, goals, longest;
    // practice
    int windMode, pGoals, pKicks;
    // current kick
    float kx, ky, windKmh, windX, windY;
    int kickPts;
    char label[64];
    char minute[8];
    bool clockRed;
    float needPow;
    int lastGain, lastMult;
    char lastNote[64];
} Session;

static Session S;
static View V;
static Scene SC;
static Ball B;
static char capText[128];
static int capAge;
static bool firstKickHint;
static bool capPreset;

static u16 pauseTop[LK_W * LK_H] __attribute__((aligned(32)));
static u16 pauseBot[LK_W * LK_H] __attribute__((aligned(32)));

enum { K_MISS = 0, K_GOAL = 1, K_QUIT = -1, K_RESTART = -2, K_MOVE = -3 };

// ------------------------------------------------------------------------------------------ commentary
static const char *cGoal[] = {"Ayoba! Right between the sticks!", "Lekker! Over it goes!", "Sharp sharp! Straight and true!",
                              "What a boot! The crowd goes mal!", "Straight down the middle, bru!",
                              "Howzit! That's a beauty!", "Pure class from the tee!", "Bang! Right over the black dot!"};
static const char *cPostIn[] = {"Ooh, off the upright... and IN!", "Doink! It sneaks over! Lucky!",
                                "Off the post and through - jislaaik!"};
static const char *cBarIn[] = {"Kisses the crossbar... and over!", "Off the bar and OVER! Phew!"};
static const char *cPostOut[] = {"Ooh, off the upright!", "Doink! Eish, so close!", "Hits the post! Agh, no!"};
static const char *cBarOut[] = {"Off the crossbar! No good.", "Smacks the bar and bounces back. Eish!"};
static const char *cWideL[] = {"Eish, wide left.", "Pulled it left, shame.", "Hooked away to the left. Nee!"};
static const char *cWideR[] = {"Eish, wide right.", "Pushed it right, ag no.", "Drifts wide right. Shame, man."};
static const char *cShort[] = {"Eish, it's fallen short!", "Not enough on it, bru.", "Didn't have the legs for that one."};
static const char *cUnder[] = {"Under the crossbar! No good.", "Too low - under the bar!"};
static const char *cTense[] = {"The whole country holds its breath...", "Silence in the stadium...", "He looks up at the posts...",
                               "Steady now, nice and easy...", "Deep breath... the routine..."};
#define PICK(a) (a[lk_rand_range(0, (int)(sizeof(a) / sizeof(a[0])) - 1)])

static void caption(const char *s) {
    strncpy(capText, s, sizeof capText - 1);
    capText[sizeof capText - 1] = 0;
    capAge = 0;
}

static bool is_goal(int ev) { return ev == EV_GOAL || ev == EV_GOAL_POST || ev == EV_GOAL_BAR; }

// ------------------------------------------------------------------------------------------ top HUD (baked per kick)
static void draw_ball_icon(u16 *fb, int x, int y, bool lost) {
    lk_blit_scaled(fb, &imBalls, 0, 0, 32, 32, x, y, 12, 12, 0);
    if (lost) {
        fast_dim(fb, x, y, 12, 12);
        for (int k = 0; k < 2; k++) {
            lk_line(fb, x + 1 + k, y + 1, x + 10 + k, y + 10, LK_RED);
            lk_line(fb, x + 10 + k, y + 1, x + 1 + k, y + 10, LK_RED);
        }
    }
}

static void draw_clock(u16 *fb, bool flash) {
    u16 cc = S.clockRed ? ((flash && ((lk_frame >> 4) & 1)) ? LK_RED : LK_RGB(140, 20, 20)) : LK_RGB(0, 90, 54);
    lk_round_rect(fb, 138, 4, 38, 18, 4, cc, 32);
    lk_text_csh(fb, LK_FONT_S, 157, 7, S.minute, LK_WHITE, LK_BLACK);
}

static void draw_scorebug(u16 *fb) {
    char b[24];
    if (S.mode == MODE_FINAL) {
        hud_box(fb, 2, 2, 134, 22, 24);
        scene_hud_rect(&SC, 2, 2, 176, 22);
        lk_blit(fb, &imEmblem, 5, 3);
        lk_text_sh(fb, LK_FONT_S, 27, 7, "BOK", LK_GOLD, LK_BLACK);
        snprintf(b, sizeof b, "%d", S.bok);
        lk_text_csh(fb, LK_FONT_M, 62, 4, b, LK_WHITE, LK_BLACK);
        lk_fill(fb, 76, 7, 1, 12, LK_RGB(90, 110, 100));
        snprintf(b, sizeof b, "%d", S.sto);
        lk_text_csh(fb, LK_FONT_M, 90, 4, b, LK_WHITE, LK_BLACK);
        lk_text_sh(fb, LK_FONT_S, 104, 7, "NZ", LK_RGB(235, 235, 235), LK_BLACK);
        draw_clock(fb, false);
    } else if (S.mode == MODE_CHALLENGE) {
        hud_box(fb, 2, 2, 152, 22, 24);
        scene_hud_rect(&SC, 2, 2, 152, 22);
        lk_blit(fb, &imEmblem, 5, 3);
        lk_text_sh(fb, LK_FONT_S, 27, 7, LK_TR("SCORE"), LK_GOLD, LK_BLACK);
        snprintf(b, sizeof b, "%d", S.score);
        lk_text_sh(fb, LK_FONT_M, 70, 4, b, LK_WHITE, LK_BLACK);
        for (int i = 0; i < 3; i++) draw_ball_icon(fb, 115 + i * 13, 7, i < S.misses);
        if (S.streak >= 3) {
            int mult = 1 + S.streak / 3;
            if (mult > 5) mult = 5;
            snprintf(b, sizeof b, LK_TR("STREAK %d  x%d"), S.streak, mult);
            draw_pill(fb, 4, 27, lk_text_w(LK_FONT_S, b) + 12, 15, LK_GOLD, 32);
            scene_hud_rect(&SC, 4, 27, lk_text_w(LK_FONT_S, b) + 12, 15);
            lk_text(fb, LK_FONT_S, 10, 28, b, LK_GREEN_D);
        }
    } else {
        hud_box(fb, 2, 2, 120, 22, 24);
        scene_hud_rect(&SC, 2, 2, 120, 22);
        lk_blit(fb, &imEmblem, 5, 3);
        lk_text_sh(fb, LK_FONT_S, 27, 7, LK_TR("PRACTICE"), LK_GOLD, LK_BLACK);
        snprintf(b, sizeof b, "%d/%d", S.pGoals, S.pKicks);
        lk_text_sh(fb, LK_FONT_S, 86, 7, b, LK_WHITE, LK_BLACK);
    }
}

static void bake_hud(u16 *fb) {
    draw_scorebug(fb);
    hud_wind_static(fb, &V, S.windX, S.windY, S.windKmh);
    char b[24];
    float dist = f_sqrt(V.kx * V.kx + V.ky * V.ky);
    int ang = (int)(f_atan2(f_abs(V.kx), V.ky) / F_DEG + 0.5f);
    int y = (S.mode == MODE_CHALLENGE && S.streak >= 3) ? 44 : 27;
    hud_box(fb, 2, y, 86, 15, 18);
    scene_hud_rect(&SC, 2, y, 86, 15);
    scene_hud_rect(&SC, 196, 2, 58, 36);
    snprintf(b, sizeof b, "%dm", (int)(dist + 0.5f));
    lk_text_sh(fb, LK_FONT_S, 7, y + 1, b, LK_WHITE, LK_BLACK);
    snprintf(b, sizeof b, LK_TR("ANGLE %d"), ang);
    hud_text_deg(fb, 34, y + 1, b, LK_GOLD_L);
}

static void rebake(void) { scene_bake(&V, &SC, bake_hud); }

static void present_kick_frame(void) {
    scene_draw(&V, &SC, &B, lk_top);
    hud_wind_anim(lk_top, &V, S.windX, S.windY, S.windKmh);
    if (S.mode == MODE_FINAL && S.clockRed) draw_clock(lk_top, true);
    hud_caption(lk_top, capText, capAge);
    capAge++;
}

// ------------------------------------------------------------------------------------------ pause
static int pause_menu(void) {
    DC_FlushRange(lk_top, sizeof pauseTop);
    DC_FlushRange(lk_bot, sizeof pauseBot);
    fast_copy(pauseTop, lk_top);
    fast_copy(pauseBot, lk_bot);
    fast_dark(pauseTop);
    fast_dark(pauseBot);
    lk_round_rect(pauseTop, 58, 70, 140, 44, 10, LK_RGB(0, 40, 24), 32);
    lk_round_rect(pauseTop, 58, 70, 140, 2, 1, LK_GOLD, 32);
    lk_text_ol(pauseTop, LK_FONT_L, 128, 77, LK_TR("PAUSED"), LK_GOLD, LK_BLACK);
    lk_text_csh(pauseBot, LK_FONT_M, 128, 24, LK_TR("Time out, ref!"), LK_WHITE, LK_BLACK);
    lk_text_csh(pauseBot, LK_FONT_S, 128, 176, LK_TR("START / B: back to the game"), LK_GOLD_L, LK_BLACK);
    DC_FlushRange(pauseTop, sizeof pauseTop);
    DC_FlushRange(pauseBot, sizeof pauseBot);
    snd_music_vol(40);
    lk_ui_select();
    const char *items[] = {LK_TR("Resume"), LK_TR("Restart"), LK_TR("Quit to title")};
    LkMenu m = {0, 3, items, 48, 64, 160, 28, 10};
    int res = 0, lastSel = -1;
    fast_copy(lk_top, pauseTop);
    for (;;) {
        lk_input();
        if (lk_down & (KEY_START | KEY_B)) { lk_ui_back(); res = 0; break; }
        int r = lk_menu_update(&m);
        if (r >= 0) { res = r; break; }
        if (m.sel != lastSel) {
            fast_copy(lk_bot, pauseBot);
            fast_menu_draw(lk_bot, &m);
            lastSel = m.sel;
        }
        lk_present();
    }
    snd_music_vol(95);
    game_steps();
    return res;
}

// ------------------------------------------------------------------------------------------ tee screen
#define BALLX 128
#define BALLY 113
#define MAXPTS 64
#define MX 230
#define MY 44
#define MW 16
#define MH 112
static int swN, swStart;
static short swX[MAXPTS], swY[MAXPTS];
static bool swiping;
static char hintText[64];
static int hintT;

static void tee_bake(void) {
    u16 *fb = gBotCache;
    fast_img(fb, &imTeeBg);
    lk_blit(fb, &imTeeBall, BALLX - 32, 74);
    hud_box(fb, -4, -4, 264, 23, 0);
    lk_fill(fb, 0, 19, LK_W, 1, LK_GOLD);
    lk_text_sh(fb, LK_FONT_S, 5, 3, S.label, LK_GOLD_L, LK_BLACK);
    hud_box(fb, MX - 6, MY - 22, MW + 12, MH + 28, 0);
    lk_fill(fb, MX, MY, MW, MH, LK_RGB(10, 26, 18));
    lk_text_csh(fb, LK_FONT_S, MX + MW / 2, MY - 19, LK_TR("PWR"), LK_GOLD_L, LK_BLACK);
    int zy = MY + MH - (92 * MH / 100);
    lk_fill(fb, MX - 3, zy, 3, 1, LK_RED);
    lk_fill(fb, MX + MW, zy, 3, 1, LK_RED);
    hud_box(fb, 4, 116, 44, 54, 0);
    lk_text_csh(fb, LK_FONT_S, 26, 118, LK_TR("CURVE"), LK_GOLD_L, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 26, 155, "L / R", LK_RGB(170, 190, 180), LK_BLACK);
    hud_box(fb, -4, 174, 264, 22, 0);
    lk_text_csh(fb, LK_FONT_S, 128, 176, LK_TR("Swipe UP through the ball  -  or hold A"), LK_WHITE, LK_BLACK);
    DC_FlushRange(fb, LK_W * LK_H * 2);
}

static void draw_tee_screen(u16 *fb, float aim, int spin, float power, bool meterOn, int ballOff) {
    fast_copy(fb, gBotCache);
    if (ballOff > 0) {
        lk_blit_ex(fb, &imTeeBg, BALLX - 32, 74, 64, 84, BALLX - 32, 74, 0);
        int sz = 64 - ballOff / 3;
        if (sz > 6 && 74 - ballOff > -90)
            lk_blit_scaled(fb, &imTeeBall, 0, 0, 64, 84, BALLX - sz / 2, 74 - ballOff, sz, sz * 84 / 64, 0);
        for (int k = 0; k < 8; k++)
            lk_circle(fb, BALLX + lk_rand_range(-22, 22), 152 + lk_rand_range(-6, 8), lk_rand_range(1, 3), LK_RGB(120, 96, 52), 32);
    } else {
        float a = aim * 3.0f * F_DEG;
        float sx = f_sin(a), cy = f_cos(a);
        int ly = BALLY - 40;
        for (int i = 0; i < 9; i++) {
            float t = 8 + i * 5.8f;
            int px = BALLX + (int)(sx * t + spin * 0.9f * (i * i) / 9.0f), py = ly - (int)(cy * t);
            int r = (i == 8) ? 3 : 2;
            lk_circle(fb, px, py, r + 1, LK_RGB(40, 30, 0), 32);
            lk_circle(fb, px, py, r, ((lk_frame / 4 + 9 - i) % 9) == 0 ? LK_WHITE : LK_GOLD, 32);
        }
    }
    for (int i = 1; i < swN; i++) thick_line(fb, swX[i - 1], swY[i - 1], swX[i], swY[i], i > swN - 4 ? LK_WHITE : LK_GOLD);
    if (swiping && swN) lk_circle(fb, swX[swN - 1], swY[swN - 1], 4, LK_GOLD_L, 32);
    char b[24];
    snprintf(b, sizeof b, LK_TR("AIM %s%d.%d"), aim < 0 ? "-" : "+", (int)f_abs(aim), ((int)(f_abs(aim) * 10)) % 10);
    lk_text_sh(fb, LK_FONT_S, 252 - lk_text_w(LK_FONT_S, b), 3, b, LK_WHITE, LK_BLACK);
    int ph = (int)(power * MH / 100.0f);
    for (int i = 0; i < ph; i += 2) {
        int pct = i * 100 / MH;
        u16 c = pct > 92 ? LK_RED : (pct > 60 ? LK_GOLD : LK_RGB(0, 150 + pct, 70));
        lk_fill(fb, MX + 1, MY + MH - 2 - i, MW - 2, 2, c);
    }
    if (ph > 0) lk_fill(fb, MX + 1, MY + MH - ph, MW - 2, 1, LK_WHITE);
    int ny = MY + MH - (int)(S.needPow * MH / 100.0f);
    lk_fill(fb, MX - 4, ny, MW + 8, 2, LK_GOLD_L);
    lk_fill(fb, MX - 7, ny - 2, 3, 6, LK_GOLD_L);
    if (meterOn && power > 92 && ((lk_frame >> 2) & 1)) lk_text_csh(fb, LK_FONT_S, MX - 14, MY + 2, LK_TR("HARD!"), LK_RED, LK_BLACK);
    for (int i = 0; i <= 8; i++) {
        int px = 24 + (spin * i * i) / 12, py = 150 - i * 3;
        lk_fill(fb, px, py, 2, 2, spin ? LK_GOLD : LK_RGB(150, 160, 150));
    }
    snprintf(b, sizeof b, "%s%d", spin > 0 ? "R" : (spin < 0 ? "L" : ""), spin < 0 ? -spin : spin);
    lk_text_sh(fb, LK_FONT_S, 34, 134, b, LK_WHITE, LK_BLACK);
    if (hintT > 0) {
        hintT--;
        int w = lk_text_w(LK_FONT_M, hintText) + 16;
        lk_round_rect(fb, 128 - w / 2, 26, w, 22, 8, LK_RGB(150, 30, 20), 32);
        lk_text_csh(fb, LK_FONT_M, 128, 29, hintText, LK_WHITE, LK_BLACK);
    }
    if (firstKickHint && !swiping && !meterOn && ballOff == 0) {
        int t = lk_frame % 90;
        int sy = t < 60 ? 172 - t * 2 : 52;
        if (t < 64) {
            for (int y = sy + 4; y < 172; y += 6) lk_fill(fb, BALLX + 1, y, 3, 3, LK_GOLD_L);
            lk_blit(fb, &imStylus, BALLX - 4, sy - 50);
        }
        lk_round_rect(fb, 150, 112, 70, 34, 8, LK_RGB(0, 90, 54), 32);
        lk_text_csh(fb, LK_FONT_S, 185, 114, LK_TR("Swipe UP"), LK_GOLD_L, LK_BLACK);
        lk_text_csh(fb, LK_FONT_S, 185, 129, LK_TR("to kick!"), LK_WHITE, LK_BLACK);
    }
}

static bool eval_swipe(float *power, float *aimOut, float *spinOut) {
    if (swN < 2) return false;
    int x0 = swX[0], y0 = swY[0], x1 = swX[swN - 1], y1 = swY[swN - 1];
    int dy = y0 - y1, dx = x1 - x0;
    if (dy < 30) {
        strcpy(hintText, LK_TR("Swipe further UP!"));
        hintT = 70;
        return false;
    }
    bool hit = false;
    for (int i = 0; i < swN && !hit; i++) {
        if (LK_ABS(swX[i] - BALLX) < 40 && swY[i] > 66 && swY[i] < 162) hit = true;
        if (i > 0 && swY[i - 1] >= BALLY && swY[i] < BALLY) {
            int den = swY[i - 1] - swY[i];
            int xc = swX[i - 1] + (swX[i] - swX[i - 1]) * (swY[i - 1] - BALLY) / (den ? den : 1);
            if (LK_ABS(xc - BALLX) < 40) hit = true;
        }
    }
    if (!hit) {
        strcpy(hintText, LK_TR("Swipe THROUGH the ball!"));
        hintT = 70;
        return false;
    }
    float ang = f_atan2((float)dx, (float)dy) / F_DEG;
    *aimOut = f_clamp(ang * 0.4f, -14, 14);
    int frames = (int)(gVblank - swStart);
    if (frames < 1) frames = 1;
    float speed = dy / (float)frames;
    float p = dy * 100.0f / 140.0f + f_clamp((speed - 8.0f) * 1.5f, -10, 10);
    *power = f_clamp(p, 5, 100);
    float L = f_sqrt((float)(dx * dx + dy * dy));
    float sum = 0;
    for (int i = 1; i < swN - 1; i++) sum += ((swX[i] - x0) * (float)(-(y1 - y0)) + (swY[i] - y0) * (float)(x1 - x0)) / L;
    float avg = swN > 2 ? sum / (swN - 2) : 0;
    *spinOut = f_clamp(-avg / 5.0f, -3, 3);
    return true;
}

// ------------------------------------------------------------------------------------------ kick setup
static void setup_kick_view(void) {
    view_setup(&V, S.kx, S.ky);
    view_render(&V, gGround);
    ball_place(&B, &V);
    scene_reset(&SC);
    scene_exclude(&SC, 0, 0, 180, 62);
    scene_exclude(&SC, 194, 0, 62, 40);
    SC.postClip = 62;
    SC.maxShift = 150;
    fireworks_clear();
    S.needPow = power_needed(&V, S.windX, S.windY);
    if (S.mode == MODE_FINAL) snprintf(SC.big, sizeof SC.big, "%d - %d", S.bok, S.sto);
    else if (S.mode == MODE_CHALLENGE) snprintf(SC.big, sizeof SC.big, "%d", S.score);
    else strcpy(SC.big, LK_TR("PRACTICE"));
    rebake();
    game_steps();
}

static void set_wind(float kmh, float dirDeg) {
    S.windKmh = kmh;
    float ms = kmh / 3.6f;
    S.windX = ms * f_cos(dirDeg * F_DEG);
    S.windY = ms * f_sin(dirDeg * F_DEG);
}

// ------------------------------------------------------------------------------------------ flight bottom (radar)
static int radN;
static short radX[160], radY[160];
static bool radBanner;

static void radar_bake(void) {
    u16 *fb = gBotCache;
    draw_radar(fb, &V, &B, 0, false);
    lk_text_csh(fb, LK_FONT_S, 17, 6, LK_TR("WIND"), LK_GOLD_L, LK_BLACK);
    draw_arrow(fb, 17, 34, S.windX, S.windY, S.windKmh < 1 ? 0 : 16, LK_GOLD);
    char b[16];
    snprintf(b, sizeof b, "%d", (int)(S.windKmh + 0.5f));
    lk_text_csh(fb, LK_FONT_M, 17, 48, b, LK_WHITE, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 17, 66, "km/h", LK_RGB(170, 190, 180), LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 238, 6, LK_TR("HGT"), LK_GOLD_L, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 238, 40, "m", LK_RGB(170, 190, 180), LK_BLACK);
    DC_FlushRange(fb, LK_W * LK_H * 2);
    radBanner = false;
}

static void draw_flight_bottom(bool decided, int ev, int sinceDecide) {
    u16 *fb = lk_bot;
    fast_copy(fb, gBotCache);
    if (radBanner) {
        if (((lk_frame >> 4) & 1))
            lk_text_csh(fb, LK_FONT_S, 128, 106,
                        S.mode == MODE_PRACTICE ? LK_TR("A: kick again   B: move spot") : LK_TR("A / tap: continue"), LK_GOLD_L, LK_BLACK);
        return;
    }
    for (int i = 0; i < radN; i++) lk_fill(fb, radX[i], radY[i], 1, 1, LK_WHITE);
    int px, py;
    radar_pos(B.x, B.y, &px, &py);
    int r = 2 + (int)(B.h / 5);
    if (r > 6) r = 6;
    fast_dim(fb, px - 2, py + 1, 5, 2);
    lk_circle(fb, px, py - (int)(B.h / 3), r + 1, LK_BLACK, 32);
    lk_circle(fb, px, py - (int)(B.h / 3), r, LK_WHITE, 32);
    char b[16];
    snprintf(b, sizeof b, "%d", (int)(B.h + 0.5f));
    lk_text_csh(fb, LK_FONT_M, 238, 22, b, LK_WHITE, LK_BLACK);
    if (decided && sinceDecide > 20) {
        bool good = is_goal(ev);
        int y = 40;
        fast_panel(fb, 40, y, 176, 82, LK_BLACK);
        fast_panel(fb, 40, y, 176, 82, LK_RGB(0, 30, 18));
        lk_fill(fb, 46, y, 164, 3, good ? LK_GOLD : LK_RED);
        const char *big = good ? LK_TR("GOAL!") : (ev == EV_POST_OUT || ev == EV_BAR_OUT ? "DOINK!" : LK_TR("MISSED"));
        lk_text_ol(fb, LK_FONT_XL, 128, y + 6, big, good ? LK_GOLD : LK_RGB(255, 120, 100), LK_BLACK);
        if (S.lastNote[0]) lk_text_csh(fb, LK_FONT_S, 128, y + 46, S.lastNote, LK_WHITE, LK_BLACK);
        DC_FlushRange(fb, LK_W * LK_H * 2);
        fast_copy(gBotCache, fb);
        radBanner = true;
    }
}

// ------------------------------------------------------------------------------------------ kick
static void apply_result(int ev, float dist) {
    bool good = is_goal(ev);
    S.lastNote[0] = 0;
    if (S.mode == MODE_FINAL && S.stage >= 5) {
        if (good) S.kicksMade++;
        snprintf(S.lastNote, sizeof S.lastNote, good ? LK_TR("Pressure kick: slotted!") : LK_TR("Missed under pressure..."));
    } else if (S.mode == MODE_FINAL) {
        if (good) {
            S.bok += S.kickPts;
            S.kicksMade++;
            snprintf(S.lastNote, sizeof S.lastNote, LK_TR("+%d points for the Bokke!"), S.kickPts);
        } else {
            snprintf(S.lastNote, sizeof S.lastNote, LK_TR("No points. Eish."));
        }
        snprintf(SC.big, sizeof SC.big, "%d - %d", S.bok, S.sto);
    } else if (S.mode == MODE_CHALLENGE) {
        if (good) {
            int ang = (int)(f_atan2(f_abs(V.kx), V.ky) / F_DEG);
            int pts = 100 + (int)(8 * (dist - 22)) + 3 * ang + 4 * (int)S.windKmh;
            int mult = 1 + S.streak / 3;
            if (mult > 5) mult = 5;
            int bonus = 0;
            if (ev == EV_GOAL_POST || ev == EV_GOAL_BAR) bonus = 100;
            else if (f_abs(B.crossX) < 0.6f) bonus = 50;
            S.lastGain = pts * mult + bonus;
            S.lastMult = mult;
            S.score += S.lastGain;
            S.streak++;
            S.goals++;
            if (S.streak > S.bestStreak) S.bestStreak = S.streak;
            if ((int)dist > S.longest) S.longest = (int)dist;
            if (bonus == 50) snprintf(S.lastNote, sizeof S.lastNote, LK_TR("+%d (x%d)  Dead centre +50!"), S.lastGain, mult);
            else if (bonus) snprintf(S.lastNote, sizeof S.lastNote, LK_TR("+%d (x%d)  Lucky bounce +100"), S.lastGain, mult);
            else snprintf(S.lastNote, sizeof S.lastNote, LK_TR("+%d points  (x%d)"), S.lastGain, mult);
        } else {
            S.misses++;
            S.streak = 0;
            snprintf(S.lastNote, sizeof S.lastNote, S.misses >= 3 ? LK_TR("Third miss - that's the hooter!") : LK_TR("Miss %d of 3"), S.misses);
        }
        snprintf(SC.big, sizeof SC.big, "%d", S.score);
    } else {
        S.pKicks++;
        if (good) S.pGoals++;
        snprintf(S.lastNote, sizeof S.lastNote, LK_TR("%d from %d in practice"), S.pGoals, S.pKicks);
    }
}

static const u8 runPoses[26] = {1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4};

// one kick from the current spot. returns K_*  (practice: +10 = move the spot afterwards)
static int take_kick(bool fadeIn) {
    float aim = 0, power = 0;
    int spin = 0;
    bool meterOn = false;
    int meterT = 0;
    swN = 0;
    swiping = false;
    hintT = 0;
    int holdL = 0, holdR = 0;
    SC.pose = P_IDLE;
    if (!capPreset) caption(PICK(cTense));
    capPreset = false;
    snd_tension();
    snd_music_vol(95);
    tee_bake();
    if (fadeIn) {
        present_kick_frame();
        draw_tee_screen(lk_bot, aim, spin, 0, false, 0);
        lk_fade_in(14);
    }
    game_steps();
    float kPow = 0, kAim = 0, kSpin = 0;
    // ---- aim phase
    for (;;) {
        lk_input();
        int steps = game_steps();
        if (lk_down & KEY_START) {
            int r = pause_menu();
            if (r == 1) return K_RESTART;
            if (r == 2) return K_QUIT;
            continue;
        }
        if (S.mode == MODE_PRACTICE && (lk_down & KEY_B) && !meterOn) return K_MOVE;
        if (lk_held & KEY_LEFT) { holdL += steps; aim -= (holdL > 20 ? 0.3f : 0.1f) * steps; } else holdL = 0;
        if (lk_held & KEY_RIGHT) { holdR += steps; aim += (holdR > 20 ? 0.3f : 0.1f) * steps; } else holdR = 0;
        if (lk_down & (KEY_UP | KEY_DOWN)) aim = 0;
        aim = f_clamp(aim, -15, 15);
        if (lk_down & KEY_L) { if (spin > -3) { spin--; lk_ui_move(); } }
        if (lk_down & KEY_R) { if (spin < 3) { spin++; lk_ui_move(); } }
        if ((lk_down & KEY_A) && !swiping) { meterOn = true; meterT = 0; }
        if (meterOn) {
            int t0 = meterT % 42;
            meterT += steps;
            int t = meterT % 84;
            power = t < 42 ? t * 100.0f / 42.0f : (84 - t) * 100.0f / 42.0f;
            if (meterT % 42 < t0) snd_tick();
            if (!(lk_held & KEY_A)) {
                kPow = power;
                kAim = aim;
                kSpin = (float)spin;
                break;
            }
        } else {
            if (lk_tapped && lk_ty > 40) {
                swiping = true;
                swN = 0;
                swStart = (int)gVblank;
            }
            if (swiping && lk_touching) {
                if (swN == 0 || LK_ABS(lk_tx - swX[swN - 1]) + LK_ABS(lk_ty - swY[swN - 1]) >= 2) {
                    if (swN < MAXPTS) { swX[swN] = (short)lk_tx; swY[swN] = (short)lk_ty; swN++; }
                }
            }
            if (swiping && (lk_released || (lk_touching && lk_ty < 6))) {
                swiping = false;
                float p, a, sp;
                if (eval_swipe(&p, &a, &sp)) {
                    kPow = p;
                    power = p;
                    kAim = aim + a;
                    kSpin = spin + sp;
                    break;
                }
            }
        }
        present_kick_frame();
        draw_tee_screen(lk_bot, aim, spin, power, meterOn, 0);
        lk_present();
    }
    if (firstKickHint) {
        firstKickHint = false;
        lk_save_set(SV_TUTORIAL, 1);
        lk_save_commit();
    }
    if (kPow > 92) {
        kAim += f_rands() * (kPow - 92) * 0.35f;
        kSpin += f_rands() * (kPow - 92) * 0.12f;
        caption(LK_TR("He's absolutely leathered that one!"));
    }
    kAim = f_clamp(kAim, -20, 20);
    kSpin = f_clamp(kSpin, -3.5f, 3.5f);
    // ---- run-up (animation frames, 2 game steps each when rendering is slow is fine)
    snd_music_vol(70);
    int ballOff = 0;
    for (int f = 0; f < 26; f++) {
        lk_input();
        SC.pose = runPoses[f];
        SC.kx = 92 + f;
        SC.ky = 191 - f * 13 / 22;
        if (f > 22) { SC.kx = 114; SC.ky = 178; }
        if (f == 21) {
            ball_launch(&B, &V, kPow, kAim, kSpin, S.windX, S.windY);
            snd_kick();
            snd_swoosh();
        }
        if (f >= 21) ballOff += 18;
        present_kick_frame();
        draw_tee_screen(lk_bot, kAim, (int)kSpin, kPow, false, ballOff);
        lk_present();
        if (f >= 21) ball_step(&B);
    }
    // ---- flight: physics runs at a fixed 60 Hz regardless of render speed
    radN = 0;
    radar_bake();
    int ev = EV_NONE, since = 0, t = 0;
    bool decided = false;
    float dist = f_sqrt(V.kx * V.kx + V.ky * V.ky);
    int pendingSnd = 0, pendingT = 0;
    game_steps();
    for (;;) {
        lk_input();
        int steps = game_steps();
        if (lk_down & KEY_START) {
            int r = pause_menu();
            if (r == 1) return K_RESTART;
            if (r == 2) return K_QUIT;
            continue;
        }
        for (int st = 0; st < steps; st++) {
            t++;
            int e = ball_step(&B);
            if ((t & 1) && radN < 160 && B.active) {
                int px, py;
                radar_pos(B.x, B.y, &px, &py);
                radX[radN] = (short)px;
                radY[radN] = (short)(py - (int)(B.h / 3));
                radN++;
            }
            if (t == 14) SC.pose = P_IDLE;
            if (e != EV_NONE && !decided) {
                decided = true;
                ev = e;
                since = 0;
                bool good = is_goal(ev);
                switch (ev) {
                    case EV_GOAL: caption(PICK(cGoal)); break;
                    case EV_GOAL_POST: caption(PICK(cPostIn)); break;
                    case EV_GOAL_BAR: caption(PICK(cBarIn)); break;
                    case EV_POST_OUT: caption(PICK(cPostOut)); break;
                    case EV_BAR_OUT: caption(PICK(cBarOut)); break;
                    case EV_WIDE_L: caption(PICK(cWideL)); break;
                    case EV_WIDE_R: caption(PICK(cWideR)); break;
                    case EV_SHORT: caption(PICK(cShort)); break;
                    default: caption(PICK(cUnder)); break;
                }
                if (ev == EV_GOAL_POST || ev == EV_GOAL_BAR || ev == EV_POST_OUT || ev == EV_BAR_OUT) {
                    snd_doink();
                    snd_ooh();
                    pendingSnd = good ? 1 : 2;
                    pendingT = 22;
                } else {
                    pendingSnd = good ? 1 : 2;
                    pendingT = 1;
                }
                apply_result(ev, dist);
                snd_music_vol(35);
                rebake();
            }
            if (pendingSnd && --pendingT <= 0) {
                if (pendingSnd == 1) {
                    snd_whistle();
                    snd_roar();
                    snd_vuvu();
                    SC.judgesUp = true;
                    SC.excite = 260;
                    SC.bigFlash = 1;
                    rebake();
                    for (int k = 0; k < 3; k++) fireworks_spawn(lk_rand_range(30, 226), lk_rand_range(8, 34));
                    snd_firework();
                    if (S.mode != MODE_PRACTICE) snd_score();
                } else {
                    snd_groan();
                }
                pendingSnd = 0;
            }
            if (decided) {
                since++;
                bool good = is_goal(ev);
                if (since == 24) SC.pose = good ? P_CHEER : P_SAD;
                if (good && SC.excite > 0 && (lk_rand() & 31) == 0) {
                    fireworks_spawn(lk_rand_range(30, 226), lk_rand_range(8, 34));
                    snd_firework();
                }
            }
        }
        if (decided) {
            bool good = is_goal(ev);
            if (since > 45 && ((lk_down & KEY_A) || lk_tapped)) break;
            if (S.mode == MODE_PRACTICE && since > 45 && (lk_down & KEY_B)) return good ? K_GOAL + 10 : K_MISS + 10;
            if (since > 900) break;
        }
        present_kick_frame();
        draw_flight_bottom(decided, ev, since);
        lk_present();
    }
    bool good = is_goal(ev);
    if (good && (int)dist > lk_save_get(SV_LONGEST, 0)) {
        lk_save_set(SV_LONGEST, (int)dist);
        lk_save_commit();
    }
    return good ? K_GOAL : K_MISS;
}

// ------------------------------------------------------------------------------------------ match events (final)
static void event_bake(const char *title, const char *line) {
    u16 *fb = gBotCache;
    fast_img(fb, &imMenuBg);
    lk_text_ol(fb, LK_FONT_L, 128, 12, title, LK_GOLD, LK_BLACK);
    hud_box(fb, 20, 50, 216, 64, 0);
    lk_blit(fb, &imEmblem, 30, 58);
    lk_text_csh(fb, LK_FONT_S, 40, 82, "BOKKE", LK_GOLD, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 216, 82, "ALL BLACKS", LK_RGB(235, 235, 235), LK_BLACK);
    lk_circle(fb, 216, 68, 9, LK_RGB(30, 50, 120), 32);
    lk_text_csh(fb, LK_FONT_S, 216, 61, "S", LK_WHITE, LK_BLACK);
    char b[24];
    snprintf(b, sizeof b, "%d - %d", S.bok, S.sto);
    lk_text_ol(fb, LK_FONT_XL, 128, 58, b, LK_WHITE, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 128, 96, S.minute, S.clockRed ? LK_RED : LK_GOLD_L, LK_BLACK);
    lk_text_wrap(fb, LK_FONT_S, 24, 124, 208, line, LK_WHITE, 14);
    DC_FlushRange(fb, LK_W * LK_H * 2);
}

static int show_event(const char *title, const char *line, int dBok, int dSto, bool fade) {
    int b0 = S.bok, s0 = S.sto;
    caption(title);
    rebake();
    event_bake(title, line);
    if (fade) {
        present_kick_frame();
        fast_copy(lk_bot, gBotCache);
        lk_fade_in(12);
    }
    game_steps();
    int f = 0;
    for (;;) {
        lk_input();
        f += game_steps();
        if (lk_down & KEY_START) {
            int r = pause_menu();
            if (r == 1) return K_RESTART;
            if (r == 2) return K_QUIT;
        }
        bool skip = f > 30 && ((lk_down & KEY_A) || lk_tapped);
        if ((f >= 40 || skip) && (dBok || dSto)) {
            S.bok = b0 + dBok;
            S.sto = s0 + dSto;
            if (dBok) { snd_roar(); snd_vuvu(); SC.excite = 200; }
            else snd_groan();
            dBok = dSto = 0;
            snprintf(SC.big, sizeof SC.big, "%d - %d", S.bok, S.sto);
            SC.bigFlash = 1;
            snd_score();
            rebake();
            event_bake(title, line);
        }
        if (skip || f > 330) break;
        present_kick_frame();
        fast_copy(lk_bot, gBotCache);
        if (f > 30 && ((lk_frame >> 4) & 1)) lk_text_csh(lk_bot, LK_FONT_S, 128, 174, LK_TR("A / tap: continue"), LK_GOLD_L, LK_BLACK);
        lk_present();
    }
    return 0;
}

// ------------------------------------------------------------------------------------------ results screens
static void bake_menu_bottom(LkMenu *m, void (*fn)(u16 *fb)) {
    fast_img(gBotCache, &imMenuBg);
    fn(gBotCache);
    fast_menu_draw(gBotCache, m);
    DC_FlushRange(gBotCache, LK_W * LK_H * 2);
}

static int rsRank, rsStars;

static void challenge_bottom(u16 *fb) {
    char b[40];
    lk_text_csh(fb, LK_FONT_S, 128, 8, LK_TR("FINAL SCORE"), LK_GOLD_L, LK_BLACK);
    snprintf(b, sizeof b, "%d", S.score);
    lk_text_ol(fb, LK_FONT_XL, 128, 22, b, LK_WHITE, LK_BLACK);
    if (rsRank == 0) {
        lk_text_csh(fb, LK_FONT_S, 128, 100, LK_TR("Ayoba! King of the kicking tee!"), LK_WHITE, LK_BLACK);
    } else if (rsRank > 0) {
        snprintf(b, sizeof b, LK_TR("Top 5! You placed #%d"), rsRank + 1);
        lk_text_ol(fb, LK_FONT_M, 128, 72, b, LK_GOLD, LK_BLACK);
        lk_text_csh(fb, LK_FONT_S, 128, 100, LK_TR("Lekker kicking, bru!"), LK_WHITE, LK_BLACK);
    } else {
        lk_text_csh(fb, LK_FONT_M, 128, 72, LK_TR("Not a top-5 score"), LK_WHITE, LK_BLACK);
        lk_text_csh(fb, LK_FONT_S, 128, 100, LK_TR("Eish. Back to the practice field!"), LK_GOLD_L, LK_BLACK);
    }
}

static int run_menu_screen(LkMenu *m, void (*bottom)(u16 *fb), void (*perFrame)(int f), int fadeFrames) {
    int last = -1, res = -1;
    for (int f = 0; res < 0; f++) {
        lk_input();
        if (f > 20) res = lk_menu_update(m);
        if (m->sel != last) {
            bake_menu_bottom(m, bottom);
            last = m->sel;
        }
        perFrame(f);
        if (f == 0) lk_fade_in(fadeFrames);
        else lk_present();
    }
    return res;
}

static void challenge_frame(int f) {
    fast_copy(lk_top, gTopBg);
    if (rsRank >= 0) confetti_draw(lk_top, false);
    fast_copy(lk_bot, gBotCache);
    if (rsRank == 0) lk_text_ol(lk_bot, LK_FONT_L, 128, 68, LK_TR("NEW HIGH SCORE!"), ((lk_frame >> 3) & 1) ? LK_GOLD : LK_GOLD_L, LK_BLACK);
    if (f == 12 && rsRank >= 0) snd_roar();
}

static int challenge_results(void) {
    rsRank = save_insert_score(S.score, S.goals);
    if (S.bestStreak > lk_save_get(SV_BEST_STREAK, 0)) lk_save_set(SV_BEST_STREAK, S.bestStreak);
    lk_save_commit();
    rsStars = S.score >= 5000 ? 3 : (S.score >= 2000 ? 2 : (S.score >= 500 ? 1 : 0));
    lk_fade_out(16);
    snd_music_stop();
    snd_fulltime();
    snd_anthem();
    fast_copy(gTopBg, gGround);
    fast_dark(gTopBg);
    lk_text_ol(gTopBg, LK_FONT_XL, 128, 14, LK_TR("FULL TIME"), LK_GOLD, LK_BLACK);
    lk_text_csh(gTopBg, LK_FONT_M, 128, 54, LK_TR("Kick Challenge"), LK_WHITE, LK_BLACK);
    hud_box(gTopBg, 40, 80, 176, 96, 0);
    char b[40];
    snprintf(b, sizeof b, LK_TR("Goals: %d"), S.goals);
    lk_text_csh(gTopBg, LK_FONT_M, 128, 86, b, LK_WHITE, LK_BLACK);
    snprintf(b, sizeof b, LK_TR("Best streak: %d"), S.bestStreak);
    lk_text_csh(gTopBg, LK_FONT_M, 128, 106, b, LK_WHITE, LK_BLACK);
    snprintf(b, sizeof b, LK_TR("Longest goal: %dm"), S.longest);
    lk_text_csh(gTopBg, LK_FONT_M, 128, 126, b, LK_WHITE, LK_BLACK);
    draw_stars(gTopBg, 128, 160, rsStars, 3);
    DC_FlushRange(gTopBg, sizeof gTopBg);
    confetti_reset(rsRank == 0 ? 140 : (rsRank > 0 ? 80 : 0));
    const char *items[] = {LK_TR("Play again"), LK_TR("Back to title")};
    LkMenu m = {0, 2, items, 48, 138, 160, 22, 6};
    int res = run_menu_screen(&m, challenge_bottom, challenge_frame, 16);
    return res == 0 ? OUT_RETRY : OUT_TITLE;
}

static void trophy_bottom(u16 *fb) {
    char b[40];
    lk_text_csh(fb, LK_FONT_S, 128, 6, LK_TR("FULL TIME - WORLD CUP FINAL"), LK_GOLD_L, LK_BLACK);
    snprintf(b, sizeof b, "%d - %d", S.bok, S.sto);
    lk_text_ol(fb, LK_FONT_XL, 128, 22, b, LK_WHITE, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 46, 32, "BOKKE", LK_GOLD, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 210, 32, "ALL BLACKS", LK_RGB(235, 235, 235), LK_BLACK);
    if (S.sdRound > 0) lk_text_csh(fb, LK_FONT_S, 128, 58, LK_TR("Won on sudden-death kicks!"), LK_GOLD_L, LK_BLACK);
    snprintf(b, sizeof b, LK_TR("Kicks made: %d of %d"), S.kicksMade, S.kickNo);
    lk_text_csh(fb, LK_FONT_S, 128, 72, b, LK_WHITE, LK_BLACK);
    int stars = S.kicksMade >= S.kickNo ? 3 : (S.kicksMade >= S.kickNo - 1 ? 2 : 1);
    draw_stars(fb, 128, 102, stars, 3);
    snprintf(b, sizeof b, LK_TR("World Cups won: %d"), lk_save_get(SV_FINALS_WON, 0));
    lk_text_csh(fb, LK_FONT_S, 128, 118, b, LK_GOLD_L, LK_BLACK);
}

static void trophy_frame(int f) {
    fast_copy(lk_top, gTopBg);
    if ((f % 40) == 0) { fireworks_spawn(lk_rand_range(20, 236), lk_rand_range(10, 60)); snd_firework(); }
    if ((f % 150) == 75) snd_vuvu();
    if ((f % 300) == 150) snd_roar();
    fireworks_draw(lk_top);
    int bob = (lk_isin((f * 40) & 4095) * 3) >> 12;
    lk_blit(lk_top, &imTrophy, 128 - 40, 54 + bob);
    int sp = (f / 6) % 8;
    int sx = 106 + sp * 6, sy = 64 + (sp * 13) % 40 + bob;
    lk_fill(lk_top, sx - 2, sy, 5, 1, LK_WHITE);
    lk_fill(lk_top, sx, sy - 2, 1, 5, LK_WHITE);
    confetti_draw(lk_top, true);
    fast_copy(lk_bot, gBotCache);
}

static int trophy_screen(void) {
    lk_save_set(SV_FINALS_WON, lk_save_get(SV_FINALS_WON, 0) + 1);
    lk_save_commit();
    lk_fade_out(20);
    snd_music_stop();
    snd_fulltime();
    snd_anthem();
    snd_roar();
    snd_vuvu();
    fast_copy(gTopBg, gGround);
    fast_dark(gTopBg);
    for (int r = 84; r > 12; r -= 8) lk_circle(gTopBg, 128, 104, r, LK_GOLD, 4);
    lk_text_ol(gTopBg, LK_FONT_L, 128, 6, LK_TR("WORLD CHAMPIONS!"), LK_GOLD, LK_BLACK);
    lk_text_csh(gTopBg, LK_FONT_S, 128, 32, LK_TR("The Lekker Bokke win the World Cup!"), LK_WHITE, LK_BLACK);
    hud_box(gTopBg, -4, 172, 264, 24, 0);
    lk_text_csh(gTopBg, LK_FONT_S, 128, 175, LK_TR("Mzansi is dancing in the streets!"), LK_GOLD_L, LK_BLACK);
    DC_FlushRange(gTopBg, sizeof gTopBg);
    confetti_reset(150);
    fireworks_clear();
    const char *items[] = {LK_TR("Play again"), LK_TR("Back to title")};
    LkMenu m = {0, 2, items, 48, 138, 160, 22, 6};
    int res = run_menu_screen(&m, trophy_bottom, trophy_frame, 20);
    return res == 0 ? OUT_RETRY : OUT_TITLE;
}

static void lost_bottom(u16 *fb) {
    char b[40];
    lk_text_csh(fb, LK_FONT_S, 128, 8, LK_TR("FULL TIME - WORLD CUP FINAL"), LK_GOLD_L, LK_BLACK);
    snprintf(b, sizeof b, "%d - %d", S.bok, S.sto);
    lk_text_ol(fb, LK_FONT_XL, 128, 26, b, LK_WHITE, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 46, 36, "BOKKE", LK_GOLD, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 210, 36, "ALL BLACKS", LK_RGB(235, 235, 235), LK_BLACK);
    snprintf(b, sizeof b, LK_TR("Kicks made: %d of %d"), S.kicksMade, S.kickNo);
    lk_text_csh(fb, LK_FONT_S, 128, 70, b, LK_WHITE, LK_BLACK);
    draw_stars(fb, 128, 104, S.kicksMade >= 4 ? 1 : 0, 3);
}

static void lost_frame(int f) {
    (void)f;
    fast_copy(lk_top, gTopBg);
    fast_copy(lk_bot, gBotCache);
}

static int final_lost_screen(const char *why) {
    lk_fade_out(16);
    snd_music_stop();
    snd_fulltime();
    snd_groan();
    snd_anthem();
    snd_music_vol(70);
    fast_copy(gTopBg, gGround);
    fast_dark(gTopBg);
    lk_text_ol(gTopBg, LK_FONT_XL, 128, 30, LK_TR("SO CLOSE..."), LK_RGB(255, 140, 110), LK_BLACK);
    lk_text_csh(gTopBg, LK_FONT_M, 128, 76, LK_TR("The All Blacks win the World Cup"), LK_WHITE, LK_BLACK);
    lk_text_csh(gTopBg, LK_FONT_S, 128, 100, why, LK_GOLD_L, LK_BLACK);
    lk_text_csh(gTopBg, LK_FONT_S, 128, 130, LK_TR("Chin up, bru. There's always next time."), LK_WHITE, LK_BLACK);
    DC_FlushRange(gTopBg, sizeof gTopBg);
    const char *items[] = {LK_TR("Try again"), LK_TR("Back to title")};
    LkMenu m = {0, 2, items, 48, 138, 160, 22, 6};
    int res = run_menu_screen(&m, lost_bottom, lost_frame, 16);
    snd_music_vol(100);
    return res == 0 ? OUT_RETRY : OUT_TITLE;
}

// ------------------------------------------------------------------------------------------ modes
static void session_init(int mode) {
    memset(&S, 0, sizeof S);
    S.mode = mode;
    firstKickHint = lk_save_get(SV_TUTORIAL, 0) == 0;
    capPreset = false;
}

typedef struct { float x, d, wind; int pts; const char *label, *minute; } FinalKick;
static FinalKick finalKicks[5] = {
    {5, 22, 6, 2, "KICK 1/5: CONVERSION - 2 PTS", "61'"},
    {-14, 30, 10, 3, "KICK 2/5: PENALTY - 3 PTS", "67'"},
    {22, 25, 13, 2, "KICK 3/5: WIDE CONVERSION - 2", "73'"},
    {-9, 40, 16, 3, "KICK 4/5: PENALTY - 3 PTS", "78'"},
    {12, 46, 20, 3, "KICK 5/5: PENALTY TO WIN!", "80:00"},
};

static void final_setup_kick(int i) {
    const FinalKick *k = &finalKicks[i];
    S.kx = k->x;
    S.ky = k->d;
    S.kickPts = k->pts;
    strcpy(S.label, k->label);
    strcpy(S.minute, k->minute);
    S.clockRed = (i == 4);
    float kdir = f_atan2(-k->d, -k->x) / F_DEG;
    float dir = kdir + ((lk_rand() & 1) ? 90.0f : -90.0f) + f_rands() * 35.0f;
    set_wind(k->wind * (0.85f + 0.3f * f_rand()), dir);
    setup_kick_view();
}

static int play_final(void) {
    session_init(MODE_FINAL);
    S.bok = 15;
    S.sto = 20;
    for (int i = 0; i < 5; i++) {
        S.stage = i;
        int r = 0;
        bool faded = false;
        if (i == 0) {
            final_setup_kick(0);
            strcpy(S.minute, "60'");
            r = show_event(LK_TR("60'  TRY BOKKE!"), LK_TR("The wing dives over in the corner! Bokke 15, All Blacks 20. Now add the extras..."), 0, 0, true);
            faded = true;
        } else if (i == 1) {
            final_setup_kick(1);
            strcpy(S.minute, "64'");
            r = show_event(LK_TR("64'  ALL BLACKS PENALTY"), LK_TR("The All Blacks slot a penalty. Eish, they stretch the lead."), 0, 3, true);
            faded = true;
        } else if (i == 2) {
            final_setup_kick(2);
            strcpy(S.minute, "70'");
            r = show_event(LK_TR("70'  ALL BLACKS TRY"), LK_TR("The All Blacks score under the posts and convert. Seven points. Jislaaik!"), 0, 7, true);
            if (r == 0) {
                strcpy(S.minute, "72'");
                r = show_event(LK_TR("72'  TRY BOKKE!"), LK_TR("Ayoba! The Bokke hit back with a try out wide. Tough conversion coming up..."), 5, 0, false);
            }
            faded = true;
        } else if (i == 3) {
            final_setup_kick(3);
        } else {
            final_setup_kick(4);
            strcpy(S.minute, "79'");
            S.clockRed = false;
            if (S.sto - S.bok > 3)
                r = show_event(LK_TR("79'  ALL BLACKS HOLD ON"), LK_TR("The All Blacks keep the ball through the phases... the clock ticks down. Eish."), 0, 0, true);
            else
                r = show_event(LK_TR("79'  DROP GOAL?"), LK_TR("The All Blacks go for a drop goal... it's WIDE! Phew! The ref awards the Bokke a penalty..."), 0, 0, true);
            faded = true;
            S.clockRed = true;
            if (r == 0 && S.sto - S.bok > 3) return final_lost_screen(LK_TR("The Bokke ran out of time."));
        }
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        strcpy(S.minute, finalKicks[i].minute);
        if (i == 4) {
            int gap = S.sto - S.bok;
            if (gap <= 0) caption(LK_TR("Level! Kick this to win the World Cup!"));
            else if (gap < 3) caption(LK_TR("Down by 2 - this kick wins the Cup!"));
            else caption(LK_TR("Down by 3 - kick it for sudden death!"));
            capPreset = true;
        }
        rebake();
        r = take_kick(!faded);
        S.kickNo++;
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        lk_fade_out(14);
    }
    if (S.bok > S.sto) return trophy_screen();
    if (S.bok < S.sto) return final_lost_screen(LK_TR("The All Blacks hang on for the win."));
    for (S.sdRound = 1;; S.sdRound++) {
        S.stage = 5;
        S.kx = (float)(lk_rand_range(5, 18) * ((lk_rand() & 1) ? 1 : -1));
        S.ky = (float)lk_rand_range(34, 42);
        S.kickPts = 3;
        snprintf(S.label, sizeof S.label, LK_TR("SUDDEN DEATH - ROUND %d"), S.sdRound);
        strcpy(S.minute, "SD");
        S.clockRed = true;
        set_wind((float)lk_rand_range(10, 22), (float)lk_rand_range(0, 359));
        setup_kick_view();
        char line[100];
        snprintf(line, sizeof line, LK_TR("Level at full time! Sudden-death kicking competition, round %d. Score and hope the All Blacks miss!"), S.sdRound);
        int r = show_event(LK_TR("SUDDEN DEATH"), line, 0, 0, true);
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        r = take_kick(false);
        S.kickNo++;
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        bool mine = (r == K_GOAL);
        int chance = 62 - S.sdRound * 6;
        bool theirs = lk_rand_range(0, 99) < chance;
        snprintf(line, sizeof line, LK_TR("The All Blacks' kicker steps up... %s"), theirs ? LK_TR("and it's GOOD.") : LK_TR("and he MISSES! Eish for them!"));
        SC.judgesUp = false;
        SC.pose = mine ? P_CHEER : P_SAD;
        lk_fade_out(10);
        r = show_event(LK_TR("ALL BLACKS KICK"), line, 0, 0, true);
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        if (mine && !theirs) return trophy_screen();
        if (!mine && theirs) return final_lost_screen(LK_TR("The All Blacks win the sudden-death kicking competition."));
        lk_fade_out(12);
    }
}

static int play_challenge(void) {
    session_init(MODE_CHALLENGE);
    while (S.misses < 3) {
        int n = S.kickNo;
        float d = 22 + f_min(30, n * 2.0f) + f_rand() * 4;
        float x = f_rands() * f_min(24, 2 + n * 1.7f);
        S.kx = (float)f_round(x);
        S.ky = (float)f_round(d);
        float wmax = f_min(28, 3 + n * 2.2f);
        set_wind(f_rand() * wmax, (float)lk_rand_range(0, 359));
        snprintf(S.label, sizeof S.label, LK_TR("KICK %d  -  MISSES %d/3"), n + 1, S.misses);
        setup_kick_view();
        int r = take_kick(true);
        S.kickNo++;
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        lk_fade_out(14);
    }
    return challenge_results();
}

static const char *windNames[4] = {"OFF", "LIGHT", "STRONG", "RANDOM"};

static void practice_wind(void) {
    switch (S.windMode) {
        case 0: set_wind(0, 0); break;
        case 1: set_wind(8, (float)lk_rand_range(0, 359)); break;
        case 2: set_wind(22, (float)lk_rand_range(0, 359)); break;
        default: set_wind((float)lk_rand_range(0, 28), (float)lk_rand_range(0, 359)); break;
    }
}

static void place_bake(void) {
    u16 *fb = gBotCache;
    V.kx = S.kx;
    V.ky = S.ky;
    draw_radar(fb, &V, NULL, 0, false);
    lk_text_csh(fb, LK_FONT_S, 17, 6, LK_TR("SPOT"), LK_GOLD_L, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 238, 6, LK_TR("WIND"), LK_GOLD_L, LK_BLACK);
    lk_text_csh(fb, LK_FONT_S, 238, 22, windNames[S.windMode], LK_WHITE, LK_BLACK);
    fast_button(fb, 4, 164, 76, 24, LK_TR("X: Wind"), false);
    fast_button(fb, 176, 164, 76, 24, LK_TR("A: Kick!"), true);
    lk_text_csh(fb, LK_FONT_S, 128, 148, LK_TR("Touch the map or use the d-pad"), LK_WHITE, LK_BLACK);
    DC_FlushRange(fb, LK_W * LK_H * 2);
}

// place the ball on the radar (practice). returns 0 kick, K_QUIT, K_RESTART
static int practice_place(bool fade) {
    int dirty = 0;
    bool needRender = false;
    int repeat = 0;
    caption(LK_TR("Pick a spot: d-pad or touch the map"));
    snd_anthem();
    place_bake();
    for (int f = 0;; f++) {
        lk_input();
        if (lk_down & KEY_START) {
            int r = pause_menu();
            if (r == 1) return K_RESTART;
            if (r == 2) return K_QUIT;
        }
        float ox = S.kx, oy = S.ky;
        u32 dk = lk_down;
        if (lk_held & (KEY_LEFT | KEY_RIGHT | KEY_UP | KEY_DOWN)) {
            repeat++;
            if (repeat > 10) dk |= lk_held;
        } else repeat = 0;
        if (dk & KEY_LEFT) S.kx -= 1;
        if (dk & KEY_RIGHT) S.kx += 1;
        if (dk & KEY_UP) S.ky -= 1;
        if (dk & KEY_DOWN) S.ky += 1;
        if (lk_touching && lk_tx > 38 && lk_tx < RAD_X1 - 4 && lk_ty < 140) {
            S.kx = (lk_tx - 38) / 2.5714f - 35.0f;
            S.ky = (lk_ty - 8) / 2.5714f - 10.0f;
        }
        S.kx = (float)f_round(f_clamp(S.kx, -25, 25));
        S.ky = (float)f_round(f_clamp(S.ky, 6, 50));
        if (S.kx != ox || S.ky != oy) { dirty = 0; needRender = true; }
        if ((lk_down & KEY_X) || lk_tap_in(4, 164, 76, 24)) {
            S.windMode = (S.windMode + 1) & 3;
            practice_wind();
            lk_ui_move();
            rebake();
            place_bake();
        }
        if (needRender) {
            dirty++;
            if (dirty > 8 && !lk_touching) {
                setup_kick_view();
                place_bake();
                needRender = false;
            }
        }
        if ((lk_down & KEY_A) || lk_tap_in(176, 164, 76, 24)) {
            lk_ui_select();
            if (needRender) setup_kick_view();
            return 0;
        }
        present_kick_frame();
        fast_copy(lk_bot, gBotCache);
        int px, py;
        radar_pos(S.kx, S.ky, &px, &py);
        lk_circle(lk_bot, px, py, 6 + ((lk_frame >> 3) & 1), LK_GOLD, 32);
        lk_circle(lk_bot, px, py, 3, LK_WHITE, 32);
        char b[16];
        snprintf(b, sizeof b, "%dm", (int)(f_sqrt(S.kx * S.kx + S.ky * S.ky) + 0.5f));
        lk_text_csh(lk_bot, LK_FONT_M, 17, 22, b, LK_WHITE, LK_BLACK);
        if (f == 0 && fade) lk_fade_in(12);
        else lk_present();
    }
}

static int play_practice(void) {
    session_init(MODE_PRACTICE);
    S.kx = 0;
    S.ky = 22;
    S.windMode = 0;
    practice_wind();
    strcpy(S.label, LK_TR("PRACTICE  -  B: move the ball"));
    bool place = true;
    for (;;) {
        if (place) {
            setup_kick_view();
            int r = practice_place(true);
            if (r == K_QUIT) return OUT_TITLE;
            if (r == K_RESTART) return OUT_RETRY;
        }
        if (S.windMode == 3) practice_wind();
        setup_kick_view();
        int r = take_kick(!place);
        if (r == K_QUIT) return OUT_TITLE;
        if (r == K_RESTART) return OUT_RETRY;
        place = (r == K_MOVE || r >= 10);
        lk_fade_out(10);
    }
}

int play_session(int mode) {
    lk_fade_out(14);
    snd_music_stop();
    int r;
    if (mode == MODE_FINAL) {
        lk_save_set(SV_FINALS_PLAYED, lk_save_get(SV_FINALS_PLAYED, 0) + 1);
        lk_save_commit();
        r = play_final();
    } else if (mode == MODE_CHALLENGE) r = play_challenge();
    else r = play_practice();
    lk_fade_out(14);
    return r;
}

// LEKKER i18n: final kick labels in the chosen language
void lk_game_lang_extra(void) {
    for (int i = 0; i < 5; i++) finalKicks[i].label = lk_tr(finalKicks[i].label);
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_play_c(void) {
    for (unsigned i = 0; i < sizeof(cGoal) / sizeof(cGoal[0]); i++) cGoal[i] = lk_tr(cGoal[i]);
    for (unsigned i = 0; i < sizeof(cPostIn) / sizeof(cPostIn[0]); i++) cPostIn[i] = lk_tr(cPostIn[i]);
    for (unsigned i = 0; i < sizeof(cBarIn) / sizeof(cBarIn[0]); i++) cBarIn[i] = lk_tr(cBarIn[i]);
    for (unsigned i = 0; i < sizeof(cPostOut) / sizeof(cPostOut[0]); i++) cPostOut[i] = lk_tr(cPostOut[i]);
    for (unsigned i = 0; i < sizeof(cBarOut) / sizeof(cBarOut[0]); i++) cBarOut[i] = lk_tr(cBarOut[i]);
    for (unsigned i = 0; i < sizeof(cWideL) / sizeof(cWideL[0]); i++) cWideL[i] = lk_tr(cWideL[i]);
    for (unsigned i = 0; i < sizeof(cWideR) / sizeof(cWideR[0]); i++) cWideR[i] = lk_tr(cWideR[i]);
    for (unsigned i = 0; i < sizeof(cShort) / sizeof(cShort[0]); i++) cShort[i] = lk_tr(cShort[i]);
    for (unsigned i = 0; i < sizeof(cUnder) / sizeof(cUnder[0]); i++) cUnder[i] = lk_tr(cUnder[i]);
    for (unsigned i = 0; i < sizeof(cTense) / sizeof(cTense[0]); i++) cTense[i] = lk_tr(cTense[i]);
    for (unsigned i = 0; i < sizeof(windNames) / sizeof(windNames[0]); i++) windNames[i] = lk_tr(windNames[i]);
}
