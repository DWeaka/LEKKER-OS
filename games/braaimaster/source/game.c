// Lekker Braai Master - gameplay
#include "game.h"
#include <stdio.h>
#include <string.h>

const char *FOOD_NAME[NFOOD] = {"Boerewors", "Lamb chop", "Sosatie", "Mielie", "Braaibroodjie", "Pap"};
const int FOOD_PRICE[NFOOD] = {25, 30, 25, 15, 20, 12};
static const int FOOD_SIDES[NFOOD] = {2, 2, 2, 4, 2, 0};
static const int FOOD_RATE[NFOOD] = {78, 96, 86, 140, 92, 0};   // doneness units per second at normal heat

#define FBIT(x) (1 << (x))
#define ALLFOOD (FBIT(F_WORS) | FBIT(F_CHOP) | FBIT(F_SOSATIE) | FBIT(F_MIELIE) | FBIT(F_BROOD) | FBIT(F_PAP))
DayCfg DAYS[NDAYS] = {
    {"Saturday Lunch", "Day 1", "Wors and chops for the family.\nEasy does it!", 200, 150,
     FBIT(F_WORS) | FBIT(F_CHOP), 2, 3, 9, 13, 56, false, false, false, false},
    {"Sunday Family Braai", "Day 2", "New: mielies need 4 turns and\nthe pap pot needs stirring!", 300, 150,
     FBIT(F_WORS) | FBIT(F_CHOP) | FBIT(F_MIELIE) | FBIT(F_PAP), 2, 3, 8, 12, 54, false, true, false, false},
    {"Rugby Watch Party", "Day 3", "The fans want sosaties!\nRain may cool the fire...", 400, 165,
     FBIT(F_WORS) | FBIT(F_CHOP) | FBIT(F_MIELIE) | FBIT(F_PAP) | FBIT(F_SOSATIE), 3, 4, 7, 11, 52, false, true, true, false},
    {"Friday Night Braai", "Day 4", "Braaibroodjies under the stars.\nLoad shedding tonight!", 460, 165,
     ALLFOOD, 3, 4, 7, 10, 52, true, true, false, true},
    {"Heritage Day Bash", "Day 5", "The biggest braai of the year!\nAnything can happen.", 600, 180,
     ALLFOOD, 3, 4, 6, 9, 50, true, true, true, true},
};

// ---------------------------------------------------------------- state
typedef struct {
    bool used;
    u8 type, down, flipT, oldVis;
    s16 side[4];
    u16 acc;
    int smokeT;
    bool held, warned;
} Item;

enum { GS_NONE, GS_WALKIN, GS_WAIT, GS_HAPPY, GS_ANGRY };
typedef struct {
    u8 state, kind, n;
    u8 order[3], got[3], q[3];
    int x, tx, pat, patMax, t, sayT, nextSay;
    const char *say;
} Guest;

typedef struct { u8 type, q; } BoardItem;
typedef struct { bool used; u8 type, q, g, k; int x0, y0, x1, y1, t, T; } Flyer;
typedef struct { bool used; int x, y, t, T; char s[48]; u16 col; u8 scr; u8 big; } Popup;
enum { P_EMBER, P_SMOKE, P_DSMOKE, P_SPARK, P_STEAM, P_RAIN, P_SPLASH, P_PUFF };
typedef struct { bool used; s32 x, y, vx, vy; s16 life, max; u8 kind, scr; } Part;
typedef struct { int x, y, t; } BurnLog;

#define NPART 110
#define NFLY 6
#define NPOP 10

static Item grill[NSLOT];
static Guest guests[4];
static const int SLOTX[4] = {84, 132, 180, 228};
static BoardItem board[3];
static int boardN;
static Flyer flyers[NFLY];
static Popup pops[NPOP];
static Part parts[NPART];
static BurnLog blogs[3];

static int mode;
static const DayCfg *cfg;
static DayCfg partyCfg;
static int heat;              // 0..100 << 8
static int logBoostT;
static int logs, logRegen;
static int papProg, papPortions, stirSndT;   // papProg 0..1000
static int spoonAng;
static int timeLeft, elapsed, spawnT, hearts, money;
static RunResult res;
static int combo;
static bool nightMode, dark;
static int shedAt, shedT, rainAt, rainT, rainSndT;
static int bannerT;
static char banner1[40], banner2[48];
static u16 bannerCol;
static int tut;               // -1 none
static int tutT;
static int cursor, traySel;
static bool btnMode;
static int sayCool;
static int lastTickSec;
static int partyLevel;
static int endT;              // >0 day ending
static u32 tick;              // simulation ticks (60 Hz, real time)
static bool ending;

// dog
enum { DOG_LIE, DOG_ALERT, DOG_RUNOUT, DOG_PEEK, DOG_STEAL, DOG_RUNBACK, DOG_HAPPY };
static int dogState, dogT, dogTimer, dogFedT, dogY, peekY;
static bool dogHasFood;

// touch
enum { TM_NONE, TM_NEW, TM_ITEM, TM_RUB, TM_STIR, TM_PAP, TM_LOG };
static int tmode, tType, tSlot, tSx, tSy, tLx, tLy, tFrames, tMoved, rubAcc;

// cheap outlined text (4 passes instead of 9)
static void text_o(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 col, u16 ol) {
    int x = cx - lk_text_w(f, s) / 2;
    lk_text(fb, f, x + 1, y + 1, s, ol);
    lk_text(fb, f, x - 1, y, s, ol);
    lk_text(fb, f, x + 1, y - 1, s, ol);
    lk_text(fb, f, x, y, s, col);
}

// ---------------------------------------------------------------- helpers
static int stage_of(int d) {
    if (d < DONE_HALF) return 0;
    if (d < DONE_PERFECT) return 1;
    if (d < DONE_OVER) return 2;
    if (d < DONE_BURNT) return 3;
    return 4;
}

static int item_visible_stage(const Item *it) {
    int n = FOOD_SIDES[it->type];
    if (n == 2) return stage_of(it->side[1 - it->down]);
    int s = 0;
    for (int i = 0; i < n; i++) s += it->side[i];
    return stage_of(s / n);
}

static int item_quality(const Item *it) {
    int n = FOOD_SIDES[it->type], mn = 9999, mx = 0;
    for (int i = 0; i < n; i++) {
        if (it->side[i] < mn) mn = it->side[i];
        if (it->side[i] > mx) mx = it->side[i];
    }
    if (mx >= DONE_BURNT) return Q_BURNT;
    if (mn < DONE_PERFECT) return Q_RAW;
    if (mx > DONE_OVER) return Q_OVER;
    return Q_PERFECT;
}

static void slot_center(int s, int *x, int *y) {
    *x = SLOT_X0 + (s % NCOL) * SLOT_W + SLOT_W / 2;
    *y = SLOT_Y0 + (s / NCOL) * SLOT_H + SLOT_H / 2 - 2;
}

static int slot_at(int x, int y) {
    if (x < SLOT_X0 || y < SLOT_Y0) return -1;
    int c = (x - SLOT_X0) / SLOT_W, r = (y - SLOT_Y0) / SLOT_H;
    if (c < 0 || c >= NCOL || r < 0 || r >= NROW) return -1;
    return r * NCOL + c;
}

static bool in_rect(int x, int y, int rx, int ry, int rw, int rh) { return x >= rx && x < rx + rw && y >= ry && y < ry + rh; }
static bool in_grill(int x, int y) { return in_rect(x, y, GX, GY, GW, GH); }
static bool in_board(int x, int y) { return in_rect(x, y, BOARD_X - 4, BOARD_Y - 6, BOARD_W + 10, BOARD_H + 10); }
static bool in_bowl(int x, int y) { return in_rect(x, y, 0, BOWL_Y - 6, 48, 192 - BOWL_Y + 6); }
static bool in_pot(int x, int y) { return in_rect(x, y, POT_X, POT_Y, 52, 54); }
static bool in_logs(int x, int y) { return in_rect(x, y, LOGS_X, LOGS_Y - 2, 48, 46); }
static bool food_on(int f) { return (cfg->foods >> f) & 1; }

static void popup(int scr, int x, int y, const char *s, u16 col, int big) {
    int best = 0, bt = 1 << 30;
    for (int i = 0; i < NPOP; i++) {
        if (!pops[i].used) { best = i; break; }
        if (pops[i].t < bt) { bt = pops[i].t; best = i; }
    }
    Popup *p = &pops[best];
    p->used = true;
    p->x = x; p->y = y; p->t = 0; p->T = big ? 80 : 60;
    snprintf(p->s, sizeof p->s, "%s", s);
    p->col = col; p->scr = (u8)scr; p->big = (u8)big;
}

static void set_banner(const char *a, const char *b, u16 col, int frames) {
    snprintf(banner1, sizeof banner1, "%s", a);
    snprintf(banner2, sizeof banner2, "%s", b ? b : "");
    bannerCol = col;
    bannerT = frames;
}

static Part *part_new(int kind, int scr, int x, int y, int vx, int vy, int life) {
    for (int i = 0; i < NPART; i++) {
        if (!parts[i].used) {
            Part *p = &parts[i];
            p->used = true; p->kind = (u8)kind; p->scr = (u8)scr;
            p->x = x << 8; p->y = y << 8; p->vx = vx; p->vy = vy; p->life = p->max = (s16)life;
            return p;
        }
    }
    return 0;
}

static void say(Guest *g, const char *s, int frames) { g->say = s; g->sayT = frames; }

static int heat_pct(void) { return heat >> 8; }

static int heat_mul(int type) {   // 8.8 fixed
    int h = heat_pct();
    int m = 60 + h * 4;          // h=49 -> 256 (1.0x), h=100 -> 460 (1.8x), h=0 -> 0.23x
    if (type == F_BROOD) m = (m * m) >> 8;
    return m;
}

