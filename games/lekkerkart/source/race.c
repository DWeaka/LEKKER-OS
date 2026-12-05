// Lekker Kart - one race: kart physics, drifting, CPU drivers, items, hazards, laps, camera
#include "kart.h"
#include <stdio.h>
#include <string.h>

Racer R[NRACERS];
int nRacers;
int raceT;
int curTrack, speedClass;
static const TrackDef *TD;
static int raceMode;
static int me;
int autoPilot, dbgSteps, dbgT[4];
static inline u32 tnow(void) { return TIMER_DATA(2) | (TIMER_DATA(3) << 16); }
extern int dbgShow;

const CharDef CHARS[NRACERS] = {
    {"Jan", "Jan", "Bakkie", 4, 2, 5, 2, 4},
    {"Steven", "Steven", "Motorbike", 3, 5, 1, 4, 2},
    {"Sipho", "Sipho", "Taxi", 5, 2, 5, 1, 2},
    {"Thandi", "Thandi", "Hatchback", 3, 4, 2, 5, 2},
    {"Vusi", "Vusi", "Spinner", 4, 3, 3, 3, 1},
    {"Oom Koos", "Koos", "Tractor", 2, 3, 5, 3, 5},
    {"Lerato", "Lerato", "Scooter", 2, 5, 1, 5, 3},
    {"Ouma Sannie", "Ouma", "Tuk-tuk", 3, 4, 2, 4, 3},
};
const char *ITEM_NAME[IT_COUNT] = {"", "Biltong Boost", "Triple Biltong", "Mielie", "Triple Mielie", "Hadeda",
                                   "Pothole", "Vuvuzela", "Protea Shield", "Baboon", "Load Shedding", "Cheetah Sprint"};

#define KART_R 6
#define BASE_TOP 131072          // 2.0 texels per frame
static const int CLASS_MUL[3] = {84, 100, 113};
static const int AI_SKILL[3] = {870, 935, 985};
typedef struct { int top, acc, turn, offMul, wgt; } Phys;
static Phys PH[NRACERS];

static inline int fwdx(int a) { return isin(a); }
static inline int fwdy(int a) { return -icos(a); }
static int dist16(int dx, int dy) {   // 16.16 in -> texels
    dx >>= 8;
    dy >>= 8;
    return isqrt((u32)((s64)dx * dx + (s64)dy * dy)) >> 8;
}
static int progress(const Racer *r) { return r->lap * TK.n + r->wp; }

// ---------------------------------------------------------------- messages / shake / events
char hudMsg[64];
int hudMsgT;
u16 hudMsgCol;
int shakeT, lsBannerT, nightCutT;
static void message(const char *s, int frames, u16 col) {
    strncpy(hudMsg, s, sizeof hudMsg - 1);
    hudMsg[sizeof hudMsg - 1] = 0;
    hudMsgT = frames;
    hudMsgCol = col;
}
static void player_event(int r, const char *s, u16 col) {
    if (r == me) message(LK_TR(s), 75, col);
}

// ---------------------------------------------------------------- thrown things
enum { OB_NONE, OB_MIELIE, OB_HADEDA, OB_POTHOLE };
typedef struct { int type; s32 x, y, vx, vy; int t, owner, target, bounces, wp; } Obj;
#define NOBJ 24
static Obj OB[NOBJ];
static Obj *obj_new(int type) {
    for (int i = 0; i < NOBJ; i++)
        if (!OB[i].type) {
            memset(&OB[i], 0, sizeof OB[i]);
            OB[i].type = type;
            return &OB[i];
        }
    return NULL;
}
#define NBOX 16
static int boxT[NBOX];

// ---------------------------------------------------------------- effects (sparks, dust, stars, rings)
typedef struct { int tex; s32 x, y, z; int t, life, size, vy; } Fx;
#define NFX 40
static Fx FX[NFX];
static void fx_add(int tex, s32 x, s32 y, s32 z, int life, int size, int vy) {
    for (int i = 0; i < NFX; i++)
        if (!FX[i].life) {
            FX[i] = (Fx){tex, x, y, z, 0, life, size, vy};
            return;
        }
}

// ---------------------------------------------------------------- hits
static void hit(int i, int spin, int snd_id) {
    Racer *r = &R[i];
    if (r->shieldT || r->cheetahT || r->fallT || r->invT || r->spinT) return;
    r->spinT = spin;
    r->invT = spin + 70;
    r->drift = 0;
    r->driftT = 0;
    r->boostT = 0;
    r->spd = r->spd / 3;
    r->vh = 40000;
    if (i == me) shakeT = 10;
    fx_add(TX_FX_STAR, r->x, 10 << 16, r->y, 40, 5, 0);
    if (snd_id >= 0) snd_at(snd_id, i == me ? 127 : 70, 64);
}

// ---------------------------------------------------------------- items
static const u8 ITEM_ODDS[5][IT_COUNT] = {
    // none biltong b3 mielie m3 hadeda pothole vuvu protea baboon loadshed cheetah
    {0, 12, 0, 36, 6, 0, 34, 12, 0, 0, 0, 0},
    {0, 18, 6, 26, 12, 8, 16, 8, 0, 6, 0, 0},
    {0, 16, 16, 16, 12, 12, 8, 4, 6, 8, 2, 0},
    {0, 10, 26, 6, 6, 12, 0, 0, 16, 10, 4, 10},
    {0, 4, 28, 0, 0, 8, 0, 0, 20, 10, 8, 22},
};
static int roll_item(int place) {
    if (raceMode == 1) return IT_BILTONG;
    int row = place <= 1 ? 0 : place <= 3 ? 1 : place <= 5 ? 2 : place <= 7 ? 3 : 4;
    int v = lk_rand_range(0, 99), acc = 0;
    for (int k = 1; k < IT_COUNT; k++) {
        acc += ITEM_ODDS[row][k];
        if (v < acc) return k;
    }
    return IT_BILTONG;
}
static void give_item(int i, int it) {
    R[i].item = it;
    R[i].itemN = (it == IT_BILTONG3 || it == IT_MIELIE3) ? 3 : 1;
    R[i].aiUseT = lk_rand_range(40, 180);
}
static int racer_at_place(int p) {
    for (int k = 0; k < nRacers; k++) if (R[k].place == p) return k;
    return -1;
}

