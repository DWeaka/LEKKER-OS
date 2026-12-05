// Lekker Kart - shared declarations (3D version: tracks, karts and props are drawn by the DS 3D hardware)
#ifndef KART_H
#define KART_H
#include "lekker.h"
#include "texids.h"
#include <stdbool.h>

// ---------------------------------------------------------------- track data (art/tracks.py)
#define NTRACKS 8
enum { TH_PTA, TH_JHB, TH_DBN, TH_SOW, TH_CPT, TH_KNP, TH_KAR, TH_DRK };
enum { HZ_NONE, HZ_TAXI, HZ_ELEPHANT, HZ_SHEEP, HZ_COW };
enum { SC_JACARANDA, SC_PALM, SC_ACACIA, SC_BUILDING, SC_BUILDING2, SC_LAMP, SC_WINDMILL, SC_ROCK, SC_SPAZA, SC_HOUSE,
       SC_BILLBOARD, SC_CONE, SC_ALOE, SC_PROTEA, SC_PINE, SC_HUT, SC_TYRE, SC_FLAG, SC_BUSH, SC_BAOBAB, SC_COUNT };
typedef struct {
    int theme, n;
    const s16 (*c)[2];          // centre line, quarter-texel units, 4 texels apart
    int hw, kerb, wall;         // half road width, kerb width, wall flag/width (texels)
    int nItems; const s16 (*items)[2];
    int nPots; const s16 (*pots)[2];
    int nBoosts; const s16 (*boosts)[2];   // {sample index, lateral % of hw}
    int nHaz; const s16 *haz; int hazard;  // crossing hazards at sample indices
    int nScen; const u16 (*scen)[3];       // {type, x, y}
    int sea, night;
    const s8 *line;                        // racing line: lateral % of hw per sample
} TrackDef;
extern const TrackDef TRACKS[NTRACKS];
const char *track_name(int t);

// ---------------------------------------------------------------- runtime track model (track.c)
// positions are 16.16 texels; angles 0..4095 (0 = up/-y on the map, clockwise)
#define MAXS 1500
typedef struct {
    const TrackDef *def;
    int n;
    s32 x[MAXS], y[MAXS];       // centre line (16.16)
    s16 tx[MAXS], ty[MAXS];     // unit tangent (4096)
    s16 ang[MAXS];              // heading of the tangent
    int hw, edge, wallLat, limitLat;   // texels: road half width, road+kerb, wall position (0 none), soft limit
} Track;
extern Track TK;
void track_load(int t);
int track_nearest(int x, int y, int hint, int range);   // sample index nearest to (x, y)
int track_lat(int i, int x, int y);                     // signed lateral offset (16.16), + = right of travel
void track_point(int i, int lat16, s32 *x, s32 *y);      // point at sample i, lateral offset (16.16)
int scen_collide(s32 *x, s32 *y, int r16);              // push out of solid scenery; returns 1 if hit

// ---------------------------------------------------------------- 3D renderer (g3d.c)
typedef struct { s32 x, y, z; int yaw, pitch; int fov; } Cam;   // x,z 16.16 texels, y 16.16 texels (height)
void g3d_begin_race(int track);      // switch the top screen to 3D, upload textures, unpack the track
void g3d_end_race(void);             // back to the 2D menu mode
void g3d_frame_begin(const Cam *c, int dark);   // sky, world chunks (dark: 0 normal, 1 load-shedding blackout)
void g3d_kart(int ch, int lod, s32 x, s32 y, s32 z, int yaw, int roll, int pitch, int polyId, int tint);
void g3d_shadow(s32 x, s32 z, int size, int polyId);
void g3d_itembox(s32 x, s32 y, s32 z, int spin, int polyId);
void g3d_model(int which, s32 x, s32 y, s32 z, int yaw, int polyId);   // props: see M_* below
void g3d_billboard(int tex, s32 x, s32 y, s32 z, int w16, int h16, int alpha, int polyId);
void g3d_decal(int tex, s32 x, s32 z, int yaw, int w16, int l16);
void g3d_frame_end(void);
extern const u8 *const TEX3D[TEX3D_COUNT];
enum { M_ELEPHANT, M_SHEEP, M_COW, M_MIELIE, M_HADEDA0, M_HADEDA1, M_HADEDA2, M_COUNT };
bool g3d_project(s32 x, s32 y, s32 z, int *sx, int *sy);
extern u16 *hudBuf;                  // top-screen overlay (drawn over the 3D), 256x192, 0 = transparent
void present3d(void);                // flush 3D, wait for vblank, upload HUD + bottom screen