// ---------------------------------------------------------------- setup
static void make_party_cfg(void) {
    partyCfg.name = LK_TR("Party Mode");
    partyCfg.sub = LK_TR("Endless");
    partyCfg.tip = LK_TR("Keep the party going as long\nas you can!");
    partyCfg.target = 0;
    partyCfg.timeSec = 0;
    partyCfg.foods = ALLFOOD;
    partyCfg.maxOrder = 2;
    partyCfg.maxGuests = 3;
    partyCfg.spawnMin = 8;
    partyCfg.spawnMax = 12;
    partyCfg.patience = 54;
    partyCfg.night = false;
    partyCfg.dog = true;
    partyCfg.rain = true;
    partyCfg.shed = true;
}

static void reset_state(void) {
    memset(grill, 0, sizeof grill);
    memset(guests, 0, sizeof guests);
    memset(board, 0, sizeof board);
    memset(flyers, 0, sizeof flyers);
    memset(pops, 0, sizeof pops);
    memset(parts, 0, sizeof parts);
    memset(blogs, 0, sizeof blogs);
    memset(&res, 0, sizeof res);
    boardN = 0;
    heat = 62 << 8;
    logBoostT = 0;
    logs = 3; logRegen = 0;
    papProg = 0; papPortions = 0; stirSndT = 0; spoonAng = 0;
    hearts = 3; money = 0; combo = 0;
    elapsed = 0;
    timeLeft = cfg->timeSec * 60;
    spawnT = 120;
    nightMode = cfg->night;
    dark = false;
    shedAt = shedT = 0;
    rainAt = rainT = 0;
    rainSndT = 0;
    if (cfg->shed) shedAt = timeLeft * lk_rand_range(35, 60) / 100;
    if (cfg->rain) rainAt = timeLeft * lk_rand_range(45, 75) / 100;
    if (mode == MODE_PARTY) { shedAt = 0; rainAt = 0; }
    bannerT = 0;
    tut = (mode == 0 && !tutorial_done()) ? 0 : -1;
    tutT = 0;
    cursor = 4; traySel = 0; btnMode = false;
    sayCool = 0;
    lastTickSec = -1;
    partyLevel = 0;
    endT = 0; ending = false;
    dogState = DOG_LIE; dogT = 0; dogTimer = lk_rand_range(22, 34) * 60; dogFedT = 0; dogY = 150; peekY = 192;
    dogHasFood = false;
    tmode = TM_NONE;
    res.mode = mode;
#ifdef DEBUG_TEST
    timeLeft = 32 * 60;
    if (cfg->shed) shedAt = timeLeft * 75 / 100;
    if (cfg->rain) rainAt = timeLeft * 92 / 100;
    dogTimer = 5 * 60;
#endif
}

// ---------------------------------------------------------------- guests
static int pick_food(void) {
    for (;;) {
        int f = lk_rand_range(0, NFOOD - 1);
        if (!food_on(f)) continue;
        if (f == F_PAP && lk_rand_range(0, 2) != 0) continue;   // pap is a less common side
        return f;
    }
}

static void spawn_guest(void) {
    int active = 0;
    for (int i = 0; i < 4; i++) if (guests[i].state != GS_NONE) active++;
    if (active >= cfg->maxGuests) return;
    int freeSlots[4], nf = 0;
    for (int i = 0; i < 4; i++) if (guests[i].state == GS_NONE) freeSlots[nf++] = i;
    if (!nf) return;
    int s = freeSlots[lk_rand_range(0, nf - 1)];
    Guest *g = &guests[s];
    memset(g, 0, sizeof *g);
    g->state = GS_WALKIN;
    g->kind = (u8)lk_rand_range(0, 5);
    if (mode == 2 && lk_rand_range(0, 1)) g->kind = (u8)(4 + lk_rand_range(0, 1));   // rugby fans
    g->x = 300 + lk_rand_range(0, 30);
    g->tx = SLOTX[s];
    int n = 1;
    if (cfg->maxOrder >= 2 && lk_rand_range(0, 99) < 45) n = 2;
    if (n == 2 && cfg->maxOrder >= 3 && lk_rand_range(0, 99) < 30) n = 3;
    if (tut >= 0 && tut < 4) n = 1;
    g->n = (u8)n;
    for (int i = 0; i < n; i++) {
        g->order[i] = (u8)pick_food();
        if (tut >= 0 && tut < 4) g->order[i] = F_WORS;
    }
    // sort so equal items are grouped (nicer ticket)
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            if (g->order[j] < g->order[i]) { u8 t = g->order[i]; g->order[i] = g->order[j]; g->order[j] = t; }
    g->patMax = g->pat = (cfg->patience + 13 * (n - 1)) * 60;
#ifdef DEBUG_TEST
    if (mode == MODE_PARTY) g->patMax = g->pat = 9 * 60;
#endif
    g->nextSay = lk_rand_range(240, 480);
}

static void guest_pay(Guest *g) {
    int base = 0, tip = 0, perf = 0;
    for (int i = 0; i < g->n; i++) {
        int p = FOOD_PRICE[g->order[i]];
        if (g->q[i] == Q_PERFECT) { base += p; tip += 8; perf++; }
        else base += p * 7 / 10;
    }
    bool fast = g->pat * 2 > g->patMax;
    if (fast) tip += 10;
    combo++;
    if (combo >= 3) tip += lk_clamp(combo - 2, 0, 5) * 2;
    int total = base + tip;
    money += total;
    res.money = money;
    res.tips += tip;
    res.served++;
    res.perfect += perf;
    char buf[24];
    snprintf(buf, sizeof buf, "+R%d", total);
    popup(0, g->x, 112, buf, LK_GOLD_L, 1);
    const char *happyLines[] = {"Lekker!", "Ayoba!", "Sharp sharp!", LK_TR("Yoh, so good!"), "Baie dankie!", LK_TR("Now we're talking!")};
    if (perf == g->n && g->n > 0) say(g, perf > 1 ? LK_TR("Perfect, boet!") : "Lekker!", 90);
    else say(g, happyLines[lk_rand_range(0, 5)], 90);
    if (fast) popup(0, g->x, 98, LK_TR("Speedy tip!"), LK_RGB(140, 230, 140), 0);
    if (combo >= 3) {
        snprintf(buf, sizeof buf, LK_TR("Combo x%d"), combo);
        popup(0, 128, 40, buf, LK_GOLD, 1);
    }
    g->state = GS_HAPPY;
    g->t = 0;
    snd_vol(SND_KACHING, 120, lk_clamp(g->x / 2, 10, 118));
    snd_vol(SND_HAPPY, 100, lk_clamp(g->x / 2, 10, 118));
}

static void update_guests(void) {
    bool frozen = (tut >= 0 && tut < 4) || ending;
    for (int i = 0; i < 4; i++) {
        Guest *g = &guests[i];
        if (g->sayT > 0) g->sayT--;
        switch (g->state) {
        case GS_WALKIN:
            g->x -= 2;
            if (g->x <= g->tx) {
                g->x = g->tx;
                g->state = GS_WAIT;
                g->t = 0;
                const char *hi[] = {LK_TR("Howzit!"), LK_TR("Hey bru!"), "Hallo!", "Sawubona!", "Molo!", "Heita!"};
                say(g, hi[lk_rand_range(0, 5)], 60);
                snd_vol(SND_ARRIVE, 80, 100);
            }
            break;
        case GS_WAIT:
            g->t++;
            if (!frozen) g->pat--;
            if (g->pat * 10 < g->patMax * 3 && --g->nextSay <= 0 && g->sayT <= 0 && sayCool <= 0) {
                const char *grumble[] = {LK_TR("Eish, I'm starving!"), LK_TR("Hurry up, boet!"), LK_TR("Is it ready yet?"), LK_TR("Ag man, come on!"), LK_TR("My tummy's growling!")};
                say(g, grumble[lk_rand_range(0, 4)], 100);
                g->nextSay = lk_rand_range(300, 520);
                sayCool = 150;
            }
            if (g->pat <= 0) {
                g->state = GS_ANGRY;
                g->t = 0;
                say(g, LK_TR("Eish! I'm going home!"), 100);
                snd_vol(SND_EISH, 127, lk_clamp(g->x / 2, 10, 118));
                hearts--;
                combo = 0;
                res.angry++;
                popup(0, g->x, 100, "-1", LK_RED, 1);
            }
            break;
        case GS_HAPPY:
        case GS_ANGRY:
            g->t++;
            if (g->t > 50) g->x += (g->state == GS_ANGRY) ? 3 : 2;
            if (g->x > 290) g->state = GS_NONE;
            break;
        default:
            break;
        }
    }
    if (sayCool > 0) sayCool--;
}

// ---------------------------------------------------------------- board & flyers
static void board_remove(int i) {
    for (int k = i; k < boardN - 1; k++) board[k] = board[k + 1];
    boardN--;
}

static bool board_add(int type, int q) {
    if (boardN >= 3) return false;
    board[boardN].type = (u8)type;
    board[boardN].q = (u8)q;
    boardN++;
    return true;
}

static void board_pos(int i, int *x, int *y) {   // top-left of icon
    *x = BOARD_X + 13;
    *y = BOARD_Y + 14 + i * 23;
}

