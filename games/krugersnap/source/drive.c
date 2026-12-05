// Lekker Kruger Snap - the game drive: world simulation, scene rendering, camera & photo scoring
#include "ks.h"

static float sqrtf_(float v) {  // no libm in the shared makefile: Newton iterations
    if (v <= 0) return 0;
    float x = v > 1 ? v : 1;
    for (int i = 0; i < 12; i++) x = 0.5f * (x + v / x);
    return x;
}

#define MAX_AN 20
#define MAX_FEAT 3
#define MAX_DUST 12
#define DRIVE_FRAMES (3 * 60 * 60)
#define FILM 24
#define SPOT_R 60

enum { LANE_FAR, LANE_NEAR, LANE_WATER, LANE_AIR, LANE_PERCH };
enum { ST_WALK, ST_IDLE, ST_SPECIAL, ST_FLEE };
static const int LANE_F[5] = {150, 256, 256, 128, 256};

typedef struct {
    bool on;
    u8 sp, lane, st, flip;
    int wx;          // lane-space x, 1/256 px
    int y, yoff;     // feet y on screen, vertical offset
    int timer, anim, frame, phase;
    int visFrames, shots, feat;
    bool seen, sounded;
} Animal;

typedef struct { bool on; int x; bool tree; } Feature;
typedef struct { int x, y, vx, life; } Dust;

static Animal an[MAX_AN];
static Feature feat[MAX_FEAT];
static Dust dust[MAX_DUST];
static int drive, camX, camPx, speedLvl, speedCur, nextSpawn, nextFeature, idleTimer, wframe;
static bool demo, night;
static int rcx, rcy, zoom;   // reticle centre, zoom 2/3
static int rareIdx = -1;
static int flybyTimer, ambTimer;

DriveResult result;
#if KS_DEBUG_FPS
u32 ks_prof[8];
#define PROF(i) ks_prof[i] = cpuGetTiming()
#else
#define PROF(i)
#endif

// ---------------------------------------------------------------- helpers
static int lane_screen_x(const Animal *a) { return (a->wx >> 8) - ((camPx * LANE_F[a->lane]) >> 8); }
static bool far_lane(const Animal *a) { return a->lane == LANE_FAR; }

static void anim_box(const Animal *a, int *x, int *y, int *w, int *h) {
    LkImage im = spr(a->sp, a->frame, far_lane(a));
    const s16 *m = spr_meta(a->sp, a->frame, far_lane(a));
    int sx = lane_screen_x(a);
    *x = a->flip ? sx - (im.w - 1 - m[0]) : sx - m[0];
    *y = a->y + a->yoff - m[1];
    *w = im.w;
    *h = im.h;
}

static Animal *alloc_an(void) {
    for (int i = 0; i < MAX_AN; i++)
        if (!an[i].on) { memset(&an[i], 0, sizeof(Animal)); an[i].on = true; an[i].feat = -1; return &an[i]; }
    return NULL;
}

static int progress256(void) { return lk_clamp(wframe * 256 / DRIVE_FRAMES, 0, 256); }

// message / banner (top screen)
static char msgText[160];
static int msgTimer;
static char bannerText[48];
static int bannerTimer;
static u16 bannerCol;

static char msgLines[4][48];
static int msgNLines;
bool bottomDirty = true;

static void say(const char *s, int frames) {
    if (demo) return;
    strncpy(msgText, s, sizeof(msgText) - 1);
    msgText[sizeof(msgText) - 1] = 0;
    msgTimer = frames;
    // wrap once (word by word) into lines that fit 212 px
    msgNLines = 0;
    const char *p = msgText;
    char line[48] = "";
    while (*p && msgNLines < 4) {
        while (*p == ' ') p++;
        const char *e = p;
        while (*e && *e != ' ') e++;
        char word[48];
        int n = lk_min((int)(e - p), 46);
        memcpy(word, p, n);
        word[n] = 0;
        char test[96];
        snprintf(test, sizeof test, "%s%s%s", line, line[0] ? " " : "", word);
        if (line[0] && lk_text_w(LK_FONT_S, test) > 212) {
            strcpy(msgLines[msgNLines++], line);
            strcpy(line, word);
        } else if (strlen(test) < sizeof line) strcpy(line, test);
        p = e;
    }
    if (line[0] && msgNLines < 4) strcpy(msgLines[msgNLines++], line);
}

static void banner(const char *s, u16 col) {
    if (demo) return;
    strncpy(bannerText, s, sizeof(bannerText) - 1);
    bannerText[sizeof(bannerText) - 1] = 0;
    bannerTimer = 120;
    bannerCol = col;
}

static void sound_at(int id, int sx, int vol) {
    if (demo) return;
    play_v(id, vol, lk_clamp(64 + (sx - 128) / 3, 8, 120));
}

// ---------------------------------------------------------------- behaviour
static void choose(Animal *a) {
    int r = lk_rand_range(0, 99);
    int act = 0 + progress256() / 16;   // the bush gets livelier as the drive goes on
    a->anim = 0;
    a->yoff = 0;
    if (lk_rand_range(0, 3) == 0 && a->st == ST_WALK) a->flip ^= 1;
    switch (a->sp) {
    case SP_HIPPO: {
        a->st = r < 40 ? ST_IDLE : (r < 72 - act ? ST_WALK : ST_SPECIAL);  // WALK = submerged
        a->timer = lk_rand_range(60, 200);
        if (a->st == ST_SPECIAL) { a->timer = 110; a->sounded = false; }
        return;
    }
    case SP_FISHEAGLE:
        if (a->lane == LANE_PERCH) {
            a->st = r < 75 - act ? ST_IDLE : ST_SPECIAL;
            a->timer = lk_rand_range(120, 300);
            if (a->st == ST_SPECIAL) { a->lane = LANE_AIR; a->wx = (lane_screen_x(a) + ((camPx * LANE_F[LANE_AIR]) >> 8)) << 8; a->sounded = false; }
        }
        return;
    default: break;
    }
    int pWalk = 45, pIdle = 25;
    switch (a->sp) {
    case SP_LION: pWalk = 35; pIdle = 30 - act; break;
    case SP_LEOPARD: pWalk = 55; pIdle = 5; break;
    case SP_ELEPHANT: pWalk = 50; pIdle = 25 - act; break;
    case SP_BUFFALO: case SP_RHINO: case SP_ZEBRA: pWalk = 40; pIdle = 10; break;
    case SP_GIRAFFE: pWalk = 50; pIdle = 25 - act; if (a->feat >= 0) { pWalk = 15; pIdle = 10; } break;
    case SP_CHEETAH: pWalk = 50; pIdle = 25 - act; break;
    case SP_WILDDOG: pWalk = 40; pIdle = 0; break;
    case SP_KUDU: pWalk = 45; pIdle = 15; break;
    case SP_IMPALA: pWalk = 30; pIdle = 40 - act * 2; break;
    case SP_WARTHOG: pWalk = 60; pIdle = 0; break;
    case SP_HORNBILL: pWalk = 65; pIdle = 10 - act / 2; break;
    }
    if (r < pWalk) { a->st = ST_WALK; a->timer = lk_rand_range(90, 260); }
    else if (r < pWalk + pIdle) { a->st = ST_IDLE; a->timer = lk_rand_range(60, 180); }
    else {
        a->st = ST_SPECIAL;
        a->timer = lk_rand_range(90, 180);
        a->sounded = false;
        if (a->sp == SP_IMPALA) a->timer = 32 * lk_rand_range(2, 3);
        if (a->sp == SP_HORNBILL) a->timer = 50;
        if (a->sp == SP_CHEETAH) a->timer = lk_rand_range(70, 110);
    }
}

