// Lekker Load Shedding Dash - gameplay
#include "game.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define FX 8
volatile u32 vblanks;
static void vbl_count(void) { vblanks++; }
void vbl_init(void) { irqSet(IRQ_VBLANK, vbl_count); irqEnable(IRQ_VBLANK); }
#define BATT_MAX 1000000          // 100.00% * 10000
#define PCT(n) ((n) * 10000)

enum { OB_DOG, OB_BIN, OB_BRAAI, OB_POTHOLE, OB_HOLE, OB_TROLLEY, OB_BOOM, OB_CABLES, OB_HADEDA, OB_COUNT };
typedef struct { int fw, fh, frames, hx0, hy0, hx1, hy1, y, slide, ground, anim; } ObDef;
static const ObDef OBD[OB_COUNT] = {
    [OB_DOG] = {36, 24, 4, 4, 7, 32, 22, GROUND_Y - 23, 0, 0, 5},
    [OB_BIN] = {22, 32, 1, 3, 4, 19, 31, GROUND_Y - 31, 0, 0, 0},
    [OB_BRAAI] = {34, 30, 1, 3, 6, 31, 29, GROUND_Y - 29, 0, 0, 0},
    [OB_POTHOLE] = {42, 10, 1, 10, 0, 32, 10, GROUND_Y - 6, 0, 1, 0},
    [OB_HOLE] = {48, 30, 1, 5, 12, 46, 30, GROUND_Y - 27, 0, 0, 0},
    [OB_TROLLEY] = {34, 30, 1, 3, 3, 31, 29, GROUND_Y - 29, 0, 0, 0},
    [OB_BOOM] = {76, 56, 1, 0, 16, 64, 24, GROUND_Y - 47, 1, 0, 0},
    [OB_CABLES] = {30, 150, 1, 4, 96, 26, 149, GROUND_Y - 172, 1, 0, 0},
    [OB_HADEDA] = {32, 20, 3, 2, 5, 28, 16, GROUND_Y - 47, 1, 0, 6},
};

enum { IT_COIN, IT_BATTERY, IT_BANK, IT_LAMP, IT_PU_GEN, IT_PU_INV, IT_PU_CANDLE, IT_PU_SOLAR };
enum { P_SPARK, P_DUST, P_SMOKE, P_ZAP, P_CONF };
enum { PW_ON, PW_GOING_OFF, PW_OFF, PW_COMING_ON };

typedef struct { bool on; int type, x, y, vx, anim, knock, kvy, ky, tip; bool seen; } Obst;   // x in FX world coords
typedef struct { bool on; int type, x, y, t; } Item;
typedef struct { bool on; int type, x, y, vx, vy, life, max; u16 col; } Part;   // screen coords FX
typedef struct { bool on; int x, y, life; char s[32]; u16 col; } Floater;
typedef struct { const char *title; char msg[160]; int dur, serial; } Note;

#define MAXOB 14
#define MAXIT 48
#define MAXP 64
#define MAXFL 8

static Obst obs[MAXOB];
static Item items[MAXIT];
static Part parts[MAXP];
static Floater floats[MAXFL];

// world/camera
static int cam;              // FX
static int camPx;
static int speed;            // FX px/frame
static int speedMul;         // 0..256
static int frame;
static int taxiT;

// runner
static int feet, vy, jumps, slideT, slideTotal, stumbleT, invT, runAnim, flipT, coyote, jumpBuf;
static bool onGround, slideQueued;
static int battery, lowWarn;
static int genT, invrT, candleT, solarT;
static int bubbleT; static const char *bubbleS;
static int shakeT;

// stage / power
static int stage, cycle, pw, pwT, litLen, darkLen;
static int stageBannerT;
static bool tutorial;
static int tipsShown;
static int hintT; static const char *hintS; static int hintX;

// shop (charge point) & robot set piece
static bool shopOn; static int shopX, shopState;  // 0 open, 1 used, 2 closed (power went off)
static bool robotOn; static int robotX;

// spawning
static int nextSpawn;        // world px
static int itemClock, puClock, tutStep, robotClock;

// results
static RunResult res;
static int bonus;

// notifications
static Note noteQ[4];
static int noteN, noteT, noteSerial;

// pressed-button visuals
static int jumpBtnT, slideBtnT;

// ---------------------------------------------------------------- helpers
static void notify(const char *title, const char *msg) {
    // newest news wins: drop anything still waiting so messages are never stale
    if (noteN >= 2) noteN = 1;
    if (noteN == 1 && noteT > 50) noteN = 0;
    noteQ[noteN].title = title;
    strncpy(noteQ[noteN].msg, msg, sizeof(noteQ[0].msg) - 1);
    noteQ[noteN].msg[sizeof(noteQ[0].msg) - 1] = 0;
    noteQ[noteN].dur = 140;
    noteQ[noteN].serial = ++noteSerial;
    if (noteN == 0) { noteT = 0; sfx_vol(SFX_NOTIFY, 90, 64); }
    noteN++;
}

static void say(const char *s, int t) { bubbleS = s; bubbleT = t; }

static void floater(int x, int y, const char *s, u16 col) {
    for (int i = 0; i < MAXFL; i++) if (!floats[i].on) {
        floats[i].on = true; floats[i].x = x; floats[i].y = y << FX; floats[i].life = 50; floats[i].col = col;
        strncpy(floats[i].s, s, 31); floats[i].s[31] = 0;
        return;
    }
}

static void part(int type, int x, int y, int vx, int vy, int life, u16 col) {
    for (int i = 0; i < MAXP; i++) if (!parts[i].on) {
        Part *p = &parts[i];
        p->on = true; p->type = type; p->x = x << FX; p->y = y << FX; p->vx = vx; p->vy = vy; p->life = p->max = life; p->col = col;
        return;
    }
}

static void burst(int type, int x, int y, int n, int spread) {
    for (int i = 0; i < n; i++)
        part(type, x + lk_rand_range(-4, 4), y + lk_rand_range(-4, 4), lk_rand_range(-spread, spread), lk_rand_range(-spread - 80, spread / 2),
             lk_rand_range(14, 26), 0);
}

static void confetti(int x, int y, int n) {
    static const u16 cols[6] = {LK_GREEN, LK_GOLD, LK_RED, LK_BLUE, LK_WHITE, LK_BLACK};
    for (int i = 0; i < n; i++)
        part(P_CONF, x + lk_rand_range(-20, 20), y + lk_rand_range(-10, 10), lk_rand_range(-300, 300), lk_rand_range(-600, -100),
             lk_rand_range(40, 70), cols[lk_rand() % 6]);
}

static int stage_speed(int s) {
    int v = 512 + (s - 1) * 77;
    if (cycle > 8) v += (cycle - 8) * 20;
    if (v > 1200) v = 1200;
    if (tutorial && s == 1) v = 470;
    return v;
}
static int stage_lit(int s) {
    if (s == 1) return (tutorial ? 34 : 26) * 60;
    int v = 26 - 2 * s;
    if (v < 14) v = 14;
    return v * 60;
}
static int stage_dark(int s) { int v = 7 + s; if (v > 15) v = 15; return v * 60; }
static int stage_drain(int s) { return 139 + (s - 1) * 23 + (cycle > 8 ? (cycle - 8) * 6 : 0); }

static int runner_wx(void) { return camPx + RUNNER_X + 22; }   // world px of runner centre

// ---------------------------------------------------------------- spawning
static Obst *spawn_ob(int type, int wx) {
    for (int i = 0; i < MAXOB; i++) if (!obs[i].on) {
        Obst *o = &obs[i];
        memset(o, 0, sizeof *o);
        o->on = true; o->type = type; o->x = wx << FX; o->y = OBD[type].y;
        if (type == OB_DOG) o->vx = -260;
        if (type == OB_TROLLEY) o->vx = -110;
        if (type == OB_HADEDA) o->vx = -300;
        return o;
    }
    return NULL;
}