static void use_item(int i, int alt) {
    Racer *r = &R[i];
    if (!r->item || r->rouletteT) return;
    int it = r->item;
    int fx = fwdx(r->ang), fy = fwdy(r->ang);
    switch (it) {
    case IT_BILTONG: case IT_BILTONG3:
        r->boostT = 75;
        r->boostPow = 2;
        snd_at(S_BOOST, i == me ? 120 : 50, 64);
        break;
    case IT_MIELIE: case IT_MIELIE3: {
        Obj *o = obj_new(OB_MIELIE);
        if (!o) break;
        int dir = alt ? -1 : 1;
        o->x = r->x + fx * 12 * 16 * dir;
        o->y = r->y + fy * 12 * 16 * dir;
        int sp = alt ? 2 * 65536 : (r->spd > 0 ? r->spd : 0) + 2 * 65536;
        o->vx = (int)(((s64)fx * sp) >> 12) * dir;
        o->vy = (int)(((s64)fy * sp) >> 12) * dir;
        o->owner = i;
        o->wp = r->wp;
        snd_at(S_THROW, i == me ? 110 : 50, 64);
        break;
    }
    case IT_HADEDA: {
        Obj *o = obj_new(OB_HADEDA);
        if (!o) break;
        o->x = r->x;
        o->y = r->y;
        o->owner = i;
        o->target = racer_at_place(r->place - 1);
        o->vx = fx * 48;
        o->vy = fy * 48;
        snd_at(S_HADEDA, 110, 64);
        break;
    }
    case IT_POTHOLE: {
        Obj *o = obj_new(OB_POTHOLE);
        if (!o) break;
        int d = alt ? 48 : -16;
        o->x = r->x + fx * d * 16;
        o->y = r->y + fy * d * 16;
        o->owner = i;
        snd_at(S_POTHOLE, i == me ? 100 : 50, 64);
        break;
    }
    case IT_VUVUZELA:
        for (int k = 0; k < nRacers; k++)
            if (k != i && dist16(R[k].x - r->x, R[k].y - r->y) < 42) hit(k, 45, -1);
        for (int k = 0; k < NOBJ; k++)
            if (OB[k].type && dist16(OB[k].x - r->x, OB[k].y - r->y) < 42) OB[k].type = OB_NONE;
        fx_add(TX_FX_RING, r->x, 2 << 16, r->y, 30, 30, 0);
        snd(S_VUVU);
        break;
    case IT_PROTEA:
        r->shieldT = 420;
        snd_at(S_SHIELD, i == me ? 120 : 60, 64);
        break;
    case IT_BABOON: {
        int a = racer_at_place(r->place - 1);
        int got = IT_MIELIE;
        if (a >= 0 && R[a].item && !R[a].rouletteT) {
            got = R[a].item;
            R[a].item = IT_NONE;
            R[a].itemN = 0;
            if (a == me) message(LK_TR("A baboon stole your item!"), 90, LK_RED);
        }
        snd(S_BABOON);
        r->item = IT_NONE;
        give_item(i, got);
        if (i == me) {
            char b[64];
            snprintf(b, sizeof b, LK_TR("Baboon got: %s"), LK_TR(ITEM_NAME[got]));
            message(b, 90, LK_GOLD);
        }
        return;
    }
    case IT_LOADSHED:
        for (int k = 0; k < nRacers; k++) {
            if (k == i || R[k].place > r->place || R[k].shieldT || R[k].cheetahT) continue;
            R[k].slowT = 150;
            R[k].darkT = 210;
        }
        lsBannerT = 120;
        snd(S_POWERDOWN);
        break;
    case IT_CHEETAH:
        r->cheetahT = 240;
        r->drift = 0;
        snd_at(S_CHEETAH, i == me ? 127 : 60, 64);
        break;
    }
    if (--r->itemN <= 0) { r->item = IT_NONE; r->itemN = 0; }
}

// ---------------------------------------------------------------- setup
static void set_phys(int i) {
    const CharDef *c = &CHARS[R[i].ch];
    Phys *p = &PH[i];
    p->top = BASE_TOP * CLASS_MUL[speedClass] / 100 * (90 + 3 * c->spd) / 100;
    p->acc = p->top * (10 + 3 * c->acc) / 1000;
    p->turn = 23 + 3 * c->hnd;
    p->offMul = R[i].ch == 5 ? 88 : 46 + 7 * c->off;
    p->wgt = c->wgt;
}

static void place_on_grid(void) {
    for (int k = 0; k < nRacers; k++) {
        int back = 8 + k * 5;
        int wi = TK.n - back;
        int side = (k & 1) ? 1 : -1;
        s32 x, y;
        track_point(wi, (side * TK.hw * 40 / 100) << 16, &x, &y);
        R[k].x = x;
        R[k].y = y;
        R[k].ang = TK.ang[wi];
        R[k].wp = wi;
        R[k].lap = -1;
        R[k].halfway = 1;
        R[k].safeWp = wi;
    }
}

// ---------------------------------------------------------------- laps & places
static void update_progress(int i, int old) {
    Racer *r = &R[i];
    int best = r->wp;
    int n = TK.n;
    if (old > n - 40 && best < 40) {
        if (r->halfway) {
            r->lap++;
            r->halfway = 0;
            if (r->lap >= 1) {
                int lt = raceT - r->lapStart;
                if (!r->bestLap || lt < r->bestLap) r->bestLap = lt;
            }
            r->lapStart = raceT;
            if (r->lap >= NLAPS && !r->finished) {
                r->finished = true;
                r->finishT = raceT;
                if (i == me) snd(S_FINISH);
            } else if (i == me && r->lap == NLAPS - 1) {
                message(LK_TR("FINAL LAP!"), 100, LK_GOLD);
                snd(S_FINAL);
            } else if (i == me && r->lap >= 1) snd(S_LAP);
        } else r->lap++;
    } else if (old < 40 && best > n - 40) r->lap--;
    if (best > n / 2 - 30 && best < n / 2 + 30) r->halfway = 1;
    if (!r->spinT && r->spd > 30000 && LK_ABS(wrapd(r->ang - TK.ang[best])) > 1600) r->wrongT++;
    else r->wrongT = 0;
}