static void spawn_one(int sp, int lane, int screenX, int y, int flip) {
    Animal *a = alloc_an();
    if (!a) return;
    a->sp = sp;
    a->lane = lane;
    a->flip = flip;
    a->wx = (screenX + ((camPx * LANE_F[lane]) >> 8)) << 8;
    a->y = y;
    a->st = ST_WALK;
    choose(a);
    a->timer = lk_rand_range(20, a->timer + 20);
}

static int pick_species(void) {
    int tot = 0, w[NSPECIES];
    int boost = progress256();
    for (int i = 0; i < NSPECIES; i++) {
        w[i] = SPECIES[i].weight[drive] * 10;
        if (SPECIES[i].rare) w[i] = w[i] * (256 + boost) / 256;
        tot += w[i];
    }
    int r = lk_rand_range(0, tot - 1);
    for (int i = 0; i < NSPECIES; i++) { if (r < w[i]) return i; r -= w[i]; }
    return SP_IMPALA;
}

static void spawn_group(int sp, int screenX, bool announce) {
    const Species *s = &SPECIES[sp];
    int n = lk_rand_range(s->groupMin, s->groupMax);
    int lane = lk_rand_range(0, 99) < (sp == SP_GIRAFFE || sp == SP_ELEPHANT ? 40 : 50) ? LANE_FAR : LANE_NEAR;
    if (sp == SP_LEOPARD || sp == SP_HORNBILL) lane = lk_rand_range(0, 2) ? LANE_NEAR : LANE_FAR;
    int flip = lk_rand_range(0, 1);
    for (int i = 0; i < n; i++) {
        int y = lane == LANE_FAR ? 126 + lk_rand_range(0, 4) : 168 + lk_rand_range(0, 8);
        spawn_one(sp, lane, screenX + i * lk_rand_range(30, 52), y, lk_rand_range(0, 4) ? flip : !flip);
    }
    if (announce && s->rare && !demo) {
        char b[80];
        snprintf(b, sizeof b, LK_TR("Radio: \"%s sighting up ahead, keep your eyes open!\""), s->shortName);
        say(b, 200);
        play(S_CHIME);
        for (int i = MAX_AN - 1; i >= 0; i--)
            if (an[i].on && an[i].sp == sp) { rareIdx = i; break; }
    }
}

static void spawn_feature(int worldX) {
    for (int i = 0; i < MAX_FEAT; i++) {
        if (feat[i].on) continue;
        feat[i].on = true;
        feat[i].x = worldX;
        feat[i].tree = !night || lk_rand_range(0, 1);
        int sx = worldX - camPx;
        int nh = lk_rand_range(1, 3);
        for (int k = 0; k < nh; k++) {
            Animal *a = alloc_an();
            if (!a) break;
            a->sp = SP_HIPPO; a->lane = LANE_WATER; a->feat = i;
            a->wx = (worldX + 28 + k * 34 + lk_rand_range(0, 12)) << 8;
            a->y = 172 + lk_rand_range(-1, 3);
            a->flip = lk_rand_range(0, 1);
            choose(a);
        }
        if (feat[i].tree && lk_rand_range(0, 99) < (night ? 0 : 70)) {
            Animal *a = alloc_an();
            if (a) {
                a->sp = SP_FISHEAGLE; a->lane = LANE_PERCH; a->feat = i;
                a->wx = (worldX + 150 - DEADTREE_W / 2 + PERCH_X) << 8;
                a->y = 164 - DEADTREE_H + PERCH_Y;
                a->st = ST_IDLE; a->timer = lk_rand_range(200, 500);
            }
        }
        if (lk_rand_range(0, 99) < 65) {  // a drinker at the water's edge
            static const int dr[5] = {SP_ELEPHANT, SP_GIRAFFE, SP_ZEBRA, SP_KUDU, SP_BUFFALO};
            int sp = dr[lk_rand_range(0, 4)];
            if (night && sp == SP_GIRAFFE) sp = SP_ELEPHANT;
            spawn_one(sp, LANE_NEAR, sx + lk_rand_range(30, 110), 165, lk_rand_range(0, 1));
            for (int k = MAX_AN - 1; k >= 0; k--)
                if (an[k].on && an[k].sp == sp && an[k].y == 165) { an[k].feat = i; an[k].st = ST_IDLE; an[k].timer = 200; break; }
        }
        return;
    }
}

// ---------------------------------------------------------------- world
void world_reset(int d, bool isDemo) {
    drive = d;
    demo = isDemo;
    night = d == DRIVE_NIGHT;
    memset(an, 0, sizeof an);
    memset(feat, 0, sizeof feat);
    memset(dust, 0, sizeof dust);
    camX = lk_rand_range(0, 2000) << 8;
    camPx = camX >> 8;
    speedLvl = 1;
    speedCur = 0;
    wframe = 0;
    rareIdx = -1;
    msgTimer = bannerTimer = 0;
    zoom = 2;
    rcx = 128;
    rcy = 128;
    idleTimer = 0;
    flybyTimer = lk_rand_range(600, 1500);
    ambTimer = 120;
    // populate the opening view
    spawn_group(pick_species(), lk_rand_range(30, 90), false);
    spawn_group(pick_species(), lk_rand_range(150, 220), false);
    nextSpawn = camPx + lk_rand_range(120, 260);
    nextFeature = camPx + lk_rand_range(260, 700);
}

static void update_animal(Animal *a) {
    const Species *s = &SPECIES[a->sp];
    int dir = a->flip ? -1 : 1;
    int scale = a->lane == LANE_FAR ? 150 : 256;
    a->anim++;
    if (--a->timer <= 0) choose(a);
    switch (a->lane) {
    case LANE_WATER:
        a->frame = a->st == ST_IDLE ? 0 : (a->st == ST_WALK ? 1 : 2);
        if (a->st == ST_SPECIAL && !a->sounded && a->anim > 10) {
            int sx = lane_screen_x(a);
            if (sx > -20 && sx < 276) sound_at(S_HIPPO, sx, 90);
            a->sounded = true;
        }
        return;
    case LANE_PERCH:
        a->frame = 0;
        return;
    case LANE_AIR:
        a->frame = 1 + ((a->anim >> 3) & 1);
        a->wx += dir * 330;
        if (a->yoff > -60) a->yoff -= (a->anim & 1);
        if (!a->sounded && a->anim > 8) { sound_at(S_EAGLE, lane_screen_x(a), 100); a->sounded = true; }
        return;
    }
    switch (a->st) {
    case ST_WALK:
        a->wx += dir * s->speed * scale / 256;
        a->frame = (a->anim / (a->sp == SP_WARTHOG || a->sp == SP_WILDDOG ? 7 : 11)) & 1;
        if (a->sp == SP_HORNBILL) a->yoff = (a->anim % 20) < 8 ? -1 : 0;
        break;
    case ST_IDLE:
        a->frame = 0;
        if (a->sp == SP_BUFFALO || a->sp == SP_RHINO || a->sp == SP_ZEBRA || a->sp == SP_WARTHOG) a->frame = 2;  // grazing
        break;
    case ST_SPECIAL:
        a->frame = 2;
        switch (a->sp) {
        case SP_CHEETAH: a->wx += dir * s->runSpeed * scale / 256; a->yoff = (a->anim & 4) ? -1 : 0; break;
        case SP_WILDDOG: a->wx += dir * s->runSpeed * scale / 256; a->frame = (a->anim >> 3) & 1 ? 2 : 0; break;
        case SP_IMPALA: {
            int ph = a->anim % 32;
            a->yoff = -(lk_isin(ph * 64) * 12) / 4096;
            a->frame = ph < 26 ? 2 : 0;
            a->wx += dir * s->runSpeed * scale / 256;
            break;
        }
        case SP_HORNBILL: {
            a->yoff = -(lk_isin(a->anim * 41) * 18) / 4096;
            a->wx += dir * s->runSpeed * scale / 256;
            break;
        }
        case SP_ELEPHANT:
            if (!a->sounded && a->anim > 6) { int sx = lane_screen_x(a); if (sx > -40 && sx < 296) sound_at(S_TRUMPET, sx, 110); a->sounded = true; }
            break;
        case SP_LION:
            if (!a->sounded && a->anim > 30 && lk_rand_range(0, 2) == 0) { int sx = lane_screen_x(a); if (sx > -40 && sx < 296) sound_at(S_ROAR, sx, 90); }
            a->sounded = true;
            break;
        case SP_BUFFALO: case SP_RHINO: case SP_ZEBRA: case SP_WARTHOG:
            a->st = ST_IDLE;
            break;
        }
        break;
    case ST_FLEE:
        a->wx += dir * s->runSpeed * scale / 256;
        a->frame = (a->anim / 5) & 1;
        if (a->sp == SP_CHEETAH || a->sp == SP_WILDDOG) a->frame = 2;
        if (a->sp == SP_IMPALA) { int ph = a->anim % 28; a->yoff = -(lk_isin(ph * 73) * 10) / 4096; a->frame = ph < 22 ? 2 : 0; }
        a->timer = 10;
        break;
    }
}