static void spawn_item(int type, int wx, int y) {
    for (int i = 0; i < MAXIT; i++) if (!items[i].on) {
        items[i].on = true; items[i].type = type; items[i].x = wx << FX; items[i].y = y; items[i].t = lk_rand() & 63;
        return;
    }
}

static void coin_row(int wx, int n, int y) {
    for (int i = 0; i < n; i++) spawn_item(IT_COIN, wx + i * 18, y);
}

// coins following a jump arc centred on cx
static void coin_arc(int cx, int n, int height) {
    for (int i = 0; i < n; i++) {
        int dx = (i - (n - 1) / 2) * 20;
        int half = (n / 2) * 20 + 10;
        int h = height * (half * half - dx * dx) / (half * half);
        spawn_item(IT_COIN, cx + dx - 7, GROUND_Y - 22 - h);
    }
}

static int allowed_obstacle(bool slideOk) {
    int pool[16], n = 0;   // DOG is listed twice: n can exceed OB_COUNT
    pool[n++] = OB_BIN; pool[n++] = OB_BRAAI; pool[n++] = OB_POTHOLE; pool[n++] = OB_DOG;
    if (stage >= 2) { pool[n++] = OB_TROLLEY; pool[n++] = OB_HOLE; pool[n++] = OB_DOG; }
    if (slideOk) {
        pool[n++] = OB_BOOM;
        if (stage >= 2) pool[n++] = OB_CABLES;
        if (stage >= 3) pool[n++] = OB_HADEDA;
    }
    return pool[lk_rand() % n];
}

static int charge_item_type(void) {
    int r = lk_rand() % 100;
    if (pw == PW_OFF || pw == PW_GOING_OFF) return r < 50 ? IT_LAMP : (r < 80 ? IT_BATTERY : IT_BANK);
    return r < 55 ? IT_BATTERY : (r < 80 ? IT_BANK : IT_LAMP);
}

static int item_h(int type) { return type == IT_BATTERY ? 20 : type == IT_BANK ? 13 : type == IT_LAMP ? 20 : type == IT_COIN ? 14 : 22; }

// returns the world length used by the pattern
static int spawn_pattern(int wx) {
    int sp = speed >> 4;  // speed in px/16 frames
    // tutorial script
    if (tutorial && tutStep < 11) {
        int st = tutStep++;
        Obst *o;
        switch (st) {
        case 0: return 120;
        case 1: o = spawn_ob(OB_BIN, wx); if (o) o->tip = 1; return 60;
        case 2: coin_row(wx, 6, GROUND_Y - 24); return 110;
        case 3: o = spawn_ob(OB_BRAAI, wx); if (o) o->tip = 2; coin_arc(wx + 17, 5, 54); spawn_item(IT_COIN, wx + 10, GROUND_Y - 112); return 60;
        case 4: spawn_item(IT_BATTERY, wx, GROUND_Y - 70); spawn_item(IT_BATTERY, wx + 40, GROUND_Y - 30); return 60;
        case 5: o = spawn_ob(OB_BOOM, wx); if (o) o->tip = 3; coin_row(wx + 8, 3, GROUND_Y - 16); return 90;
        case 6: coin_row(wx, 5, GROUND_Y - 50); return 100;
        case 7: o = spawn_ob(OB_DOG, wx + 60); if (o) o->tip = 4; return 100;
        case 8: spawn_item(IT_BANK, wx, GROUND_Y - 40); return 40;
        case 9: o = spawn_ob(OB_POTHOLE, wx); if (o) o->tip = 5; coin_arc(wx + 21, 3, 40); return 60;
        case 10: spawn_item(IT_PU_CANDLE, wx, GROUND_Y - 64); return 40;
        }
    }
    int r = lk_rand() % 100;
    if (itemClock <= 0) {
        itemClock = lk_rand_range(330, 480) + stage * 25;
        int t = charge_item_type();
        if (lk_rand() & 1) {
            Obst *o = spawn_ob(allowed_obstacle(false), wx);
            (void)o;
            spawn_item(t, wx + 8, GROUND_Y - 78);
            return 60;
        }
        coin_row(wx, 3, GROUND_Y - 24);
        spawn_item(t, wx + 60, GROUND_Y - 34);
        coin_row(wx + 84, 3, GROUND_Y - 24);
        return 140;
    }
    if (puClock <= 0) {
        puClock = lk_rand_range(1300, 1900);
        int pu = IT_PU_GEN + (lk_rand() % 4);
        if ((pw == PW_ON && pwT < 600) || pw == PW_OFF) pu = (lk_rand() & 1) ? IT_PU_CANDLE : IT_PU_GEN;
        spawn_ob(OB_BIN, wx);
        spawn_item(pu, wx, GROUND_Y - 84);
        return 60;
    }
    if (r < 50) {
        int t = allowed_obstacle(true);
        spawn_ob(t, wx);
        int w = OBD[t].fw;
        if (OBD[t].slide) {
            if (lk_rand() & 1) coin_row(wx + 6, (w - 10) / 18 + 1, GROUND_Y - 16);
        } else if (lk_rand() % 100 < 45) {
            coin_arc(wx + w / 2, 5, 52);
        }
        return w;
    }
    if (r < 66) {
        int n = lk_rand_range(4, 7);
        int y = (lk_rand() & 1) ? GROUND_Y - 24 : GROUND_Y - 60;
        coin_row(wx, n, y);
        return n * 18;
    }
    if (r < 84 && stage >= 3) {
        // double: two obstacles; second right after landing
        int a = allowed_obstacle(false), b = allowed_obstacle(stage >= 4);
        spawn_ob(a, wx);
        int gap = (sp * 40) >> 4;   // ~40 frames of running
        if (gap < 70) gap = 70;
        int x2 = wx + OBD[a].fw + gap;
        spawn_ob(b, x2);
        return x2 - wx + OBD[b].fw;
    }
    // ground obstacle with a high coin (double-jump reward)
    int t = allowed_obstacle(false);
    spawn_ob(t, wx);
    coin_arc(wx + OBD[t].fw / 2, 5, 52);
    spawn_item(IT_COIN, wx + OBD[t].fw / 2 - 7, GROUND_Y - 118);
    return OBD[t].fw;
}

static void spawn_update(void) {
    while (camPx + 300 >= nextSpawn) {
        int len = spawn_pattern(nextSpawn);
        int gapMin = (speed * 50) >> FX;
        int gapR = 230 - stage * 18;
        if (gapR < 50) gapR = 50;
        int gap = gapMin + lk_rand_range(30, 30 + gapR);
        if (pw == PW_OFF || pw == PW_GOING_OFF) gap += 40;   // a bit kinder in the dark
        if (tutorial && tutStep < 11) gap += 50;
        nextSpawn += len + gap;
    }
    if (robotClock <= 0 && !robotOn) {
        robotOn = true;
        robotX = camPx + 300;
        robotClock = lk_rand_range(900, 1500);
    }
}

static void spawn_shop(void) {
    shopOn = true;
    shopState = 0;
    // reached ~2s before the power goes off at constant speed
    int frames = litLen - 200;
    if (frames < 300) frames = 300;
    shopX = runner_wx() + ((speed * frames) >> FX) - 54;
}

