// Lekker Kart - DS 3D renderer: track chunks, sky + panorama, karts, props, effects; HUD overlay on BG3
#include "kart.h"
#include <stdlib.h>
#include <string.h>

#include "kart0_0_bin.h"
#include "kart0_1_bin.h"
#include "kart0_2_bin.h"
#include "kart1_0_bin.h"
#include "kart1_1_bin.h"
#include "kart1_2_bin.h"
#include "kart2_0_bin.h"
#include "kart2_1_bin.h"
#include "kart2_2_bin.h"
#include "kart3_0_bin.h"
#include "kart3_1_bin.h"
#include "kart3_2_bin.h"
#include "kart4_0_bin.h"
#include "kart4_1_bin.h"
#include "kart4_2_bin.h"
#include "kart5_0_bin.h"
#include "kart5_1_bin.h"
#include "kart5_2_bin.h"
#include "kart6_0_bin.h"
#include "kart6_1_bin.h"
#include "kart6_2_bin.h"
#include "kart7_0_bin.h"
#include "kart7_1_bin.h"
#include "kart7_2_bin.h"
#include "m_elephant_bin.h"
#include "m_sheep_bin.h"
#include "m_cow_bin.h"
#include "m_mielie_bin.h"
#include "m_hadeda0_bin.h"
#include "m_hadeda1_bin.h"
#include "m_hadeda2_bin.h"
#include "trk0_bin.h"
#include "trk1_bin.h"
#include "trk2_bin.h"
#include "trk3_bin.h"
#include "trk4_bin.h"
#include "trk5_bin.h"
#include "trk6_bin.h"
#include "trk7_bin.h"

static const u32 *const KART_LIST[NRACERS][3] = {
    {(const u32 *)kart0_0_bin, (const u32 *)kart0_1_bin, (const u32 *)kart0_2_bin},
    {(const u32 *)kart1_0_bin, (const u32 *)kart1_1_bin, (const u32 *)kart1_2_bin},
    {(const u32 *)kart2_0_bin, (const u32 *)kart2_1_bin, (const u32 *)kart2_2_bin},
    {(const u32 *)kart3_0_bin, (const u32 *)kart3_1_bin, (const u32 *)kart3_2_bin},
    {(const u32 *)kart4_0_bin, (const u32 *)kart4_1_bin, (const u32 *)kart4_2_bin},
    {(const u32 *)kart5_0_bin, (const u32 *)kart5_1_bin, (const u32 *)kart5_2_bin},
    {(const u32 *)kart6_0_bin, (const u32 *)kart6_1_bin, (const u32 *)kart6_2_bin},
    {(const u32 *)kart7_0_bin, (const u32 *)kart7_1_bin, (const u32 *)kart7_2_bin},
};
static const u32 *const MODEL_LIST[M_COUNT] = {
    (const u32 *)m_elephant_bin, (const u32 *)m_sheep_bin, (const u32 *)m_cow_bin, (const u32 *)m_mielie_bin,
    (const u32 *)m_hadeda0_bin, (const u32 *)m_hadeda1_bin, (const u32 *)m_hadeda2_bin,
};
static const u8 *const TRK_BIN[NTRACKS] = {trk0_bin, trk1_bin, trk2_bin, trk3_bin, trk4_bin, trk5_bin, trk6_bin, trk7_bin};

// per theme: sky top, sky horizon, fog/haze, light colour
typedef struct { u8 top[3], hor[3], haze[3], light[3], amb; } ThemeSky;
static const ThemeSky SKY[8] = {
    {{60, 140, 236}, {190, 226, 255}, {200, 222, 244}, {255, 252, 240}, 0},
    {{100, 150, 204}, {230, 214, 186}, {220, 206, 186}, {255, 244, 226}, 0},
    {{40, 150, 240}, {196, 236, 255}, {200, 232, 250}, {255, 255, 246}, 0},
    {{6, 8, 30}, {60, 40, 90}, {30, 26, 60}, {150, 150, 200}, 1},
    {{240, 140, 80}, {255, 222, 160}, {250, 210, 170}, {255, 226, 190}, 0},
    {{80, 160, 226}, {250, 222, 172}, {240, 216, 176}, {255, 244, 220}, 0},
    {{90, 176, 240}, {240, 230, 204}, {236, 224, 200}, {255, 250, 232}, 0},
    {{70, 150, 226}, {206, 230, 250}, {210, 228, 246}, {250, 252, 255}, 0},
};

