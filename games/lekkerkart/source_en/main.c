// Lekker Kart - title, menus, Grand Prix / Time Trial / Free Race flow, results, records, how to play
#include "kart.h"
#include "lk_howto.h"
#include <stdio.h>
#include <string.h>

#include "title_bin.h"

static LkImage imTitle;
Save save;
#ifndef DBG_DEFAULT
#define DBG_DEFAULT 0
#endif
int dbgShow = DBG_DEFAULT;
extern void fmt_time(char *b, int frames);

static const char *TRACK_NAME[NTRACKS] = {"Pretoria Jacaranda Lane", "Joburg City Loop", "Durban Beachfront",
                                          "Soweto Night Ride", "Cape Town Coast Road", "Kruger Safari Trail",
                                          "Karoo Dust Road", "Drakensberg Pass"};
static const char *CUP_NAME[2] = {"Biltong Cup", "Boerewors Cup"};
static const char *CLASS_NAME[3] = {"Sunday Drive", "Rush Hour", "Taxi Mode"};
static const char *CLASS_DESC[3] = {"Easy and relaxed", "Faster karts, sharper rivals", "Full speed, no mercy!"};
static const int POINTS[NRACERS] = {10, 8, 6, 5, 4, 3, 2, 1};
#define HINT_COL LK_RGB(170, 214, 184)

const char *track_name(int t) { return LK_TR(TRACK_NAME[t]); }

// ---------------------------------------------------------------- save
void save_read(void) {
    lk_save_open("lekkerkart");
    for (int c = 0; c < 2; c++)
        for (int k = 0; k < 3; k++) save.trophy[c][k] = lk_save_get(c * 3 + k, 0);
    for (int t = 0; t < NTRACKS; t++) {
        save.bestTime[t] = lk_save_get(6 + t, 0);
        save.bestLapT[t] = lk_save_get(14 + t, 0);
    }
    save.lastChar = lk_clamp(lk_save_get(22, 0), 0, NRACERS - 1);
}
void save_write(void) {
    for (int c = 0; c < 2; c++)
        for (int k = 0; k < 3; k++) lk_save_set(c * 3 + k, save.trophy[c][k]);
    for (int t = 0; t < NTRACKS; t++) {
        lk_save_set(6 + t, save.bestTime[t]);
        lk_save_set(14 + t, save.bestLapT[t]);
    }
    lk_save_set(22, save.lastChar);
    lk_save_commit();
}

// ---------------------------------------------------------------- backgrounds
static void grad(u16 *fb, u16 a, u16 b) {
    for (int y = 0; y < LK_H; y++) {
        u16 c = lk_blend(b, a, y * 32 / LK_H);
        u32 v = c | ((u32)c << 16);
        u32 *row = (u32 *)(fb + y * LK_W);
        for (int x = 0; x < LK_W / 2; x++) row[x] = v;
    }
}
static void bot_bg(const char *title) {
    grad(lk_bot, LK_GREEN, LK_RGB(0, 50, 30));
    for (int x = 0; x < LK_W; x += 16) lk_fill(lk_bot, x, 0, 8, 3, LK_GOLD);
    if (title) txt(lk_bot, LK_FONT_L, 8, 6, 240, 1, title, LK_GOLD_L, LK_GREEN_D, 2);
}
static void top_bg(void) {
    grad(lk_top, LK_RGB(12, 70, 46), LK_RGB(0, 30, 20));
    for (int x = 0; x < LK_W; x += 8)
        for (int j = 0; j < 2; j++) lk_fill(lk_top, x, 176 + j * 8, 8, 8, ((x / 8 + j) & 1) ? LK_WHITE : LK_BLACK);
}
static void hint(const char *s) { txt(lk_bot, LK_FONT_S, 4, 178, 248, 1, s, HINT_COL, 0, 0); }
static void card(u16 *fb, int x, int y, int w, int h, bool sel) {
    lk_round_rect(fb, x, y, w, h, 8, sel ? LK_GOLD : LK_RGB(0, 40, 24), 32);
    lk_round_rect(fb, x + 2, y + 2, w - 4, h - 4, 6, sel ? LK_RGB(255, 226, 120) : LK_RGB(0, 62, 38), 32);
}

static void loading(const char *what) {
    top_bg();
    lk_blit(lk_top, &imLogo, (256 - imLogo.w) / 2, 30);
    txt(lk_top, LK_FONT_L, 8, 130, 240, 1, what, LK_WHITE, LK_BLACK, 2);
    bot_bg(NULL);
    txt(lk_bot, LK_FONT_M, 8, 86, 240, 1, LK_TR("Loading..."), LK_WHITE, 0, 0);
    lk_present();
}