// ---------------------------------------------------------------- power / stages
static void power_set(int s) {
    pw = s;
    pwT = 0;
    if (s == PW_GOING_OFF) {
        sfx(SFX_POWERDOWN);
        mus_switch(MUS_DARK);
        res.blackouts++;
        if (shopOn && shopState == 0) shopState = 2;
    } else if (s == PW_OFF) {
        say("Eish!", 70);
        sfx_vol(SFX_EISH, 127, 64);
        if (tutorial && !(tipsShown & 64)) { tipsShown |= 64; notify("Shedule", LK_TR("Blackout! Your phone torch lights the way, but it drains more battery.")); }
        else notify("Shedule", LK_TR("Load shedding in progress. Stay in the light, bru!"));
    } else if (s == PW_COMING_ON) {
        sfx(SFX_FLICKER);
        mus_switch(MUS_MAIN);
    } else if (s == PW_ON) {
        sfx_vol(SFX_AYOBA, 127, 64);
        say("Ayoba!", 80);
        confetti(RUNNER_X + 22, 90, 26);
        bonus += 100 * stage;
        char b[40];
        snprintf(b, sizeof b, LK_TR("+%d SURVIVED!"), 100 * stage);
        floater(RUNNER_X + 22, 70, b, LK_GOLD_L);
        cycle++;
        if (stage < 8) {
            stage++;
            stageBannerT = 150;
            sfx(SFX_STAGE);
            char m[160];
            const char *quips[9] = {"", "", LK_TR("Hold thumbs!"), LK_TR("Charge everything!"), LK_TR("Light the candles!"), LK_TR("Eish, it's getting serious."),
                                           LK_TR("Hayibo! Stage 6!"), LK_TR("Stage 7?! Sjoe..."), LK_TR("STAGE 8! Run, bru, RUN!")};
            snprintf(m, sizeof m, LK_TR("PowerCo moves to Stage %d from now. %s"), stage, quips[stage]);
            notify("Shedule", m);
        } else {
            notify("Shedule", LK_TR("Still Stage 8. PowerCo says 'sorry for the inconvenience'."));
        }
        if (stage > res.maxStage) res.maxStage = stage;
        speed = stage_speed(stage);
        litLen = stage_lit(stage);
        darkLen = stage_dark(stage);
        spawn_shop();
    }
}

static void power_update(void) {
    pwT++;
    switch (pw) {
    case PW_ON: {
        int left = litLen - pwT;
        if (left <= 300 && left > 0 && left % 60 == 0) sfx_vol(SFX_NOTIFY, 70 + (300 - left) / 6, 64);
        if (left == 600) notify("Shedule", LK_TR("Power goes off in 10 seconds! Charge up now-now."));
        if (left <= 0) power_set(PW_GOING_OFF);
        break;
    }
    case PW_GOING_OFF:
        if (pwT >= 40) power_set(PW_OFF);
        break;
    case PW_OFF:
        if (pwT >= darkLen) power_set(PW_COMING_ON);
        break;
    case PW_COMING_ON:
        if (pwT >= 36) power_set(PW_ON);
        break;
    }
}

// is the scene lit this frame (handles flicker)?
static bool scene_lit(void) {
    if (pw == PW_ON) return true;
    if (pw == PW_OFF) return false;
    if (pw == PW_GOING_OFF) {
        static const u8 pat[40] = {1,1,1,0,0,1,1,1,1,0,0,0,1,1,0,0,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0};
        return pat[pwT < 40 ? pwT : 39];
    }
    static const u8 pat2[36] = {0,0,1,0,0,0,1,1,0,0,0,1,0,1,1,1,0,0,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,1,1,1};
    return pat2[pwT < 36 ? pwT : 35];
}

// ---------------------------------------------------------------- runner
static void runner_box(int *x0, int *y0, int *x1, int *y1) {
    int f = feet >> FX;
    if (slideT > 0) { *x0 = RUNNER_X + 8; *x1 = RUNNER_X + 40; *y0 = f - 15; *y1 = f - 2; }
    else if (!onGround) { *x0 = RUNNER_X + 14; *x1 = RUNNER_X + 30; *y0 = f - 38; *y1 = f - 6; }
    else { *x0 = RUNNER_X + 14; *x1 = RUNNER_X + 30; *y0 = f - 38; *y1 = f - 2; }
}

static void do_jump(void) {
    if (onGround || coyote > 0) {
        vy = -1536;
        jumps = 1;
        onGround = false;
        coyote = 0;
        slideT = 0;
        sfx(SFX_JUMP);
        burst(P_DUST, RUNNER_X + 20, GROUND_Y - 4, 3, 120);
        res.dist += 0;
    } else if (jumps == 1) {
        vy = -1380;
        jumps = 2;
        flipT = 24;
        sfx(SFX_DJUMP);
        burst(P_SPARK, RUNNER_X + 22, (feet >> FX) - 10, 4, 200);
    } else {
        jumpBuf = 7;
    }
}

static void hurt(Obst *o) {
    if (genT > 0) {
        o->knock = 1;
        o->kvy = -900;
        o->ky = 0;
        sfx(SFX_ZAP);
        bonus += 25;
        floater(RUNNER_X + 40, (feet >> FX) - 50, LK_TR("+25 BOOF!"), LK_GOLD_L);
        burst(P_ZAP, RUNNER_X + 40, (feet >> FX) - 20, 5, 250);
        shakeT = 6;
        return;
    }
    if (invT > 0) return;
    // one hit = game over
    battery = 0;
    res.crashed = true;
    res.hits++;
    stumbleT = 46;
    invT = 100;
    shakeT = 12;
    slideT = 0;
    sfx(SFX_HIT);
    const char *ouch[5] = {"Eish!", "Yoh!", "Haibo!", "Aikona!", LK_TR("Ag no!")};
    if (o->type == OB_DOG) say("Haibo!", 50);
    else if (o->type == OB_HADEDA) say("Voetsek!", 50);
    else if (o->type == OB_POTHOLE || o->type == OB_HOLE) say(LK_TR("Pothole!"), 50);
    else say(ouch[lk_rand() % 5], 50);
    burst(P_DUST, RUNNER_X + 26, (feet >> FX) - 6, 6, 260);
}

static void collect(Item *it) {
    int sx = (it->x >> FX) - camPx, sy = it->y;
    it->on = false;
    char b[32];
    switch (it->type) {
    case IT_COIN:
        res.coins++; bonus += 10; sfx_vol(SFX_COIN, 90, 64);
        burst(P_SPARK, sx + 7, sy + 7, 2, 120);
        return;
    case IT_BATTERY: battery += PCT(8); bonus += 25; sfx(SFX_BATTERY); floater(sx + 5, sy, "+8%", LK_RGB(120, 255, 140)); break;
    case IT_BANK: battery += PCT(20); bonus += 50; sfx(SFX_BATTERY); floater(sx + 8, sy, "+20%", LK_RGB(120, 255, 140)); say("Lekker!", 40); break;
    case IT_LAMP: battery += PCT(12); bonus += 40; sfx(SFX_BATTERY); floater(sx + 6, sy, "+12%", LK_RGB(255, 240, 140)); break;
    default: {
        const char *names[4] = {LK_TR("GENERATOR!"), LK_TR("INVERTER!"), LK_TR("CANDLE!"), LK_TR("SOLAR!")};
        const char *msgs[4] = {LK_TR("Generator! Unstoppable + magnet. Vroom vroom!"), LK_TR("Inverter! Your battery won't drain for a bit."),
                                      LK_TR("Candle! Bigger light circle in the dark."), LK_TR("Solar panel! Charging you up as you run.")};
        int k = it->type - IT_PU_GEN;
        res.powerups++;
        bonus += 100;
        sfx(SFX_POWERUP);
        floater(sx + 11, sy - 4, names[k], LK_GOLD_L);
        notify(LK_TR("Power-up"), msgs[k]);
        say("Sharp!", 40);
        if (k == 0) { genT = 360; gen_loop(true); }
        if (k == 1) invrT = 600;
        if (k == 2) candleT = 900;
        if (k == 3) solarT = 480;
        burst(P_SPARK, sx + 11, sy + 11, 8, 300);
        return;
    }
    }
    (void)b;
    if (battery > BATT_MAX) battery = BATT_MAX;
    burst(P_SPARK, sx + 6, sy + 6, 5, 200);
}

