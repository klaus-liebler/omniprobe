/*
 * CDC-ACM <-> target UART bridge with ESP auto-reset (EN / BOOT via DTR / RTS)
 *
 * Auto-reset logic is the one of esp-prog / the classic two-transistor
 * circuit used on ESP32 dev boards:
 *
 *      DTR RTS | EN   BOOT(IO0)
 *       0   0  | 1    1
 *       1   1  | 1    1
 *       0   1  | 0    1        <- reset
 *       1   0  | 1    0        <- boot mode select
 *
 * In hardware the EN line has an RC delay. esptool relies on it: it passes
 * through DTR=1/RTS=1 (EN released) right before DTR=1/RTS=0 (BOOT low).
 * We emulate the RC delay by releasing EN only after OP_EN_RELEASE_DELAY_MS.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "driver/uart.h"
#include "driver/gpio.h"
#include "tinyusb.h"
#include "tinyusb_cdc_acm.h"
#include "board_config.h"
#include "uart_bridge.h"

static const char *TAG = "uart";

#define BRIDGE_UART         ((uart_port_t)TARGET_UART_NUM)
#define USB_RX_CHUNK        CONFIG_TINYUSB_CDC_RX_BUFSIZE

static volatile uint32_t s_baud = CONFIG_OP_UART_DEFAULT_BAUD;
static volatile uint8_t s_data_bits = 8, s_parity = 0, s_stop_bits = 0;
static volatile uint32_t s_rx_bytes, s_tx_bytes;
static volatile bool s_dtr, s_rts;
static volatile bool s_port_open;
static esp_timer_handle_t s_en_timer;
static volatile bool s_en_asserted;
static volatile uint32_t s_reset_count;

/* ---- EN / BOOT output ---------------------------------------------------- */

static void line_drive(int pin, bool assert_low)
{
    if (pin < 0) {
        return;
    }
#if TGT_RESET_DRIVE_OPEN_DRAIN
    /* open drain: level 0 always, output enabled only while asserted */
    gpio_set_level(pin, assert_low ? 0 : 1);
#else
    gpio_set_level(pin, assert_low ? 1 : 0);   /* drives a transistor */
#endif
}

static void en_set(bool assert_reset)
{
    if (assert_reset && !s_en_asserted) {
        s_reset_count++;
    }
    s_en_asserted = assert_reset;
    line_drive(PIN_TGT_EN, assert_reset);
}

static void boot_set(bool assert_boot)
{
    line_drive(PIN_TGT_BOOT, assert_boot);
}

static void en_timer_cb(void *arg)
{
    (void)arg;
    /* release EN only if the current state still wants it released */
    bool want_reset = (!s_dtr && s_rts);
    if (!want_reset) {
        en_set(false);
    }
}

static void apply_line_state(bool dtr, bool rts)
{
#if CONFIG_OP_AUTORESET_ENABLE
    bool en_low = (!dtr && rts);
    bool boot_low = (dtr && !rts);

    boot_set(boot_low);
    if (en_low) {
        esp_timer_stop(s_en_timer);
        en_set(true);
    } else if (s_en_asserted) {
#if CONFIG_OP_EN_RELEASE_DELAY_MS > 0
        esp_timer_stop(s_en_timer);
        esp_timer_start_once(s_en_timer, CONFIG_OP_EN_RELEASE_DELAY_MS * 1000);
#else
        en_set(false);
#endif
    }
#else
    (void)dtr;
    (void)rts;
#endif
}

void uart_bridge_reset_target(bool into_bootloader)
{
    esp_timer_stop(s_en_timer);
    boot_set(into_bootloader);
    en_set(true);
    vTaskDelay(pdMS_TO_TICKS(100));
    en_set(false);
    vTaskDelay(pdMS_TO_TICKS(50));
    boot_set(false);
}

/* ---- CDC callbacks (TinyUSB task) ---------------------------------------- */

static void cdc_rx_cb(int itf, cdcacm_event_t *event)
{
    (void)event;
    static uint8_t buf[USB_RX_CHUNK];
    size_t n = 0;
    if (tinyusb_cdcacm_read(itf, buf, sizeof(buf), &n) == ESP_OK && n > 0) {
        uart_write_bytes(BRIDGE_UART, buf, n);
        s_tx_bytes += n;
    }
}

static void cdc_line_state_cb(int itf, cdcacm_event_t *event)
{
    (void)itf;
    s_dtr = event->line_state_changed_data.dtr;
    s_rts = event->line_state_changed_data.rts;
    s_port_open = s_dtr || s_rts;
    apply_line_state(s_dtr, s_rts);
}