void world_update(void) {
    wframe++;
    static const int SPEEDS[5] = {-200, 0, 150, 360, 700};
    int target = demo ? 140 : SPEEDS[speedLvl + 1];
    if (speedCur < target) speedCur = lk_min(target, speedCur + 8);
    if (speedCur > target) speedCur = lk_max(target, speedCur - 12);
    camX += speedCur;
    camPx = camX >> 8;
    // spawning ahead / behind
    if (camPx >= nextSpawn) {
        spawn_group(pick_species(), 270 + lk_rand_range(0, 40), true);
        nextSpawn = camPx + lk_rand_range(150, 330) - progress256() / 4;
    }
    if (camPx + 300 >= nextFeature) {
        spawn_feature(nextFeature);
        nextFeature += lk_rand_range(1300, 2100);
    }
    if (LK_ABS(speedCur) < 40) {   // patience: animals wander in when you wait
        if (++idleTimer > 330) {
            idleTimer = lk_rand_range(0, 120);
            int left = lk_rand_range(0, 1);
            int sp = pick_species();
            int lane = lk_rand_range(0, 1) ? LANE_NEAR : LANE_FAR;
            int y = lane == LANE_FAR ? 127 : 170;
            spawn_one(sp, lane, left ? -50 : 300, y, left ? 0 : 1);
            for (int k = MAX_AN - 1; k >= 0; k--) if (an[k].on && an[k].sp == sp) { an[k].st = ST_WALK; an[k].timer = 400; break; }
        }
    } else idleTimer = 0;
    if (!night && --flybyTimer <= 0) {   // fish eagle fly-by
        flybyTimer = lk_rand_range(1200, 2400);
        Animal *a = alloc_an();
        if (a) {
            a->sp = SP_FISHEAGLE; a->lane = LANE_AIR; a->flip = lk_rand_range(0, 1);
            a->wx = ((a->flip ? 290 : -40) + ((camPx * LANE_F[LANE_AIR]) >> 8)) << 8;
            a->y = lk_rand_range(56, 80);
            a->st = ST_SPECIAL;
        }
    }
    // animals
    for (int i = 0; i < MAX_AN; i++) {
        Animal *a = &an[i];
        if (!a->on) continue;
        update_animal(a);
        int sx = lane_screen_x(a);
        bool vis = sx > -30 && sx < 286;
        if (vis) {
            a->visFrames++;
            if (!a->seen) {
                a->seen = true;
                if (!demo) save.seenMask |= 1 << a->sp;
                if (a->sp == SP_LION && !demo && lk_rand_range(0, 1)) sound_at(S_ROAR, sx, 80);
            }
        }
        // speeding scares skittish animals
        if (!demo && speedLvl == 3 && vis && a->lane == LANE_NEAR && a->st != ST_FLEE &&
            (a->sp == SP_IMPALA || a->sp == SP_ZEBRA || a->sp == SP_KUDU || a->sp == SP_WARTHOG || a->sp == SP_GIRAFFE ||
             a->sp == SP_CHEETAH || a->sp == SP_LEOPARD) && lk_rand_range(0, 50) == 0) {
            a->st = ST_FLEE;
            a->flip = sx < 128;
            a->anim = 0;
            if (!(save.flags & FLAG_TUTORIAL) || lk_rand_range(0, 3) == 0) say(LK_TR("Eish! Too fast - you scared them off!"), 160);
        }
        if (sx < -260 || sx > 620 || a->yoff < -70) {
            a->on = false;
            if (rareIdx == i) rareIdx = -1;
        }
    }
    for (int i = 0; i < MAX_FEAT; i++)
        if (feat[i].on && feat[i].x - camPx < -400) feat[i].on = false;
    // dust from the wheels
    if (!night && speedCur > 300 && (wframe & 3) == 0) {
        for (int i = 0; i < MAX_DUST; i++) {
            if (dust[i].life > 0) continue;
            dust[i].x = lk_rand_range(0, 255) << 8;
            dust[i].y = 186 + lk_rand_range(0, 5);
            dust[i].vx = -speedCur * 3 / 2;
            dust[i].life = 40;
            break;
        }
    }
    for (int i = 0; i < MAX_DUST; i++) if (dust[i].life > 0) { dust[i].life--; dust[i].x += dust[i].vx; dust[i].y -= (dust[i].life & 3) == 0; }
    // ambient sounds
    if (!demo && --ambTimer <= 0) {
        ambTimer = lk_rand_range(200, 520);
        if (night) play_v(lk_rand_range(0, 2) ? S_OWL : S_HYENA, 40, lk_rand_range(10, 117));
        else play_v(lk_rand_range(0, 2) ? S_BIRD : S_GOAWAY, 46, lk_rand_range(10, 117));
    }
}

int world_tick(void) {
    static u32 lastV;
    u32 now = ks_vbl;
    int steps = (int)(now - lastV);
    lastV = now;
    if (steps < 1) steps = 1;
    if (steps > 3) steps = 3;
    for (int i = 0; i < steps; i++) world_update();
    return steps;
}

// ---------------------------------------------------------------- rendering
static void draw_animal(u16 *fb, Animal *a) {
    LkImage im = spr(a->sp, a->frame, far_lane(a));
    int x, y, w, h;
    anim_box(a, &x, &y, &w, &h);
    if (x > LK_W || x + w < 0) return;
    if (a->lane == LANE_NEAR || a->lane == LANE_FAR) {
        int sx = lane_screen_x(a);
        int rx = w * 3 / 8;
        if (a->sp == SP_GIRAFFE) rx = w / 4;
        shadow_ellipse(fb, sx + (a->flip ? 2 : -2), a->y, rx, a->lane == LANE_FAR ? 1 : 2);
    }
    blit_rle(fb, &im, x, y, a->flip);
}