// ---------------------------------------------------------------- update
static void update_world(bool jumpP, bool slideP, bool slideH) {
    frame++;
    taxiT++;
    // speed (stumble slow-down)
    int mul = 256;
    if (stumbleT > 0) {
        stumbleT--;
        mul = stumbleT > 22 ? 70 : 70 + (22 - stumbleT) * 8;
    }
    speedMul = mul;
    int step = (speed * mul) >> 8;
    cam += step;
    camPx = cam >> FX;
    res.dist = camPx / 12;

    // ---- runner input & physics
    if (jumpBuf > 0) jumpBuf--;
    if (coyote > 0) coyote--;
    if (jumpP && stumbleT < 30) do_jump();
    if (slideP) {
        if (onGround) {
            if (slideT <= 0) { sfx_vol(SFX_SLIDE, 100, 64); burst(P_DUST, RUNNER_X + 30, GROUND_Y - 3, 3, 150); slideTotal = 0; }
            slideT = 32;
        } else {
            vy = vy < 600 ? 600 : vy;   // fast fall
            slideQueued = true;
        }
    }
    if (slideT > 0) {
        slideT--;
        slideTotal++;
        if (slideH && slideT < 8 && slideTotal < 90) slideT = 8;
        if ((frame & 3) == 0) part(P_DUST, RUNNER_X + 36, GROUND_Y - 3, 120, -60, 14, 0);
    }
    if (!onGround) {
        vy += 92;
        if (slideH && vy > 0) vy += 60;
        feet += vy;
        if (flipT > 0) flipT--;
        if (feet >= GROUND_Y << FX) {
            feet = GROUND_Y << FX;
            vy = 0;
            onGround = true;
            jumps = 0;
            flipT = 0;
            burst(P_DUST, RUNNER_X + 22, GROUND_Y - 3, 3, 120);
            if (slideQueued || slideH) { slideQueued = false; slideT = 30; slideTotal = 0; sfx_vol(SFX_SLIDE, 100, 64); }
            if (jumpBuf > 0) { jumpBuf = 0; do_jump(); }
        }
    }
    runAnim += step;
    if (invT > 0) invT--;

    // ---- battery
    int drain = stage_drain(stage);
    if (pw != PW_ON) drain += drain / 2;    // phone torch on
    if (invrT > 0) drain = 0;
    if (solarT > 0) battery += 380;
    battery -= drain;
    if (battery > BATT_MAX) battery = BATT_MAX;
    if (genT > 0 && --genT == 0) gen_loop(false);
    if (invrT > 0) invrT--;
    if (candleT > 0) candleT--;
    if (solarT > 0) solarT--;
    if (battery < PCT(20) && lowWarn == 0) { lowWarn = 1; notify(LK_TR("Battery"), LK_TR("20% battery remaining. Grab power banks & batteries!")); }
    if (battery < PCT(10) && lowWarn == 1) { lowWarn = 2; notify(LK_TR("Battery"), LK_TR("10%! Your phone is about to die, bru!")); say("Eish...", 40); }
    if (battery > PCT(30)) lowWarn = 0;
    if (itemClock > 0) itemClock--;
    if (puClock > 0) puClock--;
    if (robotClock > 0) robotClock--;

    power_update();
    spawn_update();

    // ---- obstacles
    int bx0, by0, bx1, by1;
    runner_box(&bx0, &by0, &bx1, &by1);
    for (int i = 0; i < MAXOB; i++) {
        Obst *o = &obs[i];
        if (!o->on) continue;
        const ObDef *d = &OBD[o->type];
        int sx = (o->x >> FX) - camPx;
        if (sx < 250) o->x += o->vx;   // dogs, trolleys and hadedas move once on screen
        if (sx < 256 && !o->seen) {
            o->seen = true;
            int pan = 110;
            if (o->type == OB_DOG) sfx_vol(SFX_BARK, 110, pan);
            if (o->type == OB_HADEDA) sfx_vol(SFX_HADEDA, 110, pan);
            if (o->tip && !(tipsShown & (1 << o->tip))) {
                tipsShown |= 1 << o->tip;
                switch (o->tip) {
                case 1: notify(LK_TR("Tip"), LK_TR("Tap JUMP (or press A, B or Up) to hop over the bin!")); hintS = LK_TR("JUMP!"); break;
                case 2: notify(LK_TR("Tip"), LK_TR("Tap JUMP again while in the air for a DOUBLE JUMP. Grab the high coin!")); hintS = LK_TR("DOUBLE JUMP!"); break;
                case 3: notify(LK_TR("Tip"), LK_TR("Hold SLIDE (or press Down) to duck under the boom gate!")); hintS = LK_TR("SLIDE!"); break;
                case 4: notify(LK_TR("Tip"), LK_TR("Pasop! Loose dog! Dogs run at you - jump early.")); hintS = LK_TR("JUMP!"); break;
                case 5: notify(LK_TR("Tip"), LK_TR("Potholes everywhere! One bump and it's game over.")); hintS = LK_TR("JUMP!"); break;
                }
                hintT = 90;
                hintX = 1;
            }
        }
        if (o->type == OB_HADEDA) o->y = d->y + (lk_isin(frame * 60 + i * 300) >> 10);
        if (o->knock) {
            o->ky += o->kvy;
            o->kvy += 60;
            o->x += 600;
            if (o->ky > (200 << FX)) o->on = false;
        }
        o->anim++;
        sx = (o->x >> FX) - camPx;
        if (sx < -d->fw - 10) { o->on = false; continue; }
        if (o->knock) continue;
        int ox0 = sx + d->hx0, ox1 = sx + d->hx1, oy0 = o->y + d->hy0, oy1 = o->y + d->hy1;
        bool hit;
        if (d->ground) {
            hit = onGround && (RUNNER_X + 17) < ox1 && (RUNNER_X + 27) > ox0;
        } else {
            hit = bx0 < ox1 && bx1 > ox0 && by0 < oy1 && by1 > oy0;
        }
        if (hit) hurt(o);
    }
    if (hintT > 0) hintT--;

    // ---- items
    int rcx = RUNNER_X + 22, rcy = (feet >> FX) - 20;
    for (int i = 0; i < MAXIT; i++) {
        Item *it = &items[i];
        if (!it->on) continue;
        it->t++;
        int sx = (it->x >> FX) - camPx;
        if (sx < -30) { it->on = false; continue; }
        int h = item_h(it->type), w = it->type == IT_BANK ? 20 : it->type >= IT_PU_GEN ? 22 : 14;
        if (genT > 0) {   // magnet
            int dx = rcx - (sx + w / 2), dy = rcy - (it->y + h / 2);
            if (LK_ABS(dx) < 110 && LK_ABS(dy) < 110) {
                it->x += (dx << FX) / 5;
                it->y += dy / 5;
                sx = (it->x >> FX) - camPx;
            }
        }
        if (sx < bx1 + 4 && sx + w > bx0 - 4 && it->y < by1 + 4 && it->y + h > by0 - 4) collect(it);
    }

    // ---- charge point shop
    if (shopOn) {
        int sx = shopX - camPx;
        if (shopState == 0 && sx + 54 <= RUNNER_X + 22) {
            shopState = 1;
            battery += PCT(35);
            if (battery > BATT_MAX) battery = BATT_MAX;
            res.charges++;
            bonus += 250;
            sfx(SFX_CHARGE);
            say("Sharp sharp!", 70);
            floater(RUNNER_X + 22, (feet >> FX) - 56, LK_TR("+35% CHARGED!"), LK_RGB(120, 255, 140));
            confetti(RUNNER_X + 30, (feet >> FX) - 40, 14);
            notify(LK_TR("Charge point"), LK_TR("Topped up at the spaza! +35% battery and +250 points."));
        }
        if (sx < -120) shopOn = false;
        if (tutorial && !(tipsShown & 128) && sx < 250) {
            tipsShown |= 128;
            notify(LK_TR("Tip"), LK_TR("CHARGE POINT ahead! Run past it before the power goes off for +35%."));
        }
    }
    if (robotOn && robotX - camPx < -40) robotOn = false;

    // ---- particles & floaters
    for (int i = 0; i < MAXP; i++) {
        Part *p = &parts[i];
        if (!p->on) continue;
        p->x += p->vx;
        p->y += p->vy;
        if (p->type == P_CONF) p->vy += 22;
        else if (p->type == P_SMOKE) { p->vy -= 2; }
        else p->vy += 8;
        p->x -= step / 2;
        if (--p->life <= 0) p->on = false;
    }
    for (int i = 0; i < MAXFL; i++) if (floats[i].on) { floats[i].y -= 160; if (--floats[i].life <= 0) floats[i].on = false; }
    if (bubbleT > 0) bubbleT--;
    if (shakeT > 0) shakeT--;
    if (stageBannerT > 0) stageBannerT--;
    if (jumpBtnT > 0) jumpBtnT--;
    if (slideBtnT > 0) slideBtnT--;
    // braai smoke
    for (int i = 0; i < MAXOB; i++)
        if (obs[i].on && obs[i].type == OB_BRAAI && (frame % 9) == 0) {
            int sx = (obs[i].x >> FX) - camPx;
            if (sx > -30 && sx < 256) part(P_SMOKE, sx + 12 + lk_rand_range(0, 8), obs[i].y - 2, lk_rand_range(-30, 30), -100, 40, 0);
        }
}