static void cdc_line_coding_cb(int itf, cdcacm_event_t *event)
{
    (void)itf;
    const cdc_line_coding_t *lc = event->line_coding_changed_data.p_line_coding;
    uint32_t baud = lc->bit_rate;
    if (baud < 300 || baud > 5000000) {
        return;
    }
    uart_word_length_t wl = UART_DATA_8_BITS;
    switch (lc->data_bits) {
    case 5: wl = UART_DATA_5_BITS; break;
    case 6: wl = UART_DATA_6_BITS; break;
    case 7: wl = UART_DATA_7_BITS; break;
    default: wl = UART_DATA_8_BITS; break;
    }
    uart_parity_t par = UART_PARITY_DISABLE;
    if (lc->parity == 1) {
        par = UART_PARITY_ODD;
    } else if (lc->parity == 2) {
        par = UART_PARITY_EVEN;
    }
    uart_stop_bits_t sb = UART_STOP_BITS_1;
    if (lc->stop_bits == 1) {
        sb = UART_STOP_BITS_1_5;
    } else if (lc->stop_bits == 2) {
        sb = UART_STOP_BITS_2;
    }
    uart_set_baudrate(BRIDGE_UART, baud);
    uart_set_word_length(BRIDGE_UART, wl);
    uart_set_parity(BRIDGE_UART, par);
    uart_set_stop_bits(BRIDGE_UART, sb);
    s_baud = baud;
    s_data_bits = lc->data_bits;
    s_parity = lc->parity;
    s_stop_bits = lc->stop_bits;
    ESP_LOGI(TAG, "line coding %lu %u%c%s", (unsigned long)baud, lc->data_bits,
             "NOEMS"[lc->parity < 5 ? lc->parity : 0], lc->stop_bits == 2 ? "2" : "1");
}

/* ---- UART -> USB ----------------------------------------------------------- */

static void uart_rx_task(void *arg)
{
    (void)arg;
    static uint8_t buf[512];
    for (;;) {
        int n = uart_read_bytes(BRIDGE_UART, buf, sizeof(buf), pdMS_TO_TICKS(2));
        if (n <= 0) {
            continue;
        }
        s_rx_bytes += n;
        if (!tud_cdc_n_connected(0) && !s_port_open) {
            continue;   /* nobody listening, drop (like a real UART) */
        }
        size_t off = 0;
        int guard = 0;
        while (off < (size_t)n && guard++ < 50) {
            size_t q = tinyusb_cdcacm_write_queue(TINYUSB_CDC_ACM_0, buf + off, n - off);
            off += q;
            tinyusb_cdcacm_write_flush(TINYUSB_CDC_ACM_0, pdMS_TO_TICKS(10));
        }
    }
}

/* ---- init ------------------------------------------------------------------ */

static void reset_pins_init(void)
{
    uint64_t mask = 0;
    if (PIN_TGT_EN >= 0) {
        mask |= 1ULL << PIN_TGT_EN;
    }
    if (PIN_TGT_BOOT >= 0) {
        mask |= 1ULL << PIN_TGT_BOOT;
    }
    if (!mask) {
        return;
    }
    gpio_config_t cfg = {
        .pin_bit_mask = mask,
#if TGT_RESET_DRIVE_OPEN_DRAIN
        .mode = GPIO_MODE_INPUT_OUTPUT_OD,
        .pull_up_en = GPIO_PULLUP_ENABLE,
#else
        .mode = GPIO_MODE_OUTPUT,
#endif
    };
    line_drive(PIN_TGT_EN, false);
    line_drive(PIN_TGT_BOOT, false);
    gpio_config(&cfg);
    line_drive(PIN_TGT_EN, false);
    line_drive(PIN_TGT_BOOT, false);
}

esp_err_t uart_bridge_init(void)
{
    reset_pins_init();
    const esp_timer_create_args_t targs = { .callback = en_timer_cb, .name = "en_rel" };
    ESP_ERROR_CHECK(esp_timer_create(&targs, &s_en_timer));

    uart_config_t ucfg = {
        .baud_rate = CONFIG_OP_UART_DEFAULT_BAUD,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_ERROR_CHECK(uart_driver_install(BRIDGE_UART, CONFIG_OP_UART_RX_BUF, 4096, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(BRIDGE_UART, &ucfg));
    ESP_ERROR_CHECK(uart_set_pin(BRIDGE_UART, PIN_TGT_UART_TXD, PIN_TGT_UART_RXD,
                                 PIN_TGT_UART_RTS, PIN_TGT_UART_CTS));
    /* keep RX idle-high if no target is connected */
    gpio_pullup_en(PIN_TGT_UART_RXD);

    xTaskCreatePinnedToCore(uart_rx_task, "uart_rx", 3072, NULL, 8, NULL, 0);
    return ESP_OK;
}

esp_err_t uart_bridge_usb_init(void)
{
    tinyusb_config_cdcacm_t acm = {
        .cdc_port = TINYUSB_CDC_ACM_0,
        .callback_rx = cdc_rx_cb,
        .callback_rx_wanted_char = NULL,
        .callback_line_state_changed = cdc_line_state_cb,
        .callback_line_coding_changed = cdc_line_coding_cb,
    };
    return tinyusb_cdcacm_init(&acm);
}

void uart_bridge_get_status(uart_bridge_status_t *st)
{
    st->baud = s_baud;
    st->data_bits = s_data_bits;
    st->parity = s_parity;
    st->stop_bits = s_stop_bits;
    st->rx_bytes = s_rx_bytes;
    st->tx_bytes = s_tx_bytes;
    st->dtr = s_dtr;
    st->rts = s_rts;
    st->port_open = s_port_open;
    st->target_in_reset = s_en_asserted;
    st->reset_count = s_reset_count;
}