static void assign_board(void) {
    for (int b = 0; b < boardN; b++) {
        int type = board[b].type;
        int best = -1, bk = -1, bp = 1 << 30;
        for (int i = 0; i < 4; i++) {
            Guest *g = &guests[i];
            if (g->state != GS_WAIT) continue;
            for (int k = 0; k < g->n; k++) {
                if (g->order[k] == type && g->got[k] == 0) {
                    if (g->pat < bp) { bp = g->pat; best = i; bk = k; }
                    break;
                }
            }
        }
        if (best < 0) continue;
        int f = -1;
        for (int i = 0; i < NFLY; i++) if (!flyers[i].used) { f = i; break; }
        if (f < 0) return;
        Flyer *fl = &flyers[f];
        fl->used = true;
        fl->type = (u8)type;
        fl->q = board[b].q;
        fl->g = (u8)best;
        fl->k = (u8)bk;
        int bx, by;
        board_pos(b, &bx, &by);
        fl->x0 = bx; fl->y0 = by + 192;
        Guest *g = &guests[best];
        int th = g->n * 22 + 8;
        fl->x1 = g->x - 11;
        fl->y1 = 118 - th + 4 + bk * 22;
        fl->t = 0;
        fl->T = 34;
        g->got[bk] = 1;
        board_remove(b);
        b--;
    }
}

static void update_flyers(void) {
    for (int i = 0; i < NFLY; i++) {
        Flyer *f = &flyers[i];
        if (!f->used) continue;
        f->t++;
        if (f->t >= f->T) {
            f->used = false;
            Guest *g = &guests[f->g];
            if (g->state != GS_WAIT) {   // guest left: food goes back to the board
                board_add(f->type, f->q);
                continue;
            }
            g->got[f->k] = 2;
            g->q[f->k] = f->q;
            snd_vol(SND_COIN, 90, lk_clamp(g->x / 2, 10, 118));
            for (int k = 0; k < 6; k++)
                part_new(P_SPARK, 0, f->x1 + 11, f->y1 + 11, lk_rand_range(-300, 300), lk_rand_range(-400, 100), 20);
            bool done = true;
            for (int k = 0; k < g->n; k++) if (g->got[k] != 2) done = false;
            if (done) guest_pay(g);
        }
    }
}

static void flyer_pos(const Flyer *f, int *x, int *y) {
    int t = f->t * 256 / f->T;
    int e = t * (512 - t) / 256;   // ease out
    *x = f->x0 + ((f->x1 - f->x0) * e >> 8);
    *y = f->y0 + ((f->y1 - f->y0) * e >> 8);
}

// ---------------------------------------------------------------- actions
static void place_item(int type, int s) {
    Item *it = &grill[s];
    memset(it, 0, sizeof *it);
    it->used = true;
    it->type = (u8)type;
    it->down = 0;
    it->oldVis = 0;
    snd(SND_PLACE);
    int x, y;
    slot_center(s, &x, &y);
    for (int k = 0; k < 6; k++) part_new(P_STEAM, 1, x + lk_rand_range(-12, 12), y + lk_rand_range(-6, 6), lk_rand_range(-60, 60), lk_rand_range(-300, -120), 30);
    if (tut == 0 && type == F_WORS) { tut = 1; tutT = 0; }
}

static int nearest_free_slot(int x, int y) {
    int s = slot_at(x, y);
    if (s >= 0 && !grill[s].used) return s;
    int best = -1, bd = 1 << 30;
    for (int i = 0; i < NSLOT; i++) {
        if (grill[i].used) continue;
        int cx, cy;
        slot_center(i, &cx, &cy);
        int d = (cx - x) * (cx - x) + (cy - y) * (cy - y);
        if (d < bd) { bd = d; best = i; }
    }
    return best;
}

static void flip_item(int s) {
    Item *it = &grill[s];
    if (!it->used || it->flipT) return;
    it->oldVis = (u8)item_visible_stage(it);
    int n = FOOD_SIDES[it->type];
    it->down = (u8)((it->down + 1) % n);
    if (n == 2) it->oldVis = (u8)stage_of(it->side[it->down]);
    it->flipT = 14;
    it->warned = false;
    snd(SND_FLIP);
    if (tut == 1) { tut = 2; tutT = 0; }
}

static void add_heat(int amt256) {
    heat += amt256;
    if (heat > (100 << 8)) heat = 100 << 8;
    if (heat < 0) heat = 0;
}

static void serve_item(int s, int fromx, int fromy) {
    Item *it = &grill[s];
    int q = item_quality(it);
    if (q == Q_RAW) {
        snd(SND_REFUSE);
        popup(1, fromx, fromy - 10, LK_TR("Still raw!"), LK_RGB(255, 140, 140), 0);
        return;
    }
    if (q == Q_BURNT) {
        snd(SND_REFUSE);
        popup(1, fromx, fromy - 10, LK_TR("Burnt! Feed the dog"), LK_RGB(255, 140, 140), 0);
        return;
    }
    if (!board_add(it->type, q)) {
        snd(SND_REFUSE);
        popup(1, 229, 100, LK_TR("Board full!"), LK_RGB(255, 200, 120), 0);
        return;
    }
    it->used = false;
    snd_vol(SND_COIN, 70, 110);
    popup(1, 229, BOARD_Y + 4, q == Q_PERFECT ? LK_TR("Perfect!") : LK_TR("Overdone"), q == Q_PERFECT ? LK_GOLD_L : LK_RGB(230, 170, 120), 0);
    if (q == Q_PERFECT)
        for (int k = 0; k < 8; k++) part_new(P_SPARK, 1, 229, BOARD_Y + 40, lk_rand_range(-400, 400), lk_rand_range(-500, 100), 22);
    if (tut >= 1 && tut <= 3) { tut = 4; tutT = 0; }
}

static void feed_dog(int s) {
    Item *it = &grill[s];
    bool burnt = item_quality(it) == Q_BURNT;
    it->used = false;
    snd(SND_CHOMP);
    if (burnt) res.burnt++;
    popup(1, 24, BOWL_Y - 8, burnt ? LK_TR("Good boy!") : LK_TR("Dog's dinner!"), LK_RGB(255, 220, 150), 0);
    dogFedT = 30 * 60;
    if (dogState == DOG_LIE || dogState == DOG_HAPPY) { dogState = DOG_HAPPY; dogT = 0; }
    if (tut >= 1 && tut <= 3) { tut = 0; }
}

static void add_log(int x, int y) {
    if (logs <= 0) return;
    logs--;
    logBoostT = 70;
    snd(SND_LOG);
    snd(SND_WHOOSH);
    int k = 0;
    for (int i = 0; i < 3; i++) if (blogs[i].t < blogs[k].t) k = i;
    blogs[k].x = lk_clamp(x, GX + 16, GX + GW - 16);
    blogs[k].y = lk_clamp(y, GY + 8, GY + GH - 8);
    blogs[k].t = 600;
    for (int i = 0; i < 14; i++)
        part_new(P_EMBER, 1, blogs[k].x + lk_rand_range(-14, 14), blogs[k].y + lk_rand_range(-4, 4), lk_rand_range(-200, 200), lk_rand_range(-700, -250), lk_rand_range(30, 60));
    popup(1, blogs[k].x, blogs[k].y - 18, LK_TR("Whoosh!"), LK_RGB(255, 190, 90), 0);
}

static void pap_to_board(void) {
    if (papPortions <= 0) return;
    if (!board_add(F_PAP, Q_PERFECT)) {
        snd(SND_REFUSE);
        popup(1, 229, 100, LK_TR("Board full!"), LK_RGB(255, 200, 120), 0);
        return;
    }
    papPortions--;
    if (papPortions == 0) papProg = 0;
    snd_vol(SND_COIN, 70, 110);
}

static void stir(int amt) {
    if (papPortions > 0) return;
    papProg += amt;
    if (stirSndT <= 0) { snd_vol(SND_STIR, 90, 110); stirSndT = 14; }
    if (papProg >= 1000) {
        papProg = 1000;
        papPortions = 3;
        snd(SND_STAR);
        popup(1, 229, 30, LK_TR("Pap ready!"), LK_RGB(255, 255, 220), 0);
    }
}

// ---------------------------------------------------------------- dog
static void dog_steal(void) {
    dogHasFood = false;
    if (boardN > 0) {
        int pick = boardN - 1;
        for (int i = 0; i < boardN; i++) if (board[i].type == F_WORS) pick = i;
        char buf[40];
        snprintf(buf, sizeof buf, LK_TR("Jakkals took a %s!"), board[pick].type == F_WORS ? LK_TR("wors") : LK_TR("snack"));
        popup(1, 160, 120, buf, LK_RGB(255, 150, 120), 0);
        board_remove(pick);
        dogHasFood = true;
    } else {
        // grab whatever is on the closest grill corner
        static const int order[] = {11, 8, 10};
        for (int i = 0; i < 3; i++) {
            if (grill[order[i]].used) {
                grill[order[i]].used = false;
                popup(1, 160, 120, LK_TR("Jakkals stole from the grill!"), LK_RGB(255, 150, 120), 0);
                dogHasFood = true;
                break;
            }
        }
    }
    if (dogHasFood) { snd(SND_CHOMP); combo = 0; }
    else popup(1, 160, 120, LK_TR("Nothing to steal... *sniff*"), LK_RGB(230, 230, 230), 0);
}

static void update_dog(void) {
    dogT++;
    switch (dogState) {
    case DOG_LIE:
        if (dogFedT > 0) { dogFedT--; break; }
        if (!cfg->dog || ending || tut >= 0) break;
        if (--dogTimer <= 0) {
            dogState = DOG_ALERT; dogT = 0;
            snd(SND_BARK);
        }
        break;
    case DOG_HAPPY:
        if (dogFedT > 0) dogFedT--;
        if (dogT > 150) { dogState = DOG_LIE; dogT = 0; }
        break;
    case DOG_ALERT:
        if (dogT > 50) { dogState = DOG_RUNOUT; dogT = 0; }
        break;
    case DOG_RUNOUT:
        dogY += 2;
        if (dogY > 196) { dogState = DOG_PEEK; dogT = 0; peekY = 192; snd(SND_BARK); }
        break;
    case DOG_PEEK:
        if (peekY > 150) peekY -= 3;
        if (dogT > 220) { dogState = DOG_STEAL; dogT = 0; dog_steal(); }
        break;
    case DOG_STEAL:
        if (dogT > 50) { peekY += 3; }
        if (peekY >= 192) { dogState = DOG_RUNBACK; dogT = 0; dogY = 196; }
        break;
    case DOG_RUNBACK:
        if (peekY < 192) { peekY += 4; break; }
        dogY -= 2;
        if (dogY <= 150) {
            dogY = 150;
            dogState = DOG_LIE; dogT = 0;
            dogTimer = lk_rand_range(26, 42) * 60;
            dogHasFood = false;
        }
        break;
    }
}