// ---------------------------------------------------------------- generic list picker (bottom) with a top-screen painter
static int pick(const char *title, const char **opts, int n, int sel, void (*drawTop)(int)) {
    int bh = n > 4 ? 24 : 30, gap = n > 4 ? 4 : 10;
    int y0 = 40 + (130 - (n * bh + (n - 1) * gap)) / 2;
    for (;;) {
        lk_input();
        if (lk_down & KEY_B) { lk_ui_back(); return -1; }
        if (lk_down & KEY_UP) { sel = (sel + n - 1) % n; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 1) % n; lk_ui_move(); }
        if (lk_down & KEY_A) { lk_ui_select(); return sel; }
        for (int k = 0; k < n; k++)
            if (lk_tap_in(36, y0 + k * (bh + gap), 184, bh)) {
                if (k == sel) { lk_ui_select(); return k; }
                sel = k;
                lk_ui_move();
            }
        bot_bg(title);
        for (int k = 0; k < n; k++) lk_button(lk_bot, 36, y0 + k * (bh + gap), 184, bh, opts[k], k == sel);
        hint(LK_TR("A: choose   B: back"));
        drawTop(sel);
        lk_present();
    }
}

static void top_class(int sel) {
    top_bg();
    lk_blit(lk_top, &imLogo, (256 - imLogo.w) / 2, 6);
    txt(lk_top, LK_FONT_L, 8, 100, 240, 1, LK_TR(CLASS_NAME[sel]), LK_GOLD, LK_BLACK, 2);
    txt(lk_top, LK_FONT_M, 8, 128, 240, 1, LK_TR(CLASS_DESC[sel]), LK_WHITE, 0, 0);
    for (int k = 0; k < 3; k++) {
        u16 c = k <= sel ? LK_GOLD : LK_RGB(30, 70, 50);
        lk_round_rect(lk_top, 100 + k * 20, 152, 16, 12, 4, c, 32);
    }
}

static void top_cup(int sel) {
    top_bg();
    txt(lk_top, LK_FONT_L, 8, 4, 240, 1, LK_TR(CUP_NAME[sel]), LK_GOLD, LK_BLACK, 2);
    for (int k = 0; k < 4; k++) {
        int t = sel * 4 + k;
        int x = 6 + (k & 1) * 124, y = 34 + (k >> 1) * 68;
        card(lk_top, x, y, 120, 64, false);
        spr_draw(lk_top, &shMaps, t, x + 30, y + 60, 36000, 0);
        char b[16];
        sprintf(b, "%d", k + 1);
        txt(lk_top, LK_FONT_M, x + 58, y + 4, 58, 0, b, LK_GOLD, 0, 0);
        lk_text_wrap(lk_top, LK_FONT_S, x + 58, y + 22, 58, LK_TR(TRACK_NAME[t]), LK_WHITE, 12);
    }
}

// ---------------------------------------------------------------- character select
static const char *STAT_NAME[5] = {"Speed", "Acceleration", "Weight", "Handling", "Off-road"};

static void char_top(int sel) {
    top_bg();
    spr_draw(lk_top, &shPortrait, sel, 66, 160, 78000, 0);
    txt(lk_top, LK_FONT_L, 128, 6, 124, 1, LK_TR(CHARS[sel].name), LK_GOLD, LK_BLACK, 2);
    txt(lk_top, LK_FONT_M, 128, 34, 124, 1, LK_TR(CHARS[sel].vehicle), LK_WHITE, 0, 0);
    const int st[5] = {CHARS[sel].spd, CHARS[sel].acc, CHARS[sel].wgt, CHARS[sel].hnd, CHARS[sel].off};
    for (int k = 0; k < 5; k++) {
        int y = 60 + k * 22;
        txt(lk_top, LK_FONT_S, 132, y, 120, 0, LK_TR(STAT_NAME[k]), LK_GOLD_L, 0, 0);
        for (int p = 0; p < 5; p++)
            lk_round_rect(lk_top, 132 + p * 24, y + 13, 21, 6, 3, p < st[k] ? LK_GOLD : LK_RGB(30, 70, 50), 32);
    }
}