void world_render_top(void) {
    u16 *fb = lk_top;
    if (night) memset(fb, 0, LK_W * 112 * 2);
    else ks_copy(fb, &IMG_SKY[drive]);
    PROF(0);
    layer_wrap_rle(fb, &IMG_HILLS[drive == DRIVE_MORNING ? 0 : 1], (camPx * 31) >> 8, 66);
    layer_wrap_rle(fb, &IMG_TREES, (camPx * 90) >> 8, 18);
    PROF(1);
    ground_rows(fb, &IMG_GROUND, camPx);
    PROF(2);
    for (int i = 0; i < MAX_FEAT; i++)
        if (feat[i].on) lk_blit(fb, &IMG_WATER, feat[i].x - camPx, 160);
    // far lane
    for (int i = 0; i < MAX_AN; i++) if (an[i].on && an[i].lane == LANE_FAR) draw_animal(fb, &an[i]);
    layer_wrap_rle(fb, &IMG_BUSHES, (camPx * 179) >> 8, 141 - BUSH_H);
    for (int i = 0; i < MAX_FEAT; i++)
        if (feat[i].on && feat[i].tree) lk_blit(fb, &IMG_DEADTREE, feat[i].x + 150 - DEADTREE_W / 2 - camPx, 164 - DEADTREE_H);
    // near lane sorted by feet y
    int idx[MAX_AN], n = 0;
    for (int i = 0; i < MAX_AN; i++)
        if (an[i].on && (an[i].lane == LANE_NEAR || an[i].lane == LANE_WATER || an[i].lane == LANE_PERCH)) {
            int j = n++;
            while (j > 0 && an[idx[j - 1]].y > an[i].y) { idx[j] = idx[j - 1]; j--; }
            idx[j] = i;
        }
    for (int k = 0; k < n; k++) draw_animal(fb, &an[idx[k]]);
    PROF(3);
    layer_wrap_rle(fb, &IMG_GRASS, (camPx * 320) >> 8, LK_H - IMG_GRASS.h);
    for (int i = 0; i < MAX_AN; i++) if (an[i].on && an[i].lane == LANE_AIR) draw_animal(fb, &an[i]);
    for (int i = 0; i < MAX_DUST; i++)
        if (dust[i].life > 0) lk_circle(fb, dust[i].x >> 8, dust[i].y, 2 + (40 - dust[i].life) / 8, LK_RGB(230, 200, 150), dust[i].life / 3);
    if (night) {
        int sx = rcx, sy = rcy;
        if (demo) { sx = 128 + lk_isin(wframe * 6) * 70 / 4096; sy = 140; }
        night_pass(fb, &IMG_SKY[2], sx, sy, SPOT_R);
        // eyeshine for animals in the dark
        for (int i = 0; i < MAX_AN; i++) {
            Animal *a = &an[i];
            if (!a->on) continue;
            const s16 *m = spr_meta(a->sp, a->frame, far_lane(a));
            if (m[2] < 0) continue;
            if (((wframe + i * 37) % 200) < 8) continue;  // blink
            int x, y, w, h;
            anim_box(a, &x, &y, &w, &h);
            int ex = a->flip ? x + w - 1 - m[2] : x + m[2], ey = y + m[3];
            int dx = ex - sx, dy = ey - sy;
            if (dx * dx + dy * dy < (SPOT_R - 6) * (SPOT_R - 6)) continue;
            if (ex < 1 || ex > 254 || ey < 1 || ey > 190) continue;
            u16 glow = LK_RGB(120, 160, 60), core = LK_RGB(230, 255, 170);
            lk_fill(fb, ex - 1, ey, 3, 1, glow);
            lk_fill(fb, ex, ey - 1, 1, 3, glow);
            lk_fill(fb, ex, ey, 1, 1, core);
        }
    }
}

// ---------------------------------------------------------------- photo scoring
static Photo cur;
static int region_w(void) { return zoom == 2 ? 96 : 64; }
static int region_h(void) { return zoom == 2 ? 80 : 53; }

static const char *special_line(int sp) {
    switch (sp) {
    case SP_LION: return LK_TR("Ag shame, sleepy boy! Lekker yawn.");
    case SP_LEOPARD: return LK_TR("Eye contact with a leopard - eish!");
    case SP_ELEPHANT: return LK_TR("Hear that trumpet! Ayoba!");
    case SP_GIRAFFE: return LK_TR("Splayed legs at the water - classic!");
    case SP_HIPPO: return LK_TR("Those teeth, yoh! What a yawn.");
    case SP_CHEETAH: return LK_TR("Look at him go! Sharp sharp!");
    case SP_WILDDOG: return LK_TR("The painted pack on the hunt!");
    case SP_KUDU: return LK_TR("Those ears and horns, hey!");
    case SP_IMPALA: return LK_TR("Pronking! Beautiful leap!");
    case SP_HORNBILL: return LK_TR("The flying banana! Lekker.");
    case SP_FISHEAGLE: return LK_TR("The voice of Africa in flight!");
    }
    return "Lekker!";
}