static void update_places(void) {
    int idx[NRACERS];
    for (int k = 0; k < nRacers; k++) idx[k] = k;
    for (int a = 0; a < nRacers; a++)
        for (int b = a + 1; b < nRacers; b++) {
            Racer *A = &R[idx[a]], *B = &R[idx[b]];
            bool sw;
            if (A->finished != B->finished) sw = B->finished;
            else if (A->finished) sw = B->finishT < A->finishT;
            else sw = progress(B) > progress(A);
            if (sw) { int t = idx[a]; idx[a] = idx[b]; idx[b] = t; }
        }
    for (int k = 0; k < nRacers; k++) R[idx[k]].place = k + 1;
}

// ---------------------------------------------------------------- controls
typedef struct { bool gas, brake, driftHeld, driftDown, itemDown, back, up; int steer; } Ctl;

static void ai_think(int i, Ctl *c) {
    Racer *r = &R[i];
    const Phys *p = &PH[i];
    memset(c, 0, sizeof *c);
    if (--r->aiLaneT <= 0) {
        r->aiLane = lk_rand_range(-TK.hw / 5, TK.hw / 5);
        r->aiLaneT = lk_rand_range(120, 300);
    }
    int look = 9 + (r->spd > 0 ? r->spd >> 14 : 0);
    int ti = (r->wp + look) % TK.n;
    int lat = TD->line[ti] * TK.hw / 100 + r->aiLane;
    s32 tx, ty;
    track_point(ti, lat << 16, &tx, &ty);
    for (int k = 0; k < TD->nPots; k++)
        if (dist16((TD->pots[k][0] << 16) - tx, (TD->pots[k][1] << 16) - ty) < 14) { lat += lat > 0 ? -20 : 20; break; }
    for (int k = 0; k < NOBJ; k++)
        if (OB[k].type == OB_POTHOLE && dist16(OB[k].x - tx, OB[k].y - ty) < 14) { lat += lat > 0 ? -20 : 20; break; }
    lat = lk_clamp(lat, -TK.hw + 8, TK.hw - 8);
    track_point(ti, lat << 16, &tx, &ty);
    int want = iatan2((ty - r->y) >> 8, (tx - r->x) >> 8);
    int diff = wrapd(want - r->ang);
    c->steer = lk_clamp(diff * 256 / 90, -256, 256);
    c->gas = true;
    int bend = LK_ABS(wrapd(TK.ang[(r->wp + 28) % TK.n] - TK.ang[(r->wp + 4) % TK.n]));
    if (bend > 900 && r->spd > p->top * 70 / 100) { c->gas = false; c->brake = bend > 1300; }
    else if (bend > 600 && r->spd > p->top * 85 / 100) c->gas = false;
    if (LK_ABS(diff) > 700 && r->spd > p->top / 2) c->gas = false;
    if (r->drift) c->driftHeld = bend > 250 && r->driftT < 300;
    else if (bend > 520 && r->spd > p->top * 6 / 10 && LK_ABS(c->steer) > 100 && (lk_rand() & 31) == 0)
        c->driftDown = c->driftHeld = true;
    if (raceT > 90 && r->spd < p->top / 8 && !r->spinT && !r->fallT) {
        if (++r->aiStuck > 100) { r->aiStuck = 0; r->fallT = 40; }
    } else r->aiStuck = 0;
    if (r->item && !r->rouletteT) {
        if (r->aiUseT > 0) r->aiUseT--;
        bool use = false;
        int a = racer_at_place(r->place - 1);
        switch (r->item) {
        case IT_MIELIE: case IT_MIELIE3:
            if (a >= 0) {
                int dx = R[a].x - r->x, dy = R[a].y - r->y;
                if (dist16(dx, dy) < 120 && LK_ABS(wrapd(iatan2(dy >> 8, dx >> 8) - r->ang)) < 120) use = true;
            }
            if (r->aiUseT == 0 && (lk_rand() & 511) == 0) use = true;
            break;
        case IT_POTHOLE: case IT_VUVUZELA:
            for (int k = 0; k < nRacers; k++)
                if (k != i && dist16(R[k].x - r->x, R[k].y - r->y) < (r->item == IT_VUVUZELA ? 32 : 55)) use = true;
            if (r->aiUseT == 0 && (lk_rand() & 1023) == 0) use = true;
            break;
        case IT_BABOON:
            if (a >= 0 && R[a].item) use = true;
            if (r->aiUseT == 0 && (lk_rand() & 1023) == 0) use = true;
            break;
        case IT_HADEDA: case IT_LOADSHED:
            use = r->aiUseT == 0 && (lk_rand() & 63) == 0;
            break;
        default:
            use = r->aiUseT == 0 && bend < 300;
        }
        if (speedClass == 0) use = use && r->aiUseT == 0;
        c->itemDown = use;
    }
}

static void player_ctl(Ctl *c) {
    memset(c, 0, sizeof *c);
    c->gas = (lk_held & KEY_A) != 0;
    c->brake = (lk_held & KEY_B) != 0;
    c->steer = (lk_held & KEY_LEFT) ? -256 : (lk_held & KEY_RIGHT) ? 256 : 0;
    c->driftHeld = (lk_held & KEY_R) != 0;
    c->driftDown = (lk_down & KEY_R) != 0;
    c->itemDown = (lk_down & (KEY_L | KEY_X)) != 0;
    c->back = (lk_held & KEY_DOWN) != 0;
    c->up = (lk_held & KEY_UP) != 0;
}

// ---------------------------------------------------------------- physics
static void respawn(Racer *r) {
    int w = r->safeWp;
    track_point(w, 0, &r->x, &r->y);
    r->ang = TK.ang[w];
    r->wp = w;
    r->vx = r->vy = r->spd = 0;
    r->spinT = 0;
    r->drift = 0;
    r->invT = 90;
}

