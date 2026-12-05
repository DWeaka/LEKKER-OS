// Lekker Kart - race HUD (2D layer over the 3D view) and the bottom screen (standings + mini-map)
#include "kart.h"
#include <stdio.h>
#include <string.h>

extern char hudMsg[64];
extern int hudMsgT, lsBannerT, nightCutT, dbgPolys;
extern u16 hudMsgCol;
extern int dbgShow;

void fmt_time(char *b, int frames) {
    if (frames < 0) { strcpy(b, "--:--.--"); return; }
    int cs = frames * 100 / 60;
    sprintf(b, "%d:%02d.%02d", cs / 6000, (cs / 100) % 60, cs % 100);
}

// solid HUD panel: dark green with a gold rim (the HUD layer can't be see-through)
static void panel(u16 *fb, int x, int y, int w, int h) {
    lk_round_rect(fb, x, y, w, h, 7, LK_RGB(255, 196, 40), 32);
    lk_round_rect(fb, x + 2, y + 2, w - 4, h - 4, 5, LK_RGB(0, 56, 34), 32);
}

static void robot(u16 *fb, int cx, int y, int lit) {
    lk_round_rect(fb, cx - 15, y, 30, 76, 7, LK_BLACK, 32);
    lk_round_rect(fb, cx - 13, y + 2, 26, 72, 6, LK_RGB(46, 46, 52), 32);
    static const u16 on[3] = {LK_RGB(255, 50, 40), LK_RGB(255, 180, 30), LK_RGB(40, 230, 90)};
    static const u16 off[3] = {LK_RGB(90, 24, 24), LK_RGB(90, 66, 18), LK_RGB(18, 80, 36)};
    for (int k = 0; k < 3; k++) {
        bool l = (k == lit);
        lk_circle(fb, cx, y + 14 + k * 23, 10, l ? on[k] : off[k], 32);
        if (l) lk_circle(fb, cx - 3, y + 11 + k * 23, 3, LK_WHITE, 20);
    }
}

// The HUD layer keeps its contents between frames: panels are drawn once, and only what changed is
// cleared + redrawn; hudY0..hudY1 tells present3d() which rows to upload.
int hudY0 = 0, hudY1 = 192;
static int kLap, kItem, kItemN, kPlace, kBand, kFinish, kDbg;
static void dirty(int y0, int y1) {
    if (y0 < hudY0) hudY0 = y0;
    if (y1 > hudY1) hudY1 = y1;
}
static void clear_rect(int x, int y, int w, int h) {
    for (int j = y; j < y + h; j++) memset(hudBuf + j * 256 + x, 0, w * 2);
    dirty(y, y + h);
}

void hud3d_reset(void) {
    memset(hudBuf, 0, 256 * 192 * 2);
    panel(hudBuf, 3, 3, 84, 22);
    panel(hudBuf, 169, 3, 84, 22);
    panel(hudBuf, 106, 2, 44, 44);
    kLap = kItem = kItemN = kPlace = kBand = kFinish = kDbg = -1;
    hudY0 = 0;
    hudY1 = 192;
}