static void evaluate(Photo *ph, int rx, int ry, int rw, int rh) {
    float bestPts = 0;
    int best = -1;
    float bestQ = 0, bestVis = 0, bestFill = 0, bestD = 0, bestLit = 1, bestOcc = 1, bestMult = 1;
    const char *bestBonus = NULL;
    bool bestSpotted = false;
    float pts[MAX_AN];
    float rcxf = rx + rw * 0.5f, rcyf = ry + rh * 0.5f;
    static const int blurTab[5] = {85, 100, 92, 62, 36};
    float blurF = blurTab[speedLvl + 1] / 100.0f;
    int bushScroll = (camPx * 179) >> 8;
    for (int i = 0; i < MAX_AN; i++) {
        pts[i] = 0;
        Animal *a = &an[i];
        if (!a->on) continue;
        int bx, by, bw, bh;
        anim_box(a, &bx, &by, &bw, &bh);
        int ix0 = lk_max(bx, rx), iy0 = lk_max(by, ry), ix1 = lk_min(bx + bw, rx + rw), iy1 = lk_min(by + bh, ry + rh);
        if (ix1 <= ix0 || iy1 <= iy0) continue;
        float ia = (float)(ix1 - ix0) * (iy1 - iy0);
        float occ = 1.0f;
        if (a->lane == LANE_FAR) {  // hidden behind the bush layer?
            int tot = 0, visr = 0;
            for (int x = ix0; x < ix1; x += 2) {
                int col = (x + bushScroll) % BUSH_W;
                if (col < 0) col += BUSH_W;
                int top = 141 - BUSH_H + BUSH_COVER[col];
                int vb = lk_min(iy1, top);
                visr += lk_max(0, vb - iy0);
                tot += iy1 - iy0;
            }
            if (tot > 0) occ = (float)visr / tot;
        }
        float vis = ia / (bw * bh) * occ;
        float fill = ia * occ / (rw * rh);
        float dx = ((ix0 + ix1) * 0.5f - rcxf) / (rw * 0.5f), dy = ((iy0 + iy1) * 0.5f - rcyf) / (rh * 0.5f);
        float d = sqrtf_(dx * dx + dy * dy);
        float v = (vis - 0.25f) / 0.65f;
        v = v < 0 ? 0 : (v > 1 ? 1 : v);
        float sz;
        if (fill < 0.16f) sz = fill / 0.16f;
        else if (fill <= 0.6f) sz = 1.0f;
        else sz = 1.0f - (fill - 0.6f) * 1.2f;
        if (sz < 0.3f) sz = sz < 0 ? 0 : sz;
        float c = 1.0f - (d > 0.15f ? (d - 0.15f) * 0.9f : 0);
        if (c < 0) c = 0;
        float q = sqrtf_(v) * (0.2f + 0.45f * sz + 0.35f * c);
        float lit = 1.0f;
        if (night) {
            float ddx = (ix0 + ix1) * 0.5f - rcxf, ddy = (iy0 + iy1) * 0.5f - rcyf;
            float dist = sqrtf_(ddx * ddx + ddy * ddy);
            lit = dist < SPOT_R - 7 ? 1.0f : (dist < SPOT_R ? 0.6f : 0.15f);
        }
        float mult = 1.0f;
        const char *bonus = NULL;
        const Species *s = &SPECIES[a->sp];
        bool special = (a->frame == 2 && a->st == ST_SPECIAL) || (a->sp == SP_FISHEAGLE && a->lane == LANE_AIR) ||
                       (a->sp == SP_HIPPO && a->frame == 2) || (a->sp == SP_IMPALA && a->frame == 2);
        if (special && s->bonusName) { mult = s->bonusMult / 100.0f; bonus = s->bonusName; }
        else if (a->st == ST_FLEE) { mult = 1.25f; bonus = LK_TR("On the run!"); }
        else if (a->feat >= 0 && a->lane == LANE_NEAR) { mult = 1.15f; bonus = LK_TR("At the waterhole"); }
        bool spotted = a->shots == 0 && a->visFrames < 240;
        float m2 = mult * (spotted ? 1.5f : 1.0f);
        for (int k = 0; k < a->shots && k < 4; k++) m2 *= 0.6f;
        float qq = q * blurF * lit;
        float p = s->value * (0.25f + 1.25f * qq) * m2;
        if (qq < 0.1f) p *= 0.2f;
        pts[i] = p;
        if (p > bestPts) {
            bestPts = p; best = i; bestQ = qq; bestVis = vis; bestFill = fill; bestD = d; bestLit = lit; bestOcc = occ;
            bestMult = m2; bestBonus = bonus; bestSpotted = spotted;
        }
    }
    (void)bestMult;
    ph->species = -1;
    ph->points = 0;
    ph->stars = 0;
    if (best < 0) {
        const char *none[3] = {LK_TR("Eish, just grass and sky!"), LK_TR("Lekker view... but where's the animal?"), LK_TR("Nice bush. No animals though, boet.")};
        strcpy(ph->line1, LK_TR("No animal in frame"));
        strcpy(ph->comment, none[lk_rand_range(0, 2)]);
        return;
    }
    Animal *a = &an[best];
    int sp = a->sp;
    // herd + bonus species
    int herd = 0, extra = 0;
    float extraPts = 0;
    for (int i = 0; i < MAX_AN; i++) {
        if (i == best || pts[i] <= 0 || !an[i].on) continue;
        if (an[i].sp == sp) { if (herd < 3) { herd++; } }
        else if (extra < 2 && pts[i] > SPECIES[an[i].sp].value * 0.4f) { extra++; extraPts += pts[i] * 0.3f; }
    }
    float total = bestPts * (1.0f + herd * 0.2f) + extraPts;
    int stars = bestQ >= 0.8f ? 5 : bestQ >= 0.62f ? 4 : bestQ >= 0.44f ? 3 : bestQ >= 0.26f ? 2 : bestQ >= 0.1f ? 1 : 0;
    ph->species = sp;
    ph->points = (int)(total + 0.5f);
    ph->stars = stars;
    if (bestBonus && stars >= 2) snprintf(ph->line1, sizeof ph->line1, "%s - %s", SPECIES[sp].shortName, bestBonus);
    else snprintf(ph->line1, sizeof ph->line1, "%s%s", SPECIES[sp].shortName, bestSpotted ? LK_TR(" - 1st spot!") : "");
    const char *c;
    if (bestLit < 0.5f) c = LK_TR("Too dark, eish! Aim the spotlight on it.");
    else if (blurF < 0.7f && stars <= 3) c = LK_TR("Blurry! Stop the bakkie for sharp shots.");
    else if (bestVis < 0.45f) c = bestOcc < 0.7f ? LK_TR("Eish, it's hiding behind a bush!") : LK_TR("Eish, just a tail!");
    else if (bestFill < 0.07f) c = LK_TR("Too far, my china. Zoom in!");
    else if (bestFill > 0.85f) c = LK_TR("Too close - you cut it off!");
    else if (bestD > 0.7f) c = LK_TR("Centre it next time, boet.");
    else if (stars >= 4 && bestBonus && bestMult > 1.2f) c = special_line(sp);
    else if (stars == 5) { const char *g[3] = {LK_TR("Ayoba, what a shot!"), LK_TR("Sharp sharp! That's for the lodge wall!"), LK_TR("Hayibo! Magazine cover material!")}; c = g[lk_rand_range(0, 2)]; }
    else if (stars == 4) c = lk_rand_range(0, 1) ? LK_TR("Lekker shot, hey!") : LK_TR("Now that's a proper sighting!");
    else if (stars == 3) c = lk_rand_range(0, 1) ? LK_TR("Nice one! Not bad at all.") : LK_TR("Good shot - frame it bigger for more!");
    else if (herd > 0) c = LK_TR("The whole family! Get closer, hey.");
    else c = LK_TR("Ja, it's a start... keep trying!");
    snprintf(ph->comment, sizeof ph->comment, "%s", c);
    if (extra > 0 && stars >= 2 && strlen(ph->comment) < 40) strcat(ph->comment, LK_TR(" Bonus animal in shot too!"));
    a->shots++;
}

static void capture(Photo *ph, int rx, int ry, int rw, int rh) {
    ph->w = rw;
    ph->h = rh;
    for (int y = 0; y < rh; y++) memcpy(ph->px + y * rw, lk_top + (ry + y) * LK_W + rx, rw * 2);
    int passes = speedLvl == 2 ? 1 : (speedLvl == 3 ? 3 : 0);
    for (int p = 0; p < passes; p++)
        for (int y = 0; y < rh; y++) {
            u16 *r = ph->px + y * rw;
            for (int x = rw - 1; x > 1; x--) r[x] = lk_blend(r[x], lk_blend(r[x - 1], r[x - 2], 16), 14);
        }
}

// ---------------------------------------------------------------- drive state
static int film, shutterAnim, flashT, reviewT, focusLock, lastTx, lastTy, endTimer, aimHold;
static bool reviewing, ending, dragging;
static int tipStep;

static void minutes_str(char *b, int n) {
    static const int start[3] = {6 * 60, 15 * 60 + 30, 19 * 60 + 30};
    int m = start[drive] + wframe * 180 / DRIVE_FRAMES;
    snprintf(b, n, "%02d:%02d", (m / 60) % 24, m % 60);
}

static void keep_best(const Photo *ph) {
    if (ph->species < 0 || ph->points <= 0) return;
    int n = result.nBest;
    int pos = n;
    while (pos > 0 && result.best[pos - 1].points < ph->points) pos--;
    if (pos >= 3) return;
    for (int i = (n < 3 ? n : 2); i > pos; i--) result.best[i] = result.best[i - 1];
    result.best[pos] = *ph;
    if (result.nBest < 3) result.nBest++;
}