// ---------------------------------------------------------------- textures
static int texName[TEX3D_COUNT];
static u16 texW[TEX3D_COUNT], texH[TEX3D_COUNT];
static int size_enum(int s) {
    int e = 0;
    while ((8 << e) < s) e++;
    return e;
}
static void tex_load(int id) {
    if (id < 0 || id >= TEX3D_COUNT || texName[id]) return;
    const u16 *h = (const u16 *)TEX3D[id];
    int w = h[0], hh = h[1], fmt = h[2], npal = h[3], flags = h[4];
    const u16 *pal = h + 6;
    const u8 *px = (const u8 *)(pal + npal);
    int name;
    glGenTextures(1, &name);
    glBindTexture(0, name);
    int param = GL_TEXTURE_WRAP_S | GL_TEXTURE_WRAP_T | TEXGEN_OFF | ((flags & 1) ? GL_TEXTURE_COLOR0_TRANSPARENT : 0);
    if (!glTexImage2D(0, 0, fmt == 4 ? GL_RGB256 : GL_RGB16, size_enum(w), size_enum(hh), 0, param, px)) return;
    glColorTableEXT(0, 0, npal, 0, 0, pal);
    texName[id] = name;
    texW[id] = w;
    texH[id] = hh;
}

// ---------------------------------------------------------------- track chunks
typedef struct { s32 ox, oz, rad; u16 first, n; } ChunkHdr;
typedef struct { u16 tex, flags; u32 off; } ListHdr;
static u8 *trkBuf;
static const ChunkHdr *chunks;
static const ListHdr *lists;
static int nChunks, theme, curTrk;
u16 *hudBuf;
static u16 hudMem[256 * 192] __attribute__((aligned(32)));

static void fog_normal(void) {
    const ThemeSky *S = &SKY[theme];
    glFogColor(S->haze[0] >> 3, S->haze[1] >> 3, S->haze[2] >> 3, 31);
    glFogShift(6);
    glFogOffset(0x7C40);
    for (int i = 0; i < 32; i++) glFogDensity(i, i < 2 ? 0 : lk_clamp((i - 2) * 4, 0, 112));
}
static void fog_dark(void) {
    glFogColor(0, 0, 1, 31);
    glFogShift(5);
    glFogOffset(0x7400);
    for (int i = 0; i < 32; i++) glFogDensity(i, lk_clamp(i * 6, 0, 127));
}

