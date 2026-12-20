/*
 * OmniProbe logic analyzer: SUMP / Openbench Logic Sniffer protocol on the
 * second USB CDC port. Works with sigrok / PulseView, driver
 * "Openbench Logic Sniffer & SUMP compatibles" (ols), any baud rate.
 *
 * Sampling (v1, software): 8 channels are read with the ESP32-S3 dedicated
 * GPIO "ee.get_gpio_in" instruction on core 0, paced by the CPU cycle
 * counter, into an internal-RAM buffer. Up to OP_LA_MAX_RATE_HZ.
 * Interrupts on core 0 are disabled in short slices while sampling so the
 * timing is exact; between slices the USB stack can run. A capture that
 * waits for a trigger therefore may have small gaps in its pre-trigger part.
 *
 * Protocol notes (OLS):
 *  - samplerate = 100 MHz / (divider + 1)
 *  - read count / delay count are given in units of 4 samples (value + 1)
 *  - samples are returned newest first, one byte per enabled channel group
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "esp_log.h"
#include "esp_heap_caps.h"
#include "esp_cpu.h"
#include "esp_attr.h"
#include "driver/dedic_gpio.h"
#include "driver/gpio.h"
#include "hal/dedic_gpio_cpu_ll.h"
#include "tinyusb.h"
#include "tinyusb_cdc_acm.h"
#include "board_config.h"
#include "la_sump.h"

static const char *TAG = "la";

#define LA_ITF              TINYUSB_CDC_ACM_1
#define OLS_CLOCK_HZ        100000000ULL
#define CPU_HZ              ((uint64_t)CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ * 1000000ULL)
#define SLICE_US            4000        /* max. time with interrupts off */
#define NUM_STAGES          4

enum {
    CMD_RESET = 0x00, CMD_RUN = 0x01, CMD_ID = 0x02, CMD_METADATA = 0x04,
    CMD_FINISH_NOW = 0x05, CMD_XON = 0x11, CMD_XOFF = 0x13,
    CMD_DIVIDER = 0x80, CMD_CAPTURE_SIZE = 0x81, CMD_FLAGS = 0x82,
    CMD_DELAYCOUNT = 0x83, CMD_READCOUNT = 0x84,
};

typedef struct {
    uint8_t mask, value, level;
    bool start;
} stage_t;

static uint8_t *s_buf;
static uint32_t s_buf_len;
static dedic_gpio_bundle_handle_t s_bundle;

/* configuration from the host */
static uint32_t s_divider = 99;         /* 1 MHz */
static uint32_t s_read_count = 4096;
static uint32_t s_delay_count = 4096;
static uint32_t s_flags;
static stage_t s_stage[NUM_STAGES];

/* command parser */
static uint8_t s_cmd[5];
static int s_cmd_len;

static TaskHandle_t s_task;
static volatile bool s_run_req;
static volatile bool s_abort;
static volatile la_state_t s_state = LA_STATE_IDLE;
static volatile uint32_t s_rate_hz;
static portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;

static const int s_pins[LA_NUM_CHANNELS] = {
    PIN_LA_CH0, PIN_LA_CH1, PIN_LA_CH2, PIN_LA_CH3,
    PIN_LA_CH4, PIN_LA_CH5, PIN_LA_CH6, PIN_LA_CH7,
};

/* ------------------------------------------------------------------------- */

static void send(const void *data, size_t len)
{
    const uint8_t *p = data;
    int guard = 0;
    while (len && guard++ < 10000) {
        size_t n = tinyusb_cdcacm_write_queue(LA_ITF, p, len);
        p += n;
        len -= n;
        if (len || n == 0) {
            tinyusb_cdcacm_write_flush(LA_ITF, pdMS_TO_TICKS(20));
        }
    }
    tinyusb_cdcacm_write_flush(LA_ITF, 0);
}

static void put_token_str(uint8_t **p, uint8_t tok, const char *s)
{
    *(*p)++ = tok;
    size_t n = strlen(s) + 1;
    memcpy(*p, s, n);
    *p += n;
}

static void put_token_u32(uint8_t **p, uint8_t tok, uint32_t v)
{
    *(*p)++ = tok;
    *(*p)++ = (uint8_t)(v >> 24);
    *(*p)++ = (uint8_t)(v >> 16);
    *(*p)++ = (uint8_t)(v >> 8);
    *(*p)++ = (uint8_t)v;
}

static void send_metadata(void)
{
    uint8_t buf[96];
    uint8_t *p = buf;
    put_token_str(&p, 0x01, "OmniProbe LA");
    put_token_str(&p, 0x02, "SW-1.0");
    put_token_u32(&p, 0x20, LA_NUM_CHANNELS);
    put_token_u32(&p, 0x21, s_buf_len);
    put_token_u32(&p, 0x23, CONFIG_OP_LA_MAX_RATE_HZ);
    put_token_u32(&p, 0x24, 2);
    *p++ = 0x00;
    send(buf, p - buf);
}

