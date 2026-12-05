// Lekker Taxi Rush - gameplay
#include "tr.h"
#include <stdio.h>
#include <string.h>

#define MAXCARS 10
#define MAXOBS 8
#define MAXPEDS 28
#define MAXDECOR 18
#define MAXINTER 3
#define MAXX 6
#define MAXFX 48
#define MAXTXT 10
#define NSEATS 15

#define STAGE_FR 4200                  // 70 s per stage
#define TOTAL_FR (STAGE_FR * 3)
#define WINDOW_FR 420                  // 7 s to drop someone who asked
#define STOP_SPD 230                   // "slow enough" to pick up / drop off (0.9 px/f)
#define HOLE_CRASH_SPD 540
#define LAT_SPD 640

enum { R_TOWN, R_LOCAL, R_BLOCK };
static const char *routeName[3] = {"TOWN", "LOCAL", "BLOCK"};
static const int routeFare[3] = {15, 10, 12};
#define COL_TOWN LK_RGB(255, 184, 28)
#define COL_LOCAL LK_RGB(40, 200, 110)
#define COL_BLOCK LK_RGB(80, 160, 255)
static const u16 routeCol[3] = {COL_TOWN, COL_LOCAL, COL_BLOCK};

// ---------------------------------------------------------------- entities
typedef struct { bool on; int type, x, y, spd, want, bw, bh, tx, blink, dir, hit; } Car;
enum { O_HOLE0, O_HOLE1, O_WORKS, O_GOAT, O_COW };
typedef struct { bool on; int type, x, y, w, h, vx, anim, used, seen, run; } Obs;
enum { P_PASS, P_WALKER, P_LEAVE };
enum { PS_WAIT, PS_WALK, PS_KERB, PS_BOARD };
typedef struct { bool on; int kind, side, x, y, route, var, state, t, vy; } Ped;
enum { D_TREE0, D_TREE1, D_TREE2, D_STALL, D_MIELIE, D_KIOSK, D_BIN };
typedef struct { bool on; int type, x, y, flip; } Decor;
enum { L_GREEN, L_AMBER, L_RED };
typedef struct { bool on; int y, state, t, willRed, trig, passed, redDur, xt, xdir; } Inter;
typedef struct { bool on; int type, x, y, dir, spd, inter; } XCar;
enum { F_PUFF, F_SPARK, F_COIN, F_CONF };
typedef struct { bool on; int type, x, y, vx, vy, t; u16 col; } Fx;
typedef struct { bool on; int x, y, t; u16 col; bool big; char s[40]; } Txt;
enum { SS_RIDE, SS_ROBOT, SS_WANT };
typedef struct { bool used; int route, var, state, t, kind, angry; } Seat;

static Car cars[MAXCARS];
static Obs obs[MAXOBS];
static Ped peds[MAXPEDS];
static Decor decor[MAXDECOR];
static Inter inters[MAXINTER];
static XCar xcars[MAXX];
static Fx fxs[MAXFX];
static Txt txts[MAXTXT];
static Seat seats[NSEATS];

static const int carBW[9] = {22, 22, 22, 22, 22, 22, 22, 26, 30};
static const int carBH[9] = {40, 40, 40, 40, 40, 44, 44, 50, 70};

// ---------------------------------------------------------------- game state
static struct {
    int x, lane, prevLane, spd, dist, roadOff;
    int time, stage, frame, diff;
    int fare, fines, rep, repProg, combo, comboT, maxCombo;
    int dents, stall, invuln, shake, hootCd, hootFx, brakeSnd, laneSnd;
    int route, routeT;
    int passengers, drops, fulls, crashes;
    int nextCar, nextPass, nextDecor[2], nextObs, nextInter, nextAnimal, nextWorks, nextWalker;
    bool interPending;
    int ending, wrecked;
    int countdown;
    int knock;
    int dropAnim, hootAnim;
    int diceA, diceV;
    int shoutT; char shout[32];
    int bannerT; char banner[40]; u16 bannerCol;
    int hintT, hintId; bool tutorial; u32 hintsShown;
    int msgT; char msg[48];
    int lastFullAt;
} G;

static u16 pauseBot[LK_W * LK_H] __attribute__((aligned(32)));
static bool botForce = true;
static volatile u32 vbls = 0;          // vblank counter drives a fixed 60 Hz simulation step
static void vbl_count(void) { vbls++; }

static int rr(int lo, int hi) { return lk_rand_range(lo, hi); }
static int seat_count(void) { int n = 0; for (int i = 0; i < NSEATS; i++) n += seats[i].used; return n; }

// ---------------------------------------------------------------- text & fx
static void txt(int x, int y, const char *s, u16 col, bool big) {
    int best = 0;
    for (int i = 0; i < MAXTXT; i++) {
        if (!txts[i].on) { best = i; break; }
        if (txts[i].t > txts[best].t) best = i;
    }
    Txt *t = &txts[best];
    t->on = true;
    t->x = x;
    t->y = y << FX;
    t->t = 0;
    t->col = col;
    t->big = big;
    strncpy(t->s, s, sizeof(t->s) - 1);
    t->s[sizeof(t->s) - 1] = 0;
}

static void fx(int type, int x, int y, int vx, int vy, u16 col) {
    for (int i = 0; i < MAXFX; i++) {
        if (fxs[i].on) continue;
        fxs[i] = (Fx){true, type, x << FX, y << FX, vx, vy, 0, col};
        return;
    }
}

static void banner(const char *s, u16 col, int t) {
    strncpy(G.banner, s, sizeof(G.banner) - 1);
    G.banner[sizeof(G.banner) - 1] = 0;
    G.bannerCol = col;
    G.bannerT = t;
}

static void message(const char *s) {
    strncpy(G.msg, s, sizeof(G.msg) - 1);
    G.msg[sizeof(G.msg) - 1] = 0;
    G.msgT = 75;
}

static const char *hintText[] = {
    "Howzit driver! LEFT/RIGHT change lanes, UP = faster, DOWN = brake.",
    "Passengers show HAND SIGNS. Only pick up ones matching your ROUTE board!",
    "Pull into the KERB LANE next to them and hold DOWN to slow right down.",
    "SHORT LEFT! Get into the LEFT lane, slow down and press X / DROP OFF.",
    "Red robot! Stop BEFORE the white line or you'll get a fine.",
    "Hoot with A (or tap HOOTER) to hurry passengers and animals along!",
    "Pothole! Hit it fast and you'll dent the taxi. Eish!",
};
static void hint(int id) {
    if (!G.tutorial || (G.hintsShown & (1u << id))) return;
    if (G.hintT > 0 && G.hintId != id) {
        if (G.hintT > 60) return;   // let the current one finish first
    }
    G.hintsShown |= 1u << id;
    G.hintId = id;
    G.hintT = 300;
}

static void add_fare(int v) {
    G.fare += v;
    if (G.fare < 0) G.fare = 0;
}

static void rep_change(int d) {
    G.rep = lk_clamp(G.rep + d, 0, 5);
}

// ---------------------------------------------------------------- spawning
static bool zone_free(int y0, int y1) {
    for (int i = 0; i < MAXINTER; i++) {
        if (!inters[i].on) continue;
        int iy = inters[i].y >> FX;
        if (y1 > iy - 8 && y0 < iy + 78 + 8) return false;
    }
    return true;
}

static bool any_static_in(int y0, int y1) {
    for (int i = 0; i < MAXDECOR; i++)
        if (decor[i].on) { int y = decor[i].y >> FX; if (y1 > y && y0 < y + 46) return true; }
    for (int i = 0; i < MAXPEDS; i++)
        if (peds[i].on && peds[i].kind == P_PASS) { int y = peds[i].y >> FX; if (y1 > y - 30 && y0 < y + 26) return true; }
    for (int i = 0; i < MAXOBS; i++)
        if (obs[i].on) { int y = obs[i].y >> FX; if (y1 > y && y0 < y + obs[i].h) return true; }
    return false;
}

static void spawn_inter(void) {
    int y0 = -140, y1 = y0 + 78;
    if (any_static_in(y0 - 10, y1 + 10)) return;   // wait until the zone is clear
    for (int i = 0; i < MAXINTER; i++) {
        if (inters[i].on) continue;
        Inter *in = &inters[i];
        memset(in, 0, sizeof(*in));
        in->on = true;
        in->y = y0 << FX;
        int redPct = 45 + (G.diff * 45 >> 8);
        in->willRed = rr(0, 99) < redPct;
        in->trig = rr(-40, 40);
        in->redDur = rr(170, 250);
        in->state = L_GREEN;
        in->xt = 10;
        G.interPending = false;
        G.nextInter = (rr(700, 1000) - (G.diff * 300 >> 8)) << FX;
        return;
    }
}

