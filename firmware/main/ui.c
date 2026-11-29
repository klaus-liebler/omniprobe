/*
 * OmniProbe user interface: status screen, buttons, status LED
 *
 * Soft keys (two 6x6 buttons below the left / right half of the display,
 * their current function is shown in the bottom bar):
 *   left  (BOOT, IO0)  short : target power on/off (preselected voltage)
 *   right (USER, IO21) short : reset target (ARM nRESET + ESP EN pulse)
 *   right              long  : toggle preselected voltage 3V3 <-> 5V (power off only)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "driver/gpio.h"
#include "board_config.h"
#include "display.h"
#include "target_power.h"
#include "uart_bridge.h"
#include "usb_device.h"
#include "dap_usb.h"
#include "dap_port.h"
#include "ui.h"
#include "la_sump.h"

static const char *TAG = "ui";

#define LONG_PRESS_MS   1500
#define MAX_ROWS        10
#define ROW_TEXT_LEN    40

typedef struct {
    int y, h;
    char text[ROW_TEXT_LEN];
    char text2[ROW_TEXT_LEN];
    uint16_t fg, bg, fg2;
    bool valid;
} row_cache_t;

static row_cache_t s_rows[MAX_ROWS];
static char s_toast[ROW_TEXT_LEN];
static int64_t s_toast_until;
static uint16_t s_toast_color;

void ui_toast(const char *msg, bool error)
{
    strlcpy(s_toast, msg, sizeof(s_toast));
    s_toast_color = error ? COLOR_RED : COLOR_CYAN;
    s_toast_until = esp_timer_get_time() + 3000000;
    ESP_LOGI(TAG, "%s", msg);
}

/* Draw a row only if its content changed. text = left (main font),
 * text2 = right aligned (small font). */
static void draw_row(int idx, int y, int h, const font_t *f, const char *text, uint16_t fg,
                     uint16_t bg, const char *text2, uint16_t fg2)
{
    if (!display_ok() || idx >= MAX_ROWS || y + h > display_height()) {
        return;
    }
    row_cache_t *r = &s_rows[idx];
    if (!text2) {
        text2 = "";
    }
    if (r->valid && r->y == y && r->h == h && r->fg == fg && r->bg == bg && r->fg2 == fg2 &&
        strcmp(r->text, text) == 0 && strcmp(r->text2, text2) == 0) {
        return;
    }
    r->valid = true;
    r->y = y;
    r->h = h;
    r->fg = fg;
    r->bg = bg;
    r->fg2 = fg2;
    strlcpy(r->text, text, sizeof(r->text));
    strlcpy(r->text2, text2, sizeof(r->text2));

    display_band_begin(h, bg);
    display_band_text(4, (h - f->height) / 2, text, f, fg);
    if (text2[0]) {
        int w = (int)strlen(text2) * font_small.width;
        display_band_text(display_width() - w - 4, (h - font_small.height) / 2, text2, &font_small, fg2);
    }
    display_band_flush(y);
}

static void fmt_mv(char *buf, size_t n, int mv)
{
    if (mv < 0) {
        snprintf(buf, n, "-.--V");
    } else {
        snprintf(buf, n, "%d.%02dV", mv / 1000, (mv % 1000) / 10);
    }
}