// ---------------------------------------------------------------- drawing
void scene_draw(u16 *fb, int c, bool dark, int tt) {
    g_sky(fb, dark ? &art.sky_d : &art.sky, SKY_H);
    g_rlayer(fb, dark ? &rl_hills_d : &rl_hills, c / 6, HILLS_Y);
    // minibus taxis on the distant highway
    for (int k = 0; k < 3; k++) {
        int period = 640;
        int x = ((k * 230 + tt * (k == 1 ? -1 : 1) * (2 + k) / 2 - c / 6) % period + period) % period - 40;
        if (x > -24 && x < 256) g_spr(fb, &art.taxi, 0, art.taxi.w, x, HILLS_Y + 47 - 8, k == 1);
    }
    g_rlayer(fb, dark ? &rl_houses_d : &rl_houses, c * 45 / 100, HOUSES_Y);
    g_rlayer(fb, dark ? &rl_street_d : &rl_street, c, STREET_Y);
    // street lights every 256 px (lamp pools are baked into the street layer)
    for (int k = -1; k < 2; k++) {
        int x = k * 256 + 128 - (((c % 256) + 256) % 256);
        if (x > -40 && x < 256) {
            g_spr(fb, dark ? &art.pole_d : &art.pole, 0, art.pole.w, x, 162 - art.pole.h + 2, 0);
            if (!dark) g_glow(fb, x + 29, 46 + 7, 12, LK_RGB(255, 236, 170));
        }
    }
}

static void draw_obstacles(u16 *fb, bool dark) {
    // set pieces first (they stand at the back of the pavement)
    if (robotOn) {
        int x = robotX - camPx;
        g_spr(fb, dark ? &art.robot_d : &art.robot, 0, art.robot.w, x, 160 - art.robot.h, 0);
    }
    if (shopOn) {
        int x = shopX - camPx;
        bool lit = !dark && shopState != 2;
        const LkImage *im = lit ? &art.shop : &art.shop_d;
        if (x > -110 && x < 256) {
            g_spr(fb, im, 0, im->w, x, 162 - im->h, 0);
            if (lit && shopState == 0 && (frame & 16)) g_glow(fb, x + 54, 162 - im->h + 10, 14, LK_RGB(255, 220, 120));
        }
    }
    for (int i = 0; i < MAXOB; i++) {
        Obst *o = &obs[i];
        if (!o->on) continue;
        const ObDef *d = &OBD[o->type];
        int sx = (o->x >> FX) - camPx;
        if (sx > 256 || sx < -d->fw) continue;
        int y = o->y + (o->ky >> FX);
        const LkImage *im = NULL;
        switch (o->type) {
        case OB_DOG: im = dark ? &art.dog_d : &art.dog; break;
        case OB_BIN: im = dark ? &art.bin_d : &art.bin; break;
        case OB_BRAAI: im = &art.braai; break;
        case OB_POTHOLE: im = dark ? &art.pothole_d : &art.pothole; break;
        case OB_HOLE: im = dark ? &art.hole_d : &art.hole; break;
        case OB_TROLLEY: im = dark ? &art.trolley_d : &art.trolley; break;
        case OB_BOOM: im = dark ? &art.boom_d : &art.boom; break;
        case OB_CABLES: im = dark ? &art.cables_d : &art.cables; break;
        case OB_HADEDA: im = dark ? &art.hadeda_d : &art.hadeda; break;
        }
        if (!dark && !d->slide && o->type != OB_POTHOLE && !o->knock) g_shadow(fb, sx + d->fw / 2 - 8, GROUND_Y + 1, d->fw / 2 + 4, 3);
        int fr = d->frames > 1 ? (o->anim / d->anim) % d->frames : 0;
        int wob = 0;
        if (o->type == OB_TROLLEY) wob = (o->anim >> 2) & 1;
        g_spr(fb, im, fr, d->fw, sx, y - wob, 0);
        if (o->type == OB_BRAAI) g_glow(fb, sx + 17, y + 11, dark ? 16 : 10, LK_RGB(255, 140, 40));
        if (o->type == OB_DOG && dark) {   // eyes glinting in the dark
            int ey = y + 4 + ((o->anim / d->anim) % 2);
            lk_fill(fb, sx + 4, ey, 2, 1, LK_RGB(255, 240, 80));
        }
        if (o->type == OB_CABLES && !dark && (frame % 20) < 6) {
            g_spr(fb, &art.spark, (frame >> 1) & 1, 12, sx + 8 + (frame % 3) * 4, y + 140, 0);
        }
    }
}

static void draw_items(u16 *fb) {
    for (int i = 0; i < MAXIT; i++) {
        Item *it = &items[i];
        if (!it->on) continue;
        int sx = (it->x >> FX) - camPx;
        if (sx > 256 || sx < -24) continue;
        int bob = lk_isin(it->t * 64) >> 11;
        switch (it->type) {
        case IT_COIN: g_spr(fb, &art.coin, (it->t >> 3) & 3, 14, sx, it->y + bob, 0); break;
        case IT_BATTERY: g_spr(fb, &art.battery, 0, art.battery.w, sx, it->y + bob, 0); break;
        case IT_BANK: g_spr(fb, &art.bank, 0, art.bank.w, sx, it->y + bob, 0); break;
        case IT_LAMP:
            g_glow(fb, sx + 7, it->y + 11 + bob, 13, LK_RGB(255, 240, 160));
            g_spr(fb, &art.lamp, 0, art.lamp.w, sx, it->y + bob, 0);
            break;
        default:
            if ((it->t & 31) < 16) g_glow(fb, sx + 11, it->y + 11 + bob, 15, LK_RGB(255, 220, 90));
            g_spr(fb, &art.powerups, it->type - IT_PU_GEN, 22, sx, it->y + bob, 0);
        }
        if (it->type != IT_COIN && (it->t & 15) == 0) part(P_SPARK, sx + lk_rand_range(0, 14), it->y + lk_rand_range(0, 14), 0, -40, 12, 0);
    }
}

static void draw_runner(u16 *fb) {
    int f = feet >> FX;
    int fr;
    if (stumbleT > 22) fr = 17 + ((stumbleT >> 3) & 1);
    else if (slideT > 0) fr = 15 + ((slideTotal >> 3) & 1);
    else if (!onGround) {
        if (flipT > 0) fr = 11 + ((24 - flipT) * 4 / 24) % 4;
        else if (vy < -400) fr = 8;
        else if (vy < 300) fr = 9;
        else fr = 10;
    } else if (bubbleT > 0 && bubbleS && (bubbleS[0] == 'A' && bubbleS[1] == 'y')) fr = 19 + ((runAnim >> 11) & 1);
    else fr = (runAnim >> 10) & 7;
    // ground shadow shrinks with height
    int h = GROUND_Y - f;
    int sr = 13 - h / 6;
    if (sr < 4) sr = 4;
    g_shadow(fb, RUNNER_X + 18, GROUND_Y + 1, sr, 3);
    if (invT > 0 && (invT & 4)) return;
    if (genT > 0) g_glow(fb, RUNNER_X + 22, f - 22, 26, (frame & 8) ? LK_RGB(255, 220, 60) : LK_RGB(255, 160, 40));
    g_spr(fb, &art.runner, fr, RUNNER_W, RUNNER_X, f - 47, 0);
}