static void spawn_decor(int side) {
    int y = -80;
    if (!zone_free(y, y + 46)) return;
    for (int i = 0; i < MAXDECOR; i++) {
        if (decor[i].on) continue;
        Decor *d = &decor[i];
        int r = rr(0, 99);
        int t = r < 40 ? (r < 20 ? D_TREE0 : D_TREE1) : r < 55 ? D_TREE2 : r < 67 ? D_STALL : r < 77 ? D_MIELIE : r < 85 ? D_KIOSK : D_BIN;
        int cx;
        switch (t) {
            case D_TREE0: case D_TREE1: case D_TREE2: cx = 30; break;
            case D_STALL: cx = 22; break;
            case D_MIELIE: cx = 24; break;
            case D_KIOSK: cx = 22; break;
            default: cx = 40; break;
        }
        if (side) cx = 256 - cx;
        d->on = true;
        d->type = t;
        d->x = cx;
        d->y = y << FX;
        d->flip = side;
        return;
    }
}

static void spawn_passengers(void) {
    int side = rr(0, 1);
    int n = rr(0, 99) < 55 ? 1 : (rr(0, 99) < 65 ? 2 : 3);
    int y0 = -70 - (n - 1) * 16;
    if (!zone_free(y0 - 30, -70 + 26)) return;
    int matchPct = 62 - (G.diff * 14 >> 8);
    int route = rr(0, 99) < matchPct ? G.route : (G.route + rr(1, 2)) % 3;
    for (int k = 0; k < n; k++) {
        for (int i = 0; i < MAXPEDS; i++) {
            if (peds[i].on) continue;
            Ped *p = &peds[i];
            memset(p, 0, sizeof(*p));
            p->on = true;
            p->kind = P_PASS;
            p->side = side;
            int bx = 24 + rr(0, 5);
            p->x = (side ? 256 - bx : bx) << FX;
            p->y = (-70 - k * 16) << FX;
            p->route = route;
            p->var = rr(0, 5);
            p->state = PS_WAIT;
            p->t = rr(0, 30);
            break;
        }
    }
    G.nextPass = (rr(120, 210) - (G.diff * 50 >> 8)) << FX;
}

static void spawn_walker(void) {
    for (int i = 0; i < MAXPEDS; i++) {
        if (peds[i].on) continue;
        Ped *p = &peds[i];
        memset(p, 0, sizeof(*p));
        p->on = true;
        p->kind = P_WALKER;
        p->side = rr(0, 1);
        int bx = 18 + rr(0, 12);
        p->x = (p->side ? 256 - bx : bx) << FX;
        p->vy = rr(0, 1) ? 70 : -60;
        p->y = (p->vy > 0 ? -40 : -40) << FX;
        p->var = rr(0, 5);
        return;
    }
}

static int lane_free_at(int lane, int y0, int y1) {
    int lx = LANE_X(lane);
    for (int i = 0; i < MAXCARS; i++) {
        Car *c = &cars[i];
        if (!c->on) continue;
        if (LK_ABS(c->x - lx) > 30 && LK_ABS(c->tx - lx) > 30) continue;
        int cy = c->y >> FX;
        if (y1 > cy - 6 && y0 < cy + c->bh + 6) return 0;
    }
    return 1;
}

static void spawn_car(bool fromBelow) {
    int n = 0;
    for (int i = 0; i < MAXCARS; i++) n += cars[i].on;
    int maxc = 3 + (G.diff * 5 >> 8);
    if (n >= maxc) return;
    for (int i = 0; i < MAXCARS; i++) {
        if (cars[i].on) continue;
        Car *c = &cars[i];
        int r = rr(0, 99);
        int type = r < 50 ? rr(0, 4) : r < 74 ? rr(5, 6) : r < 90 ? 7 : 8;
        if (type == 8 && G.diff < 60) type = rr(0, 4);
        int lane = rr(0, 2);
        if (fromBelow && lane == G.lane) lane = (lane + rr(1, 2)) % 3;
        int bh = carBH[type];
        int y = fromBelow ? 196 : SKY_H - bh - rr(30, 60);
        if (!lane_free_at(lane, y - 20, y + bh + 20)) return;
        int want;
        if (fromBelow) want = rr(400, 560);
        else {
            int hi = G.spd - 90;
            if (hi < 200) return;   // we're crawling: nothing would come into view
            int lo = 170;
            if (hi > 520) hi = 520;
            want = rr(lo, hi);
            if (type == 8) want = lo + 20;
        }
        memset(c, 0, sizeof(*c));
        c->on = true;
        c->type = type;
        c->x = c->tx = LANE_X(lane);
        c->y = y << FX;
        c->spd = c->want = want;
        c->bw = carBW[type];
        c->bh = bh;
        return;
    }
}

static void spawn_obstacle(int type) {
    int h = type == O_WORKS ? 74 : type == O_HOLE0 ? 14 : type == O_HOLE1 ? 11 : type == O_GOAT ? 18 : 26;
    int y = -110;
    if (!zone_free(y - 4, y + h + 4)) return;
    for (int i = 0; i < MAXOBS; i++) {
        if (obs[i].on) continue;
        Obs *o = &obs[i];
        memset(o, 0, sizeof(*o));
        o->on = true;
        o->type = type;
        o->h = h;
        o->y = y << FX;
        if (type == O_GOAT || type == O_COW) {
            o->w = type == O_GOAT ? 24 : 36;
            int dir = rr(0, 1) ? 1 : -1;
            o->vx = dir * (type == O_GOAT ? 110 : 80);
            o->x = (dir > 0 ? 20 - o->w / 2 : 236 - o->w / 2) << FX;
        } else {
            int lane = rr(0, 2);
            o->w = type == O_WORKS ? 46 : type == O_HOLE0 ? 22 : 16;
            int off = type == O_WORKS ? 0 : rr(-10, 10);
            o->x = (LANE_X(lane) - o->w / 2 + off) << FX;
            // never block all lanes: roadworks avoid a lane that already has works near
            if (type == O_WORKS) {
                for (int j = 0; j < MAXOBS; j++)
                    if (j != i && obs[j].on && obs[j].type == O_WORKS && (obs[j].y >> FX) < 60) { o->on = false; return; }
            }
        }
        return;
    }
}

// ---------------------------------------------------------------- events
static void crash(const char *why) {
    if (G.invuln > 0 || G.ending) return;
    G.dents++;
    G.crashes++;
    G.stall = 45;
    G.invuln = 200;
    G.shake = 22;
    G.spd = 0;
    G.combo = 1;
    G.comboT = 0;
    G.diceV += 300;
    add_fare(-10);
    snd(S_CRASH);
    int tx = G.x >> FX;
    for (int k = 0; k < 6; k++) fx(F_PUFF, tx + rr(-14, 14), TAXI_TOP + rr(-4, 10), rr(-80, 80), rr(-120, -20), 0);
    for (int k = 0; k < 4; k++) fx(F_SPARK, tx + rr(-12, 12), TAXI_TOP + rr(0, 8), rr(-200, 200), rr(-260, -60), 0);
    txt(tx, TAXI_TOP - 8, why, LK_RED, true);
    if (seat_count() > 0) { rep_change(-1); }
    if (G.dents >= 3) {
        G.ending = 110;
        G.wrecked = 1;
        banner("TAXI'S KLAAR!", LK_RED, 110);
        engine_stop();
    } else {
        char b[40];
        sprintf(b, LK_TR("DENTED! %d/3"), G.dents);
        message(b);
    }
}

static void hoot(void) {
    G.hootCd = 26;
    G.hootAnim = 14;
    snd(S_HOOT);
    int tx = G.x >> FX;
    txt(tx, TAXI_TOP - 14, LK_TR("HOOT HOOT!"), LK_GOLD_L, false);
    for (int i = 0; i < MAXPEDS; i++) {
        Ped *p = &peds[i];
        if (!p->on || p->kind != P_PASS || p->state != PS_WAIT) continue;
        int py = p->y >> FX;
        if (py > TAXI_TOP - 190 && py < TAXI_BOT) { p->state = PS_WALK; }
    }
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on || (o->type != O_GOAT && o->type != O_COW)) continue;
        int oy = o->y >> FX;
        if (oy > -60 && oy < TAXI_BOT && !o->run) {
            o->run = 1;
            snd(o->type == O_GOAT ? S_GOAT : S_MOO);
        }
    }
    // the car right in front may pull aside
    for (int i = 0; i < MAXCARS; i++) {
        Car *c = &cars[i];
        if (!c->on || c->blink || c->x != c->tx) continue;
        int cy = c->y >> FX;
        if (LK_ABS(c->x - tx) < 20 && cy + c->bh < TAXI_TOP && cy + c->bh > TAXI_TOP - 70) {
            int lane = (c->x - 76 + 26) / 52;
            int nl = lane == 0 ? 1 : lane == 2 ? 1 : (rr(0, 1) ? 0 : 2);
            if (lane_free_at(nl, cy - 30, cy + c->bh + 30) && nl != G.lane) {
                c->blink = 30;
                c->dir = nl > lane ? 1 : -1;
                c->tx = LANE_X(nl);
            }
        }
    }
    hint(5);
}