static void render(void)
{
    char a[ROW_TEXT_LEN], b[ROW_TEXT_LEN], v1[12], v2[12];
    target_power_status_t pw;
    uart_bridge_status_t us;
    target_power_get_status(&pw);
    uart_bridge_get_status(&us);
    const int W = display_width();
    const int H = display_height();
    int y = 0, row = 0;

    /* Header */
    bool usb = usb_device_is_mounted();
    draw_row(row++, y, 32, &font_large, "OmniProbe", COLOR_WHITE, COLOR_HEADER,
             usb ? "USB" : "no USB", usb ? COLOR_GREEN : COLOR_ORANGE);
    y += 32;

    /* Power */
    const char *sel = pw.selected == TARGET_POWER_5V ? "5V" : "3V3";
    uint16_t pfg, pbg;
    if (pw.fault) {
        snprintf(a, sizeof(a), "FAULT %s", sel);
        pfg = COLOR_WHITE;
        pbg = COLOR_RED;
        snprintf(b, sizeof(b), "short?");
    } else if (pw.mode == TARGET_POWER_OFF) {
        snprintf(a, sizeof(a), "OFF   %s", sel);
        pfg = COLOR_GRAY;
        pbg = COLOR_BLACK;
        b[0] = 0;
    } else {
        fmt_mv(v1, sizeof(v1), pw.vout_mv);
        snprintf(a, sizeof(a), "%s %s", pw.mode == TARGET_POWER_5V ? "5V " : "3V3", v1);
        pfg = COLOR_BLACK;
        pbg = pw.mode == TARGET_POWER_5V ? COLOR_ORANGE : COLOR_GREEN;
        if (pw.current_ma >= 0) {
            snprintf(b, sizeof(b), "%dmA", pw.current_ma);
        } else {
            b[0] = 0;
        }
    }
    draw_row(row++, y, 32, &font_large, a, pfg, pbg, b, pfg);
    y += 32;

    /* Toast or VTref */
    fmt_mv(v1, sizeof(v1), pw.vtref_mv);
    if (s_toast_until > esp_timer_get_time()) {
        draw_row(row++, y, 20, &font_small, s_toast, s_toast_color, COLOR_BLACK, NULL, 0);
    } else {
        snprintf(a, sizeof(a), "VTref %s", v1);
        draw_row(row++, y, 20, &font_small, a, pw.vtref_mv > 1000 ? COLOR_WHITE : COLOR_GRAY,
                 COLOR_BLACK, NULL, 0);
    }
    y += 20;

    /* DAP */
    static uint32_t last_cmds;
    uint32_t cmds = dap_usb_get_command_count();
    bool active = cmds != last_cmds;
    last_cmds = cmds;
    dap_port_mode_t m = dap_port_get_mode();
    const char *ms = m == DAP_PORT_MODE_SWD ? "SWD" : m == DAP_PORT_MODE_JTAG ? "JTAG" : "idle";
    snprintf(a, sizeof(a), "DAP  %s%s", ms, dap_port_get_running() ? " run" : "");
    draw_row(row++, y, 20, &font_small, a,
             m == DAP_PORT_MODE_OFF ? COLOR_GRAY : COLOR_CYAN, COLOR_BLACK,
             active ? "***" : (dap_port_get_connected() ? "conn" : ""), COLOR_YELLOW);
    y += 20;

    /* UART */
    static const char par[] = "NOEMS";
    snprintf(a, sizeof(a), "UART %lu %u%c%s", (unsigned long)us.baud, us.data_bits,
             par[us.parity < 5 ? us.parity : 0], us.stop_bits == 2 ? "2" : "1");
    draw_row(row++, y, 20, &font_small, a, us.port_open ? COLOR_WHITE : COLOR_GRAY, COLOR_BLACK,
             us.target_in_reset ? "RESET" : (us.rx_bytes || us.tx_bytes ? "data" : ""),
             us.target_in_reset ? COLOR_RED : COLOR_GRAY);
    y += 20;

#if CONFIG_OP_LA_ENABLE
    {
        static const char *la_names[] = { "idle", "armed", "capture", "sending" };
        la_state_t ls = la_get_state();
        uint32_t r = la_get_rate();
        snprintf(a, sizeof(a), "LA   %s", la_names[ls]);
        if (r >= 1000000) {
            snprintf(b, sizeof(b), "%luMHz", (unsigned long)(r / 1000000));
        } else if (r) {
            snprintf(b, sizeof(b), "%lukHz", (unsigned long)(r / 1000));
        } else {
            b[0] = 0;
        }
        draw_row(row++, y, 20, &font_small, a, ls == LA_STATE_IDLE ? COLOR_GRAY : COLOR_YELLOW,
                 COLOR_BLACK, b, COLOR_GRAY);
        y += 20;
    }
#endif

    /* gap between status rows and soft key bar */
    const int bar_y = H - 20;
    if (y < bar_y) {
        draw_row(row++, y, bar_y - y > 32 ? 32 : bar_y - y, &font_small, "", COLOR_BLACK, COLOR_BLACK, NULL, 0);
    }

    /* soft key bar: left label above BOOT key, right label above USER key */
    const char *left = pw.mode == TARGET_POWER_OFF ? (pw.selected == TARGET_POWER_5V ? "[ 5V on ]" : "[3V3 on ]")
                                                  : "[pwr off]";
    const char *right = pw.mode == TARGET_POWER_OFF ? "[reset|3/5]" : "[ reset ]";
    draw_row(row++, bar_y, 20, &font_small, left, COLOR_WHITE, COLOR_DGRAY, right, COLOR_WHITE);
    (void)W;
    (void)v2;
}