static void move_racer(int i, const Ctl *c) {
    Racer *r = &R[i];
    const Phys *p = &PH[i];
    if (r->fallT) {
        if (--r->fallT == 20) respawn(r);
        return;
    }
    int top = p->top;
    int cap = top;
    if (r->offroad && !r->boostT && !r->cheetahT) cap = top * p->offMul / 100;
    if (r->slowT) cap = cap * 6 / 10;
    if (r->shieldT) cap = cap * 110 / 100;
    if (r->boostT) cap = cap * (r->boostPow == 1 ? 128 : 136) / 100;
    if (r->cpu && !r->cheetahT) {
        int skill = AI_SKILL[speedClass];
        if (raceMode != 1) {
            int d = progress(&R[me]) - progress(r);
            if (d > 100) skill += 60;
            else if (d > 40) skill += 25;
            else if (d < -140) skill -= 70;
            else if (d < -50) skill -= 30;
        }
        cap = cap * skill / 1000;
    }
    int target = (r->spinT || r->cheetahT) ? 0 : c->steer;
    r->steer += lk_clamp(target - r->steer, -40, 40);
    int sp = r->spd < 0 ? -r->spd : r->spd;
    int sf = lk_clamp(sp * 256 * 2 / top, 60, 256);
    sf = sf * (256 - (sp * 40 / top)) / 256;
    bool grounded = r->h == 0;
    if (r->spinT) {
        r->spinT--;
        r->spinA += r->spinT > 20 ? 300 : 150;
        r->spd = r->spd * 60 / 64;
        if (!r->spinT) r->spinA = 0;
    } else if (r->cheetahT) {
        s32 tx, ty;
        int ti = (r->wp + 16) % TK.n;
        track_point(ti, (TD->line[ti] * TK.hw / 100) << 16, &tx, &ty);
        int want = iatan2((ty - r->y) >> 8, (tx - r->x) >> 8);
        r->ang = (r->ang + lk_clamp(wrapd(want - r->ang), -80, 80)) & 4095;
        r->spd = top * 150 / 100;
    } else {
        if (c->driftDown && grounded && !r->drift) {
            r->vh = 70000;
            r->driftLvl = -1;
        }
        if (r->driftLvl == -1 && grounded && r->vh == 0) {
            r->driftLvl = 0;
            if (c->driftHeld && LK_ABS(r->steer) > 60 && r->spd > top * 40 / 100) {
                r->drift = r->steer > 0 ? 1 : -1;
                r->driftT = 0;
            }
        }
        if (r->drift) {
            if (!c->driftHeld || r->spd < top * 30 / 100) {
                int lvl = r->driftT >= 260 ? 3 : r->driftT >= 160 ? 2 : r->driftT >= 70 ? 1 : 0;
                if (lvl) {
                    r->boostT = lvl == 3 ? 85 : lvl == 2 ? 60 : 32;
                    r->boostPow = 1;
                    snd_at(S_TURBO, i == me ? 120 : 45, 64);
                }
                r->drift = 0;
                r->driftT = 0;
            } else {
                int into = r->steer != 0 && ((r->steer > 0) == (r->drift > 0));
                int amt = r->drift * p->turn * 58 / 100 + r->steer * p->turn * 40 / 100 / 256;
                r->ang = (r->ang + amt * sf / 256) & 4095;
                r->driftT += into ? 2 : 1;
            }
        } else if (r->steer) {
            int dir = r->spd >= -2000 ? 1 : -1;
            r->ang = (r->ang + dir * r->steer * p->turn * sf / 256 / 256) & 4095;
        }
        if (raceT < 0) r->spd = 0;
        else if (r->boostT && r->spd < cap) r->spd = lk_clamp(r->spd + p->acc * 3, r->spd, cap);
        else if (c->gas && !c->brake) {
            if (r->spd < cap) {
                r->spd += p->acc * (300 - r->spd * 150 / (cap + 1)) / 256;
                if (r->spd > cap) r->spd = cap;
            } else r->spd -= (r->spd - cap) / 14 + 80;
        } else if (c->brake) {
            if (r->spd > 0) r->spd -= p->acc * 3;
            else if (r->spd > -top * 35 / 100) r->spd -= p->acc / 2;
        } else {
            r->spd -= r->spd / 70 + (r->spd > 0 ? 40 : r->spd < 0 ? -40 : 0);
            if (r->spd > cap) r->spd -= (r->spd - cap) / 14;
        }
    }
    int fx = fwdx(r->ang), fy = fwdy(r->ang);
    int dvx = (int)(((s64)fx * r->spd) >> 12), dvy = (int)(((s64)fy * r->spd) >> 12);
    int grip = r->drift ? 9 : r->spinT ? 4 : 26;
    r->vx += (dvx - r->vx) * grip / 64;
    r->vy += (dvy - r->vy) * grip / 64;
    r->x += r->vx;
    r->y += r->vy;
    if (r->vh || r->h) {
        r->h += r->vh;
        r->vh -= 9000;
        if (r->h <= 0) { r->h = 0; r->vh = 0; }
    }
    r->wp = track_nearest(r->x, r->y, r->wp, 8);
    int lat = track_lat(r->wp, r->x, r->y);
    int lim = (TK.limitLat - KART_R) << 16;
    if (LK_ABS(lat) > lim) {
        int sgn = lat > 0 ? 1 : -1;
        int ex = LK_ABS(lat) - lim;
        int nx = -TK.ty[r->wp] * sgn, ny = TK.tx[r->wp] * sgn;
        r->x -= (int)(((s64)nx * ex) >> 12);
        r->y -= (int)(((s64)ny * ex) >> 12);
        int vn = (int)(((s64)r->vx * nx + (s64)r->vy * ny) >> 12);
        if (vn > 0) {
            r->vx -= (int)(((s64)nx * vn * 3 / 2) >> 12);
            r->vy -= (int)(((s64)ny * vn * 3 / 2) >> 12);
            r->spd = r->spd * 63 / 64;
            if (vn > 30000 && !r->bumpT) {
                r->bumpT = 18;
                r->spd = r->spd * 9 / 10;
                snd_at(S_BUMP, i == me ? 110 : 35, 64);
                if (i == me) shakeT = 5;
            }
            r->wallT = 6;
        }
    }
    r->offroad = LK_ABS(lat) > ((TK.edge + 2) << 16);
    if (scen_collide(&r->x, &r->y, KART_R << 16)) {
        r->spd = r->spd * 15 / 16;
        if (!r->bumpT && sp > top / 3) {
            r->bumpT = 20;
            snd_at(S_BUMP, i == me ? 110 : 35, 64);
            if (i == me) shakeT = 5;
        }
    }
    if (TD->sea && (r->x >> 16) > 878 && !r->cheetahT) {
        r->fallT = 60;
        r->drift = 0;
        r->boostT = 0;
        snd_at(S_SPLASH, i == me ? 127 : 60, 64);
        if (i == me) message(LK_TR("Splash! Swim, bru!"), 80, LK_WHITE);
        return;
    }
    for (int b = 0; b < TD->nBoosts; b++) {
        s32 bx, by;
        track_point(TD->boosts[b][0], (TD->boosts[b][1] * TK.hw / 100) << 16, &bx, &by);
        if (dist16(r->x - bx, r->y - by) < 13) {
            if (r->boostT < 30) snd_at(S_BOOST, i == me ? 110 : 35, 64);
            if (r->boostT < 50) { r->boostT = 50; r->boostPow = 2; }
        }
    }
    if (r->potCool) r->potCool--;
    else if (!r->shieldT && !r->cheetahT && grounded)
        for (int k = 0; k < TD->nPots; k++)
            if (dist16(r->x - (TD->pots[k][0] << 16), r->y - (TD->pots[k][1] << 16)) < 8) {
                r->potCool = 45;
                r->spd = r->spd * 62 / 100;
                r->vh = 60000;
                snd_at(S_POTHOLE, i == me ? 127 : 45, 64);
                if (i == me) { shakeT = 12; message(LK_TR("Eina! Pothole!"), 60, LK_RED); }
                break;
            }
    if (!r->offroad && !r->fallT) r->safeWp = r->wp;
    if (r->bumpT) r->bumpT--;
    if (r->boostT) r->boostT--;
    if (r->shieldT) r->shieldT--;
    if (r->cheetahT) r->cheetahT--;
    if (r->slowT) r->slowT--;
    if (r->darkT) r->darkT--;
    if (r->invT) r->invT--;
    if (r->wallT) r->wallT--;
    int rollT = r->drift ? -r->drift * 140 : (sp > top / 3 ? -r->steer * 60 / 256 : 0);
    r->roll += (rollT - r->roll) / 4;
    int pitchT = r->boostT ? -50 : 0;
    r->pitch += (pitchT - r->pitch) / 5;
    if (r->driftLvl >= 0)
        r->driftLvl = r->drift ? (r->driftT >= 260 ? 3 : r->driftT >= 160 ? 2 : r->driftT >= 70 ? 1 : 0) : 0;
}