static void board(Ped *p) {
    int free[NSEATS], nf = 0;
    for (int i = 0; i < NSEATS; i++) if (!seats[i].used) free[nf++] = i;
    if (!nf) return;
    Seat *s = &seats[free[rr(0, nf - 1)]];
    s->used = true;
    s->route = p->route;
    s->var = p->var;
    s->state = SS_RIDE;
    s->t = rr(420, 840);
    s->kind = rr(0, 99) < 68 ? 0 : 1;
    s->angry = 0;
    G.passengers++;
    int px = p->x >> FX, py = p->y >> FX;
    char b[40];
    if (p->route == G.route) {
        G.combo = (G.comboT > 0) ? (G.combo < 5 ? G.combo + 1 : 5) : 1;
        if (G.combo > G.maxCombo) G.maxCombo = G.combo;
        G.comboT = 600;
        int v = routeFare[p->route] * G.combo;
        add_fare(v);
        sprintf(b, "+R%d", v);
        txt(px, py - 6, b, LK_GOLD_L, true);
        if (G.combo > 1) { sprintf(b, LK_TR("COMBO x%d"), G.combo); txt(px, py + 10, b, LK_WHITE, false); }
        snd(S_SHARP);
        snd_vol(S_CASH, 80, 64);
        for (int k = 0; k < 3; k++) fx(F_COIN, px, py, rr(-90, 90), rr(-300, -180), 0);
    } else {
        add_fare(5);
        G.combo = 1;
        G.comboT = 0;
        rep_change(-1);
        txt(px, py - 6, LK_TR("EISH! WRONG ROUTE"), LK_RED, false);
        snd(S_WRONG);
    }
    if (seat_count() == NSEATS) {
        G.fulls++;
        add_fare(50);
        rep_change(1);
        banner(LK_TR("FULL TAXI! +R50"), LK_GOLD, 120);
        snd(S_FULL);
        for (int k = 0; k < 40; k++) {
            static const u16 cc[5] = {LK_GREEN, LK_GOLD, LK_RED, LK_WHITE, LK_BLUE};
            fx(F_CONF, rr(10, 246), rr(SKY_H, 60), rr(-120, 120), rr(-40, 120), cc[k % 5]);
        }
    }
}

static void drop_off(void) {
    int want = 0, robot = 0;
    for (int i = 0; i < NSEATS; i++) {
        if (!seats[i].used) continue;
        if (seats[i].state == SS_WANT) want++;
        if (seats[i].state == SS_ROBOT) robot++;
    }
    G.dropAnim = 10;
    if (!want) {
        message(robot ? LK_TR("Not yet - after the robot!") : LK_TR("Nobody wants out, driver"));
        snd_vol(S_TICK, 70, 64);
        return;
    }
    if (G.lane != 0 || LK_ABS((G.x >> FX) - LANE_X(0)) > 6) { message(LK_TR("Pull into the LEFT lane!")); snd(S_WRONG); hint(3); return; }
    if (G.spd > STOP_SPD) { message(LK_TR("Slow down first!")); snd(S_WRONG); return; }
    int total = 0, n = 0;
    int tx = G.x >> FX;
    for (int i = 0; i < NSEATS; i++) {
        Seat *s = &seats[i];
        if (!s->used || s->state != SS_WANT) continue;
        int tip = 0;
        if (!s->angry) {
            tip = 5 + (s->t > WINDOW_FR - 180 ? 5 : 0);
            if (G.rep >= 4) tip += 2;
            G.repProg++;
            if (G.repProg >= 4) { G.repProg = 0; rep_change(1); }
        }
        total += tip;
        n++;
        s->used = false;
        // passenger hops out onto the pavement
        for (int k = 0; k < MAXPEDS; k++) {
            if (peds[k].on) continue;
            Ped *p = &peds[k];
            memset(p, 0, sizeof(*p));
            p->on = true;
            p->kind = P_LEAVE;
            p->side = 0;
            p->x = (tx - 16) << FX;
            p->y = (TAXI_CY - 22 + n * 8) << FX;
            p->var = s->var;
            p->vy = 0;
            break;
        }
    }
    if (n > 1) total += 5 * (n - 1);
    G.drops += n;
    add_fare(total);
    char b[40];
    if (total) { sprintf(b, LK_TR("+R%d SHARP SHARP!"), total); txt(tx, TAXI_TOP - 4, b, LK_GOLD_L, true); snd(S_CASH); }
    else txt(tx, TAXI_TOP - 4, "Hmph.", LK_GREY, false);
    snd(S_DOOR);
}

// ---------------------------------------------------------------- init
static void game_init(bool tutorial) {
    botForce = true;
    memset(&G, 0, sizeof(G));
    memset(cars, 0, sizeof(cars));
    memset(obs, 0, sizeof(obs));
    memset(peds, 0, sizeof(peds));
    memset(decor, 0, sizeof(decor));
    memset(inters, 0, sizeof(inters));
    memset(xcars, 0, sizeof(xcars));
    memset(fxs, 0, sizeof(fxs));
    memset(txts, 0, sizeof(txts));
    memset(seats, 0, sizeof(seats));
    G.tutorial = tutorial;
    G.lane = 1;
    G.x = LANE_X(1) << FX;
    G.rep = 3;
    G.combo = 1;
    G.route = rr(0, 2);
    G.routeT = 1500;
    G.nextCar = 60;
    G.nextPass = 60 << FX;
    G.nextDecor[0] = 10 << FX;
    G.nextDecor[1] = 30 << FX;
    G.nextObs = 400 << FX;
    G.nextInter = 520 << FX;
    G.nextAnimal = 1600 << FX;
    G.nextWorks = 1300 << FX;
    G.nextWalker = 100 << FX;
    G.countdown = 150;
    // pre-populate the pavements so the first screen isn't empty
    for (int k = 0; k < 6; k++) {
        for (int s = 0; s < 2; s++) {
            spawn_decor(s);
        }
        for (int i = 0; i < MAXDECOR; i++)
            if (decor[i].on) decor[i].y += (rr(52, 64)) << FX;
    }
    for (int i = 0; i < MAXDECOR; i++)
        if (decor[i].on && (decor[i].y >> FX) > 200) decor[i].on = false;
    banner(LK_TR("MORNING RUSH"), LK_GOLD_L, 140);
}

