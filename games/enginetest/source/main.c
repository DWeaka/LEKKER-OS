// Engine smoke test: intro, text, blits, touch, sounds, save.
#include "lekker.h"
#include <stdio.h>
#include "protea_bin.h"
#include "intro_bot_bin.h"

int main(void) {
    lk_init();
    lk_studio_intro();
    LkImage logo = lk_img(protea_bin), bg = lk_img(intro_bot_bin);
    const char *items[] = {"Play", "How to play", "Scores"};
    LkMenu m = {0, 3, items, 48, 60, 160, 26, 8};
    lk_save_open("enginetest");
    int boots = lk_save_get(0, 0) + 1;
    lk_save_set(0, boots);
    lk_save_commit();
    int x = 40, chosen = -1;
    lk_brightness(0);
    while (1) {
        lk_input();
        int r = lk_menu_update(&m);
        if (r >= 0) chosen = r;
        x = (x + 1) % 256;
        lk_clear(lk_top, LK_GREEN_D);
        lk_text_csh(lk_top, LK_FONT_XL, 128, 8, "LEKKER", LK_GOLD, LK_BLACK);
        lk_text_c(lk_top, LK_FONT_L, 128, 46, LK_T("Engine test", "Enjintoets: sê ê ë ô ï"), LK_WHITE);
        lk_blit_scaled(lk_top, &logo, 0, 0, logo.w, logo.h, x - 24, 90, 48, 48, 0);
        lk_round_rect(lk_top, 20, 150, 216, 30, 12, LK_BLACK, 16);
        char buf[64];
        snprintf(buf, sizeof buf, "frame %lu  boots %d  save %s", (unsigned long)lk_frame, boots, lk_save_ok() ? "yes" : "no");
        lk_text_c(lk_top, LK_FONT_S, 128, 158, buf, LK_GOLD_L);
        lk_copy(lk_bot, &bg);
        lk_menu_draw(lk_bot, &m);
        if (chosen >= 0) { snprintf(buf, sizeof buf, "chose: %s", items[chosen]); lk_text_c(lk_bot, LK_FONT_S, 128, 160, buf, LK_WHITE); }
        if (lk_touching) lk_circle(lk_bot, lk_tx, lk_ty, 6, LK_GOLD, 20);
        lk_present();
    }
}