static void collide_racers(void) {
    for (int a = 0; a < nRacers; a++) {
        Racer *A = &R[a];
        if (A->fallT) continue;
        for (int b = a + 1; b < nRacers; b++) {
            Racer *B = &R[b];
            if (B->fallT) continue;
            int dx = (B->x - A->x) >> 8, dy = (B->y - A->y) >> 8;
            int minD = 2 * KART_R << 8;
            if (LK_ABS(dx) >= minD || LK_ABS(dy) >= minD) continue;
            int d = isqrt((u32)(dx * dx + dy * dy));
            if (d >= minD || d == 0) continue;
            bool aRam = A->shieldT || A->cheetahT, bRam = B->shieldT || B->cheetahT;
            if (aRam && !bRam) { hit(b, 45, S_CRASH); continue; }
            if (bRam && !aRam) { hit(a, 45, S_CRASH); continue; }
            int push = minD - d;
            int wa = PH[a].wgt, wb = PH[b].wgt;
            int nx = (dx << 8) / d, ny = (dy << 8) / d;
            int pa = push * wb / (wa + wb), pb = push * wa / (wa + wb);
            A->x -= nx * pa;
            A->y -= ny * pa;
            B->x += nx * pb;
            B->y += ny * pb;
            int sa = A->spd, sb = B->spd;
            A->spd = (sa * 15 + sb) / 16;
            B->spd = (sb * 15 + sa) / 16;
            if ((a == me || b == me) && !A->bumpT && !B->bumpT) {
                snd_at(S_BUMP, 90, 64);
                A->bumpT = B->bumpT = 14;
            }
        }
    }
}

// ---------------------------------------------------------------- world: thrown things, item boxes, hazards
static void hazard_pos(int k, s32 *x, s32 *y, int *dir) {
    int wi = TD->haz[k];
    int period = 560, t = (raceT + 1000 + k * 280) % period;
    int span = TK.edge + 30;
    int lat;
    if (t < 220) { lat = -span + 2 * span * t / 220; *dir = 1; }
    else if (t < 280) { lat = span; *dir = 0; }
    else if (t < 500) { lat = span - 2 * span * (t - 280) / 220; *dir = -1; }
    else { lat = -span; *dir = 0; }
    s32 xx, yy;
    track_point(wi, lat << 16, &xx, &yy);
    *x = xx;
    *y = yy;
}

