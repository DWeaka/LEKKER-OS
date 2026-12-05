// Species table and persistence
#include "ks.h"

const char *DRIVE_NAMES[3] = {"Morning Drive", "Afternoon Drive", "Night Drive"};

//  name, short, value, weights(m,a,n), big5, rare, group, speed, run, bonus, mult, fact
Species SPECIES[NSPECIES] = {
    {"Lion", "Lion", 300, {6, 8, 10}, 1, 1, 1, 2, 90, 520, "Yawning!", 160,
     "The king sleeps up to 20 hours a day. A roar carries 8 km across the bush!"},
    {"Leopard", "Leopard", 520, {1, 2, 5}, 1, 1, 1, 1, 100, 560, "Posing!", 140,
     "Shy and secretive - the rarest of the Big Five to spot. Eish, lucky you!"},
    {"Elephant", "Elephant", 220, {10, 10, 6}, 1, 0, 1, 3, 70, 260, "Trumpeting!", 150,
     "The biggest land animal. Drinks up to 200 litres of water a day."},
    {"Buffalo", "Buffalo", 200, {9, 9, 6}, 1, 0, 2, 4, 70, 300, NULL, 100,
     "Cape buffalo travel in big herds. Rangers call old bulls 'dagga boys'."},
    {"Rhino", "Rhino", 360, {4, 4, 4}, 1, 1, 1, 2, 60, 340, NULL, 100,
     "White rhinos graze with their wide square lips. Precious - protect them!"},
    {"Giraffe", "Giraffe", 150, {10, 10, 3}, 0, 0, 1, 3, 90, 300, "Drinking!", 160,
     "To drink, a giraffe must splay its long legs - a sight to snap!"},
    {"Zebra", "Zebra", 100, {14, 12, 4}, 0, 0, 2, 5, 90, 420, NULL, 100,
     "No two zebras have the same stripes - like a barcode of the bush."},
    {"Hippo", "Hippo", 170, {0, 0, 0}, 0, 0, 1, 3, 0, 0, "Yawning!", 170,
     "A hippo 'yawn' is really a warning. Those teeth are huge, hey!"},
    {"Cheetah", "Cheetah", 330, {3, 3, 0}, 0, 1, 1, 2, 110, 900, "Sprinting!", 160,
     "Fastest land animal: 0 to 100 km/h in about three seconds!"},
    {"African Wild Dog", "Wild Dog", 290, {2, 3, 1}, 0, 1, 3, 5, 120, 520, "On the run!", 130,
     "Painted wolves hunt as a team. Endangered and very special to see."},
    {"Kudu", "Kudu", 120, {9, 9, 6}, 0, 0, 1, 3, 80, 380, "On alert!", 120,
     "Greater kudu bulls grow spiral horns with two and a half twists."},
    {"Impala", "Impala", 50, {18, 16, 8}, 0, 0, 3, 6, 100, 520, "Leaping!", 160,
     "Impala can leap 3 m high and 10 m far - real bushveld athletes!"},
    {"Warthog", "Warthog", 70, {12, 10, 0}, 0, 0, 1, 4, 110, 380, NULL, 100,
     "Warthogs trot with tails straight up like little radio antennas."},
    {"Yellow-billed Hornbill", "Hornbill", 90, {10, 8, 0}, 0, 0, 1, 2, 60, 300, "In flight!", 130,
     "The 'flying banana' of the bushveld. Loves a lekker braai scrap."},
    {"African Fish Eagle", "Eagle", 180, {0, 0, 0}, 0, 0, 1, 1, 0, 300, "In flight!", 150,
     "Its haunting call is the true voice of Africa's rivers and waterholes."},
};

SaveData save;

static int pack_stars(int from, int n) {
    int v = 0;
    for (int i = 0; i < n; i++) v |= (save.stars[from + i] & 7) << (i * 3);
    return v;
}

void save_load(void) {
    memset(&save, 0, sizeof(save));
    lk_save_open("krugersnap");
    if (lk_save_get(0, 0) != SAVE_MAGIC) return;
    for (int i = 0; i < 5; i++) { save.top[i] = lk_save_get(1 + i, 0); save.topMeta[i] = lk_save_get(6 + i, 0); }
    for (int i = 0; i < NSPECIES; i++) save.best[i] = lk_save_get(11 + i, 0);
    int a = lk_save_get(26, 0), b = lk_save_get(27, 0);
    for (int i = 0; i < 10; i++) save.stars[i] = (a >> (i * 3)) & 7;
    for (int i = 0; i < 5; i++) save.stars[10 + i] = (b >> (i * 3)) & 7;
    save.flags = lk_save_get(28, 0);
    save.drives = lk_save_get(29, 0);
    save.photos = lk_save_get(30, 0);
    save.seenMask = lk_save_get(31, 0);
}

void save_write(void) {
    lk_save_set(0, SAVE_MAGIC);
    for (int i = 0; i < 5; i++) { lk_save_set(1 + i, save.top[i]); lk_save_set(6 + i, save.topMeta[i]); }
    for (int i = 0; i < NSPECIES; i++) lk_save_set(11 + i, save.best[i]);
    lk_save_set(26, pack_stars(0, 10));
    lk_save_set(27, pack_stars(10, 5));
    lk_save_set(28, save.flags);
    lk_save_set(29, save.drives);
    lk_save_set(30, save.photos);
    lk_save_set(31, save.seenMask);
    lk_save_commit();
}

int save_rank_for(int score) {
    if (score <= 0) return -1;
    for (int i = 0; i < 5; i++)
        if (score > save.top[i]) return i;
    return -1;
}

int save_insert_score(int score, int drive, const char *ini) {
    int r = save_rank_for(score);
    if (r < 0) return -1;
    for (int i = 4; i > r; i--) { save.top[i] = save.top[i - 1]; save.topMeta[i] = save.topMeta[i - 1]; }
    int p = 0;
    for (int k = 0; k < 3; k++) {
        int c = ini[k] >= 'A' && ini[k] <= 'Z' ? ini[k] - 'A' + 1 : 0;
        p |= c << (10 - k * 5);
    }
    save.top[r] = score;
    save.topMeta[r] = p | (drive << 16);
    return r;
}

void unpack_ini(int meta, char *out) {
    for (int k = 0; k < 3; k++) {
        int c = (meta >> (10 - k * 5)) & 31;
        out[k] = c ? 'A' + c - 1 : ' ';
    }
    out[3] = 0;
}

int album_count(void) {
    int n = 0;
    for (int i = 0; i < NSPECIES; i++) if (save.best[i] > 0) n++;
    return n;
}

bool big5_done(void) {
    for (int i = 0; i < NSPECIES; i++)
        if (SPECIES[i].bigFive && save.best[i] <= 0) return false;
    return true;
}

// LEKKER i18n: species names, bonus labels and facts in the chosen language
void lk_game_lang_extra(void) {
    for (int i = 0; i < NSPECIES; i++) {
        SPECIES[i].name = lk_tr(SPECIES[i].name);
        SPECIES[i].shortName = lk_tr(SPECIES[i].shortName);
        SPECIES[i].bonusName = lk_tr(SPECIES[i].bonusName);
        SPECIES[i].fact = lk_tr(SPECIES[i].fact);
    }
}

// LEKKER i18n: translate this file's string tables once the language is loaded
void lk_lang_data_c(void) {
    for (unsigned i = 0; i < sizeof(DRIVE_NAMES) / sizeof(DRIVE_NAMES[0]); i++) DRIVE_NAMES[i] = lk_tr(DRIVE_NAMES[i]);
}
