// Lekker Engine - "How to Play" kit: animated control pictograms, captions and page navigation.
// Typical page layout: top screen = header + caption (2 short lines) + control icons,
//                      bottom screen = animated demo + nav bar (lk_hp_nav).
#ifndef LK_HOWTO_H
#define LK_HOWTO_H
#include "lekker.h"

// DS buttons as pictures. pressed = drawn pushed-in and glowing.
void lk_hp_button(u16 *fb, int cx, int cy, char label, bool pressed);        // A B X Y (round, coloured)
void lk_hp_shoulder(u16 *fb, int cx, int cy, const char *label, bool pressed); // "L" "R" "START" "SELECT" (pill)
#define LK_HP_UP 1
#define LK_HP_DOWN 2
#define LK_HP_LEFT 4
#define LK_HP_RIGHT 8
void lk_hp_dpad(u16 *fb, int cx, int cy, int litDirs);
// stylus pen whose tip is at (x, y); down = touching (adds a contact ring)
void lk_hp_stylus(u16 *fb, int x, int y, bool down);
void lk_hp_tap(u16 *fb, int x, int y, int age);          // expanding ripple, age in frames since tap
void lk_hp_arrow(u16 *fb, int x0, int y0, int x1, int y1, u16 col); // dotted motion arrow with head
void lk_hp_trail(u16 *fb, const int *xs, const int *ys, int n, u16 col); // swipe trail (fades along)

// top-screen pieces
void lk_hp_header(u16 *fb, const char *game, int page, int pages);           // 18px strip "HOW TO PLAY 2/6"
void lk_hp_caption(u16 *fb, int y, const char *line1, const char *line2);    // big 2-line caption panel
void lk_hp_or(u16 *fb, int cx, int cy);                                       // small "or" bubble

// bottom-screen nav bar (y 168..191) + input. Returns: 0 stay, -1 back/exit, page changes in *page (t reset).
void lk_hp_nav(u16 *fb, int page, int pages);
int lk_hp_input(int *page, int pages, int *t);

// animation helpers
int lk_hp_ease(int t, int n);                   // 0..256 ease-in-out over n frames (clamped)
int lk_hp_lerp(int a, int b, int t256);         // a + (b-a)*t/256
int lk_hp_phase(int t, int len, int *local);    // which segment of a loop: pass segment lengths via repeated calls

#endif