static void update_world(void) {
    for (int k = 0; k < NOBJ; k++) {
        Obj *o = &OB[k];
        if (!o->type) continue;
        o->t++;
        if (o->type == OB_MIELIE) {
            o->x += o->vx;
            o->y += o->vy;
            o->wp = track_nearest(o->x, o->y, o->wp, 8);
            int lat = track_lat(o->wp, o->x, o->y);
            int lim = (TK.limitLat - 3) << 16;
            if (LK_ABS(lat) > lim) {
                int sgn = lat > 0 ? 1 : -1;
                int nx = -TK.ty[o->wp] * sgn, ny = TK.tx[o->wp] * sgn;
                int vn = (int)(((s64)o->vx * nx + (s64)o->vy * ny) >> 12);
                if (vn > 0) {
                    o->vx -= (int)(((s64)nx * vn * 2) >> 12);
                    o->vy -= (int)(((s64)ny * vn * 2) >> 12);
                    if (++o->bounces > 3) { o->type = 0; continue; }
                }
            }
            if (scen_collide(&o->x, &o->y, 3 << 16)) { o->type = 0; continue; }
            if (o->t > 400) { o->type = 0; continue; }
        } else if (o->type == OB_HADEDA) {
            if (o->target >= 0 && !R[o->target].finished) {
                int dx = R[o->target].x - o->x, dy = R[o->target].y - o->y;
                int a = iatan2(dy >> 8, dx >> 8);
                int sp = 3 * 65536 + 60000;
                o->vx += ((int)(((s64)isin(a) * sp) >> 12) - o->vx) / 6;
                o->vy += ((int)(((s64)-icos(a) * sp) >> 12) - o->vy) / 6;
            }
            o->x += o->vx;
            o->y += o->vy;
            if (o->t > 600) { o->type = 0; continue; }
        }
        for (int i = 0; i < nRacers; i++) {
            if (R[i].fallT) continue;
            if (i == o->owner && o->t < 30) continue;
            if (o->type == OB_HADEDA && o->target >= 0 && i != o->target) continue;
            if (dist16(R[i].x - o->x, R[i].y - o->y) < 9) {
                if (o->type == OB_POTHOLE) {
                    if (!R[i].shieldT && !R[i].cheetahT && !R[i].invT) {
                        R[i].spd = R[i].spd * 55 / 100;
                        R[i].vh = 60000;
                        snd_at(S_POTHOLE, i == me ? 127 : 50, 64);
                        if (i == me) shakeT = 12;
                        player_event(i, "Eina! Pothole!", LK_RED);
                    }
                } else {
                    hit(i, o->type == OB_HADEDA ? 55 : 48, o->type == OB_HADEDA ? S_HADEDA : S_SPIN);
                    player_event(i, o->type == OB_HADEDA ? "HA-HA-HADEDA!" : "Mielie'd!", LK_GOLD);
                }
                o->type = 0;
                break;
            }
        }
    }
    for (int b = 0; b < TD->nItems && b < NBOX; b++) {
        if (boxT[b]) { boxT[b]--; continue; }
        s32 bx = TD->items[b][0] << 16, by = TD->items[b][1] << 16;
        for (int i = 0; i < nRacers; i++) {
            if (R[i].fallT) continue;
            if (dist16(R[i].x - bx, R[i].y - by) < 10) {
                boxT[b] = 100;
                if (!R[i].item && !R[i].rouletteT) R[i].rouletteT = i == me ? 66 : 1;
                if (i == me) snd(S_ITEMBOX);
                fx_add(TX_FX_SPARK_O, bx, 6 << 16, by, 14, 10, 0);
                break;
            }
        }
    }
    for (int i = 0; i < nRacers; i++)
        if (R[i].rouletteT) {
            if (--R[i].rouletteT == 0) {
                give_item(i, roll_item(R[i].place));
                if (i == me) snd(S_GOTITEM);
            } else if (i == me && (R[i].rouletteT & 3) == 0) {
                R[i].rouletteShow = lk_rand_range(1, IT_COUNT - 1);
                snd_at(S_ROULETTE, 45, 64);
            }
        }
    if (TD->hazard)
        for (int k = 0; k < TD->nHaz; k++) {
            s32 hx, hy;
            int dir;
            hazard_pos(k, &hx, &hy, &dir);
            int rad = TD->hazard == HZ_ELEPHANT ? 13 : TD->hazard == HZ_TAXI ? 12 : 8;
            for (int i = 0; i < nRacers; i++) {
                if (R[i].fallT || R[i].spinT || R[i].invT) continue;
                if (dist16(R[i].x - hx, R[i].y - hy) < rad) {
                    int s = TD->hazard == HZ_ELEPHANT ? S_ELEPHANT : TD->hazard == HZ_SHEEP ? S_SHEEP :
                            TD->hazard == HZ_COW ? S_MOO : S_HOOT;
                    hit(i, 45, s);
                    player_event(i, TD->hazard == HZ_TAXI ? "Taxi! Watch out!" : "Eish! Animals crossing!", LK_GOLD);
                }
            }
        }
    for (int f = 0; f < NFX; f++)
        if (FX[f].life) {
            FX[f].t++;
            FX[f].y += FX[f].vy;
            if (FX[f].t >= FX[f].life) FX[f].life = 0;
        }
}

// ---------------------------------------------------------------- drawing
extern void hud3d_draw(int me);
extern void bottom3d_init(void);
extern void bottom3d_draw(int me);
static int camYaw, camBack;
int dbgPolys;