static void handle_long(const uint8_t *c)
{
    uint32_t v = c[1] | (c[2] << 8) | (c[3] << 16) | ((uint32_t)c[4] << 24);
    switch (c[0]) {
    case CMD_DIVIDER:
        s_divider = v & 0xFFFFFF;
        break;
    case CMD_CAPTURE_SIZE:
        s_read_count = ((v & 0xFFFF) + 1) * 4;
        s_delay_count = ((v >> 16) + 1) * 4;
        break;
    case CMD_READCOUNT:
        s_read_count = (v + 1) * 4;
        break;
    case CMD_DELAYCOUNT:
        s_delay_count = (v + 1) * 4;
        break;
    case CMD_FLAGS:
        s_flags = v;
        break;
    default:
        if ((c[0] & 0xF0) == 0xC0) {
            int st = (c[0] >> 2) & 3;
            switch (c[0] & 3) {
            case 0: s_stage[st].mask = (uint8_t)v; break;
            case 1: s_stage[st].value = (uint8_t)v; break;
            case 2:
                s_stage[st].level = (v >> 16) & 3;
                s_stage[st].start = (v >> 27) & 1;
                break;
            default: break;
            }
        }
        break;
    }
}

static void handle_byte(uint8_t b)
{
    if (s_cmd_len == 0 && !(b & 0x80)) {
        switch (b) {
        case CMD_RESET:
            s_abort = true;
            memset(s_stage, 0, sizeof(s_stage));
            break;
        case CMD_ID:
            send("1ALS", 4);
            break;
        case CMD_METADATA:
            send_metadata();
            break;
        case CMD_RUN:
            s_abort = false;
            s_run_req = true;
            xTaskNotifyGive(s_task);
            break;
        case CMD_FINISH_NOW:
            s_abort = true;
            break;
        default:
            break;  /* XON/XOFF and unknown: ignore */
        }
        return;
    }
    s_cmd[s_cmd_len++] = b;
    if (s_cmd_len == 5) {
        handle_long(s_cmd);
        s_cmd_len = 0;
    }
}

static void cdc_rx_cb(int itf, cdcacm_event_t *event)
{
    (void)event;
    uint8_t buf[64];
    size_t n = 0;
    while (tinyusb_cdcacm_read(itf, buf, sizeof(buf), &n) == ESP_OK && n > 0) {
        for (size_t i = 0; i < n; i++) {
            handle_byte(buf[i]);
        }
    }
}

/* ---- sampling ------------------------------------------------------------ */

static inline __attribute__((always_inline)) bool trigger_step(uint8_t s, int *level)
{
    for (int i = 0; i < NUM_STAGES; i++) {
        const stage_t *st = &s_stage[i];
        if (st->level != *level || (!st->mask && !st->start)) {
            continue;
        }
        if ((s & st->mask) == (st->value & st->mask)) {
            if (st->start) {
                return true;
            }
            (*level)++;
        }
    }
    return false;
}

/*
 * Samples into the ring buffer. Returns the index of the first post-trigger
 * sample or -1 if aborted. period_q8: CPU cycles per sample in Q24.8.
 */
static int __attribute__((noinline)) IRAM_ATTR capture(uint32_t total, uint32_t post, uint32_t period_q8)
{
    uint32_t pre = total - post;
    uint32_t idx = 0, filled = 0;
    int level = 0;
    bool triggered = false;
    uint32_t remaining = post;
    int trig_idx = -1;

    /* immediate trigger if no stage has a mask */
    bool any_mask = false;
    for (int i = 0; i < NUM_STAGES; i++) {
        any_mask |= s_stage[i].mask != 0;
    }
    if (!any_mask) {
        triggered = true;
        trig_idx = 0;
        remaining = total;
    }

    const uint32_t slice_samples_max = (uint32_t)(((uint64_t)SLICE_US * CPU_HZ / 1000000ULL * 256ULL) / period_q8) + 1;

    while (!s_abort) {
        uint32_t slice = slice_samples_max;
        portENTER_CRITICAL(&s_mux);
        uint64_t t_q8 = (uint64_t)esp_cpu_get_cycle_count() << 8;
        while (slice--) {
            uint32_t next = (uint32_t)(t_q8 >> 8);
            while ((int32_t)(esp_cpu_get_cycle_count() - next) < 0) {
            }
            uint8_t smp = (uint8_t)dedic_gpio_cpu_ll_read_in();
            t_q8 += period_q8;
            s_buf[idx] = smp;
            idx = (idx + 1 == total) ? 0 : idx + 1;
            if (triggered) {
                if (--remaining == 0) {
                    break;
                }
            } else {
                filled++;
                if (filled >= pre && trigger_step(smp, &level)) {
                    triggered = true;
                    trig_idx = (int)idx;    /* next written sample is post #0 */
                    remaining = post;
                    if (remaining == 0) {
                        break;
                    }
                }
            }
        }
        portEXIT_CRITICAL(&s_mux);
        if (triggered && remaining == 0) {
            /* oldest sample is at idx (ring) */
            return (int)idx;
        }
        if (!triggered) {
            s_state = LA_STATE_ARMED;
        } else {
            s_state = LA_STATE_CAPTURING;
        }
        vTaskDelay(1);   /* let USB and other core-0 tasks run */
    }
    (void)trig_idx;
    (void)filled;
    return -1;
}

