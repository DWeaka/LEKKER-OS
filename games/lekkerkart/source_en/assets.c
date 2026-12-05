// Lekker Kart - menu art, sound effects, music, engine sound, vblank counter
#include "kart.h"
#include <string.h>

#include "portraits_bin.h"
#include "heads_bin.h"
#include "icons_bin.h"
#include "logo_bin.h"
#include "trophies_bin.h"
#include "trackmaps_bin.h"
#include "mus_title_bin.h"
#include "mus_race1_bin.h"
#include "mus_race2_bin.h"
#include "mus_win_bin.h"
#include "engine_bin.h"
#include "sfx_itembox_bin.h"
#include "sfx_roulette_bin.h"
#include "sfx_gotitem_bin.h"
#include "sfx_boost_bin.h"
#include "sfx_drift_bin.h"
#include "sfx_spark_bin.h"
#include "sfx_turbo_bin.h"
#include "sfx_bump_bin.h"
#include "sfx_crash_bin.h"
#include "sfx_spin_bin.h"
#include "sfx_throw_bin.h"
#include "sfx_hadeda_bin.h"
#include "sfx_vuvu_bin.h"
#include "sfx_shield_bin.h"
#include "sfx_powerdown_bin.h"
#include "sfx_baboon_bin.h"
#include "sfx_cheetah_bin.h"
#include "sfx_splash_bin.h"
#include "sfx_pothole_bin.h"
#include "sfx_beep_bin.h"
#include "sfx_go_bin.h"
#include "sfx_lap_bin.h"
#include "sfx_final_bin.h"
#include "sfx_finish_bin.h"
#include "sfx_elephant_bin.h"
#include "sfx_sheep_bin.h"
#include "sfx_moo_bin.h"
#include "sfx_hoot_bin.h"

Sheet shPortrait, shHeads, shTrophy, shMaps;
LkImage imIcons, imLogo;

void assets_init(void) {
    sheet_load(&shPortrait, portraits_bin);
    sheet_load(&shHeads, heads_bin);
    sheet_load(&shTrophy, trophies_bin);
    sheet_load(&shMaps, trackmaps_bin);
    imIcons = lk_img(icons_bin);
    imLogo = lk_img(logo_bin);
}

// ---------------------------------------------------------------- sound
#define SFX_RATE 16384
#define MUS_RATE 8192
static const u8 *sfxData[S_SNDCOUNT] = {
    sfx_itembox_bin, sfx_roulette_bin, sfx_gotitem_bin, sfx_boost_bin, sfx_drift_bin, sfx_spark_bin, sfx_turbo_bin,
    sfx_bump_bin, sfx_crash_bin, sfx_spin_bin, sfx_throw_bin, sfx_hadeda_bin, sfx_vuvu_bin, sfx_shield_bin,
    sfx_powerdown_bin, sfx_baboon_bin, sfx_cheetah_bin, sfx_splash_bin, sfx_pothole_bin, sfx_beep_bin, sfx_go_bin,
    sfx_lap_bin, sfx_final_bin, sfx_finish_bin, sfx_elephant_bin, sfx_sheep_bin, sfx_moo_bin, sfx_hoot_bin,
};
static const size_t *sfxSize[S_SNDCOUNT] = {
    &sfx_itembox_bin_size, &sfx_roulette_bin_size, &sfx_gotitem_bin_size, &sfx_boost_bin_size, &sfx_drift_bin_size,
    &sfx_spark_bin_size, &sfx_turbo_bin_size, &sfx_bump_bin_size, &sfx_crash_bin_size, &sfx_spin_bin_size,
    &sfx_throw_bin_size, &sfx_hadeda_bin_size, &sfx_vuvu_bin_size, &sfx_shield_bin_size, &sfx_powerdown_bin_size,
    &sfx_baboon_bin_size, &sfx_cheetah_bin_size, &sfx_splash_bin_size, &sfx_pothole_bin_size, &sfx_beep_bin_size,
    &sfx_go_bin_size, &sfx_lap_bin_size, &sfx_final_bin_size, &sfx_finish_bin_size, &sfx_elephant_bin_size,
    &sfx_sheep_bin_size, &sfx_moo_bin_size, &sfx_hoot_bin_size,
};

void snd_at(int id, int vol, int pan) {
    if (id < 0 || id >= S_SNDCOUNT) return;
    lk_sfx_ex(sfxData[id], *sfxSize[id], SFX_RATE, (u8)lk_clamp(vol, 0, 127), (u8)pan);
}
void snd(int id) { snd_at(id, 120, 64); }

static int engCh = -1;
void engine_on(void) {
    if (engCh < 0) engCh = soundPlaySample(engine_bin, SoundFormat_8Bit, engine_bin_size & ~3u, 9000, 40, 64, true, 0);
}
void engine_off(void) {
    if (engCh >= 0) { soundKill(engCh); engCh = -1; }
}
void engine_pitch(int pct, int boosting) {
    if (engCh < 0) return;
    if (pct < 0) pct = -pct;
    int f = 8000 + pct * 150 + (boosting ? 4000 : 0);
    soundSetFreq(engCh, (u16)lk_clamp(f, 6000, 30000));
    soundSetVolume(engCh, (u8)(34 + pct / 6));
}

static int musCur = -1;
void music(int id) {
    if (id == musCur) return;
    const void *d[MUS_COUNT] = {mus_title_bin, mus_race1_bin, mus_race2_bin, mus_win_bin};
    const size_t *sz[MUS_COUNT] = {&mus_title_bin_size, &mus_race1_bin_size, &mus_race2_bin_size, &mus_win_bin_size};
    lk_music_stop();
    musCur = id;
    if (id == MUS_WIN) {
        lk_music(d[id], *sz[id], MUS_RATE, 110);
        return;
    }
    lk_music(d[id], *sz[id], MUS_RATE, 100);
}
void music_stop(void) {
    lk_music_stop();
    musCur = -1;
}

// ---------------------------------------------------------------- frame timing & race-mode page flip
volatile u32 vblanks;
static void vbl_count(void) { vblanks++; }
void vbl_init(void) {
    irqSet(IRQ_VBLANK, vbl_count);
    irqEnable(IRQ_VBLANK);
}

bool botDirty = true;