static void draw_world(void) {
    Racer *P = &R[me];
    int target = P->ang + (P->drift ? P->drift * 170 : 0);
    if (P->spinT || P->fallT) target = camYaw;
    camYaw = (camYaw + wrapd(target - camYaw) / 7) & 4095;
    int backT = P->boostT ? 44 : 36;
    if (camBack != backT) camBack += backT > camBack ? 1 : -1;
    Cam c;
    int D = camBack;
    c.x = P->x - isin(camYaw) * D * 16;
    c.z = P->y + icos(camYaw) * D * 16;
    c.y = (15 << 16) + P->h / 3;
    if (shakeT) { c.x += lk_rand_range(-1, 1) << 15; c.y += lk_rand_range(-1, 1) << 15; }
    c.yaw = camYaw;
    c.pitch = 900;
    c.fov = P->boostT ? 68 : 62;
    int dark = (P->darkT > 0) || nightCutT > 0;
    g3d_frame_begin(&c, dark);
    int cfx = isin(camYaw), cfz = -icos(camYaw);
    for (int b = 0; b < TD->nItems && b < NBOX; b++) {
        if (boxT[b] > 20) continue;
        s32 bx = TD->items[b][0] << 16, by = TD->items[b][1] << 16;
        int fwd = (((bx - c.x) >> 16) * cfx + ((by - c.z) >> 16) * cfz) >> 12;
        if (fwd < -10 || fwd > 700) continue;
        int bob = (isin(raceT * 40 + b * 500) * 2) >> 12;
        g3d_itembox(bx, (4 + bob) << 16, by, raceT * 300 + b * 1000, 20 + b);
    }
    if (TD->hazard)
        for (int k = 0; k < TD->nHaz; k++) {
            s32 hx, hy;
            int dir;
            hazard_pos(k, &hx, &hy, &dir);
            int a = (TK.ang[TD->haz[k]] + (dir >= 0 ? 1024 : 3072)) & 4095;
            int bounce = dir ? (((raceT >> 3) & 1) << 15) : 0;
            if (TD->hazard == HZ_TAXI) g3d_kart(2, 1, hx, bounce, hy, a, 0, 0, 40, 0);
            else g3d_model(TD->hazard == HZ_ELEPHANT ? M_ELEPHANT : TD->hazard == HZ_SHEEP ? M_SHEEP : M_COW, hx,
                           bounce, hy, a, 41);
            g3d_shadow(hx, hy, floattof32(0.2f), 60 + k);
        }
    for (int k = 0; k < NOBJ; k++) {
        Obj *o = &OB[k];
        if (!o->type) continue;
        if (o->type == OB_MIELIE) g3d_model(M_MIELIE, o->x, 0, o->y, o->t * 200, 42);
        else if (o->type == OB_HADEDA) {
            int fr = (o->t >> 2) % 3;
            int a = iatan2(o->vy >> 8, o->vx >> 8);
            g3d_model(M_HADEDA0 + fr, o->x, (12 + ((isin(o->t * 120) * 3) >> 12)) << 16, o->y, a, 43);
        } else g3d_decal(TX_C_POTHOLE, o->x, o->y, o->t, 18 << 16, 16 << 16);
    }
    for (int i = 0; i < nRacers; i++) {
        Racer *r = &R[i];
        if (r->fallT > 20 && r->fallT < 58) continue;
        if (r->invT && ((r->invT >> 2) & 1) && !r->spinT) continue;
        int dx = (r->x - c.x) >> 16, dz = (r->y - c.z) >> 16;
        int fwd = (dx * cfx + dz * cfz) >> 12;
        if (fwd < -8) continue;
        int dist = isqrt(dx * dx + dz * dz);
        int lod = i == me ? 0 : dist < 110 ? 1 : 2;
        int tint = r->shieldT ? (((raceT >> 2) & 1) ? RGB15(14, 10, 0) : RGB15(6, 4, 0)) :
                   r->cheetahT ? RGB15(12, 8, 0) : 0;
        int yaw = r->ang + r->spinA + (r->drift ? r->drift * 230 : 0);
        g3d_kart(r->ch, lod, r->x, r->h, r->y, yaw, r->roll, r->pitch, 8 + i, tint);
        g3d_shadow(r->x, r->y, floattof32(0.16f), 48 + i);
        int bx = r->x - fwdx(r->ang) * 7 * 16, by = r->y - fwdy(r->ang) * 7 * 16;
        int sx = icos(r->ang) * 4 * 16, sy = isin(r->ang) * 4 * 16;
        if (r->drift && r->driftLvl > 0 && (raceT & 1)) {
            int tex = r->driftLvl == 1 ? TX_FX_SPARK_B : r->driftLvl == 2 ? TX_FX_SPARK_O : TX_FX_SPARK_P;
            g3d_billboard(tex, bx - sx, 0, by - sy, 6 << 16, 6 << 16, 31, 30);
            g3d_billboard(tex, bx + sx, 0, by + sy, 6 << 16, 6 << 16, 31, 31);
        }
        if (r->boostT && (raceT & 2)) g3d_billboard(TX_FX_FLAME, bx, 2 << 16, by, 6 << 16, 10 << 16, 24, 32);
        if (r->offroad && r->spd > PH[i].top / 3 && (raceT & 3) == 0 && dist < 200)
            fx_add(TX_FX_DUST, bx, 0, by, 18, 7, 6000);
        if (r->spinT && (raceT & 4)) g3d_billboard(TX_FX_STAR, r->x, 12 << 16, r->y, 6 << 16, 6 << 16, 31, 33);
    }
    for (int f = 0; f < NFX; f++)
        if (FX[f].life) {
            Fx *e = &FX[f];
            int s = e->size + (e->tex == TX_FX_RING ? e->t * 2 : e->t / 4);
            g3d_billboard(e->tex, e->x, e->y, e->z, s << 16, (e->tex == TX_FX_RING ? s / 2 : s) << 16,
                          lk_clamp(31 - e->t * 24 / e->life, 6, 31), 34 + (f & 7));
        }
    g3d_frame_end();
}

// ---------------------------------------------------------------- pause (the race view stays on the top screen)
static int pause_loop(void) {
    extern void pause_bottom(int sel);
    int sel = 0;
    for (;;) {
        lk_input();
        if (lk_down & (KEY_START | KEY_B)) { lk_ui_back(); return 0; }
        if (lk_down & KEY_UP) { sel = (sel + 2) % 3; lk_ui_move(); }
        if (lk_down & KEY_DOWN) { sel = (sel + 1) % 3; lk_ui_move(); }
        if (lk_down & KEY_A) { lk_ui_select(); return sel; }
        for (int k = 0; k < 3; k++)
            if (lk_tap_in(48, 56 + k * 38, 160, 30)) { lk_ui_select(); return k; }
        draw_world();
        hud3d_draw(me);
        pause_bottom(sel);
        present3d();
    }
}