// ---------------------------------------------------------------- update
static void update_entities(int dy) {
    int tx = G.x >> FX;
    // intersections & robots
    for (int i = 0; i < MAXINTER; i++) {
        Inter *in = &inters[i];
        if (!in->on) continue;
        in->y += dy;
        int stopY = (in->y >> FX) + 75;
        if (in->willRed && in->state == L_GREEN && stopY >= in->trig) {
            in->state = L_AMBER;
            in->t = 46;
            snd_vol(S_BEEP, 90, 64);
        } else if (in->state == L_AMBER && --in->t <= 0) {
            in->state = L_RED;
            in->t = in->redDur;
            if (stopY > SKY_H && stopY < TAXI_TOP) hint(4);
        } else if (in->state == L_RED && --in->t <= 0) {
            in->state = L_GREEN;
            in->willRed = 0;
            snd_vol(S_BEEP, 60, 64);
        }
        if (!in->passed && stopY >= TAXI_TOP + 2) {
            in->passed = 1;
            if (in->state == L_RED && !G.ending) {
                add_fare(-50);
                G.fines++;
                rep_change(-1);
                G.combo = 1;
                G.comboT = 0;
                snd(S_FINE);
                banner(LK_TR("RED ROBOT! FINE -R50"), LK_RED, 110);
            }
            for (int s = 0; s < NSEATS; s++)
                if (seats[s].used && seats[s].state == SS_ROBOT) {
                    seats[s].state = SS_WANT;
                    seats[s].t = WINDOW_FR;
                    strcpy(G.shout, LK_TR("Here! After robot!"));
                    G.shoutT = 100;
                    G.knock = 1;
                    hint(3);
                }
        }
        // cross traffic while red
        if (in->state == L_RED && stopY > 0 && stopY < 260 && --in->xt <= 0) {
            in->xt = rr(40, 70);
            in->xdir = !in->xdir;
            for (int k = 0; k < MAXX; k++) {
                if (xcars[k].on) continue;
                XCar *x = &xcars[k];
                x->on = true;
                x->type = rr(0, 3);
                x->dir = in->xdir ? 1 : -1;
                int w = imXCar[x->type].w;
                x->x = (x->dir > 0 ? -w : 256) << FX;
                int lc = x->dir > 0 ? 24 : 48;
                x->y = in->y + ((lc - imXCar[x->type].h / 2 + 1) << FX);
                x->spd = rr(560, 700);
                x->inter = i;
                break;
            }
        }
        if ((in->y >> FX) > 200) in->on = false;
    }
    for (int k = 0; k < MAXX; k++) {
        XCar *x = &xcars[k];
        if (!x->on) continue;
        x->y += dy;
        x->x += x->dir * x->spd;
        int px = x->x >> FX;
        if (px < -60 || px > 300 || (x->y >> FX) > 200) x->on = false;
    }
    // obstacles
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on) continue;
        o->y += dy;
        int oy = o->y >> FX;
        if (o->type == O_GOAT || o->type == O_COW) {
            o->x += o->vx * (o->run ? 3 : 1);
            o->anim++;
            if (!o->seen && oy > SKY_H) { o->seen = 1; snd_vol(o->type == O_GOAT ? S_GOAT : S_MOO, 100, (o->x >> FX) < 128 ? 30 : 98); hint(5); }
            int ox = o->x >> FX;
            if (ox < -40 || ox > 290) o->on = false;
        }
        if (o->type <= O_HOLE1 && !o->seen && oy > SKY_H) { o->seen = 1; hint(6); }
        if (oy > 200) o->on = false;
    }
    // decor
    for (int i = 0; i < MAXDECOR; i++) {
        if (!decor[i].on) continue;
        decor[i].y += dy;
        if ((decor[i].y >> FX) > 200) decor[i].on = false;
    }
    // people
    for (int i = 0; i < MAXPEDS; i++) {
        Ped *p = &peds[i];
        if (!p->on) continue;
        p->y += dy;
        p->t++;
        int py = p->y >> FX;
        if (p->kind == P_WALKER) {
            p->y -= p->vy;
            if (py > 200 || py < -80) p->on = false;
            continue;
        }
        if (p->kind == P_LEAVE) {
            int target = 22 << FX;
            if (p->x > target) p->x -= 150;
            else { p->kind = P_WALKER; p->vy = 60; }
            if (py > 200) p->on = false;
            continue;
        }
        // passenger
        int kerbX = (p->side ? 216 : 40) << FX;
        if (p->state == PS_WAIT) {
            if (py > SKY_H - 10) hint(1);
            if (py > TAXI_TOP - 80 && py < TAXI_BOT) p->state = PS_WALK;
        } else if (p->state == PS_WALK) {
            int d = kerbX - p->x;
            int st = 200;
            if (LK_ABS(d) <= st) { p->x = kerbX; p->state = PS_KERB; }
            else p->x += d > 0 ? st : -st;
        } else if (p->state == PS_KERB) {
            if (py > TAXI_TOP - 60 && py < TAXI_TOP && p->route == G.route) hint(2);
            // pick-up check
            int laneOk = (p->side == 0 && G.lane == 0) || (p->side == 1 && G.lane == 2);
            int feet = py + 24;
            if (laneOk && LK_ABS(tx - LANE_X(G.lane)) < 7 && G.spd <= STOP_SPD && feet > TAXI_TOP - 4 && feet < TAXI_BOT + 14 &&
                !G.ending && G.stall == 0) {
                if (seat_count() + 0 >= NSEATS) {
                    if (p->t % 90 == 0) txt(p->x >> FX, py - 4, LK_TR("Eish, it's full!"), LK_WHITE, false);
                } else {
                    p->state = PS_BOARD;
                    p->t = 0;
                    snd_vol(S_DOOR, 90, p->side ? 100 : 28);
                }
            }
        } else if (p->state == PS_BOARD) {
            int targetX = (tx + (p->side ? 12 : -12)) << FX;
            p->x += (targetX - p->x) / 4;
            int targetY = (TAXI_CY - 18) << FX;
            p->y += (targetY - p->y) / 4;
            if (p->t >= 12) { p->on = false; board(p); continue; }
        }
        if (py > 200) p->on = false;
    }
    // cars
    for (int i = 0; i < MAXCARS; i++) {
        Car *c = &cars[i];
        if (!c->on) continue;
        int cy = c->y >> FX;
        int want = c->want;
        // robots ahead
        for (int k = 0; k < MAXINTER; k++) {
            Inter *in = &inters[k];
            if (!in->on || in->state == L_GREEN) continue;
            int stopY = (in->y >> FX) + 75;
            int gap = cy - stopY;
            if (gap > 2 && gap < 60) {
                if (gap < 8) want = 0;
                else if (want > (gap - 8) * 10) want = (gap - 8) * 10;
            }
        }
        // obstacles in the lane ahead (roadworks / animals)
        for (int k = 0; k < MAXOBS; k++) {
            Obs *o = &obs[k];
            if (!o->on || o->type <= O_HOLE1) continue;
            int ox = o->x >> FX, oy = o->y >> FX;
            if (c->x + c->bw / 2 > ox && c->x - c->bw / 2 < ox + o->w) {
                int gap = cy - (oy + o->h);
                if (gap > -4 && gap < 50) {
                    want = 0;
                    if (!c->blink && c->x == c->tx) {
                        int lane = (c->x - 50) / 52;
                        int nl = lane == 1 ? (rr(0, 1) ? 0 : 2) : 1;
                        if (lane_free_at(nl, cy - 20, cy + c->bh + 20)) { c->blink = 24; c->dir = nl > lane ? 1 : -1; c->tx = LANE_X(nl); }
                    }
                }
            }
        }
        // the car ahead
        for (int k = 0; k < MAXCARS; k++) {
            Car *a = &cars[k];
            if (k == i || !a->on) continue;
            if (LK_ABS(a->x - c->x) > 20 && LK_ABS(a->tx - c->x) > 20) continue;
            int ay = a->y >> FX;
            if (ay < cy && ay + a->bh + 10 > cy) { if (want > a->spd) want = a->spd; if (ay + a->bh + 3 > cy) want = 0; }
        }
        // queue behind the taxi
        if (LK_ABS(c->x - tx) < 22 && cy > TAXI_BOT - 6 && cy < TAXI_BOT + 12) {
            if (want > G.spd) want = G.spd;
        }
        if (c->spd < want) c->spd += 8;
        else if (c->spd > want) { c->spd -= 18; if (c->spd < want) c->spd = want; }
        if (c->spd < 0) c->spd = 0;
        c->y += dy - c->spd;
        // lane change behaviour
        if (c->blink > 0) {
            c->blink--;
        } else if (c->x != c->tx) {
            c->x += c->tx > c->x ? 1 : -1;
        } else if (G.diff > 40 && rr(0, 1999) < 2 + (G.diff >> 6) && cy > SKY_H - 20 && cy < TAXI_TOP - 30) {
            int lane = (c->x - 50) / 52;
            int nl = lane + (rr(0, 1) ? 1 : -1);
            if (nl >= 0 && nl <= 2 && lane_free_at(nl, cy - 40, cy + c->bh + 40)) {
                c->blink = 50;
                c->dir = nl > lane ? 1 : -1;
                c->tx = LANE_X(nl);
            }
        }
        if (c->hit > 0) c->hit--;
        cy = c->y >> FX;
        if (cy > 200 || cy < -260) c->on = false;
    }
}

static bool hit_box(int ax, int ay, int aw, int ah) {
    int tx = G.x >> FX;
    int x0 = tx - 12, x1 = tx + 12, y0 = TAXI_TOP + 2, y1 = TAXI_BOT - 3;
    return ax < x1 && ax + aw > x0 && ay < y1 && ay + ah > y0;
}