static void draw_fx(u16 *fb) {
    for (int i = 0; i < MAXP; i++) {
        Part *p = &parts[i];
        if (!p->on) continue;
        int x = p->x >> FX, y = p->y >> FX;
        int age = p->max - p->life;
        switch (p->type) {
        case P_SPARK: g_spr(fb, &art.sparkle, (age * 4 / p->max) & 3, 13, x - 6, y - 6, 0); break;
        case P_DUST: g_spr(fb, &art.dust, age * 3 / p->max, 12, x - 6, y - 5, 0); break;
        case P_SMOKE: g_spr(fb, &art.smoke, age * 4 / p->max, 14, x - 7, y - 7, 0); break;
        case P_ZAP: g_spr(fb, &art.spark, age & 1, 12, x - 6, y - 6, 0); break;
        case P_CONF: lk_fill(fb, x, y, 2 + (age & 1), 2, p->col); break;
        }
    }
}

static void draw_top_hud(u16 *fb) {
    char b[48];
    for (int i = 0; i < MAXFL; i++) if (floats[i].on) {
        Floater *f = &floats[i];
        lk_text_ol(fb, LK_FONT_S, f->x, f->y >> FX, f->s, f->col, LK_BLACK);
    }
    if (bubbleT > 0 && bubbleS) {
        int f = feet >> FX;
        int by = (slideT > 0) ? f - 20 : f - 46;
        bubble(fb, RUNNER_X + 30, by, bubbleS, LK_WHITE, LK_RGB(30, 20, 30));
    }
    // distance (top right)
    snprintf(b, sizeof b, "%d m", res.dist);
    lk_text_sh(fb, LK_FONT_M, 250 - lk_text_w(LK_FONT_M, b), 3, b, LK_WHITE, LK_BLACK);
    // stage chip top-left
    snprintf(b, sizeof b, LK_TR("STAGE %d"), stage);
    int w = lk_text_w(LK_FONT_S, b) + 10;
    lk_round_rect(fb, 4, 4, w, 15, 6, stage_color(stage), 32);
    lk_text(fb, LK_FONT_S, 9, 5, b, LK_BLACK);
    // power-up badges under the stage chip
    int px = 4;
    int pts[4] = {genT, invrT, candleT, solarT};
    for (int k = 0; k < 4; k++) if (pts[k] > 0) {
        if (pts[k] > 90 || (pts[k] & 8)) g_spr(fb, &art.pu_mini, k, 14, px, 22, 0);
        px += 16;
    }
    // low battery flash
    if (battery < PCT(15) && (frame & 32)) {
        lk_text_ol(fb, LK_FONT_M, 128, 22, LK_TR("LOW BATTERY!"), LK_RGB(255, 80, 70), LK_BLACK);
    }
    // countdown to the cut
    if (pw == PW_ON) {
        int left = litLen - pwT;
        if (left <= 300 && left > 0) {
            int sec = (left + 59) / 60;
            lk_text_ol(fb, LK_FONT_M, 128, 40, LK_TR("LIGHTS OUT IN"), LK_GOLD_L, LK_BLACK);
            snprintf(b, sizeof b, "%d", sec);
            int scale = left % 60;
            lk_text_ol(fb, scale > 40 ? LK_FONT_XL : LK_FONT_L, 128, 56, b, sec <= 2 ? LK_RGB(255, 90, 70) : LK_WHITE, LK_BLACK);
        }
    } else if (pw == PW_OFF) {
        int left = darkLen - pwT;
        if (left <= 180 && left > 0) {
            snprintf(b, sizeof b, LK_TR("POWER BACK IN %d"), (left + 59) / 60);
            lk_text_ol(fb, LK_FONT_M, 128, 40, b, LK_RGB(140, 230, 255), LK_BLACK);
        }
    }
    // stage banner
    if (stageBannerT > 0) {
        int t = 150 - stageBannerT;
        int x = t < 12 ? -200 + t * 17 : (stageBannerT < 12 ? 4 + (12 - stageBannerT) * 22 : 4);
        int y = 66;
        lk_fill(fb, x + 24, y, 200, 34, LK_BLACK);
        lk_fill(fb, x + 26, y + 2, 196, 30, stage_color(stage));
        lk_fill(fb, x + 26, y + 2, 196, 2, LK_WHITE);
        snprintf(b, sizeof b, LK_TR("STAGE %d!"), stage);
        lk_text_ol(fb, LK_FONT_L, x + 124, y + 4, b, LK_WHITE, LK_BLACK);
    }
    // tutorial hint near the obstacle
    if (hintT > 0 && hintS && (hintT & 8)) lk_text_ol(fb, LK_FONT_L, 170, 92, hintS, LK_GOLD_L, LK_BLACK);
}

// ---------------------------------------------------------------- phone (bottom screen)
static void tile(u16 *fb, int x, int y, int w, int h, bool dark, u16 col) {
    lk_round_rect(fb, x, y + 2, w, h, 8, dark ? LK_BLACK : LK_RGB(200, 186, 160), 32);
    lk_round_rect(fb, x, y, w, h, 8, col, 32);
}

static bool phoneForce = true;
static int sig[5][12];

static void restore_rows(u16 *fb, bool dark, int y0, int y1) {
    const LkImage *bg = dark ? &art.phone_dark : &art.phone_app;
    memcpy(fb + y0 * LK_W, bg->px + y0 * LK_W, (y1 - y0) * LK_W * 2);
}

// At most one phone region is redrawn per frame (except when forced) to keep frame times even.
static int phoneBudget;
static bool changed(int r, const int *v, int n) {
    if (!phoneForce && memcmp(sig[r], v, n * sizeof(int)) == 0) return false;
    if (!phoneForce && phoneBudget <= 0) return false;
    phoneBudget--;
    memcpy(sig[r], v, n * sizeof(int));
    return true;
}