static bool dog_shoo_check(int x, int y) {
    if ((dogState == DOG_PEEK) && in_rect(x, y, 202, peekY - 4, 54, 196 - peekY)) {
        snd(SND_YELP);
        popup(1, 200, peekY - 12, "Voertsek, Jakkals!", LK_RGB(255, 230, 160), 0);
        dogState = DOG_RUNBACK; dogT = 0; dogY = 196;
        return true;
    }
    return false;
}

// ---------------------------------------------------------------- events
static void update_events(void) {
    // rain
    if (rainAt > 0 && timeLeft <= rainAt && rainT == 0 && !ending) {
        rainAt = 0;
        rainT = 14 * 60;
        set_banner(LK_TR("Eish, it's raining!"), LK_TR("Keep that fire going!"), LK_RGB(170, 210, 255), 150);
        snd(SND_RAIN);
    }
    if (rainT > 0) {
        rainT--;
        for (int k = 0; k < 3; k++) part_new(P_RAIN, 0, lk_rand_range(0, 270), lk_rand_range(-10, 150), -180, 1500, 26);
        if ((tick & 7) == 0) {
            Part *p = part_new(P_SPLASH, 1, lk_rand_range(GX + 4, GX + GW - 4), lk_rand_range(GY + 4, GY + GH - 4), 0, -120, 22);
            (void)p;
        }
        if (--rainSndT <= 0) { snd_vol(lk_rand_range(0, 2) ? SND_TSS : SND_RAIN, 70, lk_rand_range(30, 100)); rainSndT = lk_rand_range(40, 80); }
        if (rainT == 0) set_banner(LK_TR("The rain stopped"), LK_TR("Sharp, back to braaing!"), LK_GOLD_L, 100);
    }
    // load shedding
    if (shedAt > 0 && timeLeft <= shedAt && !dark && !ending) {
        shedAt = 0;
        dark = true;
        shedT = 22 * 60;
        snd(SND_CLUNK);
        set_banner(LK_TR("LOAD SHEDDING!"), LK_TR("Cook by the glow of the coals!"), LK_RGB(255, 190, 90), 170);
    }
    if (dark) {
        if (--shedT <= 0) {
            dark = false;
            snd(SND_POWERON);
            set_banner(LK_TR("Power's back!"), "Ayoba!", LK_RGB(255, 240, 150), 120);
        }
    }
}

// ---------------------------------------------------------------- cooking
static void update_items(void) {
    int cooking = 0;
    for (int s = 0; s < NSLOT; s++) {
        Item *it = &grill[s];
        if (!it->used) continue;
        if (it->flipT) it->flipT--;
        bool lifted = (tmode == TM_ITEM && tSlot == s && tMoved);
        if (lifted) continue;
        cooking++;
        int rate = FOOD_RATE[it->type] * heat_mul(it->type) / 60;   // per frame << 8
        int d = it->side[it->down];
        int tot = it->acc + rate;
        it->acc = (u16)(tot & 255);
        it->side[it->down] = (s16)lk_clamp(d + (tot >> 8), 0, 1100);
        int nd = it->side[it->down];
        int x, y;
        slot_center(s, &x, &y);
        if (nd >= DONE_OVER && (tick + s * 7) % (nd >= DONE_BURNT ? 6 : 16) == 0)
            part_new(nd >= DONE_BURNT ? P_DSMOKE : P_SMOKE, 1, x + lk_rand_range(-12, 12), y + lk_rand_range(-6, 6), lk_rand_range(-60, 60), lk_rand_range(-260, -140), 50);
        else if ((tick + s * 5) % 9 == 0)
            part_new(P_SPARK, 1, x + lk_rand_range(-14, 14), y + lk_rand_range(-8, 8), lk_rand_range(-120, 120), lk_rand_range(-300, -100), 10);
        if (d < DONE_BURNT && nd >= DONE_BURNT) {
            snd(SND_BURN);
            popup(1, x, y - 16, LK_TR("Burnt!"), LK_RGB(255, 120, 100), 0);
            for (int k = 0; k < 8; k++) part_new(P_DSMOKE, 1, x + lk_rand_range(-14, 14), y + lk_rand_range(-8, 8), lk_rand_range(-100, 100), lk_rand_range(-300, -100), 60);
        }
    }
    sizzle_set(cooking ? lk_clamp(26 + cooking * 9 + heat_pct() / 4, 0, 100) : 0);
    // tutorial progression on doneness
    if (tut == 2) {
        for (int s = 0; s < NSLOT; s++)
            if (grill[s].used && item_quality(&grill[s]) == Q_PERFECT) { tut = 3; tutT = 0; }
    }
}

static void update_heat(void) {
    int decay = 7 + (rainT > 0 ? 12 : 0);   // per frame, 8.8 percent  (~2.1%/s, +5%/s in rain)
    if (mode == MODE_PARTY) decay += partyLevel;
    if (tut >= 0 && tut < 4) decay = 4;
    add_heat(-decay);
    if (logBoostT > 0) { logBoostT--; add_heat(110); }
    for (int i = 0; i < 3; i++) if (blogs[i].t > 0) blogs[i].t--;
    if (++logRegen >= 12 * 60) { logRegen = 0; if (logs < 5) logs++; }
    // embers rising from the coals
    int hp = heat_pct();
    int every = hp > 70 ? 2 : hp > 30 ? 4 : 9;
    if ((tick % every) == 0)
        part_new(P_EMBER, 1, lk_rand_range(GX + 4, GX + GW - 4), lk_rand_range(GY + 6, GY + GH - 4), lk_rand_range(-90, 90), lk_rand_range(-420, -150), lk_rand_range(25, 55));
    if (stirSndT > 0) stirSndT--;
}

static void update_parts(void) {
    for (int i = 0; i < NPART; i++) {
        Part *p = &parts[i];
        if (!p->used) continue;
        p->x += p->vx;
        p->y += p->vy;
        if (p->kind == P_SMOKE || p->kind == P_DSMOKE || p->kind == P_STEAM) { p->vx += lk_rand_range(-8, 8); p->vy = p->vy * 63 / 64; }
        if (p->kind == P_EMBER) p->vx += lk_rand_range(-20, 20);
        if (p->kind == P_SPARK) p->vy += 25;
        if (--p->life <= 0) p->used = false;
    }
    for (int i = 0; i < NPOP; i++) {
        if (!pops[i].used) continue;
        if (++pops[i].t >= pops[i].T) pops[i].used = false;
    }
}

// ---------------------------------------------------------------- input
static void handle_touch(void) {
    if (lk_tapped) {
        btnMode = false;
        int x = lk_tx, y = lk_ty;
        tSx = tLx = x; tSy = tLy = y; tFrames = 0; tMoved = 0; rubAcc = 0;
        tmode = TM_NONE;
        if (dog_shoo_check(x, y)) return;
        if (x < TRAY_X + TRAY_W + 1 && y >= TRAY_Y0 && y < TRAY_Y0 + 5 * TRAY_H) {
            int t = (y - TRAY_Y0) / TRAY_H;
            if (food_on(t)) { tmode = TM_NEW; tType = t; traySel = t; }
            else { popup(1, 24, TRAY_Y0 + t * TRAY_H + 14, LK_TR("Locked"), LK_GREY, 0); snd(SND_REFUSE); }
        } else if (in_grill(x, y)) {
            int s = slot_at(x, y);
            if (s >= 0 && grill[s].used) { tmode = TM_ITEM; tSlot = s; cursor = s; }
            else tmode = TM_RUB;
        } else if (in_pot(x, y)) {
            if (!food_on(F_PAP)) { popup(1, 229, 30, LK_TR("Not today"), LK_GREY, 0); }
            else if (papPortions > 0) tmode = TM_PAP;
            else { tmode = TM_STIR; stir(45); }
        } else if (in_logs(x, y) && logs > 0) {
            tmode = TM_LOG;
        }
        return;
    }
    if (lk_touching && tmode != TM_NONE) {
        int x = lk_tx, y = lk_ty;
        int dx = x - tLx, dy = y - tLy;
        int dist = LK_ABS(dx) + LK_ABS(dy);
        tFrames++;
        if (LK_ABS(x - tSx) + LK_ABS(y - tSy) > 7) tMoved = 1;
        if (tmode == TM_RUB && in_grill(x, y)) {
            rubAcc += dist;
            if (dist > 0) add_heat(dist * 14);
            if (dist > 3 && (tick & 1)) part_new(P_EMBER, 1, x + lk_rand_range(-6, 6), y + lk_rand_range(-4, 4), lk_rand_range(-200, 200), lk_rand_range(-500, -200), 30);
            if (rubAcc > 90) { rubAcc = 0; snd_vol(SND_WHOOSH, 70, 64); }
        }
        if (tmode == TM_STIR && in_pot(x, y)) {
            stir(dist * 3);
            spoonAng += dist * 24;
        }
        tLx = x; tLy = y;
        return;
    }
    if (lk_released && tmode != TM_NONE) {
        int x = lk_tx, y = lk_ty;
        switch (tmode) {
        case TM_NEW:
            if (in_grill(x, y)) {
                int s = nearest_free_slot(x, y);
                if (s >= 0) place_item(tType, s);
                else { popup(1, 126, 100, LK_TR("Grill is full!"), LK_RGB(255, 200, 120), 0); snd(SND_REFUSE); }
            }
            break;
        case TM_ITEM:
            if (!tMoved && tFrames < 40) {
                flip_item(tSlot);
            } else if (tMoved) {
                if (in_board(x, y)) serve_item(tSlot, x, y);
                else if (in_bowl(x, y) || x < TRAY_X + TRAY_W) feed_dog(tSlot);
                else if (in_grill(x, y)) {
                    int s = slot_at(x, y);
                    if (s >= 0 && !grill[s].used) { grill[s] = grill[tSlot]; grill[tSlot].used = false; cursor = s; }
                }
            }
            break;
        case TM_PAP:
            if (in_board(x, y)) pap_to_board();
            break;
        case TM_LOG:
            if (in_grill(x, y)) add_log(x, y);
            break;
        case TM_STIR:
            break;
        default:
            break;
        }
        tmode = TM_NONE;
    }
}