static void collisions(void) {
    if (G.ending) return;
    for (int i = 0; i < MAXCARS; i++) {
        Car *c = &cars[i];
        if (!c->on || c->hit) continue;
        if (hit_box(c->x - c->bw / 2 + 1, c->y >> FX, c->bw - 2, c->bh)) {
            if (G.invuln) continue;
            c->hit = 90;
            bool ahead = (c->y >> FX) < TAXI_CY;
            if (ahead && G.spd < HOLE_CRASH_SPD) {
                // gentle tap from behind: lose speed, the other car pulls away - no dent
                c->y -= 24 << FX;
                c->spd += 160;
                G.spd = G.spd / 3;
                G.invuln = 45;
                G.shake = 8;
                G.diceV += 160;
                G.combo = 1;
                G.comboT = 0;
                snd(S_BUMP);
                txt(G.x >> FX, TAXI_TOP - 8, LK_TR("HAYIBO! WATCH IT!"), LK_GOLD, false);
                continue;
            }
            if (ahead) { c->y -= 40 << FX; c->spd += 220; }
            crash(c->type == 7 ? LK_TR("EISH! RIVAL TAXI!") : c->type >= 5 && c->type <= 6 ? LK_TR("EISH! BAKKIE!") : LK_TR("EISH! CRASH!"));
        }
    }
    for (int k = 0; k < MAXX; k++) {
        XCar *x = &xcars[k];
        if (!x->on) continue;
        const LkImage *im = &imXCar[x->type];
        if (hit_box((x->x >> FX) + 2, (x->y >> FX) + 2, im->w - 6, im->h - 6)) crash(LK_TR("EISH! CROSS TRAFFIC!"));
    }
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on || o->used) continue;
        int ox = o->x >> FX, oy = o->y >> FX;
        if (o->type <= O_HOLE1) {
            if (hit_box(ox + 3, oy + 2, o->w - 6, o->h - 4)) {
                o->used = 1;
                if (G.spd > HOLE_CRASH_SPD) crash(LK_TR("EISH! POTHOLE!"));
                else if (G.invuln == 0) {
                    G.shake = 8;
                    G.spd = G.spd * 2 / 3;
                    G.diceV += 160;
                    snd(S_BUMP);
                    if (seat_count()) { txt(G.x >> FX, TAXI_TOP - 6, LK_TR("Ouch! My back!"), LK_WHITE, false); add_fare(-5); }
                    G.combo = 1;
                    G.comboT = 0;
                }
            }
        } else if (o->type == O_WORKS) {
            if (hit_box(ox + 2, oy + 3, o->w - 4, o->h - 4)) { o->used = 1; crash(LK_TR("EISH! ROADWORKS!")); }
        } else {
            if (hit_box(ox + 3, oy + 4, o->w - 6, o->h - 8)) {
                o->used = 1;
                o->run = 1;
                crash(o->type == O_GOAT ? LK_TR("EISH! MIND THE GOAT!") : LK_TR("EISH! MIND THE COW!"));
                snd(o->type == O_GOAT ? S_GOAT : S_MOO);
            }
        }
    }
}

static void update_seats(void) {
    for (int i = 0; i < NSEATS; i++) {
        Seat *s = &seats[i];
        if (!s->used) continue;
        if (s->state == SS_RIDE) {
            if (--s->t <= 0) {
                if (s->kind == 0) {
                    s->state = SS_WANT;
                    s->t = WINDOW_FR;
                    strcpy(G.shout, LK_TR("Short left!"));
                } else {
                    s->state = SS_ROBOT;
                    strcpy(G.shout, LK_TR("After robot!"));
                    // make sure a robot is coming soon
                    if (G.nextInter > (260 << FX)) G.nextInter = 260 << FX;
                }
                G.shoutT = 100;
                G.knock = 1;
                hint(3);
            }
        } else if (s->state == SS_WANT && !s->angry) {
            if (--s->t <= 0) {
                s->angry = 1;
                s->t = 0;
                rep_change(-1);
                G.combo = 1;
                G.comboT = 0;
                txt(G.x >> FX, TAXI_TOP - 2, LK_TR("EISH! MY STOP!"), LK_RED, true);
                snd(S_WRONG);
            }
        }
    }
}

static void update(void) {
    G.frame++;
    if (G.countdown > 0) {
        G.countdown--;
        if (G.countdown == 120 || G.countdown == 80 || G.countdown == 40) snd(S_TICK);
        if (G.countdown == 0) { snd(S_HOOT); snd(S_REV); hint(0); }
    }
    bool live = G.countdown == 0 && !G.ending;
    if (live) {
        G.time++;
        int st = G.time / STAGE_FR;
        if (st > 2) st = 2;
        if (st != G.stage) {
            G.stage = st;
            banner(st == 1 ? LK_TR("MIDDAY") : LK_TR("EVENING RUSH"), LK_GOLD_L, 140);
            snd(S_STAGE);
        }
        if (G.time >= TOTAL_FR) {
            G.ending = 150;
            banner(LK_TR("SHIFT OVER! 20:00"), LK_GOLD, 150);
            snd(S_STAGE);
            engine_stop();
        }
    }
    G.diff = lk_clamp(G.time * 256 / TOTAL_FR, 0, 256);
    int maxSpd = 768 + (G.diff * 160 >> 8);
    int cruise = 380 + (G.diff * 130 >> 8);

    // ---- input
    bool touchHoot = lk_tapped && lk_tx >= 100 && lk_tx < 156 && lk_ty >= 156;
    bool touchDrop = lk_tap_in(4, 134, 64, 54);
    if (live && G.stall == 0) {
        if ((lk_down & KEY_LEFT) && G.lane > 0) { G.lane--; snd_vol(S_SWISH, 70, 40); G.diceV += 90; }
        if ((lk_down & KEY_RIGHT) && G.lane < 2) { G.lane++; snd_vol(S_SWISH, 70, 88); G.diceV -= 90; }
        if (lk_held & KEY_UP) {
            if (G.spd < 200 && (lk_down & KEY_UP)) snd_vol(S_REV, 90, 64);
            G.spd += 12;
        } else if (lk_held & KEY_DOWN) {
            if ((lk_down & KEY_DOWN) && G.spd > 520) { snd_vol(S_BRAKE, 90, 64); G.diceV += 140; }
            G.spd -= 30;
        } else {
            if (G.spd < cruise) G.spd += 5;
            else if (G.spd > cruise) G.spd -= 4;
        }
        if ((lk_down & KEY_A) || touchHoot) { if (G.hootCd == 0) hoot(); }
        if ((lk_down & KEY_X) || touchDrop) drop_off();
    } else if (G.countdown == 0) {
        G.spd -= 20;
    }
    G.spd = lk_clamp(G.spd, 0, maxSpd);
    if (G.hootCd) G.hootCd--;
    if (G.hootAnim) G.hootAnim--;
    if (G.dropAnim) G.dropAnim--;
    if (G.stall) G.stall--;
    if (G.invuln) G.invuln--;
    if (G.shake) G.shake--;
    // lateral motion
    int target = LANE_X(G.lane) << FX;
    if (G.x < target) { G.x += LAT_SPD; if (G.x > target) G.x = target; }
    else if (G.x > target) { G.x -= LAT_SPD; if (G.x < target) G.x = target; }
    // dice physics
    G.diceV -= G.diceA / 10;
    G.diceV = G.diceV * 15 / 16;
    G.diceA += G.diceV / 8;
    G.diceA = lk_clamp(G.diceA, -700, 700);

    // ---- scroll
    int dy = G.spd;
    G.dist += dy;
    G.roadOff += dy;
    if (G.countdown == 0) {
        update_entities(dy);
        collisions();
        update_seats();
    }
    engine_set(G.spd);

    // ---- spawns (distance driven)
    if (G.countdown == 0 && !G.ending) {
        G.nextInter -= dy;
        if (G.nextInter <= 0) G.interPending = true;
        if (G.interPending) spawn_inter();
        if (!G.interPending) {
            for (int s = 0; s < 2; s++) {
                G.nextDecor[s] -= dy;
                if (G.nextDecor[s] <= 0) { spawn_decor(s); G.nextDecor[s] = rr(34, 80) << FX; }
            }
            G.nextPass -= dy;
            if (G.nextPass <= 0) spawn_passengers();
            G.nextObs -= dy;
            if (G.nextObs <= 0) {
                spawn_obstacle(rr(0, 2) ? O_HOLE0 : O_HOLE1);
                G.nextObs = (rr(280, 460) - (G.diff * 140 >> 8)) << FX;
            }
            if (G.diff > 40) {
                G.nextWorks -= dy;
                if (G.nextWorks <= 0) { spawn_obstacle(O_WORKS); G.nextWorks = (rr(1100, 1600) - (G.diff * 400 >> 8)) << FX; }
            }
            if (G.stage >= 1) {
                G.nextAnimal -= dy;
                if (G.nextAnimal <= 0) { spawn_obstacle(rr(0, 1) ? O_GOAT : O_COW); G.nextAnimal = (rr(1300, 1900) - (G.diff * 400 >> 8)) << FX; }
            }
        } else {
            for (int s = 0; s < 2; s++) G.nextDecor[s] = 90 << FX;
        }
        G.nextWalker -= dy;
        if (G.nextWalker <= 0) { spawn_walker(); G.nextWalker = rr(120, 300) << FX; }
        if (--G.nextCar <= 0) {
            spawn_car(false);
            G.nextCar = rr(70, 120) - (G.diff * 45 >> 8);
            if (G.spd < 200 && rr(0, 2) == 0) spawn_car(true);
        }
    }

    // ---- route board
    if (live) {
        if (--G.routeT <= 0) {
            G.route = (G.route + rr(1, 2)) % 3;
            G.routeT = rr(1300, 1700);
            char b[40];
            sprintf(b, LK_TR("NEW ROUTE: %s"), routeName[G.route]);
            banner(b, routeCol[G.route], 110);
            snd(S_ROUTE);
        }
        if (G.comboT > 0 && --G.comboT == 0) G.combo = 1;
    }
    if (G.knock > 0 && ++G.knock == 2) snd_vol(S_TICK, 110, 64);
    if (G.knock >= 9) { snd_vol(S_TICK, 110, 64); G.knock = 0; }

    // ---- fx & texts
    for (int i = 0; i < MAXFX; i++) {
        Fx *f = &fxs[i];
        if (!f->on) continue;
        f->t++;
        f->x += f->vx;
        f->y += f->vy + (f->type == F_CONF ? 0 : dy);
        if (f->type == F_COIN || f->type == F_SPARK) f->vy += 18;
        if (f->type == F_CONF) { f->vy = 120 + ((f->t * 7) & 63); f->vx = (lk_isin(f->t * 120 + i * 300) * 140) >> 12; }
        int life = f->type == F_PUFF ? 40 : f->type == F_CONF ? 120 : 34;
        if (f->t >= life) f->on = false;
    }
    for (int i = 0; i < MAXTXT; i++) {
        Txt *t = &txts[i];
        if (!t->on) continue;
        t->t++;
        t->y -= 110;
        if (t->t > 60) t->on = false;
    }
    if (G.bannerT) G.bannerT--;
    if (G.hintT) G.hintT--;
    if (G.msgT) G.msgT--;
    if (G.shoutT) G.shoutT--;
}