static void draw_phone(u16 *fb, bool dark) {
    char b[48];
    u16 tc = dark ? LK_WHITE : LK_RGB(34, 30, 40);
    u16 lc = dark ? LK_RGB(170, 170, 190) : LK_RGB(120, 110, 100);
    u16 tileC = dark ? LK_RGB(34, 32, 56) : LK_WHITE;
    int pct = (battery + 9999) / 10000;
    if (pct > 100) pct = 100;
    if (pct < 0) pct = 0;
    bool low = pct <= 20;
    int left, total;
    const char *lab;
    if (pw == PW_ON) { left = litLen - pwT; total = litLen; lab = LK_TR("NEXT OUTAGE IN"); }
    else if (pw == PW_OFF) { left = darkLen - pwT; total = darkLen; lab = LK_TR("POWER BACK IN"); }
    else { left = 0; total = 1; lab = pw == PW_GOING_OFF ? LK_TR("POWER OFF!") : LK_TR("POWER BACK!"); }
    if (left < 0) left = 0;
    int sec = (left + 59) / 60;
    bool urgent = pw == PW_ON && left < 300;
    phoneBudget = 1;
    int noteId = noteN > 0 ? noteQ[0].serial : -1;

    // ---- R4: touch buttons
    int v4[3] = {dark, jumpBtnT > 0, slideBtnT > 0 || slideT > 0};
    if (changed(3, v4, 3)) {
        restore_rows(fb, dark, 130, 180);
        g_clip_full();
        g_button(fb, 0, v4[1], 18, 131);
        g_button(fb, 1, v4[2], 134, 131);
        botDirty = true;
    }
    // ---- R0 + R1: status bar, header, tiles (+ notification overlay)
    int v01[12] = {dark, frame / 120, pct, stage, pw, sec, urgent && (frame & 16), low && (frame & 16),
                   0, invrT > 0, 0, noteId};
    if (changed(0, v01, 12)) {
        restore_rows(fb, dark, 0, 97);
        phone_status(fb, dark, battery / 100, frame);
        // stage tile
        tile(fb, 18, 49, 62, 46, dark, tileC);
        lk_round_rect(fb, 22, 63, 54, 28, 6, stage_color(stage), 32);
        lk_text_c(fb, LK_FONT_S, 49, 50, LK_TR("STAGE"), lc);
        snprintf(b, sizeof b, "%d", stage);
        lk_text_csh(fb, LK_FONT_L, 49, 66, b, LK_WHITE, LK_BLACK);
        // countdown tile
        tile(fb, 84, 49, 88, 46, dark, pw == PW_ON ? tileC : LK_RGB(150, 24, 34));
        lk_text_c(fb, LK_FONT_S, 128, 50, lab, pw == PW_ON ? lc : LK_GOLD_L);
        snprintf(b, sizeof b, "%d:%02d", sec / 60, sec % 60);
        lk_text_c(fb, LK_FONT_L, 128, 62, b, pw == PW_ON ? (urgent && (frame & 16) ? LK_RED : tc) : LK_WHITE);
        lk_fill(fb, 92, 88, 72, 3, dark || pw != PW_ON ? LK_RGB(80, 60, 80) : LK_RGB(220, 214, 200));
        lk_fill(fb, 92, 88, 72 * sec * 60 / (total ? total : 1) > 72 ? 72 : 72 * sec * 60 / (total ? total : 1), 3, pw == PW_ON ? LK_GREEN : LK_GOLD);
        // battery tile
        tile(fb, 176, 49, 62, 46, dark, low && (frame & 16) ? LK_RGB(200, 40, 40) : tileC);
        lk_text_c(fb, LK_FONT_S, 207, 50, invrT > 0 ? LK_TR("INVERTER") : (pw != PW_ON ? LK_TR("TORCH ON") : LK_TR("BATTERY")), low ? LK_WHITE : lc);
        draw_battery_icon(fb, 182, 64, 46, 24, pct, dark || low);
        snprintf(b, sizeof b, "%d%%", pct);
        lk_text_csh(fb, LK_FONT_M, 205, 68, b, LK_WHITE, LK_BLACK);
        if (noteN > 0) phone_notify_draw(fb, dark, noteQ[0].title, noteQ[0].msg, 20, noteQ[0].dur);
        botDirty = true;
    }
    if (noteN > 0 && ++noteT >= noteQ[0].dur) {
        for (int i = 1; i < noteN; i++) noteQ[i - 1] = noteQ[i];
        noteN--;
        noteT = 0;
        if (noteN) sfx_vol(SFX_NOTIFY, 90, 64);
    }
    // ---- R2: stats row
    int v2[4] = {dark, res.dist, res.coins, bonus};
    if (changed(1, v2, 4)) {
        restore_rows(fb, dark, 97, 113);
        snprintf(b, sizeof b, "%d m", res.dist);
        lk_text(fb, LK_FONT_M, 22, 97, b, tc);
        snprintf(b, sizeof b, "R%d", res.coins * 5);
        lk_text(fb, LK_FONT_M, 96, 97, b, dark ? LK_GOLD : LK_RGB(190, 120, 10));
        snprintf(b, sizeof b, "%d", res.dist + bonus);
        int sw = lk_text_w(LK_FONT_M, b);
        lk_text(fb, LK_FONT_M, 236 - sw, 97, b, tc);
        lk_text(fb, LK_FONT_S, 236 - sw - lk_text_w(LK_FONT_S, LK_TR("SCORE ")) - 2, 99, LK_TR("SCORE"), lc);
        botDirty = true;
    }
    // ---- R3: info row (power-ups / charge point)
    int pts[4] = {genT, invrT, candleT, solarT};
    int maxs[4] = {360, 600, 900, 480};
    int dm = shopOn && shopState == 0 ? (shopX + 54 - runner_wx()) / 12 : -1;
    if (dm < -1) dm = 0;
    int dist_frames = dm > 0 ? ((dm * 12) << FX) / (speed ? speed : 1) : 0;
    bool ok = dist_frames < litLen - pwT;
    int v3[10] = {dark, 30 * pts[0] / maxs[0], 30 * pts[1] / maxs[1], 30 * pts[2] / maxs[2], 30 * pts[3] / maxs[3], dm, ok, pw != PW_ON,
                  shopState, pts[0] + pts[1] + pts[2] + pts[3] > 0};
    if (changed(2, v3, 10)) {
        restore_rows(fb, dark, 113, 130);
        int x = 22;
        bool any = false;
        for (int k = 0; k < 4; k++) if (pts[k] > 0) {
            any = true;
            g_clip_full();
            g_spr(fb, &art.pu_mini, k, 14, x, 114, 0);
            lk_fill(fb, x + 16, 119, 30, 4, dark ? LK_RGB(60, 60, 80) : LK_RGB(220, 214, 200));
            lk_fill(fb, x + 16, 119, 30 * pts[k] / maxs[k], 4, LK_GOLD);
            x += 52;
        }
        if (!any) {
            if (dm >= 0) {
                snprintf(b, sizeof b, LK_TR("CHARGE POINT: %d m"), dm);
                lk_round_rect(fb, 20, 113, 216, 15, 7, dark ? LK_RGB(30, 60, 40) : LK_RGB(214, 240, 220), 32);
                lk_text(fb, LK_FONT_S, 28, 114, b, dark ? LK_RGB(140, 255, 170) : LK_GREEN_D);
                lk_text(fb, LK_FONT_S, 166, 114, ok ? LK_TR("Make it!") : LK_TR("Too far..."), ok ? (dark ? LK_GOLD : LK_RGB(180, 110, 0)) : LK_RED);
            } else if (pw != PW_ON) {
                lk_text(fb, LK_FONT_S, 24, 114, LK_TR("Torch on - battery drains faster!"), LK_GOLD_L);
            } else {
                lk_text(fb, LK_FONT_S, 24, 114, shopState == 1 ? LK_TR("Charged up! Sharp sharp.") : LK_TR("Keep running, champ!"), lc);
            }
        }
        botDirty = true;
    }
    if (phoneForce) {
        restore_rows(fb, dark, 180, LK_H);
        phoneForce = false;
    }
}

// ---------------------------------------------------------------- frame render
static int lightRX, lightRY;

static void render_frame(void) {
    bool lit = scene_lit();
    g_clip_full();
    if (lit) {
        scene_draw(lk_top, camPx, false, taxiT);
        draw_obstacles(lk_top, false);
    } else {
        // blackout: pitch black everywhere except the torch light
        lk_clear(lk_top, LK_RGB(0, 0, 0));
        // torch light: lit copy of the scene inside an ellipse ahead of the runner
        int tx = RUNNER_X + 46, ty = (feet >> FX) - 26;
        int trx = 72, tryy = 58;
        if (candleT > 0) { trx += 30; tryy += 22; }
        if (genT > 0) { trx = 230; tryy = 190; }
        if (battery < PCT(10)) { trx -= 14; tryy -= 10; }
        trx += (lk_rand() % 3) - 1;
        lightRX += (trx - lightRX) / 4 + ((trx > lightRX) ? 1 : (trx < lightRX ? -1 : 0));
        lightRY += (tryy - lightRY) / 4 + ((tryy > lightRY) ? 1 : (tryy < lightRY ? -1 : 0));
        int rx = lightRX, ry = lightRY;
        gclip.x0 = tx - rx < 0 ? 0 : tx - rx;
        gclip.x1 = tx + rx > LK_W ? LK_W : tx + rx;
        gclip.y0 = ty - ry < 0 ? 0 : ty - ry;
        gclip.y1 = ty + ry > LK_H ? LK_H : ty + ry;
        scene_draw(litbuf, camPx, false, taxiT);
        draw_obstacles(litbuf, false);
        draw_items(litbuf);
        g_clip_full();
        g_light_compose(lk_top, litbuf, tx, ty, rx, ry);
    }
    if (lit) draw_items(lk_top);
    draw_runner(lk_top);
    draw_fx(lk_top);
    draw_top_hud(lk_top);
    if (pw == PW_COMING_ON && pwT >= 30) g_flash(lk_top, (36 - pwT) * 3);
    // screen shake: shift rows sideways
    if (shakeT > 0) {
        int dx = ((shakeT & 2) ? 1 : -1) * (shakeT > 6 ? 3 : 1);
        for (int y = 0; y < LK_H; y++) {
            u16 *row = lk_top + y * LK_W;
            if (dx > 0) { for (int x = LK_W - 1; x >= dx; x--) row[x] = row[x - dx]; }
            else { for (int x = 0; x < LK_W + dx; x++) row[x] = row[x - dx]; }
        }
    }
    draw_phone(lk_bot, !lit);
}