static int pick_character(void) {
    int sel = save.lastChar;
    for (;;) {
        lk_input();
        if (lk_down & KEY_B) { lk_ui_back(); return -1; }
        int old = sel;
        if (lk_down & KEY_LEFT) sel = (sel & 4) | ((sel + 3) & 3);
        if (lk_down & KEY_RIGHT) sel = (sel & 4) | ((sel + 1) & 3);
        if (lk_down & (KEY_UP | KEY_DOWN)) sel ^= 4;
        for (int k = 0; k < NRACERS; k++) {
            int x = 4 + (k & 3) * 63, y = 34 + (k >> 2) * 70;
            if (lk_tap_in(x, y, 60, 66)) {
                if (sel == k) { lk_ui_select(); save.lastChar = k; return k; }
                sel = k;
            }
        }
        if (sel != old) lk_ui_move();
        if (lk_down & KEY_A) { lk_ui_select(); save.lastChar = sel; return sel; }
        bot_bg(LK_TR("Choose your driver"));
        for (int k = 0; k < NRACERS; k++) {
            int x = 4 + (k & 3) * 63, y = 34 + (k >> 2) * 70;
            card(lk_bot, x, y, 60, 66, k == sel);
            spr_draw(lk_bot, &shPortrait, k, x + 30, y + 50, 30000, 0);
            txt(lk_bot, LK_FONT_S, x + 3, y + 50, 54, 1, LK_TR(CHARS[k].shortName), k == sel ? LK_BLACK : LK_WHITE, 0, 0);
        }
        hint(LK_TR("A: choose   B: back"));
        char_top(sel);
        lk_present();
    }
}

// ---------------------------------------------------------------- track select
static void track_top(int sel) {
    top_bg();
    txt(lk_top, LK_FONT_L, 8, 4, 240, 1, LK_TR(TRACK_NAME[sel]), LK_GOLD, LK_BLACK, 2);
    card(lk_top, 6, 32, 128, 138, false);
    spr_draw(lk_top, &shMaps, sel, 70, 160, 78000, 0);
    txt(lk_top, LK_FONT_S, 140, 40, 112, 1, LK_TR(CUP_NAME[sel / 4]), LK_GOLD_L, 0, 0);
    char b[24];
    txt(lk_top, LK_FONT_S, 140, 74, 112, 1, LK_TR("Best time"), LK_WHITE, 0, 0);
    fmt_time(b, save.bestTime[sel] ? save.bestTime[sel] : -1);
    txt(lk_top, LK_FONT_M, 140, 88, 112, 1, b, LK_GOLD, 0, 0);
    txt(lk_top, LK_FONT_S, 140, 118, 112, 1, LK_TR("Best lap"), LK_WHITE, 0, 0);
    fmt_time(b, save.bestLapT[sel] ? save.bestLapT[sel] : -1);
    txt(lk_top, LK_FONT_M, 140, 132, 112, 1, b, LK_GOLD, 0, 0);
}

static int pick_track(int sel) {
    for (;;) {
        lk_input();
        if (lk_down & KEY_B) { lk_ui_back(); return -1; }
        int old = sel;
        if (lk_down & KEY_LEFT) sel = (sel & 4) | ((sel + 3) & 3);
        if (lk_down & KEY_RIGHT) sel = (sel & 4) | ((sel + 1) & 3);
        if (lk_down & (KEY_UP | KEY_DOWN)) sel ^= 4;
        for (int k = 0; k < NTRACKS; k++) {
            int x = 4 + (k & 3) * 63, y = 34 + (k >> 2) * 70;
            if (lk_tap_in(x, y, 60, 66)) {
                if (sel == k) { lk_ui_select(); return k; }
                sel = k;
            }
        }
        if (sel != old) lk_ui_move();
        if (lk_down & KEY_A) { lk_ui_select(); return sel; }
        bot_bg(LK_TR("Choose a track"));
        for (int k = 0; k < NTRACKS; k++) {
            int x = 4 + (k & 3) * 63, y = 34 + (k >> 2) * 70;
            card(lk_bot, x, y, 60, 66, k == sel);
            spr_draw(lk_bot, &shMaps, k, x + 30, y + 60, 36000, 0);
        }
        hint(LK_TR("A: choose   B: back"));
        track_top(sel);
        lk_present();
    }
}

// ---------------------------------------------------------------- racing
static void run_race(RaceResult *res) {
    loading(LK_TR(TRACK_NAME[res->track]));
    music_stop();
    lk_fade_out(10);
    race_run(res);
    music(MUS_TITLE);
}

