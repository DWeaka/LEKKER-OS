// Lekker Braai Master - assets, sound, save data, drawing helpers
#include "game.h"
#include <string.h>

#include "top_day_bin.h"
#include "top_night_bin.h"
#include "top_dark_bin.h"
#include "bot_day_bin.h"
#include "bot_night_bin.h"
#include "bot_dark_bin.h"
#include "coals_bin.h"
#include "food_bin.h"
#include "icons_bin.h"
#include "tray_bin.h"
#include "guests_bin.h"
#include "dog_bin.h"
#include "dogpeek_bin.h"
#include "pot_bin.h"
#include "logs_bin.h"
#include "flames_bin.h"
#include "sparkle_bin.h"
#include "hearts_bin.h"
#include "starbig_bin.h"
#include "starsmall_bin.h"
#include "arrow_bin.h"
#include "lock_bin.h"
#include "hud_bin.h"
#include "logo_bin.h"

#include "mus_game_bin.h"
#include "mus_title_bin.h"
#include "sfx_sizzle_bin.h"
#include "sfx_flip_bin.h"
#include "sfx_place_bin.h"
#include "sfx_kaching_bin.h"
#include "sfx_coin_bin.h"
#include "sfx_happy_bin.h"
#include "sfx_eish_bin.h"
#include "sfx_refuse_bin.h"
#include "sfx_whoosh_bin.h"
#include "sfx_bark_bin.h"
#include "sfx_yelp_bin.h"
#include "sfx_chomp_bin.h"
#include "sfx_clunk_bin.h"
#include "sfx_poweron_bin.h"
#include "sfx_stir_bin.h"
#include "sfx_logthud_bin.h"
#include "sfx_tick_bin.h"
#include "sfx_star_bin.h"
#include "sfx_fanfare_bin.h"
#include "sfx_whistle_bin.h"
#include "sfx_timeup_bin.h"
#include "sfx_rain_bin.h"
#include "sfx_tss_bin.h"
#include "sfx_burn_bin.h"
#include "sfx_arrive_bin.h"
#include "sfx_lose_bin.h"

LkImage imTopDay, imTopNight, imTopDark, imBotDay, imBotNight, imBotDark;
LkImage imCoals, imFood, imIcons, imTray, imGuests, imDog, imDogPeek, imPot, imLogs;
LkImage imFlames, imSparkle, imHearts, imStarBig, imStarSmall, imArrow, imLock, imHud, imLogo;

void assets_init(void) {
    imTopDay = lk_img(top_day_bin);
    imTopNight = lk_img(top_night_bin);
    imTopDark = lk_img(top_dark_bin);
    imBotDay = lk_img(bot_day_bin);
    imBotNight = lk_img(bot_night_bin);
    imBotDark = lk_img(bot_dark_bin);
    imCoals = lk_img(coals_bin);
    imFood = lk_img(food_bin);
    imIcons = lk_img(icons_bin);
    imTray = lk_img(tray_bin);
    imGuests = lk_img(guests_bin);
    imDog = lk_img(dog_bin);
    imDogPeek = lk_img(dogpeek_bin);
    imPot = lk_img(pot_bin);
    imLogs = lk_img(logs_bin);
    imFlames = lk_img(flames_bin);
    imSparkle = lk_img(sparkle_bin);
    imHearts = lk_img(hearts_bin);
    imStarBig = lk_img(starbig_bin);
    imStarSmall = lk_img(starsmall_bin);
    imArrow = lk_img(arrow_bin);
    imLock = lk_img(lock_bin);
    imHud = lk_img(hud_bin);
    imLogo = lk_img(logo_bin);
}

// ---------------------------------------------------------------- sound
typedef struct { const u8 *d; u32 n; } Snd;
#define S_(x) { x##_bin, x##_bin_size }
static const Snd SOUNDS[SND_COUNT] = {
    S_(sfx_sizzle), S_(sfx_flip), S_(sfx_place), S_(sfx_kaching), S_(sfx_coin), S_(sfx_happy), S_(sfx_eish),
    S_(sfx_refuse), S_(sfx_whoosh), S_(sfx_bark), S_(sfx_yelp), S_(sfx_chomp), S_(sfx_clunk), S_(sfx_poweron),
    S_(sfx_stir), S_(sfx_logthud), S_(sfx_tick), S_(sfx_star), S_(sfx_fanfare), S_(sfx_whistle), S_(sfx_timeup),
    S_(sfx_rain), S_(sfx_tss), S_(sfx_burn), S_(sfx_arrive), S_(sfx_lose),
};

