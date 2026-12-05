// Lekker Braai Master - shared declarations
#ifndef BRAAI_GAME_H
#define BRAAI_GAME_H
#include "lekker.h"

// ---------------------------------------------------------------- assets (assets.c)
extern LkImage imTopDay, imTopNight, imTopDark, imBotDay, imBotNight, imBotDark;
extern LkImage imCoals, imFood, imIcons, imTray, imGuests, imDog, imDogPeek, imPot, imLogs;
extern LkImage imFlames, imSparkle, imHearts, imStarBig, imStarSmall, imArrow, imLock, imHud, imLogo;
void assets_init(void);

// sound ids
enum {
    SND_SIZZLE, SND_FLIP, SND_PLACE, SND_KACHING, SND_COIN, SND_HAPPY, SND_EISH, SND_REFUSE, SND_WHOOSH,
    SND_BARK, SND_YELP, SND_CHOMP, SND_CLUNK, SND_POWERON, SND_STIR, SND_LOG, SND_TICK, SND_STAR,
    SND_FANFARE, SND_WHISTLE, SND_TIMEUP, SND_RAIN, SND_TSS, SND_BURN, SND_ARRIVE, SND_LOSE, SND_COUNT
};
int snd(int id);                       // play sfx, returns channel
int snd_vol(int id, int vol, int pan);
void music_title(void);
void music_game(void);
void sizzle_set(int vol);              // looping sizzle channel (0 = silent)
void sizzle_stop(void);

// ---------------------------------------------------------------- layout (bottom screen)
#define GX 56
#define GY 13
#define GW 140
#define GH 174
#define SLOT_W 46
#define SLOT_H 43
#define SLOT_X0 57
#define SLOT_Y0 14
#define NCOL 3
#define NROW 4
#define NSLOT (NCOL * NROW)
#define TRAY_X 1
#define TRAY_W 46
#define TRAY_Y0 4
#define TRAY_H 34
#define POT_X 204
#define POT_Y 2
#define BOARD_X 206
#define BOARD_Y 60
#define BOARD_W 48
#define BOARD_H 83
#define LOGS_X 206
#define LOGS_Y 147
#define BOWL_X 5
#define BOWL_Y 175

// ---------------------------------------------------------------- food
enum { F_WORS, F_CHOP, F_SOSATIE, F_MIELIE, F_BROOD, F_PAP, NFOOD };
#define NGRILLFOOD 5
extern const char *FOOD_NAME[NFOOD];
extern const int FOOD_PRICE[NFOOD];
enum { Q_RAW, Q_PERFECT, Q_OVER, Q_BURNT };
#define DONE_HALF 250
#define DONE_PERFECT 550
#define DONE_OVER 820
#define DONE_BURNT 1000

// ---------------------------------------------------------------- days
typedef struct {
    const char *name, *sub, *tip;
    int target, timeSec;
    u8 foods;          // bitmask of F_*
    u8 maxOrder, maxGuests;
    u8 spawnMin, spawnMax;  // seconds
    u8 patience;            // seconds (for a 1-item order)
    bool night, dog, rain, shed;
} DayCfg;
#define NDAYS 5
#define MODE_PARTY NDAYS
extern DayCfg DAYS[NDAYS];   // not const: names are translated at start-up

// ---------------------------------------------------------------- save layout
#define SV_SCORE 0     // 0..4
#define SV_MODE 5      // 5..9
#define SV_STARS 10    // 10..14
#define SV_UNLOCK 15
#define SV_TUTOR 16
#define SV_MAGIC 17
void save_load(void);
int hs_insert(int score, int mode);   // returns rank 0..4 or -1
int hs_score(int i);
int hs_mode(int i);
int stars_get(int day);
void stars_set(int day, int s);
int unlocked_get(void);
void unlocked_set(int d);
bool tutorial_done(void);
void tutorial_set_done(void);

// ---------------------------------------------------------------- results
typedef struct {
    int mode;            // day index or MODE_PARTY
    int money, served, perfect, angry, tips, burnt;
    int stars;
    bool failed;         // hearts lost
    int timeSurvived;    // party (seconds)
} RunResult;

// game.c
RunResult game_run(int mode);   // plays a day / party; returns results. result.mode = -1 if quit
#define RES_RESTART -2
#define RES_QUIT -1

// gfx.c helpers
void blit_rect(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy);  // opaque fast copy
void blit_cell(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy, int flags);
void blit_cell_tint(u16 *fb, const LkImage *img, int sx, int sy, int w, int h, int dx, int dy, int flags, u16 col, int amt);
void panel(u16 *fb, int x, int y, int w, int h, int alpha);
void text_ol_l(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 col, u16 ol);   // left aligned outline
void draw_food_icon(u16 *fb, int type, int x, int y);   // 22x22 icon top-left
void draw_food(u16 *fb, int type, int stage, int cx, int cy);
void draw_star_big(u16 *fb, bool full, int x, int y);
void draw_star_small(u16 *fb, bool full, int x, int y);
void draw_heart(u16 *fb, bool full, int x, int y);
void ticket(u16 *fb, int x, int y, int w, int h);
void fade_to_black(int frames);
extern volatile u32 vblanks;
void timing_init(void);
void copy_full(u16 *fb, const LkImage *img);                       // DMA full-screen copy (start of frame only)
void copy_bot_with_coals(u16 *fb, const LkImage *bg, int coalFrame); // bottom bg + animated coal bed
void fade_from_black(int frames);

// main.c (menus)
int pause_run(void);     // 0 resume, 1 restart, 2 quit
#endif