static void show_results(const RaceResult *res, int *pts, int raceNo) {
    music(MUS_WIN);
    int myPlace = 0;
    for (int k = 0; k < NRACERS; k++) if (res->order[k] == res->player) myPlace = k;
    if (pts) for (int k = 0; k < NRACERS; k++) pts[res->order[k]] += POINTS[k];
    int n = res->mode == 1 ? 1 : NRACERS;
    lk_brightness(0);
    for (int t = 0;; t++) {
        lk_input();
        if (t > 30 && ((lk_down & (KEY_A | KEY_START)) || lk_tap_in(68, 140, 120, 30))) { lk_ui_select(); break; }
        top_bg();
        char b[48];
        if (res->mode == 1) {
            txt(lk_top, LK_FONT_L, 8, 6, 240, 1, LK_TR("TIME TRIAL"), LK_GOLD, LK_BLACK, 2);
            spr_draw(lk_top, &shPortrait, res->player, 66, 160, 70000, 0);
            fmt_time(b, res->times[0]);
            txt(lk_top, LK_FONT_S, 132, 52, 120, 1, LK_TR("Time"), LK_WHITE, 0, 0);
            txt(lk_top, LK_FONT_L, 132, 66, 120, 1, b, LK_GOLD, LK_BLACK, 2);
            fmt_time(b, res->bestLap);
            txt(lk_top, LK_FONT_S, 132, 104, 120, 1, LK_TR("Best lap"), LK_WHITE, 0, 0);
            txt(lk_top, LK_FONT_M, 132, 118, 120, 1, b, LK_GOLD_L, LK_BLACK, 2);
        } else {
            txt(lk_top, LK_FONT_M, 8, 4, 240, 1, LK_TR(TRACK_NAME[res->track]), LK_GOLD, LK_BLACK, 2);
            for (int k = 0; k < n; k++) {
                if (t < k * 5) break;
                int y = 25 + k * 19;
                bool mine = res->order[k] == res->player;
                lk_round_rect(lk_top, 6, y, 244, 18, 6, mine ? LK_GOLD : LK_RGB(0, 50, 30), 32);
                sprintf(b, "%d", k + 1);
                txt(lk_top, LK_FONT_M, 10, y + 1, 18, 1, b, mine ? LK_BLACK : LK_GOLD, 0, 0);
                spr_draw(lk_top, &shHeads, res->order[k], 42, y + 20, 50000, 0);
                txt(lk_top, LK_FONT_S, 58, y + 3, 86, 0, LK_TR(CHARS[res->order[k]].name), mine ? LK_BLACK : LK_WHITE, 0, 0);
                fmt_time(b, res->times[k]);
                txt(lk_top, LK_FONT_S, 146, y + 3, 64, 2, b, mine ? LK_BLACK : LK_GOLD_L, 0, 0);
                if (pts) {
                    sprintf(b, "+%d", POINTS[k]);
                    txt(lk_top, LK_FONT_S, 214, y + 3, 32, 2, b, mine ? LK_GREEN_D : LK_GOLD, 0, 0);
                }
            }
        }
        bot_bg(NULL);
        if (res->mode != 1) {
            static const char *PL[4] = {"Lekker! You won!", "Great drive!", "On the podium!", "Keep trying, bru!"};
            txt(lk_bot, LK_FONT_L, 8, 26, 240, 1, LK_TR(PL[myPlace < 3 ? myPlace : 3]), LK_GOLD, LK_BLACK, 2);
            sprintf(b, "%d / %d", myPlace + 1, NRACERS);
            txt(lk_bot, LK_FONT_XL, 8, 58, 240, 1, b, LK_WHITE, LK_BLACK, 2);
        }
        if (raceNo >= 0) {
            snprintf(b, sizeof b, LK_TR("Race %d of 4"), raceNo + 1);
            txt(lk_bot, LK_FONT_M, 8, 108, 240, 1, b, LK_GOLD_L, 0, 0);
        }
        lk_button(lk_bot, 68, 140, 120, 30, LK_TR("Continue"), true);
        lk_present();
    }
    music(MUS_TITLE);
}