int snd_vol(int id, int vol, int pan) {
    if (id < 0 || id >= SND_COUNT) return -1;
    return lk_sfx_ex(SOUNDS[id].d, SOUNDS[id].n, 16384, (u8)lk_clamp(vol, 0, 127), (u8)lk_clamp(pan, 0, 127));
}
int snd(int id) { return snd_vol(id, 120, 64); }

void music_title(void) { lk_music(mus_title_bin, mus_title_bin_size, 16384, 92); }
void music_game(void) { lk_music(mus_game_bin, mus_game_bin_size, 16384, 78); }

static int sizzleCh = -1;
void sizzle_set(int vol) {
    vol = lk_clamp(vol, 0, 127);
    if (sizzleCh < 0) {
        if (vol <= 0) return;
        sizzleCh = soundPlaySample(sfx_sizzle_bin, SoundFormat_8Bit, sfx_sizzle_bin_size & ~3u, 16384, (u8)vol, 64, true, 0);
        return;
    }
    soundSetVolume(sizzleCh, (u8)vol);
}
void sizzle_stop(void) {
    if (sizzleCh >= 0) soundKill(sizzleCh);
    sizzleCh = -1;
}

// ---------------------------------------------------------------- save data
void save_load(void) {
    lk_save_open("braaimaster");
    if (lk_save_get(SV_MAGIC, 0) != 0xB4A1) {
        for (int i = 0; i < 32; i++) lk_save_set(i, 0);
        lk_save_set(SV_MAGIC, 0xB4A1);
    }
}
int hs_score(int i) { return lk_save_get(SV_SCORE + i, 0); }
int hs_mode(int i) { return lk_save_get(SV_MODE + i, 0); }
int hs_insert(int score, int mode) {
    if (score <= 0) return -1;
    int rank = -1;
    for (int i = 0; i < 5; i++)
        if (score > hs_score(i)) { rank = i; break; }
    if (rank < 0) return -1;
    for (int i = 4; i > rank; i--) {
        lk_save_set(SV_SCORE + i, hs_score(i - 1));
        lk_save_set(SV_MODE + i, hs_mode(i - 1));
    }
    lk_save_set(SV_SCORE + rank, score);
    lk_save_set(SV_MODE + rank, mode + 1);
    lk_save_commit();
    return rank;
}
int stars_get(int day) { return lk_save_get(SV_STARS + day, 0); }
void stars_set(int day, int s) {
    if (s > stars_get(day)) { lk_save_set(SV_STARS + day, s); lk_save_commit(); }
}
int unlocked_get(void) { return lk_save_get(SV_UNLOCK, 0); }
void unlocked_set(int d) {
    if (d > unlocked_get()) { lk_save_set(SV_UNLOCK, d); lk_save_commit(); }
}
bool tutorial_done(void) { return lk_save_get(SV_TUTOR, 0) != 0; }
void tutorial_set_done(void) { lk_save_set(SV_TUTOR, 1); lk_save_commit(); }

// ---------------------------------------------------------------- drawing helpers
void blit_rect(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy) {
    for (int y = 0; y < h; y++) {
        int yy = dy + y;
        if (yy < 0 || yy >= LK_H) continue;
        memcpy(fb + yy * LK_W + dx, img->px + (sy + y) * img->w + sx, w * 2);
    }
}

void blit_cell(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy, int flags) {
    lk_blit_ex(fb, img, sx, sy, w, h, dx, dy, flags);
}

