/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "font.h"

/* RGB565 colors */
#define COLOR_BLACK   0x0000
#define COLOR_WHITE   0xFFFF
#define COLOR_GRAY    0x8410
#define COLOR_DGRAY   0x2104
#define COLOR_RED     0xF800
#define COLOR_GREEN   0x07E0
#define COLOR_BLUE    0x041F
#define COLOR_CYAN    0x07FF
#define COLOR_YELLOW  0xFFE0
#define COLOR_ORANGE  0xFC00
#define COLOR_HEADER  0x10A2

esp_err_t display_init(void);
bool display_ok(void);
int display_width(void);
int display_height(void);
void display_set_backlight(int percent);

/* Band rendering: begin -> fill/text (y relative to band) -> flush(y on screen) */
void display_band_begin(int h, uint16_t bg);
void display_band_fill(int x, int w, int y, int h, uint16_t color);
int  display_band_text(int x, int y, const char *s, const font_t *f, uint16_t fg);
void display_band_flush(int y);
