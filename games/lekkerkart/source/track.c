// Lekker Kart - runtime track model: centre line, lateral offsets, scenery collision, math helpers
#include "kart.h"
#include <string.h>

Track TK;

// ---------------------------------------------------------------- math
int isqrt(u32 v) {
    u32 r = 0, b = 1u << 30;
    while (b > v) b >>= 2;
    while (b) {
        if (v >= r + b) { v -= r + b; r = (r >> 1) + b; }
        else r >>= 1;
        b >>= 2;
    }
    return (int)r;
}

int iatan2(int y, int x) {
    int X = x, Y = -y;
    if (X == 0 && Y == 0) return 0;
    int ax = X < 0 ? -X : X, ay = Y < 0 ? -Y : Y;
    int t, base;
    if (ax <= ay) {
        t = (int)(((s64)ax << 12) / ay);
        base = (512 * t + ((178 * (s64)t * (4096 - t)) >> 12)) >> 12;
    } else {
        t = (int)(((s64)ay << 12) / ax);
        base = 1024 - ((512 * t + ((178 * (s64)t * (4096 - t)) >> 12)) >> 12);
    }
    int a;
    if (Y >= 0) a = X >= 0 ? base : 4096 - base;
    else a = X >= 0 ? 2048 - base : 2048 + base;
    return a & 4095;
}

// ---------------------------------------------------------------- solid scenery grid
#define GCELL 64                 // texels per grid cell
#define GN 18                    // covers -64..1088
typedef struct { s16 x, y; u8 r; } Solid;
static Solid solids[400];
static u16 cellStart[GN * GN + 1];
static u16 cellIdx[400];
static int nSolids;

static int solid_radius(int type) {
    switch (type) {
    case SC_BUILDING: return 15;
    case SC_BUILDING2: return 14;
    case SC_HOUSE: return 12;
    case SC_SPAZA: return 11;
    case SC_HUT: return 9;
    case SC_ROCK: return 6;
    case SC_BAOBAB: return 6;
    case SC_JACARANDA: case SC_PALM: case SC_ACACIA: case SC_PINE: case SC_WINDMILL: return 3;
    case SC_LAMP: case SC_CONE: case SC_TYRE: case SC_FLAG: case SC_BILLBOARD: return 2;
    default: return 0;   // bushes, aloes, proteas: drive through
    }
}

static int cell_of(int x, int y) {
    int cx = lk_clamp((x + 64) / GCELL, 0, GN - 1), cy = lk_clamp((y + 64) / GCELL, 0, GN - 1);
    return cy * GN + cx;
}

static void build_solids(const TrackDef *T) {
    nSolids = 0;
    static u16 cnt[GN * GN];
    memset(cnt, 0, sizeof cnt);
    for (int s = 0; s < T->nScen && nSolids < 400; s++) {
        int r = solid_radius(T->scen[s][0]);
        if (!r) continue;
        solids[nSolids].x = T->scen[s][1];
        solids[nSolids].y = T->scen[s][2];
        solids[nSolids].r = r;
        cnt[cell_of(T->scen[s][1], T->scen[s][2])]++;
        nSolids++;
    }
    cellStart[0] = 0;
    for (int c = 0; c < GN * GN; c++) cellStart[c + 1] = cellStart[c] + cnt[c];
    static u16 fill[GN * GN];
    memset(fill, 0, sizeof fill);
    for (int i = 0; i < nSolids; i++) {
        int c = cell_of(solids[i].x, solids[i].y);
        cellIdx[cellStart[c] + fill[c]++] = i;
    }
}

int scen_collide(s32 *x, s32 *y, int r16) {
    int px = *x >> 16, py = *y >> 16;
    int hit = 0;
    for (int dy = -1; dy <= 1; dy++)
        for (int dx = -1; dx <= 1; dx++) {
            int cx = (px + 64) / GCELL + dx, cy = (py + 64) / GCELL + dy;
            if ((unsigned)cx >= GN || (unsigned)cy >= GN) continue;
            int c = cy * GN + cx;
            for (int k = cellStart[c]; k < cellStart[c + 1]; k++) {
                Solid *s = &solids[cellIdx[k]];
                int ddx = *x - (s->x << 16), ddy = *y - (s->y << 16);
                int minD = (s->r << 16) + r16;
                if (LK_ABS(ddx) >= minD || LK_ABS(ddy) >= minD) continue;
                int d = isqrt((u32)(((s64)(ddx >> 8) * (ddx >> 8)) + ((s64)(ddy >> 8) * (ddy >> 8)))) << 8;
                if (d >= minD) continue;
                if (d < 256) { ddx = 1 << 16; d = 1 << 16; }
                int push = minD - d;
                *x += (int)(((s64)ddx * push) / d);
                *y += (int)(((s64)ddy * push) / d);
                hit = 1;
            }
        }
    return hit;
}

// ---------------------------------------------------------------- centre line
void track_load(int t) {
    const TrackDef *T = &TRACKS[t];
    TK.def = T;
    TK.n = T->n;
    for (int i = 0; i < T->n; i++) {
        TK.x[i] = T->c[i][0] << 14;
        TK.y[i] = T->c[i][1] << 14;
    }
    for (int i = 0; i < T->n; i++) {
        int a = (i + T->n - 2) % T->n, b = (i + 2) % T->n;
        int dx = (TK.x[b] - TK.x[a]) >> 8, dy = (TK.y[b] - TK.y[a]) >> 8;
        int L = isqrt((u32)(dx * dx + dy * dy));
        if (!L) L = 1;
        TK.tx[i] = dx * 4096 / L;
        TK.ty[i] = dy * 4096 / L;
        TK.ang[i] = iatan2(dy, dx);
    }
    TK.hw = T->hw;
    TK.edge = T->hw + T->kerb;
    TK.wallLat = T->wall ? T->hw + T->kerb + 5 : 0;
    TK.limitLat = T->wall ? TK.wallLat : T->hw + T->kerb + 70;
    build_solids(T);
}

int track_nearest(int x, int y, int hint, int range) {
    int best = hint, bd = 0x7fffffff;
    int n = TK.n;
    if (range <= 0 || range >= n / 2) {
        for (int i = 0; i < n; i += 2) {
            int dx = (TK.x[i] - x) >> 10, dy = (TK.y[i] - y) >> 10;
            int d = dx * dx + dy * dy;
            if (d < bd) { bd = d; best = i; }
        }
        hint = best;
        range = 3;
        bd = 0x7fffffff;
    }
    for (int k = -range; k <= range; k++) {
        int i = hint + k;
        if (i < 0) i += n;
        if (i >= n) i -= n;
        int dx = (TK.x[i] - x) >> 10, dy = (TK.y[i] - y) >> 10;
        int d = dx * dx + dy * dy;
        if (d < bd) { bd = d; best = i; }
    }
    return best;
}

// lateral offset: + = right-hand side of the direction of travel (normal = (-ty, tx))
int track_lat(int i, int x, int y) {
    s64 dx = x - TK.x[i], dy = y - TK.y[i];
    return (int)((dx * -TK.ty[i] + dy * TK.tx[i]) >> 12);
}

void track_point(int i, int lat16, s32 *x, s32 *y) {
    i %= TK.n;
    if (i < 0) i += TK.n;
    *x = TK.x[i] + (int)(((s64)-TK.ty[i] * lat16) >> 12);
    *y = TK.y[i] + (int)(((s64)TK.tx[i] * lat16) >> 12);
}