static void take_photo(void) {
    int rw = region_w(), rh = region_h();
    int rx = rcx - rw / 2, ry = rcy - rh / 2;
    capture(&cur, rx, ry, rw, rh);
    evaluate(&cur, rx, ry, rw, rh);
    film--;
    result.photosTaken++;
    save.photos++;
    result.score += cur.points;
    if (cur.species >= 0 && cur.stars >= 1) {
        int sp = cur.species;
        bool isNew = save.best[sp] <= 0;
        result.speciesMask |= 1 << sp;
        if (cur.points > save.best[sp]) save.best[sp] = cur.points;
        if (cur.stars > save.stars[sp]) save.stars[sp] = cur.stars;
        if (isNew) {
            result.newSpeciesMask |= 1 << sp;
            char b[64];
            snprintf(b, sizeof b, LK_TR("NEW: %s!"), SPECIES[sp].shortName);
            banner(b, LK_GOLD_L);
            play(S_NEWSP);
            if (SPECIES[sp].bigFive && big5_done() && !(save.flags & FLAG_BIG5)) {
                save.flags |= FLAG_BIG5;
                banner(LK_TR("BIG FIVE COMPLETE!"), LK_GOLD);
                say(LK_TR("Ayoba!! You've photographed the whole Big Five! Badge earned!"), 240);
            }
        }
    }
    keep_best(&cur);
    reviewing = true;
    reviewT = 0;
}

static void tutorial_tips(void) {
    const struct { int t; const char *s; } TIPS[] = {
        {40, LK_TR("Howzit! I'm Ranger Thabo. Spot animals up top as we drive.")},
        {330, LK_TR("Drag on the viewfinder or use the D-pad to aim.")},
        {640, LK_TR("Tap SNAP or press A to shoot. 24 shots on the roll!")},
        {950, LK_TR("Press L to slow down or STOP - moving shots blur!")},
        {1260, LK_TR("B zooms 3x for far animals. Fill the frame!")},
        {1570, LK_TR("Bonus for action shots - and for spotting first!")},
    };
    if (save.flags & FLAG_TUTORIAL) return;
    if (tipStep < 6 && wframe >= TIPS[tipStep].t) { say(TIPS[tipStep].s, 210); tipStep++; }
}

// ---------------------------------------------------------------- HUD drawing
static void draw_top_hud(void) {
    u16 *fb = lk_top;
    int rw = region_w(), rh = region_h();
    int rx = rcx - rw / 2, ry = rcy - rh / 2;
    u16 bc = focusLock ? LK_RGB(90, 240, 120) : LK_WHITE;
    bracket(fb, rx - 1, ry - 1, rw + 2, rh + 2, 10, LK_BLACK);
    bracket(fb, rx, ry, rw, rh, 9, bc);
    lk_fill(fb, rcx - 4, rcy, 3, 1, bc);
    lk_fill(fb, rcx + 2, rcy, 3, 1, bc);
    lk_fill(fb, rcx, rcy - 4, 1, 3, bc);
    lk_fill(fb, rcx, rcy + 2, 1, 3, bc);
    char b[32];
    panel(fb, 2, 2, 82, 19, 18);
    snprintf(b, sizeof b, "%d", result.score);
    tc_draw(fb, 0, LK_FONT_M, 8, 3, b, LK_GOLD_L, LK_BLACK, 1);
    tc_draw(fb, 1, LK_FONT_S, 10 + lk_text_w(LK_FONT_M, b), 7, LK_TR("pts"), LK_WHITE, LK_BLACK, 1);
    panel(fb, 186, 2, 68, 19, 18);
    lk_blit(fb, &IMG_DRIVEIC[drive], 188, 1);
    minutes_str(b, sizeof b);
    tc_draw(fb, 2, LK_FONT_M, 210, 3, b, LK_WHITE, LK_BLACK, 1);
    // rare sighting pointer
    if (rareIdx >= 0 && an[rareIdx].on) {
        int sx = lane_screen_x(&an[rareIdx]);
        if (sx > 262 || sx < -6) {
            int right = sx > 262;
            int ax = right ? 238 : 4, ay = 92 + ((wframe >> 3) & 1);
            blit_flip(fb, &IMG_ARROW, ax, ay, !right);
            const char *nm = SPECIES[an[rareIdx].sp].shortName;
            int tw = lk_text_w(LK_FONT_S, nm);
            tc_draw(fb, 3, LK_FONT_S, right ? 236 - tw : 20, ay + 2, nm, LK_GOLD_L, LK_BLACK, 1);
        } else if (sx > 0 && sx < 256) rareIdx = -1;
    }
    if (bannerTimer > 0) {
        int y = 62 + (bannerTimer > 110 ? (bannerTimer - 110) * 3 : 0);
        tc_draw(fb, 4, LK_FONT_L, 128 - lk_text_w(LK_FONT_L, bannerText) / 2, y, bannerText, bannerCol, LK_BLACK, 2);
    }
    if (msgTimer > 0) {
        int ph = lk_max(32, msgNLines * 12 + 8);
        int y = 23;
        if (msgTimer < 10) y -= (10 - msgTimer) * 5;
        panel(fb, 3, y, 250, ph, 22);
        lk_blit(fb, &IMG_RANGER, 5, y + 1);
        for (int i = 0; i < msgNLines; i++) tc_draw(fb, 5 + i, LK_FONT_S, 38, y + 3 + i * 12, msgLines[i], LK_WHITE, 0, 0);
    }
}

static const char *SPEED_LBL[5] = {"REV", "STOP", "SLOW", "DRIVE", "FAST"};

static int lastFilm = -1, lastZoom = -1, lastShut = -1, lastSpeed = -9;

static void draw_bottom_camera(void) {
    u16 *fb = lk_bot;
    bool full = bottomDirty;
    if (bottomDirty) {
        ks_copy(fb, &IMG_CAMERA);
        lk_text_csh(fb, LK_FONT_S, 228, 170, LK_TR("II PAUSE"), LK_GOLD_L, LK_GREEN_D);
        bottomDirty = false;
    }
    PROF(4);
    int rw = region_w(), rh = region_h();
    int rx = rcx - rw / 2, ry = rcy - rh / 2;
    int shake = speedLvl == 2 ? 1 : (speedLvl == 3 ? 2 : 0);
    if (shake) { rx = lk_clamp(rx + lk_rand_range(-shake, shake), 0, LK_W - rw); ry = lk_clamp(ry + lk_rand_range(-shake, shake), 0, LK_H - rh); }
    vf_blit(fb, lk_top, rx, ry, zoom);
    if (zoom == 3) lk_fill(fb, 4, 163, 192, 1, LK_BLACK);
    PROF(5);
    // viewfinder overlays (redrawn every frame on top of the fresh viewfinder image)
    u16 fc = focusLock ? LK_RGB(90, 240, 120) : LK_WHITE;
    bracket(fb, 76, 64, 48, 40, 7, fc);
    lk_fill(fb, 99, 83, 3, 1, fc);
    lk_fill(fb, 100, 82, 1, 3, fc);
    char b[24];
    snprintf(b, sizeof b, "%dx", zoom);
    tc_draw(fb, 9, LK_FONT_M, 9, 6, b, LK_GOLD_L, LK_BLACK, 1);
    tc_draw(fb, 10, LK_FONT_S, 9, 148, focusLock ? LK_TR("AF LOCK") : "AF", fc, LK_BLACK, 1);
    if (night) tc_draw(fb, 11, LK_FONT_S, 150, 6, LK_TR("SPOTLIGHT"), LK_GOLD_L, LK_BLACK, 1);
    else {  // battery
        lk_fill(fb, 172, 8, 18, 9, LK_WHITE);
        lk_fill(fb, 173, 9, 16, 7, LK_BLACK);
        lk_fill(fb, 190, 10, 2, 5, LK_WHITE);
        lk_fill(fb, 174, 10, 10, 5, LK_RGB(90, 230, 120));
    }
    if (shake && (wframe & 16)) tc_draw(fb, 12, LK_FONT_S, 120, 148, LK_TR("SHAKY! STOP"), LK_RGB(255, 90, 70), LK_BLACK, 1);
    lk_fill(fb, 4, 4, 192, 1, LK_BLACK);
    if (flashT > 0) lk_fill_alpha(fb, 4, 4, 192, 160, LK_WHITE, flashT * 5);
    // panel widgets: only redrawn when their state changes
    if (full || film != lastFilm) {
        if (!full) cam_restore(205, 14, 46, 30);
        snprintf(b, sizeof b, "%d", film);
        lk_text_c(fb, LK_FONT_L, 228, 17, b, film <= 3 ? LK_RGB(170, 30, 20) : LK_RGB(30, 50, 24));
        lastFilm = film;
    }
    if (full || zoom != lastZoom) {
        if (!full) cam_restore(204, 52, 48, 22);
        snprintf(b, sizeof b, LK_TR("ZOOM %dx"), zoom);
        lk_text_csh(fb, LK_FONT_S, 228, 57, b, LK_WHITE, LK_BLACK);
        lastZoom = zoom;
    }
    int sh = shutterAnim > 0;
    if (full || sh != lastShut) {
        if (!full) cam_restore(202, 92, 52, 52);
        if (sh) lk_circle(fb, 228, 118, 22, LK_BLACK, 12);
        lk_text_ol(fb, LK_FONT_M, 228, 110 + sh, "SNAP", LK_WHITE, LK_RGB(110, 20, 20));
        lk_text_csh(fb, LK_FONT_S, 228, 128 + sh, "(A)", LK_GOLD_L, LK_RGB(110, 20, 20));
        lastShut = sh;
    }
    if (full || speedLvl != lastSpeed) {
        if (!full) cam_restore(3, 171, 194, 18);
        for (int i = 0; i < 5; i++) {
            int x = 4 + i * 38;
            bool sel = i == speedLvl + 1;
            if (sel) {
                lk_round_rect(fb, x + 1, 172, 36, 16, 6, LK_GOLD, 32);
                lk_round_rect(fb, x + 2, 173, 34, 7, 4, LK_WHITE, 10);
                lk_text_c(fb, LK_FONT_S, x + 19, 174, SPEED_LBL[i], LK_GREEN_D);
            } else {
                lk_text_c(fb, LK_FONT_S, x + 19, 174, SPEED_LBL[i], LK_RGB(150, 150, 150));
            }
            if (i > 0) lk_fill(fb, x, 174, 1, 12, LK_RGB(60, 60, 64));
        }
        lastSpeed = speedLvl;
    }
}