void g3d_begin_race(int track) {
    curTrk = track;
    theme = TRACKS[track].theme;
    videoSetMode(MODE_5_3D | DISPLAY_BG0_ACTIVE | DISPLAY_BG3_ACTIVE);
    vramSetBankA(VRAM_A_TEXTURE);
    vramSetBankB(VRAM_B_TEXTURE);
    vramSetBankD(VRAM_D_MAIN_BG_0x06000000);
    vramSetBankE(VRAM_E_TEX_PALETTE);
    int bg = bgInit(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    bgSetPriority(bg, 0);
    bgSetPriority(0, 1);
    bgUpdate();
    hudBuf = hudMem;
    memset(hudMem, 0, sizeof hudMem);
    dmaFillWords(0, (void *)0x06000000, 256 * 192 * 2);
    glInit();
    glEnable(GL_TEXTURE_2D | GL_ANTIALIAS | GL_OUTLINE | GL_FOG | GL_BLEND);
    const ThemeSky *S = &SKY[theme];
    glClearColor(S->top[0] >> 3, S->top[1] >> 3, S->top[2] >> 3, 31);
    glClearPolyID(0);
    glClearDepth(0x7FFF);
    glViewport(0, 0, 255, 191);
    for (int i = 0; i < 8; i++) glSetOutlineColor(i, RGB15(3, 2, 4));
    glMaterialf(GL_SPECULAR, 0);
    glMaterialf(GL_EMISSION, 0);
    fog_normal();
    // textures for this track only
    glResetTextures();
    memset(texName, 0, sizeof texName);
    for (int k = 0; k < 8; k++) tex_load(TX_THEME(theme, k));
    static const int common[] = {TX_C_START, TX_C_BOOST, TX_C_POTHOLE, TX_C_ITEMBOX, TX_FX_SPARK_B, TX_FX_SPARK_O,
                                 TX_FX_SPARK_P, TX_FX_FLAME, TX_FX_DUST, TX_FX_STAR, TX_FX_RING};
    for (unsigned k = 0; k < sizeof common / sizeof common[0]; k++) tex_load(common[k]);
    tex_load(TX_PANO0 + theme);
    // unpack the track geometry
    const u32 *src = (const u32 *)TRK_BIN[track];
    u32 size = src[0] >> 8;
    trkBuf = (u8 *)malloc(size + 16);
    swiDecompressLZSSWram((void *)src, trkBuf);
    nChunks = *(u16 *)(trkBuf + 4);
    chunks = (const ChunkHdr *)(trkBuf + 8);
    lists = (const ListHdr *)(trkBuf + 8 + nChunks * sizeof(ChunkHdr));
    int nl = *(u16 *)(trkBuf + 6);
    for (int i = 0; i < nl; i++) tex_load(lists[i].tex);   // facades, scenery billboards actually used
}

void g3d_end_race(void) {
    free(trkBuf);
    trkBuf = NULL;
    glResetTextures();
    videoSetMode(MODE_5_2D | DISPLAY_BG3_ACTIVE);
    vramSetBankA(VRAM_A_MAIN_BG_0x06000000);
    vramSetBankB(VRAM_B_MAIN_BG_0x06020000);
    vramSetBankD(VRAM_D_LCD);
    vramSetBankE(VRAM_E_LCD);
    bgInit(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
    DC_FlushRange(lk_top, 256 * 192 * 2);
    dmaCopyWords(3, lk_top, (void *)BG_BMP_RAM(0), 256 * 192 * 2);
    dmaCopyWords(3, lk_top, (void *)BG_BMP_RAM(8), 256 * 192 * 2);
    bgUpdate();
}

// ---------------------------------------------------------------- frame
static Cam cam;
static int camFx, camFz, camRx, camRz;    // forward / right (4096)
static int darkNow;
#define F32(v16) ((v16) >> 9)               // 16.16 texels -> f32 GL units (1 unit = 32 texels)

static void sky(void) {
    const ThemeSky *S = &SKY[theme];
    // gradient cylinder (unit ring scaled up to radius 30 units)
    glPushMatrix();
    glTranslatef32(F32(cam.x), 0, F32(cam.z));
    glScalef32(inttof32(30), inttof32(30), inttof32(30));
    glBindTexture(0, 0);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_ID(1));
    const int ylo = -inttof32(2) / 30, ymid = inttof32(7) / 30, yhi = inttof32(30) / 30;
    glBegin(GL_QUADS);
    for (int s = 0; s < 16; s++) {
        int a0 = s * 2048, a1 = (s + 1) * 2048;   // 32768 per circle
        int x0 = cosLerp(a0), z0 = sinLerp(a0), x1 = cosLerp(a1), z1 = sinLerp(a1);
        glColor3b(S->hor[0], S->hor[1], S->hor[2]);
        glVertex3v16(x0, ylo, z0);
        glVertex3v16(x1, ylo, z1);
        glColor3b((S->hor[0] + S->top[0]) / 2, (S->hor[1] + S->top[1]) / 2, (S->hor[2] + S->top[2]) / 2);
        glVertex3v16(x1, ymid, z1);
        glVertex3v16(x0, ymid, z0);
        glVertex3v16(x0, ymid, z0);
        glVertex3v16(x1, ymid, z1);
        glColor3b(S->top[0], S->top[1], S->top[2]);
        glVertex3v16(x1, yhi, z1);
        glVertex3v16(x0, yhi, z0);
    }
    glEnd();
    glPopMatrix(1);
    // panorama ring (alpha-cut texture, 512 texels around)
    int pt = TX_PANO0 + theme;
    if (!texName[pt]) return;
    glPushMatrix();
    glTranslatef32(F32(cam.x), 0, F32(cam.z));
    glScalef32(inttof32(28), inttof32(28), inttof32(28));
    glBindTexture(0, texName[pt]);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_ID(2));
    glColor3b(255, 255, 255);
    const int plo = -floattof32(0.6f) / 28, phi = inttof32(6) / 28;
    glBegin(GL_QUADS);
    for (int s = 0; s < 16; s++) {
        int a0 = s * 2048, a1 = a0 + 2048;
        int x0 = sinLerp(a0), z0 = -cosLerp(a0), x1 = sinLerp(a1), z1 = -cosLerp(a1);
        glTexCoord2t16(inttot16(s * 32), inttot16(32));
        glVertex3v16(x0, plo, z0);
        glTexCoord2t16(inttot16(s * 32 + 32), inttot16(32));
        glVertex3v16(x1, plo, z1);
        glTexCoord2t16(inttot16(s * 32 + 32), 0);
        glVertex3v16(x1, phi, z1);
        glTexCoord2t16(inttot16(s * 32), 0);
        glVertex3v16(x0, phi, z0);
    }
    glEnd();
    glPopMatrix(1);
}