static void handle_buttons(void) {
    u32 d = lk_down;
    if (d & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT | KEY_A | KEY_B | KEY_X | KEY_Y | KEY_L | KEY_R)) btnMode = true;
    int c = cursor % NCOL, r = cursor / NCOL;
    if (d & KEY_LEFT) c = (c + NCOL - 1) % NCOL;
    if (d & KEY_RIGHT) c = (c + 1) % NCOL;
    if (d & KEY_UP) r = (r + NROW - 1) % NROW;
    if (d & KEY_DOWN) r = (r + 1) % NROW;
    cursor = r * NCOL + c;
    if (d & (KEY_L | KEY_R)) {
        int dir = (d & KEY_R) ? 1 : -1;
        for (int k = 0; k < NGRILLFOOD; k++) {
            traySel = (traySel + dir + NGRILLFOOD) % NGRILLFOOD;
            if (food_on(traySel)) break;
        }
        lk_ui_move();
    }
    if (!food_on(traySel)) traySel = 0;
    int x, y;
    slot_center(cursor, &x, &y);
    if (d & KEY_A) {
        if (grill[cursor].used) flip_item(cursor);
        else place_item(traySel, cursor);
    }
    if ((d & KEY_B) && grill[cursor].used) {
        if (item_quality(&grill[cursor]) == Q_BURNT) feed_dog(cursor);
        else serve_item(cursor, x, y);
    }
    if (d & KEY_X) {
        if (logs > 0) add_log(x, y);
        else { snd(SND_REFUSE); popup(1, 229, 160, LK_TR("No logs"), LK_GREY, 0); }
    }
    if ((d & KEY_Y) && food_on(F_PAP)) {
        if (papPortions > 0) pap_to_board();
        else { stir(110); spoonAng += 900; }
    }
    if ((d & KEY_SELECT) && dogState == DOG_PEEK) dog_shoo_check(229, 180);
}

// ---------------------------------------------------------------- drawing: top screen
static int guest_frame(const Guest *g) {
    if (g->state == GS_HAPPY) return 1;
    if (g->state == GS_ANGRY) return 2;
    if (g->state == GS_WAIT && g->pat * 10 < g->patMax * 3) return 2;
    if (g->state == GS_WALKIN || (g->state != GS_WAIT && g->t > 50)) return ((tick >> 3) & 1) ? 3 : 0;
    return 0;
}

static void draw_say(int x, int y, const char *s) {
    int w = lk_text_w(LK_FONT_S, s) + 10;
    int bx = lk_clamp(x - w / 2, 2, 254 - w);
    lk_round_rect(lk_top, bx, y, w, 15, 6, LK_WHITE, 32);
    lk_round_rect(lk_top, bx, y + 14, w, 1, 0, LK_RGB(120, 100, 80), 32);
    for (int i = 0; i < 4; i++) lk_fill(lk_top, lk_clamp(x, bx + 6, bx + w - 8) - i + 2, y + 15 + i, 1 + 0, 1, LK_WHITE);
    lk_text(lk_top, LK_FONT_S, bx + 5, y + 1, s, LK_RGB(50, 34, 24));
}

static void draw_top(void) {
    const LkImage *bg = dark ? &imTopDark : (nightMode ? &imTopNight : &imTopDay);
    copy_full(lk_top, bg);
    u16 tcol = LK_RGB(8, 12, 36);
    int tamt = dark ? 20 : 0;
    // dog
    if (dogState == DOG_LIE || dogState == DOG_ALERT || dogState == DOG_RUNOUT || dogState == DOG_RUNBACK || dogState == DOG_HAPPY) {
        int fr = 0, dx = 2, dy = dogY;
        if (dogState == DOG_ALERT || dogState == DOG_HAPPY) fr = 1 + ((tick >> 3) & 1);
        if (dogState == DOG_RUNOUT || dogState == DOG_RUNBACK) { fr = 3 + ((tick >> 2) & 1); dx = 2 + (dogY - 150) / 3; }
        if (dogState == DOG_LIE && dogFedT > 0) fr = 1 + ((tick >> 4) & 1);
        if (dogY < 192) blit_cell_tint(lk_top, &imDog, 0, fr * 34, 48, 34, dx, dy, 0, tcol, tamt);
        if (dogState == DOG_ALERT) {
            lk_round_rect(lk_top, dx + 6, dy - 16, 14, 14, 7, LK_WHITE, 32);
            lk_text_c(lk_top, LK_FONT_M, dx + 13, dy - 17, "!", LK_RED);
        }
    }
    // guests
    for (int i = 0; i < 4; i++) {
        Guest *g = &guests[i];
        if (g->state == GS_NONE) continue;
        int fr = guest_frame(g);
        int bob = 0;
        if (g->state == GS_WALKIN || g->t > 50) bob = ((tick >> 2) & 1);
        if (g->state == GS_HAPPY && g->t < 50) bob = -((LK_ABS(lk_isin(g->t * 160)) * 6) >> 12);
        if (g->state == GS_ANGRY && g->t < 50) bob = (g->t & 2) ? 1 : -1;
        int gx = g->x - 18, gy = 124 + bob;
        if (gx > -36 && gx < 256)
            blit_cell_tint(lk_top, &imGuests, (fr) * 36, g->kind * 62, 36, 62, gx, gy, 0, tcol, tamt);
    }
    // tickets
    for (int i = 0; i < 4; i++) {
        Guest *g = &guests[i];
        if (g->state != GS_WAIT) continue;
        int th = g->n * 22 + 8;
        int tx = g->x - 14, ty = 118 - th;
        int shake = (g->pat * 10 < g->patMax * 2) ? (((tick >> 1) & 1) ? 1 : -1) : 0;
        tx += shake;
        ticket(lk_top, tx, ty, 28, th);
        for (int k = 0; k < g->n; k++) {
            int ix = tx + 3, iy = ty + 5 + k * 22;
            bool flyingHere = false;
            for (int f = 0; f < NFLY; f++) if (flyers[f].used && flyers[f].g == i && flyers[f].k == k) flyingHere = true;
            if (g->got[k] == 2) {
                draw_food_icon(lk_top, g->order[k], ix, iy);
                lk_round_rect(lk_top, ix + 10, iy + 9, 12, 12, 6, LK_GREEN, 32);
                lk_line(lk_top, ix + 13, iy + 15, ix + 15, iy + 17, LK_WHITE);
                lk_line(lk_top, ix + 15, iy + 17, ix + 19, iy + 12, LK_WHITE);
                lk_line(lk_top, ix + 13, iy + 14, ix + 15, iy + 16, LK_WHITE);
                lk_line(lk_top, ix + 15, iy + 16, ix + 19, iy + 11, LK_WHITE);
            } else if (!flyingHere) {
                draw_food_icon(lk_top, g->order[k], ix, iy);
            }
        }
        // patience bar
        int pw = 26 * g->pat / g->patMax;
        u16 pc = g->pat * 2 > g->patMax ? LK_RGB(60, 200, 80) : (g->pat * 10 > g->patMax * 3 ? LK_GOLD : LK_RED);
        lk_fill(lk_top, tx + 1, 119, 26, 4, LK_RGB(40, 30, 24));
        lk_fill(lk_top, tx + 1, 120, pw, 2, pc);
    }
    // speech
    for (int i = 0; i < 4; i++) {
        Guest *g = &guests[i];
        if (g->state == GS_NONE || g->sayT <= 0 || !g->say) continue;
        int y = (g->state == GS_WAIT) ? 118 - (g->n * 22 + 8) - 18 : 100;
        draw_say(g->x, y, g->say);
    }
    // flyers on top
    for (int i = 0; i < NFLY; i++) {
        if (!flyers[i].used) continue;
        int x, y;
        flyer_pos(&flyers[i], &x, &y);
        if (y < 192) draw_food_icon(lk_top, flyers[i].type, x, y);
    }
    // particles (top)
    for (int i = 0; i < NPART; i++) {
        Part *p = &parts[i];
        if (!p->used || p->scr != 0) continue;
        int x = p->x >> 8, y = p->y >> 8;
        if (p->kind == P_RAIN) lk_line(lk_top, x, y, x - 1, y + 6, dark ? LK_RGB(70, 80, 110) : LK_RGB(190, 210, 240));
        else if (p->kind == P_SPARK) lk_fill(lk_top, x, y, 2, 2, (p->life & 2) ? LK_GOLD_L : LK_WHITE);
    }
    // popups (top)
    for (int i = 0; i < NPOP; i++) {
        Popup *p = &pops[i];
        if (!p->used || p->scr != 0) continue;
        int y = p->y - p->t / 2;
        text_o(lk_top, p->big ? LK_FONT_M : LK_FONT_S, lk_clamp(p->x, 30, 226), y, p->s, p->col, LK_BLACK);
    }
    // HUD
    blit_rect(lk_top, &imHud, 0, 0, 256, 18, 0, 0);
    for (int i = 0; i < 3; i++) draw_heart(lk_top, i < hearts, 3 + i * 12, 4);
    char buf[40];
    if (mode == MODE_PARTY) snprintf(buf, sizeof buf, LK_TR("PARTY Lv%d"), partyLevel + 1);
    else snprintf(buf, sizeof buf, LK_TR("DAY %d"), mode + 1);
    lk_text_sh(lk_top, LK_FONT_S, 42, 2, buf, LK_GOLD_L, LK_GREEN_D);
    int secs = (mode == MODE_PARTY ? elapsed : timeLeft + 59) / 60;
    snprintf(buf, sizeof buf, "%d:%02d", secs / 60, secs % 60);
    u16 cc = (mode != MODE_PARTY && secs <= 10 && (tick & 16)) ? LK_RED : LK_WHITE;
    lk_text_csh(lk_top, LK_FONT_M, 128, 0, buf, cc, LK_BLACK);
    if (mode == MODE_PARTY) snprintf(buf, sizeof buf, "R%d", money);
    else snprintf(buf, sizeof buf, "R%d/%d", money, cfg->target);
    int w = lk_text_w(LK_FONT_M, buf);
    u16 mc = (mode != MODE_PARTY && money >= cfg->target) ? LK_RGB(140, 255, 140) : LK_GOLD_L;
    lk_text_sh(lk_top, LK_FONT_M, 252 - w, 0, buf, mc, LK_BLACK);
    // target progress line
    if (mode != MODE_PARTY) {
        int pw = lk_clamp(money * 256 / (cfg->target * 2), 0, 256);
        lk_fill(lk_top, 0, 17, pw, 1, LK_RGB(140, 255, 140));
        lk_fill(lk_top, 128, 16, 1, 2, LK_WHITE);
    }
    // banner
    if (bannerT > 0) {
        int y = 46;
        lk_round_rect(lk_top, 20, y, 216, banner2[0] ? 40 : 24, 6, LK_RGB(16, 34, 22), 32);
        lk_fill(lk_top, 26, y, 204, 1, LK_GOLD);
        text_o(lk_top, LK_FONT_M, 128, y + 3, banner1, bannerCol, LK_BLACK);
        if (banner2[0]) text_o(lk_top, LK_FONT_S, 128, y + 22, banner2, LK_WHITE, LK_BLACK);
    }
    // tutorial hint
    if (tut >= 0 && tut <= 4) {
        const char *hints[] = {
            LK_TR("Drag a BOEREWORS from the tray onto the grill!"),
            LK_TR("Only the bottom cooks. When the bar under it turns GOLD, TAP it to flip!"),
            LK_TR("Lekker! Now cook the other side until golden too..."),
            LK_TR("Both sides golden! Drag it onto the SERVE board."),
            LK_TR("Sharp! Keep the fire hot: drag a log onto the coals or rub the coals fast."),
        };
        const char *h = hints[tut];
        bool burnt = false;
        for (int s = 0; s < NSLOT; s++) if (grill[s].used && item_quality(&grill[s]) == Q_BURNT) burnt = true;
        if (burnt && tut < 4) h = LK_TR("Oops, it burnt! Drag it to the dog bowl and try again.");
        lk_round_rect(lk_top, 6, 21, 244, 30, 6, LK_RGB(255, 248, 225), 32);
        lk_fill(lk_top, 6, 50, 244, 1, LK_GOLD);
        lk_text_wrap(lk_top, LK_FONT_S, 12, 23, 232, h, LK_RGB(60, 36, 20), 13);
    }
}