static void show_standings(const int *pts, int player, bool final, int cup) {
    int idx[NRACERS];
    for (int k = 0; k < NRACERS; k++) idx[k] = k;
    for (int a = 0; a < NRACERS; a++)
        for (int b = a + 1; b < NRACERS; b++)
            if (pts[idx[b]] > pts[idx[a]] || (pts[idx[b]] == pts[idx[a]] && idx[b] == player)) {
                int t = idx[a]; idx[a] = idx[b]; idx[b] = t;
            }
    int myRank = 0;
    for (int k = 0; k < NRACERS; k++) if (idx[k] == player) myRank = k;
    if (final) {
        music(MUS_WIN);
        if (myRank < 3) {
            int tr = 3 - myRank;
            if (tr > save.trophy[cup][speedClass]) save.trophy[cup][speedClass] = tr;
            save_write();
        }
    }
    for (int t = 0;; t++) {
        lk_input();
        if (t > 30 && ((lk_down & (KEY_A | KEY_START)) || lk_tap_in(68, 140, 120, 30))) { lk_ui_select(); break; }
        top_bg();
        char b[48];
        if (final) {
            txt(lk_top, LK_FONT_L, 8, 4, 240, 1, LK_TR(CUP_NAME[cup]), LK_GOLD, LK_BLACK, 2);
            static const int px[3] = {128, 54, 202}, ph[3] = {56, 38, 26};
            for (int k = 0; k < 3; k++) {
                int x = px[k], h = ph[k];
                u16 col = k == 0 ? LK_GOLD : k == 1 ? LK_RGB(200, 204, 212) : LK_RGB(210, 140, 80);
                lk_fill(lk_top, x - 34, 176 - h, 68, h, col);
                sprintf(b, "%d", k + 1);
                txt(lk_top, LK_FONT_L, x - 30, 176 - h + 6, 60, 1, b, LK_WHITE, LK_BLACK, 2);
                int bob = ((t / 8 + k) & 1);
                spr_draw(lk_top, &shPortrait, idx[k], x, 176 - h - bob, 46000, 0);
            }
            if (myRank < 3) spr_draw(lk_top, &shTrophy, myRank, 128, 66, 1 << 16, 0);
        } else {
            txt(lk_top, LK_FONT_L, 8, 4, 240, 1, LK_TR("Standings"), LK_GOLD, LK_BLACK, 2);
            for (int k = 0; k < NRACERS; k++) {
                int y = 32 + k * 18;
                bool mine = idx[k] == player;
                lk_round_rect(lk_top, 28, y, 200, 17, 6, mine ? LK_GOLD : LK_RGB(0, 50, 30), 32);
                sprintf(b, "%d", k + 1);
                txt(lk_top, LK_FONT_M, 32, y, 18, 1, b, mine ? LK_BLACK : LK_GOLD, 0, 0);
                spr_draw(lk_top, &shHeads, idx[k], 64, y + 19, 50000, 0);
                txt(lk_top, LK_FONT_S, 80, y + 2, 104, 0, LK_TR(CHARS[idx[k]].name), mine ? LK_BLACK : LK_WHITE, 0, 0);
                sprintf(b, "%d", pts[idx[k]]);
                txt(lk_top, LK_FONT_M, 186, y, 36, 2, b, mine ? LK_BLACK : LK_GOLD_L, 0, 0);
            }
        }
        bot_bg(NULL);
        if (final) {
            static const char *MSG[4] = {"Champion! Gold trophy!", "Silver trophy!", "Bronze trophy!", "No trophy this time"};
            txt(lk_bot, LK_FONT_L, 8, 40, 240, 1, LK_TR(MSG[myRank < 3 ? myRank : 3]), LK_GOLD, LK_BLACK, 2);
            snprintf(b, sizeof b, LK_TR("Points: %d"), pts[player]);
            txt(lk_bot, LK_FONT_M, 8, 80, 240, 1, b, LK_WHITE, 0, 0);
        }
        lk_button(lk_bot, 68, 140, 120, 30, LK_TR("Continue"), true);
        lk_present();
    }
    music(MUS_TITLE);
}

static void grand_prix(void) {
    const char *cls[3] = {LK_TR(CLASS_NAME[0]), LK_TR(CLASS_NAME[1]), LK_TR(CLASS_NAME[2])};
    int c = pick(LK_TR("Grand Prix"), cls, 3, 1, top_class);
    if (c < 0) return;
    const char *cups[2] = {LK_TR(CUP_NAME[0]), LK_TR(CUP_NAME[1])};
    int cup = pick(LK_TR("Choose a cup"), cups, 2, 0, top_cup);
    if (cup < 0) return;
    int ch = pick_character();
    if (ch < 0) return;
    save_write();
    int pts[NRACERS] = {0};
    for (int r = 0; r < 4; r++) {
        RaceResult res;
        memset(&res, 0, sizeof res);
        res.mode = 0;
        res.track = cup * 4 + r;
        res.cls = c;
        res.player = ch;
        speedClass = c;
        run_race(&res);
        if (res.quit) return;
        if (res.restart) { r--; continue; }
        show_results(&res, pts, r);
        show_standings(pts, ch, r == 3, cup);
    }
}

