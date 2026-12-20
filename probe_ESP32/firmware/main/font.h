/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdint.h>

typedef struct {
    uint8_t width, height;      /* cell size in pixels */
    uint8_t first, last;        /* character range     */
    const uint8_t *data;        /* 1 bpp, row major, rows padded to bytes */
} font_t;

extern const font_t font_small;    /* 10 x 20 */
extern const font_t font_large;    /* 16 x 32 */