// ---------------------------------------------------------------- drawing: bottom screen
static void draw_meter(int s, int x, int y) {
    Item *it = &grill[s];
    int n = FOOD_SIDES[it->type];
    int bx = x - 14, by = y + 17;
    lk_fill(lk_bot, bx - 1, by - 1, 30, 6, LK_RGB(20, 14, 12));
    // zones (0..1000 -> 0..28)
    lk_fill(lk_bot, bx, by, 15, 4, LK_RGB(220, 110, 120));
    lk_fill(lk_bot, bx + 15, by, 8, 4, LK_GOLD);
    lk_fill(lk_bot, bx + 23, by, 5, 4, LK_RGB(130, 70, 36));
    int d = lk_clamp(it->side[it->down], 0, 1000);
    int mx = bx + d * 28 / 1000;
    lk_fill(lk_bot, mx - 1, by - 2, 3, 8, LK_BLACK);
    lk_fill(lk_bot, mx, by - 1, 1, 6, LK_WHITE);
    // side pips
    for (int i = 0; i < n; i++) {
        int st = stage_of(it->side[i]);
        u16 c = st <= 1 ? LK_RGB(220, 110, 120) : st == 2 ? LK_GOLD : st == 3 ? LK_RGB(130, 70, 36) : LK_BLACK;
        int px = x - n * 3 + i * 6;
        lk_fill(lk_bot, px, by + 6, 4, 3, LK_RGB(20, 14, 12));
        lk_fill(lk_bot, px + 1, by + 6, 2, 2, c);
        if (i == it->down) lk_fill(lk_bot, px, by + 9, 4, 1, LK_WHITE);
    }
}

static void draw_item(int s, int x, int y, bool lifted) {
    Item *it = &grill[s];
    int st = item_visible_stage(it);
    if (it->flipT && !lifted) {
        int t = 14 - it->flipT;            // 0..13
        int half = 7;
        int sc = (t < half) ? (half - t) * 256 / half : (t - half + 1) * 256 / half;
        int stage = (t < half) ? it->oldVis : st;
        int hop = (lk_isin(t * 4096 / 28) * 9) >> 12;
        int dh = lk_clamp(42 * sc / 256, 2, 42);
        lk_blit_scaled(lk_bot, &imFood, stage * 46, it->type * 42, 46, 42, x - 23, y - 21 - hop + (42 - dh) / 2, 46, dh, t < half ? 0 : LK_FLIPY);
        return;
    }
    if (lifted) {
        draw_food(lk_bot, it->type, st, x, y);
        return;
    }
    draw_food(lk_bot, it->type, st, x, y);
    int q = item_quality(it);
    if (q == Q_PERFECT) {
        int ph = (tick + s * 13) % 40;
        if (ph < 16) lk_blit_ex(lk_bot, &imSparkle, (ph < 8 ? 0 : 11), 0, 11, 11, x + 8 - (s % 3) * 6, y - 18 + (s % 2) * 6, 0);
    }
    draw_meter(s, x, y);
    // flip cue
    int dn = it->side[it->down];
    int n = FOOD_SIDES[it->type];
    bool otherRaw = false;
    for (int i = 0; i < n; i++) if (i != it->down && it->side[i] < DONE_PERFECT) otherRaw = true;
    if (dn >= DONE_PERFECT && dn < DONE_BURNT && otherRaw && (tick & 16))
        text_o(lk_bot, LK_FONT_S, x, y - 24, LK_TR("FLIP!"), LK_GOLD_L, LK_BLACK);
    else if (q == Q_PERFECT && (tick & 32))
        text_o(lk_bot, LK_FONT_S, x, y - 24, LK_TR("READY"), LK_RGB(150, 255, 150), LK_BLACK);
}