static void again_top(int sel) { (void)sel; top_class(1); }

static void time_trial(void) {
    int ch = pick_character();
    if (ch < 0) return;
    int t = pick_track(0);
    if (t < 0) return;
    save_write();
    for (;;) {
        RaceResult res;
        memset(&res, 0, sizeof res);
        res.mode = 1;
        res.track = t;
        res.cls = 2;
        res.player = ch;
        run_race(&res);
        if (res.quit) return;
        if (res.restart) continue;
        bool rec = false;
        if (res.times[0] > 0 && (!save.bestTime[t] || res.times[0] < save.bestTime[t])) { save.bestTime[t] = res.times[0]; rec = true; }
        if (res.bestLap > 0 && (!save.bestLapT[t] || res.bestLap < save.bestLapT[t])) { save.bestLapT[t] = res.bestLap; rec = true; }
        if (rec) {
            save_write();
            snd(S_FINISH);
            lk_brightness(0);
            for (int k = 0; k < 100; k++) {
                bot_bg(NULL);
                txt(lk_bot, LK_FONT_L, 8, 70, 240, 1, LK_TR("NEW RECORD!"), (k >> 3) & 1 ? LK_GOLD : LK_WHITE, LK_BLACK, 2);
                track_top(t);
                lk_present();
            }
        }
        show_results(&res, NULL, -1);
        const char *again[2] = {LK_TR("Race again"), LK_TR("Main menu")};
        if (pick(LK_TR("Time Trial"), again, 2, 0, again_top) != 0) return;
    }
}

static void free_race(void) {
    const char *cls[3] = {LK_TR(CLASS_NAME[0]), LK_TR(CLASS_NAME[1]), LK_TR(CLASS_NAME[2])};
    int c = pick(LK_TR("Free Race"), cls, 3, 1, top_class);
    if (c < 0) return;
    int ch = pick_character();
    if (ch < 0) return;
    int t = pick_track(0);
    if (t < 0) return;
    save_write();
    for (;;) {
        RaceResult res;
        memset(&res, 0, sizeof res);
        res.mode = 2;
        res.track = t;
        res.cls = c;
        res.player = ch;
        speedClass = c;
        run_race(&res);
        if (res.quit) return;
        if (res.restart) continue;
        show_results(&res, NULL, -1);
        const char *again[3] = {LK_TR("Race again"), LK_TR("Next track"), LK_TR("Main menu")};
        int a = pick(LK_TR("Free Race"), again, 3, 0, again_top);
        if (a == 1) t = (t + 1) % NTRACKS;
        else if (a != 0) return;
    }
}

// ---------------------------------------------------------------- records
static void records(void) {
    for (;;) {
        lk_input();
        if ((lk_down & (KEY_A | KEY_B | KEY_START)) || lk_tapped) { lk_ui_back(); return; }
        top_bg();
        txt(lk_top, LK_FONT_L, 8, 4, 240, 1, LK_TR("Trophies"), LK_GOLD, LK_BLACK, 2);
        for (int c = 0; c < 2; c++) {
            int y = 38 + c * 66;
            card(lk_top, 6, y, 244, 60, false);
            txt(lk_top, LK_FONT_M, 14, y + 20, 110, 0, LK_TR(CUP_NAME[c]), LK_WHITE, 0, 0);
            for (int k = 0; k < 3; k++) {
                int x = 150 + k * 34;
                int tr = save.trophy[c][k];
                if (tr) spr_draw(lk_top, &shTrophy, 3 - tr, x, y + 56, 1 << 16, 0);
                else lk_round_rect(lk_top, x - 13, y + 8, 26, 46, 6, LK_RGB(0, 40, 24), 32);
            }
        }
        for (int k = 0; k < 3; k++)
            txt(lk_top, LK_FONT_S, 133 + k * 34, 166, 34, 1, LK_TR(CLASS_NAME[k]), LK_GOLD_L, 0, 0);
        bot_bg(LK_TR("Best times"));
        for (int t = 0; t < NTRACKS; t++) {
            char b[24];
            int y = 36 + t * 17;
            txt(lk_bot, LK_FONT_S, 8, y, 170, 0, LK_TR(TRACK_NAME[t]), LK_WHITE, 0, 0);
            fmt_time(b, save.bestTime[t] ? save.bestTime[t] : -1);
            txt(lk_bot, LK_FONT_S, 180, y, 70, 2, b, LK_GOLD, 0, 0);
        }
        lk_present();
    }
}

