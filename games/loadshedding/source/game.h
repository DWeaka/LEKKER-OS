// Lekker Load Shedding Dash - shared declarations
#ifndef LS_GAME_H
#define LS_GAME_H
#include "lekker.h"

// ---- layout (matches art/common.py) ----
#define SKY_H 120
#define HILLS_Y 54
#define HOUSES_Y 56
#define STREET_Y 108
#define STREET_TRANS_ROWS 52   // street rows above this have transparency (fence), below are opaque
#define GROUND_Y 172
#define RUNNER_X 50
#define RUNNER_W 44
#define RUNNER_H 48

// ---- images (gfx.c) ----
typedef struct {
    LkImage sky, sky_d, hills, hills_d, houses, houses_d, street, street_d, pole, pole_d, shop, shop_d, robot, robot_d, taxi;
    LkImage runner, runner_sad, dog, dog_d, bin, bin_d, braai, pothole, pothole_d, hole, hole_d, trolley, trolley_d;
    LkImage boom, boom_d, cables, cables_d, hadeda, hadeda_d;
    LkImage coin, battery, bank, lamp, powerups, pu_mini;
    LkImage sparkle, dust, smoke, spark;
    LkImage phone_app, phone_dark, phone_home, buttons, logo, shedule_icon;
} Art;
extern Art art;
void art_load(void);

// clip rectangle used by all g_* drawing
typedef struct { int x0, y0, x1, y1; } Clip;
extern Clip gclip;
void g_clip_full(void);
void g_layer(u16 *fb, const LkImage *img, int scroll, int y0, int transRows);
void g_spr(u16 *fb, const LkImage *img, int frame, int fw, int dx, int dy, int flip);
void g_button(u16 *fb, int kind, int pressed, int x, int y);   // kind 0 = JUMP, 1 = SLIDE (label drawn in the chosen language)
void g_shadow(u16 *fb, int cx, int cy, int rx, int ry);
void g_glow(u16 *fb, int cx, int cy, int r, u16 col);  // additive-ish warm glow
void g_light_compose(u16 *dst, const u16 *lit, int cx, int cy, int rx, int ry);
void g_dim_copy(u16 *dst, const u16 *src, int shift);  // dst = src darkened (1 = half, 2 = quarter)
void g_flash(u16 *fb, int amt);                         // towards white, amt 0..32 (rows subset)
extern u16 *litbuf;   // offscreen 256x192 buffer
typedef struct { const LkImage *img; int transRows; int *off; u16 *runs; } RLayer;
extern RLayer rl_hills, rl_hills_d, rl_houses, rl_houses_d, rl_street, rl_street_d;
void g_rlayer(u16 *fb, const RLayer *L, int scroll, int y0);
void g_sky(u16 *fb, const LkImage *sky, int rows);
void copy16(u16 *d, const u16 *s, int n);
void g_top_init(void);
u16 *g_top_shown(void);
void present_hold(void);
extern bool botDirty;   // set when lk_bot changed and must be uploaded by present()

// ---- audio (audio.c) ----
enum { SFX_JUMP, SFX_DJUMP, SFX_SLIDE, SFX_COIN, SFX_BATTERY, SFX_CHARGE, SFX_BARK, SFX_HIT, SFX_POWERDOWN, SFX_EISH,
       SFX_AYOBA, SFX_POWERUP, SFX_NOTIFY, SFX_STAGE, SFX_HADEDA, SFX_GAMEOVER, SFX_FANFARE, SFX_FLICKER, SFX_ZAP, SFX_COUNT };
void sfx(int id);
void sfx_vol(int id, int vol, int pan);
void gen_loop(bool on);
enum { MUS_MAIN, MUS_DARK };
void mus_start(int track);        // from the top, looping
void mus_switch(int track);       // keep the song position (blackout <-> power back)
void mus_update(void);            // call every frame
void mus_stop(void);
void mus_volume(int v);
void present(void);               // own present (bottom uploaded only when botDirty) + mus_update
void fade_out(int frames);
void fade_in(int frames);

extern volatile u32 vblanks;
void vbl_init(void);

// ---- save (main.c) ----
typedef struct {
    int best_dist, tutorial_done, runs, best_stage;
    int score[5], initials[5], stage[5], dist[5];
    int last_initials;
} SaveData;
extern SaveData save;
void save_write(void);

// ---- game (game.c) ----
typedef struct {
    int score, dist, coins, stage, charges, hits, powerups, blackouts, maxStage;
    bool quit;   // quit to title from pause
    bool restart;
    bool crashed;   // run ended by hitting an obstacle (one hit = game over)
} RunResult;
RunResult game_run(bool tutorial);

// shared scene rendering (also used by title / how-to)
void scene_draw(u16 *fb, int cam, bool dark, int taxiT);
void scene_draw_lit_dark(u16 *fb, int cam, int lcx, int lcy, int rx, int ry, int taxiT);

// ---- phone (phone.c) ----
void phone_clock(char *buf, int frames);
void phone_status(u16 *fb, bool dark, int battery10000, int frames);
void phone_notify_draw(u16 *fb, bool dark, const char *title, const char *msg, int t, int dur);
void draw_battery_icon(u16 *fb, int x, int y, int w, int h, int pct, bool dark);
u16 stage_color(int stage);

// text helpers
void text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 col, u16 ol);
void bubble(u16 *fb, int x, int y, const char *s, u16 bg, u16 fg);

#endif