void g3d_frame_begin(const Cam *c, int dark) {
    cam = *c;
    if (dark != darkNow) {
        darkNow = dark;
        if (dark) { fog_dark(); glClearColor(0, 0, 1, 31); }
        else {
            fog_normal();
            const ThemeSky *S = &SKY[theme];
            glClearColor(S->top[0] >> 3, S->top[1] >> 3, S->top[2] >> 3, 31);
        }
    }
    camFx = isin(cam.yaw);
    camFz = -icos(cam.yaw);
    camRx = icos(cam.yaw);
    camRz = isin(cam.yaw);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluPerspectivef32((cam.fov * DEGREES_IN_CIRCLE) / 360, floattof32(256.0f / 192.0f), floattof32(0.3f), inttof32(40));
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    // eye -> look a little below the horizon (pitch)
    s32 ex = F32(cam.x), ey = F32(cam.y), ez = F32(cam.z);
    s32 lx = ex + (camFx << 0), lz = ez + (camFz << 0);
    s32 ly = ey - (cam.pitch << 0);
    gluLookAtf32(ex, ey, ez, lx, ly, lz, 0, inttof32(1), 0);
    const ThemeSky *S = &SKY[theme];
    int lr = dark ? 10 : S->light[0] >> 3, lg = dark ? 10 : S->light[1] >> 3, lb = dark ? 14 : S->light[2] >> 3;
    glLight(0, RGB15(lr, lg, lb), floattov10(-0.45), floattov10(-0.78), floattov10(-0.42));
    if (!dark) sky();
    // world chunks: distance + view cone culling
    int range = dark ? 9 * 32 : 30 * 32;       // texels
    s32 cx = cam.x >> 16, cz = cam.z >> 16;
    glBindTexture(0, 0);
    for (int i = 0; i < nChunks; i++) {
        const ChunkHdr *ch = &chunks[i];
        int ox = (ch->ox * 32) >> 12, oz = (ch->oz * 32) >> 12, rad = (ch->rad * 32) >> 12;   // texels
        int dx = ox - cx, dz = oz - cz;
        int fwd = (dx * camFx + dz * camFz) >> 12;
        if (fwd < -rad - 40) continue;
        if (LK_ABS(dx) > range + rad || LK_ABS(dz) > range + rad) continue;
        if (dx * dx + dz * dz > (range + rad) * (range + rad)) continue;
        int side = (dx * camRx + dz * camRz) >> 12;
        if (LK_ABS(side) > fwd + rad + 60) continue;           // outside a ~90 degree cone
        glPushMatrix();
        glTranslatef32(ch->ox, 0, ch->oz);
        for (int k = 0; k < ch->n; k++) {
            const ListHdr *L = &lists[ch->first + k];
            if (L->tex != 0xFFFF) {
                if (!texName[L->tex]) continue;
                glBindTexture(0, texName[L->tex]);
            } else glBindTexture(0, 0);
            glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_FOG | POLY_ID(0));
            glCallList((const u32 *)(trkBuf + L->off));
        }
        glPopMatrix(1);
    }
}