static void la_task(void *arg)
{
    (void)arg;

    /* the dedicated GPIO bundle belongs to this core (0) */
    dedic_gpio_bundle_config_t cfg = {
        .gpio_array = s_pins,
        .array_size = LA_NUM_CHANNELS,
        .flags = { .in_en = 1 },
    };
    uint32_t mask = 0;
    if (dedic_gpio_new_bundle(&cfg, &s_bundle) != ESP_OK ||
        dedic_gpio_get_in_mask(s_bundle, &mask) != ESP_OK || mask != 0xFF) {
        ESP_LOGE(TAG, "dedicated GPIO bundle failed (mask 0x%lx), LA disabled", (unsigned long)mask);
        vTaskDelete(NULL);
    }

    /* dedicated LA inputs (J14) idle low when nothing is connected */
    for (int i = 0; i < 4; i++) {
        gpio_pulldown_en(s_pins[i]);
    }

    for (;;) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        if (!s_run_req) {
            continue;
        }
        s_run_req = false;

        uint32_t total = s_read_count > s_buf_len ? s_buf_len : s_read_count;
        uint32_t post = s_delay_count > total ? total : s_delay_count;
        uint64_t rate = OLS_CLOCK_HZ / ((uint64_t)s_divider + 1);
        if (rate > CONFIG_OP_LA_MAX_RATE_HZ) {
            rate = CONFIG_OP_LA_MAX_RATE_HZ;
        }
        s_rate_hz = (uint32_t)rate;
        uint32_t period_q8 = (uint32_t)((CPU_HZ * 256ULL) / rate);

        ESP_LOGI(TAG, "capture %lu samples (%lu post) @ %lu Hz",
                 (unsigned long)total, (unsigned long)post, (unsigned long)rate);
        s_state = LA_STATE_ARMED;
        int oldest = capture(total, post, period_q8);
        if (oldest < 0) {
            s_state = LA_STATE_IDLE;
            ESP_LOGI(TAG, "capture aborted");
            continue;
        }

        /* send newest first; one byte per enabled channel group */
        s_state = LA_STATE_SENDING;
        int groups = 0;
        for (int g = 0; g < 4; g++) {
            if (!(s_flags & (1U << (2 + g)))) {
                groups++;
            }
        }
        if (groups == 0) {
            groups = 1;
        }
        uint8_t out[256];
        size_t o = 0;
        uint32_t i = (oldest == 0) ? total - 1 : (uint32_t)oldest - 1;
        for (uint32_t n = 0; n < total && !s_abort; n++) {
            out[o++] = s_buf[i];
            for (int g = 1; g < groups; g++) {
                out[o++] = 0;
            }
            if (o > sizeof(out) - 4) {
                send(out, o);
                o = 0;
            }
            i = (i == 0) ? total - 1 : i - 1;
        }
        if (o) {
            send(out, o);
        }
        s_state = LA_STATE_IDLE;
    }
}

/* ------------------------------------------------------------------------- */

la_state_t la_get_state(void)
{
    return s_state;
}

uint32_t la_get_rate(void)
{
    return s_rate_hz;
}

esp_err_t la_init(void)
{
    s_buf_len = CONFIG_OP_LA_BUFFER_KB * 1024;
    s_buf = heap_caps_malloc(s_buf_len, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    if (!s_buf) {
        ESP_LOGE(TAG, "no memory for %lu byte sample buffer", (unsigned long)s_buf_len);
        return ESP_ERR_NO_MEM;
    }
    if (xTaskCreatePinnedToCore(la_task, "la", 4096, NULL, 4, &s_task, 0) != pdPASS) {
        return ESP_ERR_NO_MEM;
    }
    tinyusb_config_cdcacm_t acm = {
        .cdc_port = LA_ITF,
        .callback_rx = cdc_rx_cb,
    };
    return tinyusb_cdcacm_init(&acm);
}