// ---------------------------------------------------------------- pause
static u16 *pauseBot;

static int pause_menu(void) {
    if (!pauseBot) pauseBot = (u16 *)malloc(LK_W * LK_H * 2);
    g_dim_copy(litbuf, g_top_shown(), 2);
    g_dim_copy(pauseBot, lk_bot, 2);
    mus_volume(40);
    gen_loop(false);
    const char *it[3] = {LK_TR("Resume"), LK_TR("Restart"), LK_TR("Quit to title")};
    LkMenu m = {0, 3, it, 58, 66, 140, 28, 8};
    lk_ui_select();
    for (;;) {
        lk_input();
        int r = lk_menu_update(&m);
        if (lk_down & KEY_B) { lk_ui_back(); r = 0; }
        if (lk_down & KEY_START) r = 0;
        copy16(lk_top, litbuf, LK_W * LK_H);
        lk_text_ol(lk_top, LK_FONT_XL, 128, 62, LK_TR("PAUSED"), LK_GOLD_L, LK_BLACK);
        lk_text_ol(lk_top, LK_FONT_S, 128, 104, LK_TR("Even the runner needs a breather."), LK_WHITE, LK_BLACK);
        memcpy(lk_bot, pauseBot, LK_W * LK_H * 2);
        lk_round_rect(lk_bot, 40, 30, 176, 148, 14, LK_RGB(16, 30, 24), 28);
        lk_text_c(lk_bot, LK_FONT_M, 128, 38, LK_TR("Shedule is paused"), LK_GOLD_L);
        lk_menu_draw(lk_bot, &m);
        botDirty = true;
        present();
        if (r >= 0) {
            mus_volume(100);
            if (r == 0 && genT > 0) gen_loop(true);
            phoneForce = true;
            return r;
        }
    }
}

// ---------------------------------------------------------------- game over
static void phone_death(void) {
    gen_loop(false);
    mus_stop();
    sfx(SFX_GAMEOVER);
    if (res.crashed) say(LK_TR("Eish! Game over!"), 200);
    else say(LK_TR("Eish! Phone's dead!"), 200);
    for (int t = 0; t < 170; t++) {
        lk_input();
        // runner slows to a stop
        if (speed > 0) speed -= 12;
        if (speed < 0) speed = 0;
        cam += speed;
        camPx = cam >> FX;
        stumbleT = t < 60 ? 40 : 0;
        if (bubbleT > 0) bubbleT--;
        for (int i = 0; i < MAXP; i++) if (parts[i].on) { parts[i].x += parts[i].vx; parts[i].y += parts[i].vy; if (--parts[i].life <= 0) parts[i].on = false; }
        g_clip_full();
        bool dark = pw != PW_ON;
        scene_draw(lk_top, camPx, dark, taxiT + t);
        draw_obstacles(lk_top, dark);
        draw_runner(lk_top);
        draw_fx(lk_top);
        if (bubbleT > 0) bubble(lk_top, RUNNER_X + 30, (feet >> FX) - 46, bubbleS, LK_WHITE, LK_RGB(30, 20, 30));
        if (dark) lk_darken(lk_top, lk_clamp(t / 4, 0, 18));
        // bottom: the phone dies
        botDirty = true;
        if (t < 40) {
            phoneForce = true;
            draw_phone(lk_bot, dark);
            if (t & 4) lk_fill_alpha(lk_bot, 14, 12, 228, 168, LK_BLACK, 16);
        } else {
            lk_copy(lk_bot, &art.phone_dark);
            lk_fill(lk_bot, 13, 11, 230, 170, LK_BLACK);
            if (t < 140) {
                if (!res.crashed && ((t / 10) & 1)) {
                    draw_battery_icon(lk_bot, 96, 70, 64, 30, 0, true);
                    lk_fill(lk_bot, 108, 80, 4, 10, LK_RED);
                }
                lk_text_c(lk_bot, LK_FONT_S, 128, 110, res.crashed ? LK_TR("Game over") : LK_TR("Battery empty"), LK_GREY);
            }
        }
        present();
    }
}

// ---------------------------------------------------------------- main loop
static void reset_run(void) {
    memset(obs, 0, sizeof obs);
    memset(items, 0, sizeof items);
    memset(parts, 0, sizeof parts);
    memset(floats, 0, sizeof floats);
    memset(&res, 0, sizeof res);
    cam = 0; camPx = 0; frame = 0; taxiT = 0;
    feet = GROUND_Y << FX; vy = 0; jumps = 0; slideT = 0; stumbleT = 0; invT = 0; runAnim = 0; flipT = 0;
    onGround = true; slideQueued = false; coyote = 0; jumpBuf = 0;
    battery = BATT_MAX; lowWarn = 0;
    genT = invrT = candleT = solarT = 0;
    bubbleT = 0; shakeT = 0; stageBannerT = 0; hintT = 0;
    stage = 1; cycle = 1; res.maxStage = 1;
    speed = stage_speed(1);
    litLen = stage_lit(1);
    darkLen = stage_dark(1);
    pw = PW_ON; pwT = 0;
    shopOn = false; robotOn = false;
    nextSpawn = 330;
    itemClock = 420; puClock = 1500; tutStep = 0; robotClock = 400;
    bonus = 0;
    noteN = 0; noteT = 0;
    tipsShown = 0;
    lightRX = 72; lightRY = 58;
    jumpBtnT = slideBtnT = 0;
    phoneForce = true;
    spawn_shop();
}

RunResult game_run(bool tut) {
    tutorial = tut;
    reset_run();
    mus_start(MUS_MAIN);
    notify("Shedule", tut ? LK_TR("Stage 1 load shedding today. Get home before your phone dies!")
                          : LK_TR("Stage 1 load shedding starts soon. Run, bru!"));
    say(LK_TR("Howzit!"), 70);
    render_frame();
    present();
    fade_in(20);
    u32 lastV = vblanks;
    for (;;) {
        lk_input();
        bool jumpP = (lk_down & (KEY_A | KEY_B | KEY_UP | KEY_X)) != 0;
        bool slideP = (lk_down & (KEY_DOWN | KEY_R | KEY_L)) != 0;
        bool slideH = (lk_held & (KEY_DOWN | KEY_R | KEY_L)) != 0;
        if (lk_tap_in(18, 131, 104, 44)) jumpP = true;
        if (lk_tap_in(134, 131, 104, 44)) slideP = true;
        if (lk_touch_in(134, 131, 104, 44)) slideH = true;
        if (jumpP) jumpBtnT = 8;
        if (slideP) slideBtnT = 8;
        bool pauseP = (lk_down & KEY_START) || lk_tap_in(216, 25, 24, 22);
        if (pauseP) {
            int r = pause_menu();
            if (r == 1) { res.restart = true; fade_out(16); gen_loop(false); return res; }
            if (r == 2) { res.quit = true; fade_out(16); gen_loop(false); mus_stop(); return res; }
            lastV = vblanks;
            continue;
        }
        // fixed 60 Hz logic: catch up if a frame took longer than one vblank
        u32 now = vblanks;
        int steps = (int)(now - lastV);
        lastV = now;
        if (steps < 1) steps = 1;
        if (steps > 4) steps = 4;
        for (int k = 0; k < steps && battery > 0; k++) update_world(k == 0 && jumpP, k == 0 && slideP, slideH);
        res.score = res.dist + bonus;
        res.stage = stage;
        if (battery <= 0) {
            battery = 0;
            phone_death();
            res.score = res.dist + bonus;
            fade_out(20);
            return res;
        }
        render_frame();
        present();
    }
}