static void draw_polaroid(u16 *fb, const Photo *ph, int ox, int oy, int t) {
    // card
    lk_fill_alpha(fb, ox + 4, oy + 4, 160, 168, LK_BLACK, 12);
    lk_fill(fb, ox, oy, 160, 168, LK_RGB(250, 248, 240));
    lk_fill(fb, ox, oy + 166, 160, 2, LK_RGB(220, 214, 200));
    LkImage im = {ph->w, ph->h, ph->px};
    lk_blit_scaled(fb, &im, 0, 0, ph->w, ph->h, ox + 8, oy + 8, 144, 120, 0);
    lk_fill(fb, ox + 8, oy + 8, 144, 1, LK_RGB(200, 196, 186));
    // caption
    lk_text(fb, LK_FONT_S, ox + 9, oy + 131, ph->line1, LK_RGB(40, 40, 60));
    int shown = lk_clamp((t - 14) / 9, 0, ph->stars);
    for (int i = 0; i < 5; i++) lk_blit(fb, i < shown ? &IMG_STAR_ON : &IMG_STAR_OFF, ox + 9 + i * 14, oy + 147);
    char b[24];
    snprintf(b, sizeof b, "+%d", ph->points);
    lk_text(fb, LK_FONT_M, ox + 156 - lk_text_w(LK_FONT_M, b), oy + 145, b, LK_GREEN);
}

static void draw_bottom_review(void) {
    u16 *fb = lk_bot;
    ks_copy(fb, &IMG_MENUBG);
    int slide = reviewT < 12 ? (12 - reviewT) * 16 : 0;
    draw_polaroid(fb, &cur, 10, 12 + slide, reviewT);
    // ranger comment
    lk_blit(fb, &IMG_RANGER, 186, 14);
    lk_round_rect(fb, 176, 48, 74, 112, 6, LK_RGB(255, 250, 235), 32);
    lk_round_rect(fb, 196, 44, 10, 6, 2, LK_RGB(255, 250, 235), 32);
    lk_text_wrap(fb, LK_FONT_S, 180, 52, 68, cur.comment, LK_RGB(50, 40, 30), 12);
    lk_text_c(fb, LK_FONT_S, 213, 166, LK_TR("A: next"), LK_RGB(70, 50, 30));
    if (flashT > 0) lk_fill_alpha(fb, 0, 0, 256, 192, LK_WHITE, flashT * 5);
}

// ---------------------------------------------------------------- pause
static int pause_menu(void) {
    const char *items[] = {LK_TR("Resume"), LK_TR("Restart drive"), LK_TR("Quit to title")};
    LkMenu m = {0, 3, items, 48, 56, 160, 28, 10};
    lk_music_volume(40);
    engine_set(0);
    lk_ui_select();
    while (1) {
        lk_input();
        int r = lk_menu_update(&m);
        if (lk_down & (KEY_START | KEY_B)) { r = 0; lk_ui_back(); }
        world_render_top();
        bottomDirty = true;
        draw_bottom_camera();
        draw_top_hud();
        dim_screen(lk_top);
        lk_text_ol(lk_top, LK_FONT_XL, 128, 70, LK_TR("PAUSED"), LK_GOLD, LK_BLACK);
        lk_text_csh(lk_top, LK_FONT_S, 128, 110, DRIVE_NAMES[drive], LK_WHITE, LK_BLACK);
        dim_screen(lk_bot);
        lk_menu_draw(lk_bot, &m);
        lk_present();
        if (r >= 0) {
            lk_music_volume(night ? 70 : 96);
            engine_set(speedLvl);
            bottomDirty = true;
            return r;
        }
    }
}