void g3d_kart(int ch, int lod, s32 x, s32 y, s32 z, int yaw, int roll, int pitch, int polyId, int tint) {
    glPushMatrix();
    glTranslatef32(F32(x), F32(y), F32(z));
    glRotateYi(-yaw * 8);
    if (pitch) glRotateXi(pitch * 8);
    if (roll) glRotateZi(roll * 8);
    glBindTexture(0, 0);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_FORMAT_LIGHT0 | POLY_FOG | POLY_ID(polyId));
    if (tint) glMaterialf(GL_EMISSION, tint);
    glCallList(KART_LIST[ch][lod]);
    if (tint) glMaterialf(GL_EMISSION, 0);
    glPopMatrix(1);
}

void g3d_model(int which, s32 x, s32 y, s32 z, int yaw, int polyId) {
    glPushMatrix();
    glTranslatef32(F32(x), F32(y), F32(z));
    glRotateYi(-yaw * 8);
    glBindTexture(0, 0);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_FORMAT_LIGHT0 | POLY_FOG | POLY_ID(polyId));
    glCallList(MODEL_LIST[which]);
    glPopMatrix(1);
}

void g3d_shadow(s32 x, s32 z, int size, int polyId) {
    glPushMatrix();
    glTranslatef32(F32(x), floattof32(0.03f), F32(z));
    glBindTexture(0, 0);
    glPolyFmt(POLY_ALPHA(11) | POLY_CULL_NONE | POLY_ID(polyId));
    glColor3b(0, 0, 0);
    int s = size;    // f32
    glBegin(GL_QUADS);
    glVertex3v16(-s, 0, -s * 13 / 10);
    glVertex3v16(s, 0, -s * 13 / 10);
    glVertex3v16(s, 0, s * 13 / 10);
    glVertex3v16(-s, 0, s * 13 / 10);
    glEnd();
    glPopMatrix(1);
}

void g3d_itembox(s32 x, s32 y, s32 z, int spin, int polyId) {
    if (!texName[TX_C_ITEMBOX]) return;
    glPushMatrix();
    glTranslatef32(F32(x), F32(y), F32(z));
    glRotateYi(spin * 8);
    glRotateXi(2600);
    glBindTexture(0, texName[TX_C_ITEMBOX]);
    glPolyFmt(POLY_ALPHA(26) | POLY_CULL_BACK | POLY_FOG | POLY_ID(polyId));
    const v16 S = floattov16(0.085f);
    static const s8 F[6][4][3] = {
        {{-1, -1, 1}, {1, -1, 1}, {1, 1, 1}, {-1, 1, 1}},     {{1, -1, -1}, {-1, -1, -1}, {-1, 1, -1}, {1, 1, -1}},
        {{1, -1, 1}, {1, -1, -1}, {1, 1, -1}, {1, 1, 1}},     {{-1, -1, -1}, {-1, -1, 1}, {-1, 1, 1}, {-1, 1, -1}},
        {{-1, 1, 1}, {1, 1, 1}, {1, 1, -1}, {-1, 1, -1}},     {{-1, -1, -1}, {1, -1, -1}, {1, -1, 1}, {-1, -1, 1}},
    };
    static const u8 shadeF[6] = {255, 200, 230, 180, 255, 160};
    glBegin(GL_QUADS);
    for (int f = 0; f < 6; f++) {
        glColor3b(shadeF[f], shadeF[f], shadeF[f]);
        static const s16 uv[4][2] = {{0, 32}, {32, 32}, {32, 0}, {0, 0}};
        for (int v = 0; v < 4; v++) {
            glTexCoord2t16(inttot16(uv[v][0]), inttot16(uv[v][1]));
            glVertex3v16(F[f][v][0] * S, F[f][v][1] * S, F[f][v][2] * S);
        }
    }
    glEnd();
    glPopMatrix(1);
}