// ---------------------------------------------------------------- how to play
#define HOW_PAGES 6
static void howto_top(int page, int t) {
    top_bg();
    switch (page) {
    case 0:
        lk_blit(lk_top, &imLogo, (256 - imLogo.w) / 2, 22);
        txt(lk_top, LK_FONT_L, 8, 116, 240, 1, LK_TR("3 laps. Be first!"), LK_GOLD, LK_BLACK, 2);
        for (int k = 0; k < NRACERS; k++) spr_draw(lk_top, &shHeads, k, 32 + k * 27, 166 - ((t / 8 + k) & 1), 1 << 16, 0);
        break;
    case 1: {
        int ph = t % 150;
        spr_draw(lk_top, &shPortrait, 4, 128, 150, 80000, 0);
        u16 col = ph < 70 ? LK_RGB(120, 210, 255) : ph < 120 ? LK_RGB(255, 160, 40) : LK_RGB(255, 100, 230);
        for (int k = 0; k < 5; k++) lk_circle(lk_top, 90 + k * 19, 160 + ((k + t / 3) & 1) * 3, 4, col, 32);
        txt(lk_top, LK_FONT_M, 8, 24, 240, 1, ph < 70 ? LK_TR("Blue sparks...") : LK_TR("Orange sparks!"), col, LK_BLACK, 2);
        break;
    }
    case 2:
        lk_round_rect(lk_top, 104, 62, 48, 48, 8, LK_GOLD, 32);
        lk_round_rect(lk_top, 106, 64, 44, 44, 7, LK_GREEN_D, 32);
        lk_blit_ex(lk_top, &imIcons, 32 * (1 + (t / 20) % 11), 0, 32, 32, 112, 70, 0);
        txt(lk_top, LK_FONT_L, 8, 130, 240, 1, LK_TR("Lekker boxes"), LK_GOLD, LK_BLACK, 2);
        break;
    case 3:
        txt(lk_top, LK_FONT_M, 8, 4, 240, 1, LK_TR("Proudly South African items"), LK_GOLD, LK_BLACK, 2);
        for (int k = 1; k < IT_COUNT; k++) {
            int col = (k - 1) % 2, row = (k - 1) / 2;
            int x = 6 + col * 124, y = 26 + row * 25;
            lk_blit_ex(lk_top, &imIcons, k * 32, 0, 32, 32, x, y - 4, 0);
            txt(lk_top, LK_FONT_S, x + 34, y + 4, 88, 0, LK_TR(ITEM_NAME[k]), LK_WHITE, 0, 0);
        }
        break;
    case 4:
        lk_blit_ex(lk_top, &imIcons, 6 * 32, 0, 32, 32, 48, 70, 0);
        txt(lk_top, LK_FONT_M, 4, 110, 120, 1, LK_TR("Potholes!"), LK_RED, LK_BLACK, 2);
        lk_blit_ex(lk_top, &imIcons, 10 * 32, 0, 32, 32, 176, 70, 0);
        txt(lk_top, LK_FONT_M, 132, 110, 120, 1, LK_TR("Animals crossing"), LK_GOLD_L, LK_BLACK, 2);
        if ((t / 40) & 1) txt(lk_top, LK_FONT_L, 8, 24, 240, 1, LK_TR("LOAD SHEDDING!"), LK_RGB(255, 70, 50), LK_BLACK, 2);
        break;
    default:
        for (int k = 0; k < 3; k++) spr_draw(lk_top, &shTrophy, k, 70 + k * 58, 120, 1 << 16, 0);
        txt(lk_top, LK_FONT_L, 8, 20, 240, 1, LK_TR("Grand Prix"), LK_GOLD, LK_BLACK, 2);
        txt(lk_top, LK_FONT_M, 8, 136, 240, 1, LK_TR("10 8 6 5 4 3 2 1 points"), LK_WHITE, 0, 0);
        break;
    }
    lk_hp_header(lk_top, "LEKKER KART", page, HOW_PAGES);
}

