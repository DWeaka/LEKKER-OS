// Lekker Load Shedding Dash - phone (bottom screen) widgets
#include "game.h"
#include <stdio.h>

// in-game clock: starts at 17:58, one game-minute every 2 seconds
void phone_clock(char *buf, int frames) {
    int mins = 17 * 60 + 58 + frames / 120;
    snprintf(buf, 8, "%02d:%02d", (mins / 60) % 24, mins % 60);
}

void draw_battery_icon(u16 *fb, int x, int y, int w, int h, int pct, bool dark) {
    u16 frame = dark ? LK_WHITE : LK_RGB(30, 30, 40);
    lk_round_rect(fb, x, y, w, h, 3, frame, 32);
    lk_round_rect(fb, x + 2, y + 2, w - 4, h - 4, 2, dark ? LK_RGB(20, 20, 30) : LK_RGB(240, 236, 226), 32);
    lk_fill(fb, x + w, y + h / 4, 3, h / 2, frame);
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    u16 c = pct > 50 ? LK_RGB(40, 200, 90) : pct > 20 ? LK_RGB(255, 190, 30) : LK_RGB(230, 50, 40);
    int fw = (w - 6) * pct / 100;
    if (pct > 0 && fw < 1) fw = 1;
    lk_fill(fb, x + 3, y + 3, fw, h - 6, c);
    if (fw > 3) lk_fill(fb, x + 3, y + 3, fw, (h - 6) / 3, lk_blend(LK_WHITE, c, 10));
}

void phone_status(u16 *fb, bool dark, int battery10000, int frames) {
    char buf[16];
    phone_clock(buf, frames);
    u16 c = dark ? LK_WHITE : LK_RGB(30, 30, 40);
    lk_text(fb, LK_FONT_S, 24, 12, buf, c);
    int pct = (battery10000 + 99) / 100;
    if (pct > 100) pct = 100;
    if (pct < 0) pct = 0;
    // fill the static battery outline (206..228 x 14..22)
    u16 fc = pct > 50 ? LK_RGB(40, 190, 90) : pct > 20 ? LK_RGB(240, 170, 20) : LK_RGB(230, 50, 40);
    int fw = 20 * pct / 100;
    lk_fill(fb, 207, 15, 21, 7, dark ? LK_RGB(16, 16, 28) : LK_RGB(250, 250, 250));
    if (fw > 0) lk_fill(fb, 208, 16, fw, 5, fc);
    snprintf(buf, sizeof buf, "%d%%", pct);
    lk_text(fb, LK_FONT_S, 167 - lk_text_w(LK_FONT_S, buf), 12, buf, c);
}

// sliding push-notification banner. t = frames since shown, dur = total frames
void phone_notify_draw(u16 *fb, bool dark, const char *title, const char *msg, int t, int dur) {
    int off = 0;
    if (t < 10) off = (10 - t) * 8;
    else if (t > dur - 10) off = (t - (dur - 10)) * 8;
    int y = 27 - off;
    if (y < -50) return;
    int x = 22, w = 212;
    int h = 20 + lk_text_wrap(NULL, LK_FONT_S, x + 28, 0, w - 34, msg, 0, 11);
    lk_round_rect(fb, x, y + 2, w, h, 10, dark ? LK_BLACK : LK_RGB(150, 140, 120), 32);
    lk_round_rect(fb, x, y, w, h, 10, dark ? LK_RGB(40, 40, 60) : LK_WHITE, 32);
    lk_round_rect(fb, x, y, 4, h, 2, LK_GOLD, 32);
    lk_blit(fb, &art.shedule_icon, x + 7, y + 5);
    u16 tc = dark ? LK_GOLD_L : LK_GREEN;
    u16 mc = dark ? LK_WHITE : LK_RGB(30, 30, 40);
    lk_text(fb, LK_FONT_S, x + 28, y + 3, title, tc);
    lk_text(fb, LK_FONT_S, x + 28 + lk_text_w(LK_FONT_S, title) + 4, y + 3, LK_TR("now"), dark ? LK_GREY : LK_RGB(140, 140, 140));
    lk_text_wrap(fb, LK_FONT_S, x + 28, y + 16, w - 34, msg, mc, 11);
}

u16 stage_color(int stage) {
    static const u16 cols[9] = {
        LK_RGB(120, 120, 120), LK_RGB(250, 200, 40), LK_RGB(250, 170, 30), LK_RGB(250, 140, 30), LK_RGB(240, 100, 30),
        LK_RGB(224, 60, 49), LK_RGB(200, 30, 60), LK_RGB(160, 40, 140), LK_RGB(110, 30, 150),
    };
    if (stage < 0) stage = 0;
    if (stage > 8) stage = 8;
    return cols[stage];
}