// Fast darkening blit (load shedding): amt > 0 darkens with cheap shifts instead of per-pixel blending.
// amt <= 12 -> 50% brightness, otherwise ~37%. (col is ignored; kept for call compatibility.)
void blit_cell_tint(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy, int flags, u16 col, int amt) {
    (void)col;
    if (amt <= 0) { lk_blit_ex(fb, img, sx, sy, w, h, dx, dy, flags); return; }
    bool strong = amt > 12;
    for (int y = 0; y < h; y++) {
        int yy = dy + y;
        if (yy < 0 || yy >= LK_H) continue;
        const u16 *src = img->px + (sy + y) * img->w + sx;
        u16 *dst = fb + yy * LK_W;
        for (int x = 0; x < w; x++) {
            int xx = dx + x;
            if (xx < 0 || xx >= LK_W) continue;
            u16 p = src[(flags & LK_FLIPX) ? (w - 1 - x) : x];
            if (p & 0x8000) {
                u16 h1 = (p >> 1) & 0x3DEF;
                dst[xx] = (strong ? (u16)(((p >> 2) & 0x1CE7) + ((p >> 3) & 0x0C63)) : h1) | 0x8000;
            }
        }
    }
}

void panel(u16 *fb, int x, int y, int w, int h, int alpha) {
    lk_round_rect(fb, x, y, w, h, 6, LK_RGB(10, 20, 14), alpha);
    lk_round_rect(fb, x, y, w, 1, 0, LK_GOLD, 24);
}

void text_ol_l(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 col, u16 ol) {
    lk_text_ol(fb, f, x + lk_text_w(f, s) / 2, y, s, col, ol);
}

void draw_food_icon(u16 *fb, int type, int x, int y) {
    lk_blit_ex(fb, &imIcons, type * 22, 0, 22, 22, x, y, 0);
}

void draw_food(u16 *fb, int type, int stage, int cx, int cy) {
    lk_blit_ex(fb, &imFood, stage * 46, type * 42, 46, 42, cx - 23, cy - 21, 0);
}

void draw_star_big(u16 *fb, bool full, int x, int y) { lk_blit_ex(fb, &imStarBig, full ? 0 : 30, 0, 30, 30, x, y, 0); }
void draw_star_small(u16 *fb, bool full, int x, int y) { lk_blit_ex(fb, &imStarSmall, full ? 0 : 11, 0, 11, 11, x, y, 0); }
void draw_heart(u16 *fb, bool full, int x, int y) { lk_blit_ex(fb, &imHearts, full ? 0 : 11, 0, 11, 10, x, y, 0); }

void ticket(u16 *fb, int x, int y, int w, int h) {
    lk_round_rect(fb, x - 1, y - 1, w + 2, h + 2, 5, LK_RGB(90, 70, 50), 32);
    lk_round_rect(fb, x, y, w, h, 4, LK_RGB(255, 251, 238), 32);
    lk_fill(fb, x + 3, y + 2, w - 6, 1, LK_RGB(230, 70, 60));
}

// ---------------------------------------------------------------- timing + fast DMA copies
volatile u32 vblanks = 0;
static void vbl_count(void) { vblanks++; }
void timing_init(void) {
    irqSet(IRQ_VBLANK, vbl_count);
    irqEnable(IRQ_VBLANK);
}

// The framebuffers were cleaned+invalidated from the data cache by lk_present(), so DMA into them is safe
// as long as nothing has drawn into them yet this frame.
void copy_full(u16 *fb, const LkImage *img) {
    DC_InvalidateRange(fb, LK_W * LK_H * 2);
    dmaCopyWords(0, img->px, fb, LK_W * LK_H * 2);
}

void copy_bot_with_coals(u16 *fb, const LkImage *bg, int coalFrame) {
    DC_InvalidateRange(fb, LK_W * LK_H * 2);
    dmaCopyWords(0, bg->px, fb, LK_W * GY * 2);
    const u16 *coal = imCoals.px + coalFrame * GH * GW;
    for (int y = GY; y < GY + GH; y++) {
        const u16 *s = bg->px + y * LK_W;
        u16 *d = fb + y * LK_W;
        dmaCopyWords(0, s, d, GX * 2);
        dmaCopyWords(0, coal, d + GX, GW * 2);
        dmaCopyWords(0, s + GX + GW, d + GX + GW, (LK_W - GX - GW) * 2);
        coal += GW;
    }
    dmaCopyWords(0, bg->px + (GY + GH) * LK_W, fb + (GY + GH) * LK_W, LK_W * (LK_H - GY - GH) * 2);
}

void fade_to_black(int frames) { lk_fade_out(frames); }
void fade_from_black(int frames) { lk_fade_in(frames); }