// ---------------------------------------------------------------- render: top
static void draw_ped(Ped *p) {
    int x = (p->x >> FX) - 8, y = p->y >> FX;
    int pose = 0;
    if (p->kind == P_WALKER || p->kind == P_LEAVE) pose = 2 + ((p->t >> 3) & 1);
    else if (p->state == PS_WALK || p->state == PS_BOARD) pose = 2 + ((p->t >> 2) & 1);
    else if (p->state == PS_KERB) pose = ((p->t >> 4) % 3) ? 1 : 0;
    else pose = ((p->t >> 5) & 3) == 0 ? 1 : 0;
    sheet_draw(lk_top, &shPeople, pose, p->var, x, y, 0);
}

static void render_top(void) {
    gxClipY0 = SKY_H;
    gxClipY1 = LK_H;
    int sy = 0, sx = 0;
    if (G.shake) { sy = rr(-2, 2); sx = rr(-2, 2); }
    gx_vscroll(lk_top, &imRoad, (G.roadOff >> FX) + sy, SKY_H, LK_H);
    for (int i = 0; i < MAXINTER; i++)
        if (inters[i].on) gx_opaque_rows(lk_top, &imInter, (inters[i].y >> FX) + sy);
    // ground level: potholes & roadworks
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on) continue;
        int ox = o->x >> FX, oy = (o->y >> FX) + sy;
        if (o->type == O_HOLE0) gx_spr(lk_top, &imHole[0], ox, oy);
        else if (o->type == O_HOLE1) gx_spr(lk_top, &imHole[1], ox, oy);
        else if (o->type == O_WORKS) gx_spr(lk_top, &imWorks, ox, oy);
    }
    for (int i = 0; i < MAXDECOR; i++) {
        Decor *d = &decor[i];
        if (!d->on || d->type <= D_TREE2) continue;
        const LkImage *im = d->type == D_STALL ? &imStall : d->type == D_MIELIE ? &imMielie : d->type == D_KIOSK ? &imKiosk : &imBin;
        int y = (d->y >> FX) + sy;
        gx_blit(lk_top, im, 0, 0, im->w, im->h, d->x - im->w / 2, y, d->flip ? LK_FLIPX : 0);
        if (d->type == D_MIELIE && ((G.frame + i * 13) % 24) == 0) fx(F_PUFF, d->x + rr(-3, 3), (d->y >> FX) + 6, rr(-20, 20), -160, 0);
    }
    for (int i = 0; i < MAXPEDS; i++)
        if (peds[i].on) draw_ped(&peds[i]);
    // vehicles & animals
    for (int i = 0; i < MAXCARS; i++) {
        Car *c = &cars[i];
        if (!c->on) continue;
        int x = c->x - c->bw / 2 - 2, y = (c->y >> FX) - 1 + sy;
        gx_spr(lk_top, &imCar[c->type], x, y);
        if (c->blink && ((c->blink >> 3) & 1)) {
            int bx = c->dir > 0 ? c->x + c->bw / 2 - 2 : c->x - c->bw / 2;
            gxClipY0 = SKY_H;
            if (y + 2 >= SKY_H) lk_fill(lk_top, bx, y + 2, 3, 3, LK_RGB(255, 170, 0));
            if (y + c->bh - 3 >= SKY_H) lk_fill(lk_top, bx, y + c->bh - 3, 3, 3, LK_RGB(255, 170, 0));
        }
        // brake lights when stopping
        if (c->spd < c->want - 60 || c->spd == 0) {
            int yb = y + c->bh - 2;
            if (yb >= SKY_H && yb < LK_H - 2) {
                lk_fill(lk_top, x + 3, yb, 4, 2, LK_RGB(255, 40, 40));
                lk_fill(lk_top, x + c->bw - 3, yb, 4, 2, LK_RGB(255, 40, 40));
            }
        }
    }
    for (int k = 0; k < MAXX; k++) {
        XCar *x = &xcars[k];
        if (!x->on) continue;
        const LkImage *im = &imXCar[x->type];
        gx_blit(lk_top, im, 0, 0, im->w, im->h, x->x >> FX, (x->y >> FX) + sy, x->dir < 0 ? LK_FLIPX : 0);
    }
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on || o->type < O_GOAT) continue;
        const Sheet *s = o->type == O_GOAT ? &shGoat : &shCow;
        int fr = (o->anim >> (o->run ? 2 : 4)) & 1;
        sheet_draw(lk_top, s, fr, 0, o->x >> FX, (o->y >> FX) + sy, o->vx < 0 ? LK_FLIPX : 0);
    }
    // the taxi
    int tx = (G.x >> FX) + sx;
    int lean = 1;
    int target = LANE_X(G.lane) << FX;
    if (G.x < target - (4 << FX)) lean = 2;
    else if (G.x > target + (4 << FX)) lean = 0;
    if (!(G.invuln && ((G.invuln >> 2) & 1))) {
        int row = G.dents > 2 ? 2 : G.dents;
        sheet_draw(lk_top, &shTaxi, lean, row, tx - 20, TAXI_CY - 31 + sy, 0);
        if ((lk_held & KEY_DOWN) && lean == 1 && G.countdown == 0) {
            lk_fill(lk_top, tx - 12, TAXI_BOT - 3, 4, 3, LK_RGB(255, 60, 50));
            lk_fill(lk_top, tx + 9, TAXI_BOT - 3, 4, 3, LK_RGB(255, 60, 50));
        }
        if (lean != 1 && ((G.frame >> 3) & 1)) {
            int bx = lean == 0 ? tx - 14 : tx + 12;
            lk_fill(lk_top, bx, TAXI_TOP + 1, 3, 3, LK_RGB(255, 170, 0));
            lk_fill(lk_top, bx, TAXI_BOT - 4, 3, 3, LK_RGB(255, 170, 0));
        }
    }
    if (G.stall && G.dents < 3 && (G.frame & 7) == 0) fx(F_PUFF, tx + rr(-6, 6), TAXI_TOP + 2, rr(-30, 30), -200, 0);
    if (G.ending && G.wrecked && (G.frame & 3) == 0) fx(F_PUFF, tx + rr(-8, 8), TAXI_TOP + rr(0, 6), rr(-40, 40), -220, 0);
    // tree canopies over everything on the pavement
    for (int i = 0; i < MAXDECOR; i++) {
        Decor *d = &decor[i];
        if (!d->on || d->type > D_TREE2) continue;
        const LkImage *im = &imTree[d->type];
        gx_blit(lk_top, im, 0, 0, im->w, im->h, d->x - 22, (d->y >> FX) + sy, d->flip ? LK_FLIPX : 0);
    }
    // robots on the corners
    for (int i = 0; i < MAXINTER; i++) {
        Inter *in = &inters[i];
        if (!in->on) continue;
        int stopY = (in->y >> FX) + 75 + sy;
        int col = in->state == L_RED ? 0 : in->state == L_AMBER ? 1 : 2;
        sheet_draw(lk_top, &shRobot, col, 0, 38, stopY - 33, 0);
        sheet_draw(lk_top, &shRobot, col, 0, 206, stopY - 33, 0);
    }
    // passenger bubbles
    for (int i = 0; i < MAXPEDS; i++) {
        Ped *p = &peds[i];
        if (!p->on || p->kind != P_PASS || p->state == PS_BOARD) continue;
        int bob = (p->state == PS_KERB) ? ((lk_isin(G.frame * 80 + i * 500) * 2) >> 12) : 0;
        int bx = (p->x >> FX) - 13 + (p->side ? -6 : 6);
        sheet_draw(lk_top, &shBubble, p->route, 0, bx, (p->y >> FX) - 27 + bob + sy, 0);
    }
    // fx
    for (int i = 0; i < MAXFX; i++) {
        Fx *f = &fxs[i];
        if (!f->on) continue;
        int x = f->x >> FX, y = f->y >> FX;
        switch (f->type) {
            case F_PUFF: sheet_draw(lk_top, &shPuff, lk_clamp(f->t / 10, 0, 3), 0, x - 9, y - 9, 0); break;
            case F_SPARK: if (f->t < 18) gx_spr(lk_top, &imSpark, x - 8, y - 8); break;
            case F_COIN: gx_spr(lk_top, &imCoin, x - 6, y - 6); break;
            default: if (y >= SKY_H && y < LK_H - 3) lk_fill(lk_top, x, y, 3, 2 + (f->t & 1), f->col); break;
        }
    }
    // incoming hazard warnings at the top of the road
    for (int i = 0; i < MAXOBS; i++) {
        Obs *o = &obs[i];
        if (!o->on) continue;
        int oy = o->y >> FX;
        if (oy + o->h < SKY_H && oy + o->h > SKY_H - 90 && ((G.frame >> 3) & 1)) {
            int cx = (o->x >> FX) + o->w / 2;
            gx_spr(lk_top, &imWarn, lk_clamp(cx - 7, 52, 190), SKY_H + 2);
        }
    }
    // shout bubble from the taxi + left arrow guide
    bool anyWant = false;
    for (int i = 0; i < NSEATS; i++) if (seats[i].used && seats[i].state == SS_WANT) anyWant = true;
    if (anyWant && G.lane != 0 && ((G.frame >> 4) & 1)) gx_spr(lk_top, &imArrowL, tx - 46, TAXI_CY - 8);
    gxClipY0 = 0;
    if (G.shoutT) {
        int w = lk_text_w(LK_FONT_S, G.shout) + 12;
        int bx = lk_clamp(tx - w / 2, 2, 254 - w), by = TAXI_TOP - 26;
        lk_round_rect(lk_top, bx - 1, by - 1, w + 2, 18, 7, LK_BLACK, 32);
        lk_round_rect(lk_top, bx, by, w, 16, 6, LK_WHITE, 32);
        lk_fill(lk_top, tx - 3, by + 15, 6, 3, LK_WHITE);
        lk_fill(lk_top, tx - 1, by + 18, 2, 2, LK_WHITE);
        lk_text(lk_top, LK_FONT_S, bx + 6, by + 2, G.shout, LK_BLACK);
    } else if (anyWant && G.lane == 0 && G.spd <= STOP_SPD && ((G.frame >> 4) & 1)) {
        lk_text_ol(lk_top, LK_FONT_S, tx, TAXI_TOP - 16, LK_TR("X = DROP OFF"), LK_GOLD_L, LK_BLACK);
    }
    // sky / skyline strip (parallax by lane position)
    int px = (G.x >> FX) - 128;
    int st = G.stage;
    {
        static u16 skyBuf[LK_W * SKY_H];
        static int skyKey[4] = {-1, -1, -1, -1};
        int key[4] = {st, (int)(G.frame / 24), 40 + px / 8, 10 + px / 3};
        if (memcmp(key, skyKey, sizeof(key))) {
            lk_bg_hscroll(lk_top, &imSky[st], key[1], 0, SKY_H);
            gx_hwrap(lk_top, &imFar[st], key[2], 0);
            gx_hwrap(lk_top, &imNear[st], key[3], 0);
            memcpy(skyBuf, lk_top, sizeof(skyBuf));
            memcpy(skyKey, key, sizeof(key));
        } else {
            memcpy(lk_top, skyBuf, sizeof(skyBuf));
        }
    }
    gx_dim(lk_top, 0, SKY_H, LK_W, 1);
    // floating texts
    for (int i = 0; i < MAXTXT; i++) {
        Txt *t = &txts[i];
        if (!t->on) continue;
        int y = t->y >> FX;
        int w = lk_text_w(t->big ? LK_FONT_M : LK_FONT_S, t->s);
        int cx = lk_clamp(t->x, w / 2 + 2, 254 - w / 2);
        lk_text_sh(lk_top, t->big ? LK_FONT_M : LK_FONT_S, cx - w / 2, y, t->s, t->col, LK_BLACK);
    }
    // banners, hints, messages
    if (G.countdown > 0) {
        const char *s = G.countdown > 120 ? "3" : G.countdown > 80 ? "2" : G.countdown > 40 ? "1" : LK_TR("SHARP! GO!");
        tc_draw(lk_top, LK_FONT_XL, 128, 88, s, LK_GOLD_L, LK_GREEN_D, 0);
    }
    if (G.bannerT) {
        int y = 44;
        int w = lk_text_w(LK_FONT_L, G.banner) + 24;
        int slide = G.bannerT > 130 ? (G.bannerT - 130) * 12 : 0;
        gx_panel(lk_top, 128 - w / 2 + slide, y, w, 30, G.bannerCol);
        tc_draw(lk_top, LK_FONT_L, 128 + slide, y + 3, G.banner, G.bannerCol, LK_BLACK, 0);
    } else if (G.hintT) {
        int hh = lk_text_wrap(NULL, LK_FONT_S, 0, 0, 232, hintText[G.hintId], LK_WHITE, 15);
        gx_panel(lk_top, 6, 34, 244, hh + 6, LK_GOLD);
        tc_draw(lk_top, LK_FONT_S, 12, 37, hintText[G.hintId], LK_WHITE, 0, 232);
    }
    if (G.msgT) {
        int w = lk_text_w(LK_FONT_S, G.msg) + 16;
        int my = G.hintT ? 88 : 62;
        gx_panel(lk_top, 128 - w / 2, my, w, 18, LK_WHITE);
        lk_text_c(lk_top, LK_FONT_S, 128, my + 2, G.msg, LK_WHITE);
    }
}

