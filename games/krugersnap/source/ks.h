// Lekker Kruger Snap - shared declarations
#ifndef KS_H
#define KS_H
#include "lekker.h"
#include "gen_assets.h"
#include <stdio.h>
#include <string.h>

static inline int lk_min(int a, int b) { return a < b ? a : b; }
static inline int lk_max(int a, int b) { return a > b ? a : b; }

// ---------------------------------------------------------------- species
enum {
    SP_LION, SP_LEOPARD, SP_ELEPHANT, SP_BUFFALO, SP_RHINO, SP_GIRAFFE, SP_ZEBRA, SP_HIPPO,
    SP_CHEETAH, SP_WILDDOG, SP_KUDU, SP_IMPALA, SP_WARTHOG, SP_HORNBILL, SP_FISHEAGLE, NSPECIES
};

typedef struct {
    const char *name;
    const char *shortName;
    int value;           // base points
    u8 weight[3];        // spawn weight per drive (morning, afternoon, night)
    u8 bigFive;
    u8 rare;             // triggers ranger radio call
    u8 groupMin, groupMax;
    int speed;           // walk speed (1/256 px per frame)
    int runSpeed;
    const char *bonusName; // special-pose bonus label (NULL = no bonus)
    int bonusMult;       // x100
    const char *fact;
} Species;
extern Species SPECIES[NSPECIES];   // not const: names / facts are translated at start-up

enum { DRIVE_MORNING, DRIVE_AFTERNOON, DRIVE_NIGHT };
extern const char *DRIVE_NAMES[3];

// ---------------------------------------------------------------- graphics helpers (gfx.c)
void gfx_init(void);
extern volatile u32 ks_vbl;
#define KS_DEBUG_FPS 0
extern bool bottomDirty;
LkImage spr(int species, int frame, int far);
const s16 *spr_meta(int species, int frame, int far);  // ax, ay, ex, ey
void blit_flip(u16 *fb, const LkImage *im, int x, int y, int flip);
void blit_sil(u16 *fb, const LkImage *im, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh, u16 col);
void layer_wrap(u16 *fb, const LkImage *im, int scroll, int y);
void layer_wrap_rle(u16 *fb, const LkImage *im, int scroll, int y);
void ks_copy(u16 *fb, const LkImage *im);
void cam_restore(int x, int y, int w, int h);
void blit_rle(u16 *fb, const LkImage *im, int x0, int y0, int flip);
void tc_draw(u16 *fb, int slot, const LkFont *f, int x, int y, const char *s, u16 col, u16 sh, int mode);
void vf_blit(u16 *dst, const u16 *src, int rx, int ry, int zoom);
void ground_rows(u16 *fb, const LkImage *g, int camPx);
void night_pass(u16 *fb, const LkImage *sky, int cx, int cy, int r);
void dim_screen(u16 *fb);
void dim_rect(u16 *fb, int x, int y, int w, int h);
void shadow_ellipse(u16 *fb, int cx, int cy, int rx, int ry);
void draw_stars(u16 *fb, int x, int y, int n, int of);
void panel(u16 *fb, int x, int y, int w, int h, int alpha);
void bracket(u16 *fb, int x, int y, int w, int h, int len, u16 col);
void text_box_wrap(u16 *fb, const LkFont *f, int x, int y, int w, const char *s, u16 col, int lineh);
int gfx_ground_factor(int y);  // ground scroll factor (x256) at screen row y

extern LkImage IMG_SKY[3], IMG_HILLS[2], IMG_TREES, IMG_GROUND, IMG_BUSHES, IMG_GRASS, IMG_WATER, IMG_DEADTREE;
extern LkImage IMG_CAMERA, IMG_MENUBG, IMG_JOURNAL, IMG_LOGO, IMG_STAR_ON, IMG_STAR_OFF, IMG_TICK;
extern LkImage IMG_DRIVEIC[3], IMG_BADGE, IMG_RANGER, IMG_ARROW;

// ---------------------------------------------------------------- audio (gfx.c)
void snd_init(void);
void sfx(const void *d, u32 n);
void sfx_v(const void *d, u32 n, int vol, int pan);
void music_title(void);
void music_drive(int vol);
void engine_start(void);
void engine_set(int speedLevel);
void engine_stop(void);
void crickets_start(void);
void crickets_stop(void);
enum { S_SHUTTER, S_WIND, S_ROAR, S_TRUMPET, S_BIRD, S_GOAWAY, S_EAGLE, S_HIPPO, S_CHIME, S_NEWSP, S_STAR,
       S_HYENA, S_RESULTS, S_ZOOM, S_FOCUS, S_EMPTY, S_OWL, S_COUNT };
void play(int id);
void play_v(int id, int vol, int pan);

// ---------------------------------------------------------------- save (data.c)
#define SAVE_MAGIC 0x4B534E31
typedef struct {
    int top[5];
    int topMeta[5];      // initials (15 bits) | drive << 16
    int best[NSPECIES];  // best photo score per species
    u8 stars[NSPECIES];  // best stars per species
    int flags;           // bit0 tutorial done, bit1 big five badge
    int drives, photos;
    int seenMask;
} SaveData;
extern SaveData save;
#define FLAG_TUTORIAL 1
#define FLAG_BIG5 2
void save_load(void);
void save_write(void);
int save_insert_score(int score, int drive, const char *ini); // returns rank 0..4 or -1
int save_rank_for(int score);
void unpack_ini(int meta, char *out);
int album_count(void);
bool big5_done(void);

// ---------------------------------------------------------------- photos (drive.c)
#define PHOTO_W 96
#define PHOTO_H 80
typedef struct {
    u16 px[PHOTO_W * PHOTO_H];
    int w, h;
    int species;     // -1 = nothing
    int points, stars;
    char line1[64];  // headline e.g. "Lion - Yawning!"
    char comment[112];
} Photo;

typedef struct {
    int drive;
    int score;
    int photosTaken;
    int speciesMask;      // species photographed this drive (>=1 star)
    int newSpeciesMask;   // first time ever
    int varietyBonus, big5Bonus;
    Photo best[3];
    int nBest;
    bool outOfFilm;
} DriveResult;
extern DriveResult result;

// ---------------------------------------------------------------- world / drive (drive.c)
void world_reset(int drive, bool demo);
void world_update(void);
int world_tick(void);   // runs world_update for each elapsed vblank (fixed 60 Hz), returns steps
void world_render_top(void);   // scene only (no HUD)
int drive_run(int drive);      // returns 0 = finished (results), 1 = restart, 2 = quit to title

// ---------------------------------------------------------------- menus (menus.c)


#endif