static void howto_bottom(int page, int t) {
    bot_bg(NULL);
    const char *c1 = "", *c2 = "";
    switch (page) {
    case 0:
        lk_hp_button(lk_bot, 60, 56, 'A', (t / 20) & 1);
        txt(lk_bot, LK_FONT_S, 30, 76, 60, 1, LK_TR("gas"), LK_WHITE, LK_BLACK, 2);
        lk_hp_button(lk_bot, 128, 56, 'B', false);
        txt(lk_bot, LK_FONT_S, 98, 76, 60, 1, LK_TR("brake"), LK_WHITE, LK_BLACK, 2);
        lk_hp_dpad(lk_bot, 196, 60, ((t / 30) & 1) ? LK_HP_LEFT : LK_HP_RIGHT);
        txt(lk_bot, LK_FONT_S, 166, 88, 60, 1, LK_TR("steer"), LK_WHITE, LK_BLACK, 2);
        c1 = "A = gas, B = brake";
        c2 = "D-pad left/right to steer";
        break;
    case 1:
        lk_hp_shoulder(lk_bot, 70, 56, "R", (t % 150) > 20 && (t % 150) < 140);
        lk_hp_dpad(lk_bot, 170, 60, LK_HP_LEFT);
        c1 = "Hold R and steer to drift";
        c2 = "Let go on orange sparks = BOOST";
        break;
    case 2:
        lk_hp_shoulder(lk_bot, 70, 56, "L", (t / 20) & 1);
        lk_hp_or(lk_bot, 128, 56);
        lk_hp_button(lk_bot, 186, 56, 'X', (t / 20) & 1);
        c1 = "Drive through boxes for items";
        c2 = "L or X to use. Hold DOWN to throw back";
        break;
    case 3:
        c1 = "Behind? You get better items!";
        c2 = "Cheetah Sprint drives for you";
        break;
    case 4:
        c1 = "Potholes, walls and animals slow you";
        c2 = "Load shedding = drive in the dark!";
        break;
    default:
        c1 = "4 races in a cup. Most points wins";
        c2 = "Top 3 = trophy. Lekker!";
        break;
    }
    lk_hp_caption(lk_bot, 104, LK_TR(c1), LK_TR(c2));
    lk_hp_nav(lk_bot, page, HOW_PAGES);
}

static void how_to_play(void) {
    int page = 0, t = 0;
    for (;;) {
        lk_input();
        t++;
        if (lk_hp_input(&page, HOW_PAGES, &t) < 0) break;
        howto_top(page, t);
        howto_bottom(page, t);
        lk_present();
    }
}

// ---------------------------------------------------------------- title
static int title_menu(void) {
    static const char *items[5];
    items[0] = LK_TR("Grand Prix");
    items[1] = LK_TR("Time Trial");
    items[2] = LK_TR("Free Race");
    items[3] = LK_TR("How to Play");
    items[4] = LK_TR("Records");
    static int sel = 0;
    for (int t = 0;; t++) {
        lk_input();
        if (lk_down & KEY_UP) { sel = (sel + 4) % 5; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 1) % 5; lk_ui_move(); }
        if (lk_down & KEY_A) return sel;
        for (int k = 0; k < 5; k++)
            if (lk_tap_in(44, 14 + k * 30, 168, 26)) {
                if (k == sel) return k;
                sel = k;
                lk_ui_move();
            }
        if ((lk_held & (KEY_L | KEY_R)) == (KEY_L | KEY_R) && (lk_down & KEY_SELECT)) dbgShow ^= 1;
        lk_copy(lk_top, &imTitle);
        if ((t >> 5) & 1) txt(lk_top, LK_FONT_S, 8, 178, 240, 1, LK_TR("Proudly South African"), LK_WHITE, LK_BLACK, 2);
        bot_bg(NULL);
        for (int k = 0; k < 5; k++) lk_button(lk_bot, 44, 14 + k * 30, 168, 26, items[k], k == sel);
        for (int k = 0; k < NRACERS; k++) spr_draw(lk_bot, &shHeads, k, 22 + k * 30, 190, 1 << 16, 0);
        lk_present();
    }
}

int main(void) {
    lk_init();
    lk_studio_intro();
    assets_init();
    imTitle = lk_img(title_bin);
    vbl_init();
    save_read();
    music(MUS_TITLE);
    lk_copy(lk_top, &imTitle);
    bot_bg(NULL);
    lk_fade_in(16);
    for (;;) {
        int c = title_menu();
        lk_ui_select();
        if (c == 0) grand_prix();
        else if (c == 1) time_trial();
        else if (c == 2) free_race();
        else if (c == 3) how_to_play();
        else records();
    }
}
