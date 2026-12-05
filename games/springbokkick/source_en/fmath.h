// Tiny float helpers (libm is not linked in the shared build)
#ifndef FMATH_H
#define FMATH_H
#include "lekker.h"

#define F_PI 3.14159265f
#define F_DEG (F_PI / 180.0f)

static inline float f_abs(float x) { return x < 0 ? -x : x; }
static inline float f_min(float a, float b) { return a < b ? a : b; }
static inline float f_max(float a, float b) { return a > b ? a : b; }
static inline float f_clamp(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

static inline float f_sqrt(float x) {
    if (x <= 0) return 0;
    union { float f; u32 i; } u = { x };
    u.i = 0x1fbd1df5 + (u.i >> 1);
    float y = u.f;
    y = 0.5f * (y + x / y);
    y = 0.5f * (y + x / y);
    return y;
}

// radians -> lk 4096 angle units
static inline float f_sin(float r) { return lk_isin((int)(r * 651.8986f)) / 4096.0f; }
static inline float f_cos(float r) { return lk_icos((int)(r * 651.8986f)) / 4096.0f; }

static inline float f_atan2(float y, float x) {
    float ax = f_abs(x), ay = f_abs(y);
    if (ax < 1e-9f && ay < 1e-9f) return 0;
    float a = (ax > ay) ? ay / ax : ax / ay;
    float s = a * a;
    float r = ((-0.0464964749f * s + 0.15931422f) * s - 0.327622764f) * s * a + a;
    if (ay > ax) r = 1.57079637f - r;
    if (x < 0) r = 3.14159274f - r;
    if (y < 0) r = -r;
    return r;
}

static inline float f_rand(void) { return (lk_rand() & 0xFFFF) / 65535.0f; }          // 0..1
static inline float f_rands(void) { return f_rand() * 2.0f - 1.0f; }                     // -1..1
static inline int f_round(float x) { return x < 0 ? (int)(x - 0.5f) : (int)(x + 0.5f); }

#endif