// ---------------------------------------------------------------- the drive loop
int drive_run(int d) {
    world_reset(d, false);
    memset(&result, 0, sizeof result);
    result.drive = d;
    film = FILM;
    shutterAnim = flashT = reviewT = focusLock = endTimer = aimHold = 0;
    reviewing = ending = dragging = false;
    tipStep = 0;
    rcx = 128;
    rcy = 136;
    music_drive(night ? 70 : 96);
    engine_start();
    engine_set(speedLvl);
    if (night) crickets_start();
    if (night) say(LK_TR("Night drive! The spotlight follows your camera - look for glowing eyes."), 260);
    else if (save.flags & FLAG_TUTORIAL) say(d == DRIVE_MORNING ? LK_TR("Morning! The bush is waking up. Let's find some animals.") : LK_TR("Golden hour, my china. Perfect light for photos!"), 200);
    lk_brightness(-16);
    int ret = 0;
    u32 lastV = ks_vbl;
    int starsPlayed = 0;
    bool snapNow = false;
    bottomDirty = true;
    for (int f = 0;; f++) {
        lk_input();
        u32 now = ks_vbl;
        int steps = lk_clamp((int)(now - lastV), 1, 3);
        lastV = now;
        if (f < 16) lk_brightness(-16 + f);
        if (reviewing) {
            if (reviewT == 0) starsPlayed = 0;
            reviewT += steps;
            if (starsPlayed < cur.stars && reviewT >= 14 + 9 * (starsPlayed + 1)) { starsPlayed++; play(S_STAR); }
            if ((reviewT > 16 && (lk_down & (KEY_A | KEY_B | KEY_START) || lk_tapped)) || reviewT > 240) {
                reviewing = false;
                bottomDirty = true;
                play(S_WIND);
                if (film == 0) { ending = true; result.outOfFilm = true; say(LK_TR("Eish, out of film! Back to camp for a cold drink."), 200); }
            }
        } else if (!ending) {
            if (lk_down & KEY_START || lk_tap_in(203, 164, 50, 26)) {
                int r = pause_menu();
                if (r == 1) { ret = 1; break; }
                if (r == 2) { ret = 2; break; }
                lk_input();
            }
            // speed
            int ol = speedLvl;
            if (lk_down & KEY_L) speedLvl = lk_max(-1, speedLvl - 1);
            if (lk_down & KEY_R) speedLvl = lk_min(3, speedLvl + 1);
            for (int i = 0; i < 5; i++) if (lk_tap_in(4 + i * 38, 170, 38, 20)) speedLvl = i - 1;
            if (ol != speedLvl) { lk_ui_move(); engine_set(speedLvl); }
            // zoom
            if (lk_down & KEY_B || lk_tap_in(203, 50, 50, 26)) {
                zoom = zoom == 2 ? 3 : 2;
                play(S_ZOOM);
            }
            // aim: d-pad
            int sp = aimHold > 14 ? 4 : 2;
            if (lk_held & (KEY_LEFT | KEY_RIGHT | KEY_UP | KEY_DOWN)) aimHold++; else aimHold = 0;
            if (lk_held & KEY_LEFT) rcx -= sp;
            if (lk_held & KEY_RIGHT) rcx += sp;
            if (lk_held & KEY_UP) rcy -= sp;
            if (lk_held & KEY_DOWN) rcy += sp;
            // aim: stylus drag on viewfinder
            if (lk_tapped && lk_tx >= 4 && lk_tx < 196 && lk_ty >= 4 && lk_ty < 164) { dragging = true; lastTx = lk_tx; lastTy = lk_ty; }
            if (dragging && lk_touching) {
                int k = zoom == 2 ? 3 : 2;   // drag sensitivity (x/4)
                rcx += (lk_tx - lastTx) * k / 4;
                rcy += (lk_ty - lastTy) * k / 4;
                if ((lk_tx - lastTx) * k / 4 != 0) lastTx = lk_tx;
                if ((lk_ty - lastTy) * k / 4 != 0) lastTy = lk_ty;
            }
            if (!lk_touching) dragging = false;
            int rw = region_w(), rh = region_h();
            rcx = lk_clamp(rcx, rw / 2, LK_W - rw / 2);
            rcy = lk_clamp(rcy, rh / 2 + 22, LK_H - rh / 2);
            // shutter
            bool snap = (lk_down & KEY_A) || (lk_tapped && (lk_tx - 228) * (lk_tx - 228) + (lk_ty - 118) * (lk_ty - 118) < 27 * 27);
            if (snap) {
                shutterAnim = 8;
                if (film > 0) { flashT = 6; play(S_SHUTTER); }
                else { play(S_EMPTY); say(LK_TR("Out of film!"), 90); }
            }
            for (int k = 0; k < steps; k++) world_update();
            tutorial_tips();
            if (wframe >= DRIVE_FRAMES && !ending) {
                ending = true;
                say(night ? LK_TR("Time's up - back to camp. What a night!") : LK_TR("That's the drive done - back to camp!"), 200);
            }
            // autofocus lock: an animal under the reticle centre
            int lock = 0;
            for (int i = 0; i < MAX_AN; i++) {
                if (!an[i].on) continue;
                int x, y, w, h;
                anim_box(&an[i], &x, &y, &w, &h);
                if (rcx >= x + w / 6 && rcx < x + w - w / 6 && rcy >= y && rcy < y + h) { lock = 1; break; }
            }
            if (lock && !focusLock) play_v(S_FOCUS, 50, 64);
            focusLock = lock;
            snapNow = snap && film > 0;
        } else {
            for (int k = 0; k < steps; k++) world_update();
            endTimer += steps;
            if (endTimer > 150) break;
        }
        shutterAnim = lk_max(0, shutterAnim - steps);
        flashT = lk_max(0, flashT - steps);
        msgTimer = lk_max(0, msgTimer - steps);
        bannerTimer = lk_max(0, bannerTimer - steps);
#if KS_DEBUG_FPS
        cpuStartTiming(0);
        u32 t0 = cpuGetTiming();
        world_render_top();
        if (snapNow) { take_photo(); snapNow = false; }
        u32 t1 = cpuGetTiming();
        if (reviewing) draw_bottom_review();
        else draw_bottom_camera();
        u32 t2 = cpuGetTiming();
        draw_top_hud();
        u32 t3 = cpuGetTiming();
        static u32 pres;
        {
            char tb[96];
            snprintf(tb, sizeof tb, "sk%lu ht%lu gr%lu an%lu gs%lu cam%lu vf%lu bh%lu H%lu", (unsigned long)((ks_prof[0] - t0) >> 10), (unsigned long)((ks_prof[1] - ks_prof[0]) >> 10),
                     (unsigned long)((ks_prof[2] - ks_prof[1]) >> 10), (unsigned long)((ks_prof[3] - ks_prof[2]) >> 10), (unsigned long)((t1 - ks_prof[3]) >> 10),
                     (unsigned long)((ks_prof[4] - t1) >> 10), (unsigned long)((ks_prof[5] - ks_prof[4]) >> 10), (unsigned long)((t2 - ks_prof[5]) >> 10), (unsigned long)((t3 - t2) >> 10));
            (void)pres;
            lk_fill(lk_top, 0, 60, 256, 26, LK_BLACK);
            lk_text(lk_top, LK_FONT_S, 2, 61, tb, LK_WHITE);
            lk_text(lk_top, LK_FONT_S, 2, 73, tb + 34, LK_WHITE);
        }
#else
        world_render_top();
        if (snapNow) { take_photo(); snapNow = false; }
        if (reviewing) draw_bottom_review();
        else draw_bottom_camera();
        draw_top_hud();
#endif
#if KS_DEBUG_FPS
        {
            static u32 lastV, fr, shown;
            fr++;
            if (ks_vbl - lastV >= 60) { shown = fr * 60 / (ks_vbl - lastV); fr = 0; lastV = ks_vbl; }
            char fb_[16];
            snprintf(fb_, sizeof fb_, "%lu fps", (unsigned long)shown);
            lk_text_sh(lk_top, LK_FONT_M, 100, 3, fb_, LK_RED, LK_BLACK);
        }
        u32 t4 = cpuGetTiming();
        lk_present();
        pres = cpuGetTiming() - t4;
#else
        lk_present();
#endif
    }
    engine_stop();
    crickets_stop();
    if (ret == 0) {
        save.flags |= FLAG_TUTORIAL;
        save.drives++;
        int nsp = 0;
        for (int i = 0; i < NSPECIES; i++) if (result.speciesMask & (1 << i)) nsp++;
        result.varietyBonus = nsp * 50;
        bool all5 = true;
        for (int i = 0; i < NSPECIES; i++) if (SPECIES[i].bigFive && !(result.speciesMask & (1 << i))) all5 = false;
        result.big5Bonus = all5 ? 1000 : 0;
        result.score += result.varietyBonus + result.big5Bonus;
    }
    save_write();
    lk_fade_out(16);
    lk_music_stop();
    return ret;
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_drive_c(void) {
    for (unsigned i = 0; i < sizeof(SPEED_LBL) / sizeof(SPEED_LBL[0]); i++) SPEED_LBL[i] = lk_tr(SPEED_LBL[i]);
}