void hud3d_draw(int me) {
    u16 *fb = hudBuf;
    Racer *P = &R[me];
    char b[64];
    // lap
    int lap = lk_clamp(P->lap + 1, 1, NLAPS);
    if (lap != kLap) {
        kLap = lap;
        lk_round_rect(fb, 5, 5, 80, 18, 5, LK_RGB(0, 56, 34), 32);
        snprintf(b, sizeof b, "%s %d/%d", LK_TR("LAP"), lap, NLAPS);
        txt(fb, LK_FONT_M, 8, 6, 74, 1, b, LK_WHITE, LK_BLACK, 0);
        dirty(3, 26);
    }
    // time (changes every frame: plain fill + one text pass)
    fmt_time(b, raceT > 0 ? (P->finished ? P->finishT : raceT) : 0);
    lk_fill(fb, 174, 6, 74, 16, LK_RGB(0, 56, 34));
    lk_text(fb, LK_FONT_M, 211 - lk_text_w(LK_FONT_M, b) / 2, 6, b, LK_GOLD_L);
    dirty(5, 23);
    // item
    int it = P->rouletteT ? P->rouletteShow : P->item;
    int itn = (P->item && !P->rouletteT) ? P->itemN : 0;
    if (it != kItem || itn != kItemN) {
        kItem = it;
        kItemN = itn;
        lk_round_rect(fb, 108, 4, 40, 40, 5, LK_RGB(0, 56, 34), 32);
        if (it > 0 && it < IT_COUNT) lk_blit_ex(fb, &imIcons, it * 32, 0, 32, 32, 112, 8, 0);
        clear_rect(108, 47, 40, 9);
        for (int k = 0; k < itn && itn > 1; k++) lk_circle(fb, 120 + k * 8, 51, 3, LK_GOLD, 32);
        dirty(2, 56);
    }
    // position
    if (nRacers > 1 && P->place != kPlace) {
        kPlace = P->place;
        clear_rect(192, 142, 64, 48);
        snprintf(b, sizeof b, "%d", P->place);
        u16 pc = P->place == 1 ? LK_GOLD : P->place <= 3 ? LK_WHITE : LK_GOLD_L;
        txt(fb, LK_FONT_XL, 196, 146, 40, 1, b, pc, LK_BLACK, 2);
        snprintf(b, sizeof b, "/%d", nRacers);
        txt(fb, LK_FONT_S, 234, 170, 22, 0, b, LK_WHITE, LK_BLACK, 2);
    }
    // middle band: countdown, banners, messages - redrawn only when what it shows changes
    int cd = raceT < -180 ? 9 : raceT < -120 ? 3 : raceT < -60 ? 2 : raceT < 0 ? 1 : raceT < 40 ? 0 : -1;
    int blink = lsBannerT ? ((lsBannerT >> 3) & 1) : 0;
    int key = (cd + 2) | (blink << 4) | ((hudMsgT > 0) << 5) | (P->finished << 6) | ((int)((u32)hudMsg[0] * 131 +
              (u32)hudMsg[1] * 7 + (u32)hudMsg[3]) << 7);
    if (key != kBand) {
        kBand = key;
        clear_rect(0, 50, 256, 84);
        if (cd >= 0) {
            robot(fb, 128, 54, cd == 9 ? -1 : cd >= 2 ? 0 : cd == 1 ? 1 : 2);
            const char *n = cd == 9 ? "" : cd == 3 ? "3" : cd == 2 ? "2" : cd == 1 ? "1" : LK_TR("GO!");
            if (*n) txt(fb, LK_FONT_XL, 150, 76, 100, 1, n, cd == 0 ? LK_RGB(70, 240, 110) : LK_GOLD, LK_BLACK, 2);
        }
        if (blink) txt(fb, LK_FONT_L, 8, 52, 240, 1, LK_TR("LOAD SHEDDING!"), LK_RGB(255, 80, 60), LK_BLACK, 2);
        if (hudMsgT && hudMsg[0]) txt(fb, LK_FONT_L, 8, 80, 240, 1, hudMsg, hudMsgCol, LK_BLACK, 2);
        if (P->finished) txt(fb, LK_FONT_XL, 8, 58, 240, 1, LK_TR("FINISH!"), LK_GOLD, LK_BLACK, 2);
    }
    if (dbgShow) {
        extern int dbgSteps, dbgT[4];
        clear_rect(0, 178, 190, 14);
        snprintf(b, sizeof b, "p%d f%d.%02d L%d W%d H%d P%d", dbgPolys, dbgSteps / 100, dbgSteps % 100, dbgT[0], dbgT[1],
                 dbgT[2], dbgT[3]);
        lk_text(fb, LK_FONT_S, 4, 178, b, LK_WHITE);
    }
}

// ---------------------------------------------------------------- bottom screen
static int mapX, mapY;      // top-left of the 110x110 mini map

static void bg_rect(u16 *fb, int x, int y, int w, int h) {
    for (int j = y; j < y + h; j++) {
        u16 c = lk_blend(LK_GREEN, LK_GREEN_D, 6 + j * 14 / LK_H);
        u16 *row = fb + j * LK_W + x;
        for (int i = 0; i < w; i++) row[i] = c;
    }
}