// ---------------------------------------------------------------- render: bottom dashboard
static void render_bot_draw(void);
// The dashboard is only redrawn when something it shows has changed.
static bool render_bot(void) {
    int sig[48], n = 0;
    sig[n++] = G.route;
    sig[n++] = lk_clamp(G.routeT * 96 / 1700, 0, 96);
    sig[n++] = G.routeT < 180 && ((G.frame >> 3) & 1);
    sig[n++] = G.fare;
    sig[n++] = G.combo;
    sig[n++] = G.combo > 1 ? G.comboT * 88 / 600 : 0;
    sig[n++] = G.diceA / 40;
    sig[n++] = (G.spd * 36) >> FX;
    sig[n++] = (360 + G.time * 840 / TOTAL_FR) | ((G.time > TOTAL_FR - 600 && ((G.frame >> 4) & 1)) << 12);
    sig[n++] = G.stage | (G.rep << 4) | (G.dents << 8) | ((G.hootAnim > 0) << 12) | ((G.dropAnim > 0) << 13) | (((G.frame >> 3) & 1) << 14);
    bool flash = false;
    for (int i = 0; i < NSEATS; i++) {
        Seat *st = &seats[i];
        sig[n++] = st->used ? (1 + st->var) | (st->route << 4) | (st->state << 6) | (st->angry << 8) : 0;
        if (st->used && st->state == SS_WANT) flash = true;
    }
    if (!flash) sig[9] &= ~(1 << 14);
    static int last[48];
    static int parity = 0;
    parity ^= 1;
    if (!botForce && (parity || !memcmp(sig, last, n * sizeof(int)))) return false;   // dashboard at most 30 Hz
    memcpy(last, sig, n * sizeof(int));
    botForce = false;
    render_bot_draw();
    return true;
}

