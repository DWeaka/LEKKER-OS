// Vblank counter so game logic runs at a fixed 60 Hz even when rendering is slower
#include "game.h"
volatile u32 gVblank = 0;
static u32 lastV = 0;
static void on_vblank(void) { gVblank++; }
void timing_init(void) {
    irqSet(IRQ_VBLANK, on_vblank);
    irqEnable(IRQ_VBLANK);
    lastV = gVblank;
}
int game_steps(void) {
    u32 v = gVblank;
    int n = (int)(v - lastV);
    lastV = v;
    if (n < 1) n = 1;
    if (n > 4) n = 4;
    return n;
}