static void bottom_bg(u16 *fb) {
    bg_rect(fb, 0, 0, LK_W, LK_H);
    for (int x = 0; x < LK_W; x += 16) lk_fill(fb, x, 0, 8, 3, LK_GOLD);
}

void bottom3d_init(void) {
    mapX = 140;
    mapY = 34;
    bottom_bg(lk_bot);
    txt(lk_bot, LK_FONT_S, 136, 12, 118, 1, track_name(curTrack), LK_GOLD_L, 0, 0);
    txt(lk_bot, LK_FONT_S, 136, 172, 118, 1, LK_TR("START: pause"), LK_RGB(170, 210, 180), 0, 0);
    botDirty = true;
}

void bottom3d_draw(int me) {
    u16 *fb = lk_bot;
    static int phase;
    phase ^= 1;
    if (phase) {
        // standings
        bg_rect(fb, 0, 4, 134, 186);
        int idx[NRACERS];
        for (int k = 0; k < nRacers; k++) idx[R[k].place - 1] = k;
        for (int p = 0; p < nRacers; p++) {
            int i = idx[p];
            int y = 6 + p * 23;
            bool mine = i == me;
            lk_round_rect(fb, 3, y, 128, 21, 6, mine ? LK_GOLD : LK_RGB(0, 50, 30), 32);
            char b[8];
            sprintf(b, "%d", p + 1);
            txt(fb, LK_FONT_M, 6, y + 2, 16, 1, b, mine ? LK_BLACK : LK_GOLD, 0, 0);
            spr_draw(fb, &shHeads, R[i].ch, 34, y + 21, 1 << 16, 0);
            txt(fb, LK_FONT_S, 50, y + 4, 62, 0, LK_TR(CHARS[R[i].ch].shortName), mine ? LK_BLACK : LK_WHITE, 0, 0);
            if (R[i].finished) lk_circle(fb, 122, y + 10, 4, mine ? LK_GREEN_D : LK_GOLD, 32);
        }
    } else {
        // mini map + item / lap info
        bg_rect(fb, 134, 26, 122, 144);
        lk_round_rect(fb, mapX - 4, mapY - 4, 118, 118, 10, LK_RGB(0, 40, 24), 32);
        spr_draw(fb, &shMaps, curTrack, mapX + 55, mapY + 110, 81920, 0);
        for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < nRacers; i++) {
                if ((i == me) != (pass == 1)) continue;
                int mx = mapX + ((R[i].x >> 16) * 110 >> 10), my = mapY + ((R[i].y >> 16) * 110 >> 10);
                if (i == me) {
                    lk_circle(fb, mx, my, 5, LK_BLACK, 32);
                    lk_circle(fb, mx, my, 4, LK_GOLD, 32);
                } else {
                    lk_circle(fb, mx, my, 3, LK_BLACK, 32);
                    lk_circle(fb, mx, my, 2, LK_RED, 32);
                }
            }
        const char *info = "";
        if (R[me].item && !R[me].rouletteT) info = LK_TR(ITEM_NAME[R[me].item]);
        else if (R[me].lap >= NLAPS - 1 && !R[me].finished) info = LK_TR("FINAL LAP!");
        txt(fb, LK_FONT_S, 136, 152, 118, 1, info, LK_GOLD, 0, 0);
    }
    botDirty = true;
}

// pause screen: bottom menu; the race view stays on top (redrawn by the caller)
void pause_bottom(int sel) {
    u16 *fb = lk_bot;
    bottom_bg(fb);
    txt(fb, LK_FONT_L, 8, 14, 240, 1, LK_TR("PAUSED"), LK_GOLD_L, LK_GREEN_D, 2);
    static const char *items[3] = {"Continue", "Restart race", "Quit"};
    for (int k = 0; k < 3; k++) lk_button(fb, 48, 56 + k * 38, 160, 30, LK_TR(items[k]), k == sel);
    botDirty = true;
}