/* ---- buttons / LED --------------------------------------------------------- */

typedef struct {
    int pin;
    bool down;
    bool long_fired;
    int64_t t_down;
} button_t;

static button_t s_btn_a = { .pin = PIN_BTN_A };
static button_t s_btn_b = { .pin = PIN_BTN_B };

/* returns 1 = short press, 2 = long press, 0 = nothing */
static int button_poll(button_t *b)
{
    if (b->pin < 0) {
        return 0;
    }
    bool pressed = gpio_get_level(b->pin) == 0;
    int64_t now = esp_timer_get_time();
    int ev = 0;
    if (pressed && !b->down) {
        b->down = true;
        b->long_fired = false;
        b->t_down = now;
    } else if (pressed && b->down && !b->long_fired && now - b->t_down > LONG_PRESS_MS * 1000) {
        b->long_fired = true;
        ev = 2;
    } else if (!pressed && b->down) {
        b->down = false;
        if (!b->long_fired && now - b->t_down > 30000) {
            ev = 1;
        }
    }
    return ev;
}

static void handle_buttons(void)
{
    int a = button_poll(&s_btn_a);
    int b = button_poll(&s_btn_b);

    if (a == 1) {
        esp_err_t err = target_power_toggle();
        if (err == ESP_ERR_INVALID_STATE) {
            ui_toast("Target has own supply!", true);
        } else if (err == ESP_FAIL) {
            ui_toast("Power fault - short?", true);
        }
    }
    if (b == 1) {
        ui_toast("Target reset", false);
        dap_port_target_reset(true);
        uart_bridge_reset_target(false);
        dap_port_target_reset(false);
    }
    if (b == 2) {
        target_power_status_t st;
        target_power_get_status(&st);
        if (st.mode != TARGET_POWER_OFF) {
            ui_toast("Switch power off first", true);
        } else {
            target_power_mode_t n = st.selected == TARGET_POWER_5V ? TARGET_POWER_3V3 : TARGET_POWER_5V;
            target_power_select(n);
            ui_toast(n == TARGET_POWER_5V ? "Selected 5V" : "Selected 3V3", false);
        }
    }
}

static void led_update(void)
{
#if PIN_LED_STATUS >= 0
    static uint32_t last;
    static int blink;
    uint32_t cmds = dap_usb_get_command_count();
    bool on = usb_device_is_mounted();
    if (cmds != last) {
        last = cmds;
        blink = 2;
    }
    if (blink > 0) {
        on = (blink & 1);
        blink--;
    }
    gpio_set_level(PIN_LED_STATUS, on ? LED_ACTIVE_LEVEL : !LED_ACTIVE_LEVEL);
#endif
}

static void ui_task(void *arg)
{
    (void)arg;
    int tick = 0;
    for (;;) {
        handle_buttons();
        if ((tick % 5) == 0) {          /* 50 ms * 5 = 250 ms */
            render();
            led_update();
        }
        tick++;
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

esp_err_t ui_init(void)
{
    uint64_t mask = 0;
    if (PIN_BTN_A >= 0) mask |= 1ULL << PIN_BTN_A;
    if (PIN_BTN_B >= 0) mask |= 1ULL << PIN_BTN_B;
    gpio_config_t in = { .pin_bit_mask = mask, .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE };
    gpio_config(&in);
#if PIN_LED_STATUS >= 0
    gpio_config_t led = { .pin_bit_mask = 1ULL << PIN_LED_STATUS, .mode = GPIO_MODE_OUTPUT };
    gpio_config(&led);
#endif

#if CONFIG_OP_DISPLAY_ENABLE
    if (display_init() != ESP_OK) {
        ESP_LOGE(TAG, "display init failed, continuing without display");
    }
#endif
    xTaskCreatePinnedToCore(ui_task, "ui", 4096, NULL, 3, NULL, 0);
    return ESP_OK;
}