// ---------------------------------------------------------------- racers & items
#define NRACERS 8
#define NLAPS 3
enum { IT_NONE, IT_BILTONG, IT_BILTONG3, IT_MIELIE, IT_MIELIE3, IT_HADEDA, IT_POTHOLE, IT_VUVUZELA, IT_PROTEA,
       IT_BABOON, IT_LOADSHED, IT_CHEETAH, IT_COUNT };
extern const char *ITEM_NAME[IT_COUNT];
typedef struct { const char *name, *shortName, *vehicle; int spd, acc, wgt, hnd, off; } CharDef;
extern const CharDef CHARS[NRACERS];

typedef struct {
    s32 x, y, vx, vy;            // 16.16 texels, velocity per frame
    s32 h, vh;                   // hop height (16.16 texels) and vertical speed
    int ang, spd;                // heading, forward speed (16.16 texels/frame)
    int ch;
    bool cpu;
    int steer;                   // smoothed steering -256..256
    int drift, driftT, driftLvl; // direction, charge, level 0..3
    int boostT, boostPow;
    int spinT, spinA, invT;      // spin-out, visual spin, invulnerable after a hit
    int shieldT, cheetahT, slowT, darkT, bumpT, potCool;
    int item, itemN, rouletteT, rouletteShow;
    int lap, wp, halfway, place;
    bool finished;
    int finishT, lapStart, bestLap;
    int fallT, safeWp, wrongT, offroad, wallT;
    int roll, pitch;             // visual body roll / pitch
    int aiLane, aiLaneT, aiUseT, aiStuck;
} Racer;
extern Racer R[NRACERS];
extern int nRacers;
extern int raceT;
extern int curTrack, speedClass;

typedef struct {
    int mode;        // 0 GP, 1 time trial, 2 free race
    int track, cls, player;
    int order[NRACERS];
    int times[NRACERS];
    int bestLap;
    bool quit, restart;
} RaceResult;
void race_run(RaceResult *res);

// ---------------------------------------------------------------- 2D sprite sheets (menus: portraits, heads, trophies...)
typedef struct { u8 x, y, w, h; u32 off; } SprFrame;
typedef struct { int n, cw, ch, ncol, ay; const u16 *pal; const SprFrame *fr; const u8 *px; } Sheet;
void sheet_load(Sheet *s, const void *bin);
void spr_draw(u16 *fb, const Sheet *s, int frame, int sx, int sy, int scale, int flags);
extern Sheet shPortrait, shHeads, shTrophy, shMaps;
extern LkImage imIcons, imLogo;

// text that always fits its box (picks a smaller font, then clips; never overlaps neighbours)
// align: 0 left, 1 centre, 2 right. style: 0 plain, 1 shadow, 2 outline
void txt(u16 *fb, const LkFont *f, int x, int y, int w, int align, const char *s, u16 col, u16 ol, int style);

// ---------------------------------------------------------------- sound
void assets_init(void);
enum { S_ITEMBOX, S_ROULETTE, S_GOTITEM, S_BOOST, S_DRIFT, S_SPARK, S_TURBO, S_BUMP, S_CRASH, S_SPIN, S_THROW, S_HADEDA,
       S_VUVU, S_SHIELD, S_POWERDOWN, S_BABOON, S_CHEETAH, S_SPLASH, S_POTHOLE, S_BEEP, S_GO, S_LAP, S_FINAL,
       S_FINISH, S_ELEPHANT, S_SHEEP, S_MOO, S_HOOT, S_SNDCOUNT };
void snd(int id);
void snd_at(int id, int vol, int pan);
void engine_on(void);
void engine_off(void);
void engine_pitch(int pct, int boosting);
enum { MUS_TITLE, MUS_RACE1, MUS_RACE2, MUS_WIN, MUS_COUNT };
void music(int id);
void music_stop(void);
extern volatile u32 vblanks;
void vbl_init(void);
extern bool botDirty;

// ---------------------------------------------------------------- persistence
typedef struct { int trophy[2][3]; int bestTime[NTRACKS]; int bestLapT[NTRACKS]; int lastChar; } Save;
extern Save save;
void save_read(void);
void save_write(void);

// ---------------------------------------------------------------- math
int iatan2(int y, int x);        // angle of vector (x, y): 0 = up (-y), clockwise, 0..4095
static inline int isin(int a) { return lk_isin(a & 4095); }
static inline int icos(int a) { return lk_icos(a & 4095); }
int isqrt(u32 v);
static inline int wrapd(int d) { return ((d + 2048) & 4095) - 2048; }

#endif
