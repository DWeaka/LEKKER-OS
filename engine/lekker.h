// Lekker Engine - tiny software-rendered 2D engine for Nintendo DS(i) homebrew (libnds 1.8)
// Both screens are 256x192 16-bit framebuffers in RAM (lk_top / lk_bot), presented every frame.
// Pixel format: BGR555 with bit 15 set = opaque (DS native). Images: see tools/lkassets.py.
#ifndef LEKKER_H
#define LEKKER_H
#include <nds.h>
#include <stdbool.h>

#define LK_W 256
#define LK_H 192

// ---- colours ----
#define LK_RGB(r, g, b) ((u16)(((r) >> 3) | (((g) >> 3) << 5) | (((b) >> 3) << 10) | 0x8000))
#define LK_GREEN   LK_RGB(0, 119, 73)
#define LK_GREEN_D LK_RGB(0, 70, 42)
#define LK_GOLD    LK_RGB(255, 184, 28)
#define LK_GOLD_L  LK_RGB(255, 214, 110)
#define LK_RED     LK_RGB(224, 60, 49)
#define LK_BLUE    LK_RGB(0, 40, 150)
#define LK_WHITE   LK_RGB(250, 250, 247)
#define LK_BLACK   LK_RGB(12, 12, 12)
#define LK_GREY    LK_RGB(150, 150, 150)

// ---- images ----
typedef struct { int w, h; const u16 *px; } LkImage;
LkImage lk_img(const void *bin);          // wrap a .bin produced by lkassets.save_img_bin

#define LK_FLIPX 1
#define LK_FLIPY 2

extern u16 *lk_top;   // top screen framebuffer (RAM)
extern u16 *lk_bot;   // bottom (touch) screen framebuffer (RAM)
extern u32 lk_frame;  // frames since lk_init

void lk_init(void);
void lk_present(void);                       // wait vblank and show both framebuffers
void lk_clear(u16 *fb, u16 color);
void lk_copy(u16 *fb, const LkImage *full);  // full-screen 256x192 image, fast
void lk_bg_hscroll(u16 *fb, const LkImage *bg, int scroll, int y0, int h); // tile horizontally (bg.w any)
void lk_blit(u16 *fb, const LkImage *img, int x, int y);
void lk_blit_ex(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int flags);
void lk_blit_scaled(u16 *fb, const LkImage *img, int sx, int sy, int sw, int sh, int dx, int dy, int dw, int dh, int flags);
void lk_blit_alpha(u16 *fb, const LkImage *img, int x, int y, int alpha);         // alpha 0..32
void lk_blit_tint(u16 *fb, const LkImage *img, int x, int y, u16 color, int amt);   // amt 0..32 towards colour
void lk_fill(u16 *fb, int x, int y, int w, int h, u16 color);
void lk_fill_alpha(u16 *fb, int x, int y, int w, int h, u16 color, int alpha);   // alpha 0..32
void lk_round_rect(u16 *fb, int x, int y, int w, int h, int r, u16 color, int alpha);
void lk_circle(u16 *fb, int cx, int cy, int r, u16 color, int alpha);
void lk_line(u16 *fb, int x0, int y0, int x1, int y1, u16 color);
void lk_darken(u16 *fb, int amt);  // whole screen towards black, amt 0..32
u16 lk_blend(u16 a, u16 b, int t); // t 0..32 weight of a

// ---- text (Poppins) ----
typedef struct LkFont LkFont;
extern const LkFont *LK_FONT_S;   // ~11px SemiBold
extern const LkFont *LK_FONT_M;   // ~15px Bold
extern const LkFont *LK_FONT_L;   // ~22px ExtraBold
extern const LkFont *LK_FONT_XL;  // ~32px Black
int lk_text(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 color);       // returns width
int lk_text_w(const LkFont *f, const char *s);
int lk_font_h(const LkFont *f);
void lk_text_c(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color);   // centred
void lk_text_sh(u16 *fb, const LkFont *f, int x, int y, const char *s, u16 color, u16 shadow); // drop shadow
void lk_text_csh(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color, u16 shadow);
void lk_text_ol(u16 *fb, const LkFont *f, int cx, int y, const char *s, u16 color, u16 outline); // centred + outline
int lk_text_wrap(u16 *fb, const LkFont *f, int x, int y, int w, const char *s, u16 color, int lineh); // returns height

// ---- input ----
extern u32 lk_down, lk_held, lk_up;  // KEY_* masks
extern int lk_tx, lk_ty;             // touch position (bottom screen) when touching
extern bool lk_touching, lk_tapped, lk_released;
void lk_input(void);                 // call once per frame (lk_present does NOT call it)
bool lk_tap_in(int x, int y, int w, int h);    // tapped inside rect this frame
bool lk_touch_in(int x, int y, int w, int h);  // currently touching inside rect

// ---- UI helpers (green & gold) ----
void lk_button(u16 *fb, int x, int y, int w, int h, const char *label, bool selected);
// vertical menu on the bottom screen: returns chosen index or -1; handles d-pad, A, touch, sounds
typedef struct { int sel; int n; const char **items; int x, y, w, h, gap; } LkMenu;
int lk_menu_update(LkMenu *m);
void lk_menu_draw(u16 *fb, LkMenu *m);

// ---- sound (signed 8-bit mono PCM) ----
void lk_music(const void *data, u32 bytes, u16 rate, u8 vol);  // loops
void lk_music_stop(void);
void lk_music_volume(u8 vol);
int lk_sfx(const void *data, u32 bytes, u16 rate);             // returns channel or -1
int lk_sfx_ex(const void *data, u32 bytes, u16 rate, u8 vol, u8 pan);
void lk_sfx_stop(int ch);
void lk_ui_select(void);   // built-in marimba UI sounds
void lk_ui_back(void);
void lk_ui_move(void);

// ---- fades & intro ----
void lk_brightness(int level);       // -16 (black) .. 0 (normal) .. 16 (white), both screens
void lk_fade_in(int frames);         // from black, presenting current framebuffers
void lk_fade_out(int frames);
void lk_studio_intro(void);          // "Lekker Studios" splash with jingle (skippable)

// ---- languages: the 11 official languages of South Africa (alphabetical) ----
// Chosen on the picker shown right after lk_studio_intro(). English text is in the code; LK_TR("English")
// returns the chosen language's text, loaded from /_nds/lekker/lang/<code>/ (falls back to English).
enum { LK_AF, LK_EN, LK_NR, LK_XH, LK_ZU, LK_NSO, LK_ST, LK_TN, LK_SS, LK_VE, LK_TS, LK_NLANG };
extern int lk_lang;
const char *lk_tr(const char *en);
#define LK_TR(s) lk_tr(s)
void lk_language_select(void);       // picker (called by lk_studio_intro); sets lk_lang and loads its text
void lk_game_lang(void);             // optional in a game: translate its own tables (called after loading)

// ---- persistence: 32 ints per game, stored at /_nds/lekker/<name>.sav ----
void lk_save_open(const char *name);
int lk_save_get(int idx, int def);
void lk_save_set(int idx, int value);
void lk_save_commit(void);
bool lk_save_ok(void);

// ---- misc ----
u32 lk_rand(void);
int lk_rand_range(int lo, int hi);   // inclusive
int lk_clamp(int v, int lo, int hi);
int lk_isin(int angle);              // angle 0..4095 -> -4096..4096
int lk_icos(int angle);
#define LK_ABS(x) ((x) < 0 ? -(x) : (x))

#endif