static void draw_bottom(void) {
    const LkImage *bg = dark ? &imBotDark : (nightMode ? &imBotNight : &imBotDay);
    int hp = heat_pct();
    int lvl = hp < 30 ? 0 : hp < 70 ? 1 : 2;
    int fr = ((tick / 12) & 1);
    copy_bot_with_coals(lk_bot, bg, lvl * 2 + fr);
    u16 tcol = LK_RGB(6, 6, 16);
    int tamt = dark ? 18 : 0;
    // burning logs + flames
    for (int i = 0; i < 3; i++) {
        BurnLog *b = &blogs[i];
        if (b->t <= 0) continue;
        lk_blit_ex(lk_bot, &imLogs, 0, 11, 30, 11, b->x - 15, b->y - 5, 0);
        if (b->t > 420) {
            int f = (tick >> 2) % 3;
            lk_blit_ex(lk_bot, &imFlames, f * 20, 0, 20, 28, b->x - 18, b->y - 26, 0);
            lk_blit_ex(lk_bot, &imFlames, ((f + 1) % 3) * 20, 0, 20, 28, b->x - 2, b->y - 28, LK_FLIPX);
        } else if ((tick + i * 5) % 8 == 0) {
            part_new(P_EMBER, 1, b->x + lk_rand_range(-10, 10), b->y, lk_rand_range(-80, 80), -300, 30);
        }
    }
    // embers (under food)
    for (int i = 0; i < NPART; i++) {
        Part *p = &parts[i];
        if (!p->used || p->scr != 1 || p->kind != P_EMBER) continue;
        int x = p->x >> 8, y = p->y >> 8;
        u16 c = (p->life > p->max / 2) ? LK_RGB(255, 210, 90) : LK_RGB(255, 120, 40);
        lk_fill(lk_bot, x, y, (p->life & 4) ? 2 : 1, (p->life & 4) ? 2 : 1, c);
    }
    // rain splashes on coals
    for (int i = 0; i < NPART; i++) {
        Part *p = &parts[i];
        if (!p->used || p->kind != P_SPLASH) continue;
        int x = p->x >> 8, y = p->y >> 8, r = (p->max - p->life) / 5 + 1;
        lk_circle(lk_bot, x, y, r, LK_RGB(220, 230, 240), 10);
    }
    // grill items
    for (int s = 0; s < NSLOT; s++) {
        if (!grill[s].used) continue;
        if (tmode == TM_ITEM && tSlot == s && tMoved) continue;
        int x, y;
        slot_center(s, &x, &y);
        draw_item(s, x, y, false);
    }
    // smoke/steam/sparks
    for (int i = 0; i < NPART; i++) {
        Part *p = &parts[i];
        if (!p->used || p->scr != 1) continue;
        int x = p->x >> 8, y = p->y >> 8;
        int age = p->max - p->life;
        switch (p->kind) {
        case P_SMOKE:
            lk_circle(lk_bot, x, y, lk_clamp(2 + age / 8, 2, 6), LK_RGB(200, 200, 200), lk_clamp(p->life / 3, 2, 12));
            break;
        case P_DSMOKE:
            lk_circle(lk_bot, x, y, lk_clamp(2 + age / 6, 2, 7), LK_RGB(40, 36, 34), lk_clamp(p->life / 2, 3, 18));
            break;
        case P_STEAM:
            lk_circle(lk_bot, x, y, 1 + age / 6, LK_WHITE, lk_clamp(p->life / 2, 2, 12));
            break;
        case P_SPARK:
            lk_fill(lk_bot, x, y, 1, 1, (p->life & 2) ? LK_GOLD_L : LK_WHITE);
            break;
        default:
            break;
        }
    }
    // tray
    for (int t = 0; t < NGRILLFOOD; t++) {
        int ty = TRAY_Y0 + t * TRAY_H;
        if (food_on(t)) {
            blit_cell_tint(lk_bot, &imTray, t * 44, 0, 44, 30, TRAY_X + 1, ty, 0, tcol, tamt);
            if (btnMode && t == traySel) {
                lk_round_rect(lk_bot, 2, ty - 1, 44, 2, 0, LK_GOLD, 32);
                lk_round_rect(lk_bot, 2, ty + 29, 44, 2, 0, LK_GOLD, 32);
                lk_fill(lk_bot, 2, ty - 1, 2, 32, LK_GOLD);
                lk_fill(lk_bot, 44, ty - 1, 2, 32, LK_GOLD);
            }
        } else {
            lk_blit(lk_bot, &imLock, 18, ty + 8);
        }
    }
    // pap pot
    if (food_on(F_PAP)) {
        int ps = papPortions > 0 ? 3 : (papProg < 350 ? 1 : 2);
        blit_cell_tint(lk_bot, &imPot, ps * 52, 0, 52, 52, POT_X, POT_Y, 0, tcol, tamt);
        if (papPortions == 0) {
            // spoon
            int a = spoonAng + (tmode == TM_STIR ? 0 : 0);
            int sx = 230 + (lk_icos(a) * 11 >> 12), sy = 28 + (lk_isin(a) * 9 >> 12);
            lk_line(lk_bot, sx, sy, sx + 12, sy - 18, LK_RGB(150, 100, 56));
            lk_line(lk_bot, sx + 1, sy, sx + 13, sy - 18, LK_RGB(190, 140, 90));
            lk_circle(lk_bot, sx, sy, 3, LK_RGB(170, 120, 70), 32);
            lk_fill(lk_bot, 208, 54, 44, 4, LK_RGB(30, 20, 14));
            lk_fill(lk_bot, 209, 55, papProg * 42 / 1000, 2, LK_RGB(250, 245, 230));
            if ((tick & 32) && tmode != TM_STIR) text_o(lk_bot, LK_FONT_S, 230, 18, LK_TR("STIR"), LK_WHITE, LK_BLACK);
        } else {
            char b[8];
            snprintf(b, sizeof b, "x%d", papPortions);
            text_o(lk_bot, LK_FONT_M, 244, 38, b, LK_GOLD_L, LK_BLACK);
            if ((tick % 24) == 0) part_new(P_STEAM, 1, 228 + lk_rand_range(-8, 8), 24, lk_rand_range(-40, 40), -200, 40);
        }
    }
    // board items
    for (int i = 0; i < boardN; i++) {
        int x, y;
        board_pos(i, &x, &y);
        draw_food_icon(lk_bot, board[i].type, x, y);
        if (board[i].q == Q_PERFECT) draw_star_small(lk_bot, true, x + 15, y - 3);
    }
    // logs pile
    for (int i = 0; i < logs; i++) {
        static const int lx[5] = {209, 223, 216, 209, 223};
        static const int ly[5] = {176, 176, 166, 156, 156};
        blit_cell_tint(lk_bot, &imLogs, 0, 0, 30, 11, lx[i], ly[i], 0, tcol, tamt);
    }
    if (logs == 0) text_o(lk_bot, LK_FONT_S, 229, 162, LK_TR("wait..."), LK_GREY, LK_BLACK);
    // heat bar
    {
        int w = 122 * hp / 100;
        u16 c = hp < 30 ? LK_RGB(90, 150, 255) : hp < 70 ? LK_RGB(120, 220, 90) : LK_RGB(255, 90, 50);
        lk_fill(lk_bot, 69, 5, w, 4, c);
        lk_fill(lk_bot, 69, 5, w, 1, lk_blend(LK_WHITE, c, 14));
        lk_fill(lk_bot, 69 + 122 * 30 / 100, 3, 1, 8, LK_RGB(200, 200, 200));
        lk_fill(lk_bot, 69 + 122 * 70 / 100, 3, 1, 8, LK_RGB(200, 200, 200));
        int f = (tick >> 3) % 3;
        lk_blit_scaled(lk_bot, &imFlames, f * 20, 0, 20, 28, 56, 0, 10, 13, 0);
        if (hp < 25 && (tick & 32)) text_o(lk_bot, LK_FONT_S, 128, 15, LK_TR("Fire low! Add a log / rub coals"), LK_RGB(160, 200, 255), LK_BLACK);
        else if (hp > 88 && (tick & 32)) text_o(lk_bot, LK_FONT_S, 128, 15, LK_TR("Very hot!"), LK_RGB(255, 150, 100), LK_BLACK);
    }
    // dog peeking
    if (dogState == DOG_PEEK || dogState == DOG_STEAL || (dogState == DOG_RUNBACK && peekY < 192)) {
        int fr = (dogState == DOG_STEAL && dogHasFood) ? 1 : 0;
        blit_cell_tint(lk_bot, &imDogPeek, fr * 48, 0, 48, 40, 206, peekY, 0, tcol, tamt / 2);
        if (dogState == DOG_PEEK && (tick & 16)) text_o(lk_bot, LK_FONT_S, 200, peekY - 12, LK_TR("Tap to shoo!"), LK_GOLD_L, LK_BLACK);
    }
    // popups (bottom)
    for (int i = 0; i < NPOP; i++) {
        Popup *p = &pops[i];
        if (!p->used || p->scr != 1) continue;
        text_o(lk_bot, p->big ? LK_FONT_M : LK_FONT_S, lk_clamp(p->x, 40, 216), p->y - p->t / 3, p->s, p->col, LK_BLACK);
    }
    // flyers leaving the bottom screen
    for (int i = 0; i < NFLY; i++) {
        if (!flyers[i].used) continue;
        int x, y;
        flyer_pos(&flyers[i], &x, &y);
        if (y >= 192 - 22) draw_food_icon(lk_bot, flyers[i].type, x, y - 192);
    }
    // cursor (button mode)
    if (btnMode) {
        int x = SLOT_X0 + (cursor % NCOL) * SLOT_W, y = SLOT_Y0 + (cursor / NCOL) * SLOT_H;
        u16 c = (tick & 8) ? LK_GOLD : LK_GOLD_L;
        lk_fill(lk_bot, x + 1, y + 1, 10, 2, c); lk_fill(lk_bot, x + 1, y + 1, 2, 10, c);
        lk_fill(lk_bot, x + SLOT_W - 11, y + 1, 10, 2, c); lk_fill(lk_bot, x + SLOT_W - 3, y + 1, 2, 10, c);
        lk_fill(lk_bot, x + 1, y + SLOT_H - 3, 10, 2, c); lk_fill(lk_bot, x + 1, y + SLOT_H - 11, 2, 10, c);
        lk_fill(lk_bot, x + SLOT_W - 11, y + SLOT_H - 3, 10, 2, c); lk_fill(lk_bot, x + SLOT_W - 3, y + SLOT_H - 11, 2, 10, c);
    }
    // dragged thing
    if (lk_touching) {
        int x = lk_tx, y = lk_ty - 6;
        if (tmode == TM_NEW) draw_food(lk_bot, tType, 0, x, y);
        else if (tmode == TM_ITEM && tMoved) draw_item(tSlot, x, y, true);
        else if (tmode == TM_PAP) draw_food_icon(lk_bot, F_PAP, x - 11, y - 11);
        else if (tmode == TM_LOG) lk_blit_ex(lk_bot, &imLogs, 0, 0, 30, 11, x - 15, y - 5, 0);
    }
    // tutorial arrow
    if (tut >= 0 && tut <= 4) {
        int ax = -1, ay = 0;
        int bounce = (lk_isin(tick * 80) * 4) >> 12;
        if (tut == 0) { ax = 50; ay = TRAY_Y0 + 2; }
        else if (tut == 1 || tut == 2) {
            for (int s = 0; s < NSLOT; s++) if (grill[s].used) { int x, y; slot_center(s, &x, &y); ax = x - 8; ay = y - 46; break; }
        } else if (tut == 3) { ax = 222; ay = BOARD_Y + 6; }
        else if (tut == 4) { ax = 222; ay = LOGS_Y - 14; }
        if (ax >= 0) {
            if (tut == 0) lk_blit_ex(lk_bot, &imArrow, 0, 0, 16, 20, ax + bounce, ay + 4, 0);
            else lk_blit(lk_bot, &imArrow, ax, ay + bounce);
        }
    }
}

