// Music + sound effects
#include "game.h"
#include "mus_anthem_bin.h"
#include "mus_tension_bin.h"
#include "sfx_kick_bin.h"
#include "sfx_roar_bin.h"
#include "sfx_groan_bin.h"
#include "sfx_ooh_bin.h"
#include "sfx_vuvu_bin.h"
#include "sfx_whistle_bin.h"
#include "sfx_fulltime_bin.h"
#include "sfx_doink_bin.h"
#include "sfx_firework_bin.h"
#include "sfx_swoosh_bin.h"
#include "sfx_tick_bin.h"
#include "sfx_score_bin.h"

#define RATE 16384
static int curMusic = -1;

void snd_anthem(void) {
    if (curMusic == 0) return;
    lk_music(mus_anthem_bin, mus_anthem_bin_size, RATE, 100);
    curMusic = 0;
}

void snd_tension(void) {
    if (curMusic == 1) return;
    lk_music(mus_tension_bin, mus_tension_bin_size, RATE, 105);
    curMusic = 1;
}

void snd_music_stop(void) {
    lk_music_stop();
    curMusic = -1;
}

void snd_music_vol(int v) { lk_music_volume((u8)v); }

void snd_kick(void) { lk_sfx_ex(sfx_kick_bin, sfx_kick_bin_size, RATE, 127, 64); }
void snd_roar(void) { lk_sfx_ex(sfx_roar_bin, sfx_roar_bin_size, RATE, 127, 64); }
void snd_groan(void) { lk_sfx_ex(sfx_groan_bin, sfx_groan_bin_size, RATE, 120, 64); }
void snd_ooh(void) { lk_sfx_ex(sfx_ooh_bin, sfx_ooh_bin_size, RATE, 120, 64); }
void snd_vuvu(void) { lk_sfx_ex(sfx_vuvu_bin, sfx_vuvu_bin_size, RATE, 100, lk_rand_range(30, 98)); }
void snd_whistle(void) { lk_sfx_ex(sfx_whistle_bin, sfx_whistle_bin_size, RATE, 110, 64); }
void snd_fulltime(void) { lk_sfx_ex(sfx_fulltime_bin, sfx_fulltime_bin_size, RATE, 115, 64); }
void snd_doink(void) { lk_sfx_ex(sfx_doink_bin, sfx_doink_bin_size, RATE, 127, 64); }
void snd_firework(void) { lk_sfx_ex(sfx_firework_bin, sfx_firework_bin_size, RATE, 90, lk_rand_range(20, 108)); }
void snd_swoosh(void) { lk_sfx_ex(sfx_swoosh_bin, sfx_swoosh_bin_size, RATE, 100, 64); }
void snd_tick(void) { lk_sfx_ex(sfx_tick_bin, sfx_tick_bin_size, RATE, 60, 64); }
void snd_score(void) { lk_sfx_ex(sfx_score_bin, sfx_score_bin_size, RATE, 110, 64); }