void g3d_billboard(int tex, s32 x, s32 y, s32 z, int w16, int h16, int alpha, int polyId) {
    if (!texName[tex]) return;
    // camera-facing quad: right vector from the camera yaw
    int hw = F32(w16) / 2, hh = F32(h16);
    int rx = (hw * camRx) >> 12, rz = (hw * camRz) >> 12;
    glPushMatrix();
    glTranslatef32(F32(x), F32(y), F32(z));
    glBindTexture(0, texName[tex]);
    glPolyFmt(POLY_ALPHA(alpha) | POLY_CULL_NONE | POLY_ID(polyId));
    glColor3b(255, 255, 255);
    int tw = texW[tex], th = texH[tex];
    glBegin(GL_QUADS);
    glTexCoord2t16(0, inttot16(th));
    glVertex3v16(-rx, 0, -rz);
    glTexCoord2t16(inttot16(tw), inttot16(th));
    glVertex3v16(rx, 0, rz);
    glTexCoord2t16(inttot16(tw), 0);
    glVertex3v16(rx, hh, rz);
    glTexCoord2t16(0, 0);
    glVertex3v16(-rx, hh, -rz);
    glEnd();
    glPopMatrix(1);
}

void g3d_decal(int tex, s32 x, s32 z, int yaw, int w16, int l16) {
    if (!texName[tex]) return;
    glPushMatrix();
    glTranslatef32(F32(x), floattof32(0.04f), F32(z));
    glRotateYi(-yaw * 8);
    glBindTexture(0, texName[tex]);
    glPolyFmt(POLY_ALPHA(31) | POLY_CULL_NONE | POLY_FOG | POLY_ID(0));
    glColor3b(255, 255, 255);
    int hw = F32(w16) / 2, hl = F32(l16) / 2;
    int tw = texW[tex], th = texH[tex];
    glBegin(GL_QUADS);
    glTexCoord2t16(0, inttot16(th));
    glVertex3v16(-hw, 0, hl);
    glTexCoord2t16(inttot16(tw), inttot16(th));
    glVertex3v16(hw, 0, hl);
    glTexCoord2t16(inttot16(tw), 0);
    glVertex3v16(hw, 0, -hl);
    glTexCoord2t16(0, 0);
    glVertex3v16(-hw, 0, -hl);
    glEnd();
    glPopMatrix(1);
}

void g3d_frame_end(void) {}

bool g3d_project(s32 x, s32 y, s32 z, int *sx, int *sy) {
    // simple pinhole projection matching the camera (used for HUD markers only)
    int dx = (x - cam.x) >> 8, dy = (y - cam.y) >> 8, dz = (z - cam.z) >> 8;   // 8.8 texels
    int f = (dx * camFx + dz * camFz) >> 12;
    if (f < 256) return false;
    int r = (dx * camRx + dz * camRz) >> 12;
    int foc = 128 * 4096 / 2560;    // ~tan(fov/2)
    (void)foc;
    *sx = 128 + (r * 160) / f;
    *sy = 96 - (dy * 160) / f;
    return true;
}

// ---------------------------------------------------------------- present: 3D swap + HUD + bottom screen
void present3d(void) {
    extern int dbgPolys;
    glGetInt(GL_GET_POLYGON_RAM_COUNT, &dbgPolys);
    glFlush(0);
    extern int hudY0, hudY1;
    int y0 = hudY0, y1 = hudY1;
    if (y1 > y0) DC_FlushRange(hudBuf + y0 * 256, (y1 - y0) * 512);
    if (botDirty) DC_FlushRange(lk_bot, 256 * 192 * 2);
    swiWaitForVBlank();
    if (y1 > y0) dmaCopyWords(3, hudBuf + y0 * 256, (void *)(0x06000000 + y0 * 512), (y1 - y0) * 512);
    hudY0 = 192;
    hudY1 = 0;
    if (botDirty) {
        dmaCopyWords(3, lk_bot, (void *)BG_BMP_RAM_SUB(0), 256 * 192 * 2);
        botDirty = false;
    }
    lk_frame++;
}