// ---------------------------------------------------------------- day intro / end
static void draw_intro_card(int t) {
    // drawn over the top screen during the opening seconds
    int y = 40;
    panel(lk_top, 16, y, 224, 92, 24);
    char buf[48];
    if (mode == MODE_PARTY) snprintf(buf, sizeof buf, LK_TR("PARTY MODE"));
    else snprintf(buf, sizeof buf, "%s", cfg->sub);
    text_o(lk_top, LK_FONT_S, 128, y + 4, buf, LK_GOLD_L, LK_BLACK);
    text_o(lk_top, LK_FONT_L, 128, y + 16, cfg->name, LK_WHITE, LK_BLACK);
    if (mode != MODE_PARTY) {
        snprintf(buf, sizeof buf, LK_TR("Target: R%d"), cfg->target);
        text_o(lk_top, LK_FONT_M, 128, y + 42, buf, LK_GOLD, LK_BLACK);
    } else {
        text_o(lk_top, LK_FONT_M, 128, y + 42, LK_TR("3 hearts - how long can you last?"), LK_GOLD, LK_BLACK);
    }
    lk_text_wrap(lk_top, LK_FONT_S, 30, y + 62, 200, cfg->tip, LK_WHITE, 12);
    (void)t;
}

// ---------------------------------------------------------------- party difficulty
static void update_party(void) {
    int lvl = elapsed / (45 * 60);
    if (lvl != partyLevel) {
        partyLevel = lvl;
        char b[32];
        snprintf(b, sizeof b, LK_TR("Level %d!"), lvl + 1);
        set_banner(b, LK_TR("More hungry guests are arriving"), LK_GOLD_L, 120);
        snd(SND_WHISTLE);
    }
    partyCfg.maxGuests = (u8)lk_clamp(3 + lvl / 2, 3, 4);
    partyCfg.maxOrder = (u8)lk_clamp(2 + lvl / 2, 2, 3);
    partyCfg.spawnMin = (u8)lk_clamp(8 - lvl, 4, 8);
    partyCfg.spawnMax = (u8)lk_clamp(12 - lvl, 6, 12);
    partyCfg.patience = (u8)lk_clamp(54 - lvl * 3, 34, 54);
    // day/night cycle every 100 s, with load shedding & rain chances
    bool night = ((elapsed / (100 * 60)) & 1) != 0;
    if (night != nightMode) {
        nightMode = night;
        set_banner(night ? LK_TR("The sun is setting...") : LK_TR("Good morning!"), night ? LK_TR("Fairy lights on!") : LK_TR("The party goes on"), LK_GOLD_L, 120);
        if (night && lk_rand_range(0, 99) < 70) shedAt = 1, shedT = 0;
    }
    if (nightMode && shedAt == 1 && !dark && lk_rand_range(0, 900) == 0) {
        dark = true; shedAt = 0; shedT = 22 * 60;
        snd(SND_CLUNK);
        set_banner(LK_TR("LOAD SHEDDING!"), LK_TR("Cook by the glow of the coals!"), LK_RGB(255, 190, 90), 170);
    }
    if (rainT == 0 && elapsed > 60 * 60 && lk_rand_range(0, 4000) == 0) {
        rainT = 14 * 60;
        set_banner(LK_TR("Eish, it's raining!"), LK_TR("Keep that fire going!"), LK_RGB(170, 210, 255), 150);
        snd(SND_RAIN);
    }
}

// ---------------------------------------------------------------- debug fps meter
#ifdef DEBUG_FPS
static int dbgFps = 0;
static u32 dbgV0 = 0, dbgF0 = 0;
static void debug_fps(void) {
    if (vblanks - dbgV0 >= 60) {
        dbgFps = (int)((lk_frame - dbgF0) * 60 / (vblanks - dbgV0));
        dbgV0 = vblanks; dbgF0 = lk_frame;
    }
    char b[24];
    snprintf(b, sizeof b, "%d fps", dbgFps);
    text_o(lk_bot, LK_FONT_S, 128, 178, b, LK_WHITE, LK_BLACK);
}
#endif

// one 60 Hz simulation step
static void sim_step(void) {
    tick++;
    update_heat();
    update_items();
    update_guests();
    assign_board();
    update_flyers();
    update_dog();
    update_parts();
    if (bannerT > 0) bannerT--;
    if (tut == 4) {
        if (++tutT > 360) { tut = -1; tutorial_set_done(); spawnT = 90; }
    }
    bool tutorialBlock = (tut >= 0 && tut < 4);
    if (!ending && !tutorialBlock) {
        elapsed++;
        if (mode == MODE_PARTY) update_party();
        else {
            timeLeft--;
            int sec = (timeLeft + 59) / 60;
            if (sec <= 10 && sec != lastTickSec && sec > 0) { lastTickSec = sec; snd_vol(SND_TICK, 100, 64); }
            if (timeLeft == 20 * 60) set_banner(LK_TR("Last orders!"), LK_TR("20 seconds left"), LK_GOLD_L, 100);
        }
        update_events();
        if (tut < 0 && --spawnT <= 0) {
            spawn_guest();
            spawnT = lk_rand_range(cfg->spawnMin * 60, cfg->spawnMax * 60);
            int waiting = 0;
            for (int i = 0; i < 4; i++) if (guests[i].state == GS_WAIT || guests[i].state == GS_WALKIN) waiting++;
            if (waiting <= 1) spawnT /= 2;     // don't leave the braai master idle
        }
        if (mode != MODE_PARTY && timeLeft <= 0) {
            ending = true; endT = 0;
            res.failed = false;
            set_banner(LK_TR("Time's up!"), LK_TR("Lekker braai, master!"), LK_GOLD_L, 200);
            snd(SND_TIMEUP);
        }
        if (hearts <= 0) {
            ending = true; endT = 0;
            res.failed = true;
            set_banner(mode == MODE_PARTY ? LK_TR("Party's over!") : LK_TR("The guests went home hungry!"), "Eish...", LK_RGB(255, 140, 120), 200);
            snd(SND_LOSE);
        }
    }
    if (ending) endT++;
}

// ---------------------------------------------------------------- main loop
RunResult game_run(int m) {
    mode = m;
    if (mode == MODE_PARTY) { make_party_cfg(); cfg = &partyCfg; }
    else cfg = &DAYS[mode];
    reset_state();
    tick = 0;
    music_game();
    int introT = 0;
    // opening: draw first frame, fade in
    draw_top();
    draw_bottom();
    if (tut < 0) draw_intro_card(0);
    lk_fade_in(20);
    snd(SND_WHISTLE);
    u32 lastV = vblanks;
    bool topSkipped = false;
    while (1) {
        lk_input();
        u32 now = vblanks;
        int ticks = (int)(now - lastV);
        lastV = now;
        if (ticks < 1) ticks = 1;
        if (ticks > 4) ticks = 4;
        // ---- intro card
        if (introT < 150 && tut < 0) {
            introT += ticks;
            if (introT > 20 && (lk_tapped || (lk_down & (KEY_A | KEY_START | KEY_B)))) introT = 150;
            for (int k = 0; k < ticks; k++) { tick++; update_parts(); update_heat(); }
            draw_top();
            draw_bottom();
            draw_intro_card(introT);
            if (introT > 30 && (tick & 32)) text_o(lk_bot, LK_FONT_M, 126, 90, LK_TR("Tap to start!"), LK_WHITE, LK_BLACK);
            lk_present();
            if (introT >= 150) { introT = 150; spawnT = 60; }
            continue;
        }
        if (introT < 150) {   // tutorial: skip the card, first guest immediately
            introT = 150;
            spawn_guest();
            spawnT = 99999;
        }
        // ---- pause
        if ((lk_down & KEY_START) && !ending) {
            sizzle_set(0);
            lk_music_volume(30);
            int r = pause_run();
            lk_music_volume(78);
            lastV = vblanks;
            if (r == 1) { sizzle_stop(); res.mode = RES_RESTART; return res; }
            if (r == 2) { sizzle_stop(); res.mode = RES_QUIT; return res; }
            continue;
        }
        // ---- input (once per rendered frame), then fixed 60 Hz simulation steps
        if (!ending) {
            handle_touch();
            handle_buttons();
        } else {
            tmode = TM_NONE;
        }
        for (int k = 0; k < ticks; k++) sim_step();
        if (ending && endT > 120) break;
        // ---- draw (if we are running slow, refresh the top screen every other frame only)
        if (ticks < 3 || topSkipped) { draw_top(); topSkipped = false; }
        else topSkipped = true;
        draw_bottom();
#ifdef DEBUG_FPS
        debug_fps();
#endif
        lk_present();
    }
    sizzle_stop();
    res.money = money;
    res.timeSurvived = elapsed / 60;
    if (mode != MODE_PARTY && !res.failed) {
        int t = cfg->target;
        res.stars = money >= t * 2 ? 3 : money * 2 >= t * 3 ? 2 : money >= t ? 1 : 0;
    } else res.stars = 0;
    if (mode != MODE_PARTY && res.stars == 0) res.failed = true;
    lk_fade_out(24);
    return res;
}

// LEKKER i18n: day names / tips in the chosen language
void lk_game_lang_extra(void) {
    for (int i = 0; i < NDAYS; i++) {
        DAYS[i].name = lk_tr(DAYS[i].name);
        DAYS[i].sub = lk_tr(DAYS[i].sub);
        DAYS[i].tip = lk_tr(DAYS[i].tip);
    }
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_game_c(void) {
    for (unsigned i = 0; i < sizeof(FOOD_NAME) / sizeof(FOOD_NAME[0]); i++) FOOD_NAME[i] = lk_tr(FOOD_NAME[i]);
}
