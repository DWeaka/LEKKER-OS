// Lekker Load Shedding Dash - music manager (position-synced main/blackout mixes) + sfx
#include "game.h"

#include "mus_main_bin.h"
#include "mus_dark_bin.h"
#include "sfx_jump_bin.h"
#include "sfx_djump_bin.h"
#include "sfx_slide_bin.h"
#include "sfx_coin_bin.h"
#include "sfx_battery_bin.h"
#include "sfx_charge_bin.h"
#include "sfx_bark_bin.h"
#include "sfx_hit_bin.h"
#include "sfx_powerdown_bin.h"
#include "sfx_eish_bin.h"
#include "sfx_ayoba_bin.h"
#include "sfx_powerup_bin.h"
#include "sfx_gen_bin.h"
#include "sfx_notify_bin.h"
#include "sfx_stage_bin.h"
#include "sfx_hadeda_bin.h"
#include "sfx_gameover_bin.h"
#include "sfx_fanfare_bin.h"
#include "sfx_flicker_bin.h"
#include "sfx_zap_bin.h"

#define RATE 16384

static const u8 *sfxData[SFX_COUNT] = {
    sfx_jump_bin, sfx_djump_bin, sfx_slide_bin, sfx_coin_bin, sfx_battery_bin, sfx_charge_bin, sfx_bark_bin, sfx_hit_bin,
    sfx_powerdown_bin, sfx_eish_bin, sfx_ayoba_bin, sfx_powerup_bin, sfx_notify_bin, sfx_stage_bin, sfx_hadeda_bin,
    sfx_gameover_bin, sfx_fanfare_bin, sfx_flicker_bin, sfx_zap_bin,
};
static const size_t *sfxSizes[SFX_COUNT] = {
    &sfx_jump_bin_size, &sfx_djump_bin_size, &sfx_slide_bin_size, &sfx_coin_bin_size, &sfx_battery_bin_size,
    &sfx_charge_bin_size, &sfx_bark_bin_size, &sfx_hit_bin_size, &sfx_powerdown_bin_size, &sfx_eish_bin_size,
    &sfx_ayoba_bin_size, &sfx_powerup_bin_size, &sfx_notify_bin_size, &sfx_stage_bin_size, &sfx_hadeda_bin_size,
    &sfx_gameover_bin_size, &sfx_fanfare_bin_size, &sfx_flicker_bin_size, &sfx_zap_bin_size,
};

void sfx_vol(int id, int vol, int pan) {
    if (id < 0 || id >= SFX_COUNT) return;
    lk_sfx_ex(sfxData[id], *sfxSizes[id], RATE, (u8)vol, (u8)pan);
}

void sfx(int id) { sfx_vol(id, 120, 64); }

static int genCh = -1;
void gen_loop(bool on) {
    if (on && genCh < 0) genCh = soundPlaySample(sfx_gen_bin, SoundFormat_8Bit, sfx_gen_bin_size & ~3u, RATE, 70, 64, true, 0);
    if (!on && genCh >= 0) { soundKill(genCh); genCh = -1; }
}

// ---------------------------------------------------------------- music
// The DS plays 16384 Hz as timer -1024 -> 16364.25 Hz; frames are 59.8261 Hz => 273.53 bytes/frame.
#define BPF_NUM 27353
#define BPF_DEN 100

static int musCh = -1, musTrack = -1, musVol = 100;
static u32 musLen;
static u32 musStart;      // virtual frame at which position 0 played
static bool musTail;      // currently playing a one-shot tail from mid-song
static u32 musTailEnd;
static bool musOn = false;

static const u8 *track_data(int t) { return t == MUS_DARK ? mus_dark_bin : mus_main_bin; }
static u32 track_size(int t) { return (t == MUS_DARK ? mus_dark_bin_size : mus_main_bin_size) & ~3u; }

static void kill_ch(void) {
    if (musCh >= 0) soundKill(musCh);
    musCh = -1;
}

void mus_start(int track) {
    kill_ch();
    musTrack = track;
    musLen = track_size(track);
    musCh = soundPlaySample(track_data(track), SoundFormat_8Bit, musLen, RATE, (u8)musVol, 64, true, 0);
    musStart = lk_frame;
    musTail = false;
    musOn = true;
}

static u32 frames_to_bytes(u32 f) { return (u32)(((u64)f * BPF_NUM) / BPF_DEN); }
static u32 bytes_to_frames(u32 b) { return (u32)(((u64)b * BPF_DEN) / BPF_NUM); }

void mus_switch(int track) {
    if (!musOn) { mus_start(track); return; }
    if (track == musTrack) return;
    u32 len = track_size(track);
    u32 pos = frames_to_bytes(lk_frame - musStart) % len;
    pos &= ~3u;
    kill_ch();
    musTrack = track;
    musLen = len;
    if (len - pos < 2048) {  // nearly at the loop point: just restart
        musCh = soundPlaySample(track_data(track), SoundFormat_8Bit, len, RATE, (u8)musVol, 64, true, 0);
        musStart = lk_frame;
        musTail = false;
        return;
    }
    musCh = soundPlaySample(track_data(track) + pos, SoundFormat_8Bit, len - pos, RATE, (u8)musVol, 64, false, 0);
    musTail = true;
    musTailEnd = lk_frame + bytes_to_frames(len - pos);
}

void mus_update(void) {
    if (!musOn || !musTail) return;
    if ((s32)(lk_frame - musTailEnd) >= 0) {
        musCh = soundPlaySample(track_data(musTrack), SoundFormat_8Bit, musLen, RATE, (u8)musVol, 64, true, 0);
        musStart = lk_frame;
        musTail = false;
    }
}

void mus_stop(void) {
    kill_ch();
    musOn = false;
    musTail = false;
}

void mus_volume(int v) {
    musVol = v;
    if (musCh >= 0) soundSetVolume(musCh, (u8)v);
}

void fade_out(int frames) {
    for (int i = 0; i <= frames; i++) {
        lk_brightness(-(16 * i) / frames);
        present_hold();
    }
}

void fade_in(int frames) {
    for (int i = 0; i <= frames; i++) {
        lk_brightness(-16 + (16 * i) / frames);
        present_hold();
    }
}
