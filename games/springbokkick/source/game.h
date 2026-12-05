// Lekker Springbok Kick - shared declarations
#ifndef GAME_H
#define GAME_H
#include "lekker.h"
#include "fmath.h"

// fixed 60 Hz game clock (timing.c)
extern volatile u32 gVblank;
void timing_init(void);
int game_steps(void);   // vblanks elapsed since the last call (1..4)

// ---- camera / world (metres). Posts on the try line Y=0, field towards +Y, X across.
#define HOR 70            // horizon screen row
#define CAMH 3.0f         // camera height
#define FOC 360.0f        // focal length in pixels
#define CAMBACK 10.5f     // camera distance behind the ball
#define POST_HALF 2.8f    // half the gap between the uprights
#define BAR_H 3.0f        // crossbar height
#define POST_TOP 11.0f    // upright height
#define BALL_R 0.17f      // physical ball radius used for collisions
#define GRAV 9.8f
#define DT (1.0f / 60.0f)

typedef struct {
    float kx, ky;          // kick spot (ball on tee)
    float cx, cy;          // camera position on the ground plane
    float fx, fy, rx, ry;  // forward / right unit vectors
    int pano;              // panorama column shown at screen x = 0
} View;

typedef struct {
    float x, y, h, vx, vy, vh;
    float spin;            // lateral curve accel (m/s^2, + = to the right of the kick)
    float windX, windY;    // wind accel applied each step
    float dirX, dirY;      // horizontal launch direction (for curve)
    bool active, onTee, crossed;
    float frame, frameRate;
    int trailN;
    short tx[10], ty[10];
    int bounces;
    float crossX, crossH;  // where it crossed the posts plane
} Ball;

enum { EV_NONE, EV_GOAL, EV_GOAL_POST, EV_GOAL_BAR, EV_WIDE_L, EV_WIDE_R, EV_POST_OUT, EV_BAR_OUT, EV_UNDER, EV_SHORT };

typedef struct {
    int pose;              // kicker frame 0..6 (idle run1 run2 kick follow cheer sad)
    int kx, ky;            // kicker screen position (feet centre)
    bool show;
    bool judgesUp;
    int excite;            // >0 crowd celebrating
    char big[32];          // big screen text
    int bigFlash;
    int postClip;          // posts redrawn over a ball behind them are clipped above this row (HUD)
    int shift;             // camera tilt: scene drawn this many rows lower (follows the ball)
    int maxShift;
    int nHud;
    short hud[6][4];       // baked HUD panels that stay fixed while the camera tilts
    int nEx;
    short ex[4][4];        // rects where crowd flags / flashes are not drawn (baked HUD)
} Scene;

enum { P_IDLE, P_RUN1, P_RUN2, P_KICK, P_FOLLOW, P_CHEER, P_SAD };

// ---- art (stadium.c)
extern LkImage imPano, imBalls, imTeeBall, imTeeBg, imRadar, imMenuBg, imEmblem, imLogo, imTrophy, imKicker,
    imJudge, imCFlags, imPennant, imStylus;
extern u16 gTopBg[LK_W * LK_H];    // ground + posts + baked HUD (per kick)
extern u16 gGround[LK_W * LK_H];   // clean perspective render
extern u16 gBotCache[LK_W * LK_H]; // cached bottom-screen composition
void art_init(void);
void view_setup(View *v, float kx, float ky);
void view_render(const View *v, u16 *dst);
bool view_project(const View *v, float x, float y, float h, float *sx, float *sy, float *z);
void scene_reset(Scene *s);
void scene_bake(const View *v, Scene *s, void (*hud)(u16 *fb)); // gGround -> gTopBg + judges, posts, HUD
void scene_exclude(Scene *s, int x, int y, int w, int h);
void scene_hud_rect(Scene *s, int x, int y, int w, int h);
void scene_draw(const View *v, Scene *s, Ball *b, u16 *fb);   // copies gTopBg + all live elements
void fireworks_spawn(int x, int y);
void fireworks_draw(u16 *fb);
void fireworks_clear(void);
void confetti_reset(int n);
void confetti_draw(u16 *fb, bool gold);

// ---- physics (stadium.c)
void ball_place(Ball *b, const View *v);
void ball_launch(Ball *b, const View *v, float power, float aimDeg, float spin, float windX, float windY);
int ball_step(Ball *b);              // returns EV_* when the kick is decided this step
float power_needed(const View *v, float windX, float windY);

// ---- HUD helpers (hud.c)
void fast_copy(u16 *dst, const u16 *src);          // full screen DMA copy (src must be flushed)
void fast_img(u16 *dst, const LkImage *img);       // full screen image via DMA
void fast_panel(u16 *fb, int x, int y, int w, int h, u16 col);  // 50% blend towards col, rounded corners
void fast_dim(u16 *fb, int x, int y, int w, int h);  // 50% darker
void fast_dark(u16 *fb);                           // whole screen 75% darker
void hud_box(u16 *fb, int x, int y, int w, int h, int alpha);
void hud_caption(u16 *fb, const char *s, int age);
void hud_wind(u16 *fb, const View *v, float windX, float windY, float kmh);
void hud_wind_static(u16 *fb, const View *v, float windX, float windY, float kmh);
void hud_wind_anim(u16 *fb, const View *v, float windX, float windY, float kmh);
void fast_button(u16 *fb, int x, int y, int w, int h, const char *label, bool selected);
void fast_menu_draw(u16 *fb, LkMenu *m);
void hud_text_deg(u16 *fb, int x, int y, const char *s, u16 col);
void draw_stars(u16 *fb, int cx, int y, int n, int of);
void draw_pill(u16 *fb, int x, int y, int w, int h, u16 col, int alpha);
void draw_radar(u16 *fb, const View *v, Ball *b, float aimDeg, bool showAim);
void radar_pos(float X, float Y, int *px, int *py);
void draw_arrow(u16 *fb, int cx, int cy, float dx, float dy, int len, u16 col);
void thick_line(u16 *fb, int x0, int y0, int x1, int y1, u16 col);

// ---- sound (sound.c)
void snd_anthem(void);
void snd_tension(void);
void snd_music_stop(void);
void snd_music_vol(int v);
void snd_kick(void);
void snd_roar(void);
void snd_groan(void);
void snd_ooh(void);
void snd_vuvu(void);
void snd_whistle(void);
void snd_fulltime(void);
void snd_doink(void);
void snd_firework(void);
void snd_swoosh(void);
void snd_tick(void);
void snd_score(void);

// ---- save (main.c)
#define SV_SCORE 0      // 0..4 challenge top scores
#define SV_GOALS 5      // 5..9 goals for those scores
#define SV_FINALS_WON 10
#define SV_FINALS_PLAYED 11
#define SV_TUTORIAL 12
#define SV_BEST_STREAK 13
#define SV_LONGEST 14
int save_insert_score(int score, int goals);  // returns rank 0..4 or -1

// ---- game modes (play.c)
enum { MODE_FINAL, MODE_CHALLENGE, MODE_PRACTICE };
enum { OUT_TITLE, OUT_RETRY };
int play_session(int mode);
void transition_out(void);

// ---- misc
extern const char *gHowtoHint;

#endif
