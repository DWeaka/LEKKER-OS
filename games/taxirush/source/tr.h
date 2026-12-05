// Lekker Taxi Rush - shared declarations
#ifndef TR_H
#define TR_H
#include "lekker.h"

// ---------------------------------------------------------------- layout
#define SKY_H 28
#define LANE_X(l) (76 + (l) * 52)
#define TAXI_CY 154          // taxi centre (screen y) on the top screen
#define TAXI_TOP (TAXI_CY - 27)
#define TAXI_BOT (TAXI_CY + 27)
#define FX 8                 // fixed point shift
#define MAGIC 0xFC1F         // shadow marker pixel in our art

// ---------------------------------------------------------------- images
typedef struct { LkImage im; int fw, fh; } Sheet;
extern LkImage imRoad, imInter, imSky[3], imFar[3], imNear[3];
extern Sheet shTaxi, shPeople, shBubble, shGoat, shCow, shRobot, shPuff, shBoards, shSeats, shHooter, shDrop, shDice, shIcons, shTaxiSide;
extern LkImage imCar[9], imXCar[4], imHole[2], imWorks, imTree[3], imStall, imMielie, imKiosk, imBin;
extern LkImage imSpark, imCoin, imWarn, imArrowL, imDash, imMeter, imTitleBg, imTitleNear, imTitleRoad, imLogo, imMenuBg;
void assets_init(void);
void sheet_draw(u16 *fb, const Sheet *s, int col, int row, int x, int y, int flags);

// ---------------------------------------------------------------- sound
enum { S_HOOT, S_SHARP, S_GOAT, S_MOO, S_CASH, S_BRAKE, S_REV, S_CRASH, S_BEEP, S_FINE, S_DOOR, S_WRONG, S_FULL,
       S_STAGE, S_OVER, S_CHEER, S_ROUTE, S_BUMP, S_SWISH, S_TICK, S_COUNT };
void snd(int id);
void snd_vol(int id, int vol, int pan);
void music_title(void);
void music_game(void);
void engine_start(void);
void engine_set(int speedFx);   // speed in px/frame << FX
void engine_stop(void);

// ---------------------------------------------------------------- gfx helpers
extern int gxClipY0, gxClipY1;   // vertical clip for gx_* sprite blits (top world)
extern int gxShakeX, gxShakeY;   // world camera shake offsets
void gx_blit(u16 *fb, const LkImage *im, int sx, int sy, int sw, int sh, int dx, int dy, int flags);
static inline void gx_spr(u16 *fb, const LkImage *im, int x, int y) { gx_blit(fb, im, 0, 0, im->w, im->h, x, y, 0); }
void gx_copy_full(u16 *fb, const LkImage *im);   // DMA full-screen image copy
void tr_present(bool bottom);   // like lk_present, bottom upload optional
void gx_vscroll(u16 *fb, const LkImage *tile, int off, int y0, int y1);
void gx_opaque_rows(u16 *fb, const LkImage *im, int y);
void gx_hwrap(u16 *fb, const LkImage *im, int scroll, int y0);
void gx_dim(u16 *fb, int x, int y, int w, int h);           // ~50% darker, fast
void gx_dim_all(u16 *fb);
void gx_panel(u16 *fb, int x, int y, int w, int h, u16 border); // dimmed rounded panel with border
void gx_text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 col, u16 ol);
void gx_rands(char *buf, int v);                              // "R1 234"
void tc_draw(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 col, u16 ol, int wrap); // cached text; x = centre (wrap=0) or left (wrap=width)

// ---------------------------------------------------------------- game
typedef struct {
    int score, fare, bonusRep, bonusShift, fines, passengers, drops, fulls, maxCombo, crashes, rep, wrecked, secs;
} GameResult;
// returns 0 = finished (result filled), 1 = quit to title
int game_run(GameResult *res, bool tutorial);

// ---------------------------------------------------------------- persistence
#define NSCORES 5
extern int hiScore[NSCORES];
extern char hiName[NSCORES][4];
void scores_load(void);
void scores_save(void);
int scores_rank(int score);   // 0..4 or -1

#endif
