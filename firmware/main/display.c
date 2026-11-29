/*
 * Minimal ST7789 text display driver (esp_lcd) with band rendering.
 * No framebuffer: each UI row is rendered into a small DMA buffer and sent.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "esp_log.h"
#include "esp_check.h"
#include "esp_heap_caps.h"
#include "driver/spi_master.h"
#include "driver/ledc.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_vendor.h"
#include "esp_lcd_panel_ops.h"
#include "board_config.h"
#include "display.h"

static const char *TAG = "lcd";

#if CONFIG_OP_DISPLAY_172x320
#define LCD_W 320
#define LCD_H 172
#define LCD_X_GAP 0
#define LCD_Y_GAP 34
#elif CONFIG_OP_DISPLAY_240x280
#define LCD_W 280
#define LCD_H 240
#define LCD_X_GAP 20
#define LCD_Y_GAP 0
#elif CONFIG_OP_DISPLAY_240x240
#define LCD_W 240
#define LCD_H 240
#define LCD_X_GAP 0
#define LCD_Y_GAP 0
#else /* 135x240 */
#define LCD_W 240
#define LCD_H 135
#define LCD_X_GAP 40
#define LCD_Y_GAP 53
#endif

#define BAND_MAX_H 32

static esp_lcd_panel_handle_t s_panel;
static SemaphoreHandle_t s_done;
static uint16_t *s_band;
static int s_band_h;
static bool s_ok;

static bool on_color_done(esp_lcd_panel_io_handle_t io, esp_lcd_panel_io_event_data_t *edata, void *ctx)
{
    BaseType_t hp = pdFALSE;
    xSemaphoreGiveFromISR(s_done, &hp);
    return hp == pdTRUE;
}

int display_width(void)  { return LCD_W; }
int display_height(void) { return LCD_H; }
bool display_ok(void)    { return s_ok; }

static void backlight_init(void)
{
    ledc_timer_config_t t = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_10_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = 5000,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&t);
    ledc_channel_config_t c = {
        .gpio_num = PIN_LCD_BL,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0,
        .duty = 0,
        .flags.output_invert = LCD_BL_ACTIVE_LEVEL ? 0 : 1,
    };
    ledc_channel_config(&c);
}

void display_set_backlight(int percent)
{
    if (percent < 0) percent = 0;
    if (percent > 100) percent = 100;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, (1023 * percent) / 100);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

esp_err_t display_init(void)
{
    backlight_init();

    spi_bus_config_t bus = {
        .sclk_io_num = PIN_LCD_SCLK,
        .mosi_io_num = PIN_LCD_MOSI,
        .miso_io_num = -1,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = LCD_W * BAND_MAX_H * 2,
    };
    ESP_RETURN_ON_ERROR(spi_bus_initialize(LCD_SPI_HOST, &bus, SPI_DMA_CH_AUTO), TAG, "spi");

    s_done = xSemaphoreCreateBinary();
    esp_lcd_panel_io_handle_t io;
    esp_lcd_panel_io_spi_config_t io_cfg = {
        .dc_gpio_num = PIN_LCD_DC,
        .cs_gpio_num = PIN_LCD_CS,
        .pclk_hz = CONFIG_OP_DISPLAY_SPI_MHZ * 1000 * 1000,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
        .spi_mode = 0,
        .trans_queue_depth = 4,
        .on_color_trans_done = on_color_done,
    };
    ESP_RETURN_ON_ERROR(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)LCD_SPI_HOST, &io_cfg, &io),
                        TAG, "panel io");

    esp_lcd_panel_dev_config_t pcfg = {
        .reset_gpio_num = PIN_LCD_RST,
        .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_RGB,
        .bits_per_pixel = 16,
    };
    ESP_RETURN_ON_ERROR(esp_lcd_new_panel_st7789(io, &pcfg, &s_panel), TAG, "st7789");
    esp_lcd_panel_reset(s_panel);
    esp_lcd_panel_init(s_panel);
    esp_lcd_panel_invert_color(s_panel, true);     /* IPS panels */

    const bool landscape = (LCD_W > LCD_H);
    esp_lcd_panel_swap_xy(s_panel, landscape);
#if CONFIG_OP_DISPLAY_ROTATE_180
    esp_lcd_panel_mirror(s_panel, true, !landscape);
#else
    esp_lcd_panel_mirror(s_panel, false, landscape);
#endif
    esp_lcd_panel_set_gap(s_panel, LCD_X_GAP, LCD_Y_GAP);

    s_band = heap_caps_malloc(LCD_W * BAND_MAX_H * sizeof(uint16_t), MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    ESP_RETURN_ON_FALSE(s_band, ESP_ERR_NO_MEM, TAG, "band buffer");

    /* clear screen */
    xSemaphoreGive(s_done);
    for (int y = 0; y < LCD_H; y += BAND_MAX_H) {
        int h = (LCD_H - y) < BAND_MAX_H ? (LCD_H - y) : BAND_MAX_H;
        display_band_begin(h, COLOR_BLACK);
        display_band_flush(y);
    }
    esp_lcd_panel_disp_on_off(s_panel, true);
    display_set_backlight(80);
    s_ok = true;
    ESP_LOGI(TAG, "ST7789 %dx%d ready", LCD_W, LCD_H);
    return ESP_OK;
}

static inline uint16_t swap16(uint16_t c)
{
    return (uint16_t)((c << 8) | (c >> 8));
}

void display_band_begin(int h, uint16_t bg)
{
    if (h > BAND_MAX_H) {
        h = BAND_MAX_H;
    }
    /* previous transfer must be complete before the buffer is reused */
    xSemaphoreTake(s_done, portMAX_DELAY);
    s_band_h = h;
    uint16_t c = swap16(bg);
    for (int i = 0; i < LCD_W * h; i++) {
        s_band[i] = c;
    }
}

void display_band_fill(int x, int w, int y, int h, uint16_t color)
{
    uint16_t c = swap16(color);
    for (int yy = y; yy < y + h && yy < s_band_h; yy++) {
        if (yy < 0) continue;
        for (int xx = x; xx < x + w && xx < LCD_W; xx++) {
            if (xx >= 0) s_band[yy * LCD_W + xx] = c;
        }
    }
}

int display_band_text(int x, int y, const char *s, const font_t *f, uint16_t fg)
{
    uint16_t c = swap16(fg);
    int bpr = (f->width + 7) / 8;
    for (; *s; s++) {
        if (x + f->width > LCD_W) {
            break;
        }
        uint8_t ch = (uint8_t)*s;
        if (ch < f->first || ch > f->last) {
            ch = '?';
        }
        const uint8_t *g = f->data + (size_t)(ch - f->first) * bpr * f->height;
        for (int gy = 0; gy < f->height; gy++) {
            int by = y + gy;
            if (by < 0 || by >= s_band_h) continue;
            for (int gx = 0; gx < f->width; gx++) {
                if (g[gy * bpr + (gx >> 3)] & (0x80 >> (gx & 7))) {
                    s_band[by * LCD_W + x + gx] = c;
                }
            }
        }
        x += f->width;
    }
    return x;
}

void display_band_flush(int y)
{
    esp_lcd_panel_draw_bitmap(s_panel, 0, y, LCD_W, y + s_band_h, s_band);
    /* s_done is given by on_color_done when the DMA is finished */
}