// ---------------------------------------------------------------- main race loop
void race_run(RaceResult *res) {
    curTrack = res->track;
    speedClass = res->cls;
    raceMode = res->mode;
    TD = &TRACKS[curTrack];
    track_load(curTrack);
    memset(R, 0, sizeof R);
    memset(OB, 0, sizeof OB);
    memset(FX, 0, sizeof FX);
    memset(boxT, 0, sizeof boxT);
    nRacers = raceMode == 1 ? 1 : NRACERS;
    int order[NRACERS], n = 0;
    for (int k = 0; k < NRACERS; k++) if (k != res->player) order[n++] = k;
    for (int k = n - 1; k > 0; k--) { int j = lk_rand_range(0, k); int t = order[k]; order[k] = order[j]; order[j] = t; }
    me = nRacers - 1;
    for (int k = 0; k < nRacers; k++) {
        R[k].ch = (k == me) ? res->player : order[k];
        R[k].cpu = k != me;
        set_phys(k);
    }
    place_on_grid();
    update_places();
    if (raceMode == 1) give_item(me, IT_BILTONG3);
    camYaw = R[me].ang;
    camBack = 36;
    raceT = -210;
    hudMsgT = shakeT = lsBannerT = nightCutT = 0;
    autoPilot = dbgShow >= 2;
    TIMER_CR(2) = 0; TIMER_CR(3) = 0; TIMER_DATA(2) = 0; TIMER_DATA(3) = 0;
    TIMER_CR(3) = TIMER_ENABLE | TIMER_CASCADE;
    TIMER_CR(2) = TIMER_ENABLE | TIMER_DIV_1;
    g3d_begin_race(curTrack);
    bottom3d_init();
    extern void hud3d_reset(void);
    hud3d_reset();
    engine_on();
    music(curTrack < 4 ? MUS_RACE1 : MUS_RACE2);
    bool rocketOk = false, stalled = false;
    int endT = 0;
    lk_brightness(-16);
    u32 lastV = vblanks;
    int fadeIn = 16;
    for (;;) {
        u32 now = vblanks;
        int steps = (int)(now - lastV);
        if (steps < 1) steps = 1;
        if (steps > 3) steps = 3;
        lastV = now;
        dbgSteps = (dbgSteps * 7 + steps * 100) / 8;
        u32 t0 = tnow();
        for (int s = 0; s < steps; s++) {
            lk_input();
            if (dbgShow && (lk_down & KEY_SELECT)) autoPilot ^= 1;
            if ((lk_down & KEY_START) && raceT > 0 && !R[me].finished) {
                engine_off();
                int ch = pause_loop();
                if (ch == 1) { res->restart = true; break; }
                if (ch == 2) { res->quit = true; break; }
                engine_on();
                lastV = vblanks;
                break;
            }
            raceT++;
            if (raceT == -180 || raceT == -120 || raceT == -60) snd(S_BEEP);
            if (raceT == 0) snd(S_GO);
            if (raceT < 0) {
                if (lk_held & KEY_A) {
                    if (raceT < -75) stalled = true;
                    else if (raceT > -30 && !stalled) rocketOk = true;
                } else rocketOk = false;
            }
            if (raceT == 1) {
                if (rocketOk) { R[me].boostT = 60; R[me].boostPow = 1; message(LK_TR("Rocket start! Lekker!"), 70, LK_GOLD); }
                else if (stalled) { R[me].spinT = 24; message(LK_TR("Stalled! Eish!"), 60, LK_RED); }
                for (int k = 0; k < nRacers; k++)
                    if (R[k].cpu && lk_rand_range(0, 2) == 0) { R[k].boostT = 40; R[k].boostPow = 1; }
            }
            for (int i = 0; i < nRacers; i++) {
                Ctl c;
                if (R[i].cpu || R[i].finished || autoPilot) ai_think(i, &c);
                else player_ctl(&c);
                if (c.itemDown && raceT > 0) use_item(i, R[i].cpu ? 0 : (R[i].item == IT_POTHOLE ? c.up : c.back));
                int oldWp = R[i].wp;
                move_racer(i, &c);
                update_progress(i, oldWp);
            }
            collide_racers();
            update_world();
            update_places();
            if (TD->night && raceT > 0 && raceT % 1800 == 900) { nightCutT = 420; lsBannerT = 120; snd(S_POWERDOWN); }
            if (nightCutT) nightCutT--;
            if (hudMsgT) hudMsgT--;
            if (shakeT) shakeT--;
            if (lsBannerT) lsBannerT--;
            if (R[me].wrongT == 90) message(LK_TR("WRONG WAY!"), 80, LK_RED);
            if (R[me].finished) endT++;
        }
        if (res->quit || res->restart) break;
        engine_pitch(R[me].spd * 100 / PH[me].top, R[me].boostT);
        u32 t1 = tnow();
        draw_world();
        u32 t2 = tnow();
        hud3d_draw(me);
        if ((lk_frame & 3) == 0) bottom3d_draw(me);
        u32 t3 = tnow();
        dbgT[0] = (dbgT[0] * 7 + (t1 - t0) / 33 / steps) / 8;
        dbgT[1] = (dbgT[1] * 7 + (t2 - t1) / 33) / 8;
        dbgT[2] = (dbgT[2] * 7 + (t3 - t2) / 33) / 8;
        present3d();
        dbgT[3] = (dbgT[3] * 7 + (tnow() - t3) / 33) / 8;
        if (fadeIn > 0) { fadeIn -= 2; lk_brightness(-fadeIn); }
        bool allDone = true;
        for (int i = 0; i < nRacers; i++) if (!R[i].finished) allDone = false;
        if (R[me].finished && (endT > 330 || (allDone && endT > 150))) break;
    }
    engine_off();
    for (int k = 16; k >= 0; k -= 2) {
        lk_brightness(k - 16);
        draw_world();
        hud3d_draw(me);
        present3d();
    }
    g3d_end_race();
    if (res->quit || res->restart) return;
    int idx[NRACERS];
    for (int k = 0; k < nRacers; k++) idx[R[k].place - 1] = k;
    for (int k = 0; k < nRacers; k++) {
        res->order[k] = R[idx[k]].ch;
        res->times[k] = R[idx[k]].finished ? R[idx[k]].finishT : -1;
    }
    res->bestLap = R[me].bestLap;
}