static void render_bot_draw(void) {
    gxClipY0 = 0;
    gxClipY1 = LK_H;
    gx_copy_full(lk_bot, &imDash);
    char b[32];
    // route board
    bool blink = G.routeT < 180 && ((G.frame >> 3) & 1);
    sheet_draw(lk_bot, &shBoards, 0, G.route, 4, 3, 0);
    if (blink) {
        lk_fill(lk_bot, 4, 3, 100, 2, LK_WHITE);
        lk_fill(lk_bot, 4, 45, 100, 2, LK_WHITE);
        lk_fill(lk_bot, 4, 3, 2, 44, LK_WHITE);
        lk_fill(lk_bot, 102, 3, 2, 44, LK_WHITE);
    }
    int bw = lk_clamp(G.routeT * 96 / 1700, 0, 96);
    lk_fill(lk_bot, 6, 48, 96, 2, LK_RGB(20, 20, 24));
    lk_fill(lk_bot, 6, 48, bw, 2, routeCol[G.route]);
    // fare meter
    gx_spr(lk_bot, &imMeter, 152, 3);
    gx_rands(b, G.fare);
    int fw = lk_text_w(LK_FONT_L, b);
    lk_text(lk_bot, LK_FONT_L, 244 - fw, 17, b, LK_GOLD_L);
    if (G.combo > 1) {
        sprintf(b, "x%d", G.combo);
        lk_round_rect(lk_bot, 158, 25, 30, 14, 6, LK_GOLD, 32);
        lk_text_c(lk_bot, LK_FONT_S, 173, 26, b, LK_GREEN_D);
        lk_fill(lk_bot, 158, 40, G.comboT * 88 / 600, 2, LK_GOLD);
    }
    // rear-view mirror dice
    int a = G.diceA;
    for (int k = 0; k < 2; k++) {
        int pxp = k ? 133 : 123, len = k ? 22 : 16;
        int ang = (a * (k ? 9 : 11)) / 10;
        int dx = (lk_isin(ang) * len) >> 12, dyy = (lk_icos(ang) * len) >> 12;
        lk_line(lk_bot, pxp, 13, pxp + dx, 13 + dyy, LK_RGB(230, 230, 230));
        sheet_draw(lk_bot, &shDice, k, 0, pxp + dx - 7, 13 + dyy - 2, 0);
    }
    // seats
    int n = seat_count();
    sprintf(b, LK_TR("SEATS %d/15"), n);
    lk_text(lk_bot, LK_FONT_S, 10, 58, b, n == NSEATS ? LK_GOLD : LK_RGB(200, 200, 200));
    for (int i = 0; i < NSEATS; i++) {
        int x = 12 + (i % 5) * 17, y = 76 + (i / 5) * 16;
        Seat *s = &seats[i];
        sheet_draw(lk_bot, &shSeats, s->used ? 1 + s->var : 0, 0, x, y, 0);
        if (s->used) {
            lk_fill(lk_bot, x + 11, y + 9, 4, 4, routeCol[s->route]);
            if (s->state == SS_WANT && ((G.frame >> 3) & 1)) {
                u16 c = s->angry ? LK_RED : LK_GOLD;
                lk_fill(lk_bot, x - 1, y - 1, 17, 1, c);
                lk_fill(lk_bot, x - 1, y + 13, 17, 1, c);
                lk_fill(lk_bot, x - 1, y - 1, 1, 15, c);
                lk_fill(lk_bot, x + 15, y - 1, 1, 15, c);
            } else if (s->state == SS_ROBOT) {
                lk_fill(lk_bot, x, y, 4, 4, LK_RGB(255, 60, 50));
            }
        }
    }
    // speedo
    int kmh = (G.spd * 36) >> FX;
    int ang = (150 + 240 * lk_clamp(kmh, 0, 140) / 140) * 4096 / 360;
    int ca = lk_icos(ang), sa = lk_isin(ang);
    for (int o = -1; o <= 1; o++) {
        int ox = (-sa * o) >> 12, oy = (ca * o) >> 12;
        lk_line(lk_bot, 128 + ox, 100 + oy, 128 + ((ca * 25) >> 12), 100 + ((sa * 25) >> 12), LK_RGB(255, 70, 50));
    }
    lk_circle(lk_bot, 128, 100, 4, LK_RGB(200, 200, 205), 32);
    lk_circle(lk_bot, 128, 100, 2, LK_RGB(60, 60, 66), 32);
    sprintf(b, "%d", kmh);
    lk_text_c(lk_bot, LK_FONT_S, 128, 104, b, LK_WHITE);
    // right panel: clock, stage, rep, dents
    int mins = 360 + G.time * 840 / TOTAL_FR;
    sprintf(b, "%02d:%02d", mins / 60, mins % 60);
    lk_text_c(lk_bot, LK_FONT_L, 206, 57, b, (G.time > TOTAL_FR - 600 && ((G.frame >> 4) & 1)) ? LK_RED : LK_WHITE);
    const char *stn[3] = {LK_TR("MORNING RUSH"), LK_TR("MIDDAY"), LK_TR("EVENING RUSH")};
    lk_text_c(lk_bot, LK_FONT_S, 206, 81, stn[G.stage], LK_GOLD_L);
    lk_text(lk_bot, LK_FONT_S, 164, 97, "REP", LK_RGB(170, 170, 180));
    for (int i = 0; i < 5; i++) sheet_draw(lk_bot, &shIcons, i < G.rep ? 0 : 1, 0, 186 + i * 13, 96, 0);
    lk_text(lk_bot, LK_FONT_S, 164, 113, LK_TR("CAR"), LK_RGB(170, 170, 180));
    for (int i = 0; i < 3; i++) sheet_draw(lk_bot, &shIcons, i < 3 - G.dents ? 2 : 3, 0, 186 + i * 16, 112, 0);
    // drop-off button & hooter
    bool want = false;
    for (int i = 0; i < NSEATS; i++) if (seats[i].used && seats[i].state == SS_WANT) want = true;
    int ds = G.dropAnim ? 2 : (want ? (((G.frame >> 3) & 1) ? 1 : 0) : 0);
    if (want && !G.dropAnim) ds = 1;
    sheet_draw(lk_bot, &shDrop, ds, 0, 4, 134, 0);
    if (want && ((G.frame >> 3) & 1)) lk_text_ol(lk_bot, LK_FONT_S, 36, 122, LK_TR("SHORT LEFT!"), LK_GOLD_L, LK_BLACK);
    sheet_draw(lk_bot, &shHooter, G.hootAnim ? 1 : 0, 0, 100, 156, 0);
}

// ---------------------------------------------------------------- pause
static int pause_menu(void) {
    engine_stop();
    lk_music_volume(40);
    gx_dim_all(lk_top);
    gx_panel(lk_top, 58, 70, 140, 46, LK_GOLD);
    lk_text_ol(lk_top, LK_FONT_L, 128, 74, LK_TR("PAUSED"), LK_GOLD_L, LK_BLACK);
    lk_text_c(lk_top, LK_FONT_S, 128, 98, LK_TR("Take a breather, driver"), LK_WHITE);
    gx_dim_all(lk_bot);
    memcpy(pauseBot, lk_bot, sizeof(pauseBot));
    botForce = true;
    const char *items[] = {LK_TR("Resume"), LK_TR("Restart"), LK_TR("Quit to title")};
    LkMenu m = {0, 3, items, 48, 52, 160, 28, 10};
    lk_ui_select();
    while (1) {
        lk_input();
        int r = lk_menu_update(&m);
        if (lk_down & (KEY_START | KEY_B)) { lk_ui_back(); r = 0; }
        memcpy(lk_bot, pauseBot, sizeof(pauseBot));
        lk_text_ol(lk_bot, LK_FONT_L, 128, 14, LK_TR("PAUSED"), LK_GOLD_L, LK_BLACK);
        lk_menu_draw(lk_bot, &m);
        lk_present();
        if (r >= 0) {
            lk_music_volume(88);
            if (r == 0) engine_start();
            return r;
        }
    }
}

// ---------------------------------------------------------------- main loop
int game_run(GameResult *res, bool tutorial) {
    game_init(tutorial);
    irqSet(IRQ_VBLANK, vbl_count);
    irqEnable(IRQ_VBLANK);
    music_game();
    engine_start();
    update();
    render_top();
    render_bot();
    lk_fade_in(16);
    u32 lastV = vbls;
    while (1) {
        lk_input();
        if ((lk_down & KEY_START) && !G.ending) {
            int r = pause_menu();
            if (r == 1) {
                lk_fade_out(12);
                engine_stop();
                game_init(tutorial);
                music_game();
                engine_start();
                update();
                render_top();
                render_bot();
                lk_fade_in(12);
                lastV = vbls;
                continue;
            }
            if (r == 2) {
                lk_fade_out(16);
                engine_stop();
                lk_music_stop();
                return 1;
            }
            lk_input();
            lastV = vbls;
        }
        u32 now = vbls;
        int steps = (int)(now - lastV);
        lastV = now;
        if (steps < 1) steps = 1;
        if (steps > 3) steps = 3;
        bool done = false;
        for (int k = 0; k < steps && !done; k++) {
            update();
            if (G.ending && --G.ending == 0) done = true;
            lk_down = 0;           // edge-triggered input only counts once per rendered frame
            lk_tapped = false;
        }
        if (done) break;
        render_top();
        bool bot = render_bot();
        tr_present(bot);
    }
    engine_stop();
    lk_fade_out(20);
    lk_music_stop();
    memset(res, 0, sizeof(*res));
    res->fare = G.fare;
    res->rep = G.rep;
    res->bonusRep = G.rep * 25;
    res->wrecked = G.wrecked;
    res->bonusShift = G.wrecked ? 0 : 100;
    res->fines = G.fines;
    res->passengers = G.passengers;
    res->drops = G.drops;
    res->fulls = G.fulls;
    res->maxCombo = G.maxCombo;
    res->crashes = G.crashes;
    res->secs = G.time / 60;
    res->score = res->fare + res->bonusRep + res->bonusShift;
    return 0;
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_game_c(void) {
    for (unsigned i = 0; i < sizeof(hintText) / sizeof(hintText[0]); i++) hintText[i] = lk_tr(hintText[i]);
}
