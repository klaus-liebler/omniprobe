/*
 * OmniProbe CMSIS-DAP port glue (ESP32-S3)
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <string.h>
#include "esp_log.h"
#include "esp_check.h"
#include "esp_mac.h"
#include "esp_app_desc.h"
#include "driver/gpio.h"
#include "driver/dedic_gpio.h"
#include "soc/gpio_struct.h"
#include "board_config.h"
#include "DAP_config.h"
#include "dap_port.h"

static const char *TAG = "dap_port";

static dedic_gpio_bundle_handle_t s_out_bundle;
static dedic_gpio_bundle_handle_t s_in_bundle;
static volatile dap_port_mode_t s_mode = DAP_PORT_MODE_OFF;
static volatile uint32_t s_connected;
static volatile uint32_t s_running;

static void od_pin_init(int pin)
{
    if (pin < 0) {
        return;
    }
    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << pin,
        .mode = GPIO_MODE_INPUT_OUTPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&cfg);
    gpio_set_level(pin, 0);     /* when output gets enabled it pulls low */
    dap_gpio_oe(pin, 0);        /* released */
}

void dap_port_init(void)
{
    static bool done;
    if (done) {
        PORT_OFF();
        return;
    }

    /* Out bundle: SWCLK/TCK, SWDIO/TMS, TDI (order == channel bits) */
    const int out_pins[] = { PIN_DAP_SWCLK_TCK, PIN_DAP_SWDIO_TMS, PIN_DAP_TDI };
    dedic_gpio_bundle_config_t out_cfg = {
        .gpio_array = out_pins,
        .array_size = sizeof(out_pins) / sizeof(out_pins[0]),
        .flags = { .out_en = 1 },
    };
    ESP_ERROR_CHECK(dedic_gpio_new_bundle(&out_cfg, &s_out_bundle));

    /* In bundle: SWDIO/TMS, TDO */
    const int in_pins[] = { PIN_DAP_SWDIO_TMS, PIN_DAP_TDO_SWO };
    dedic_gpio_bundle_config_t in_cfg = {
        .gpio_array = in_pins,
        .array_size = sizeof(in_pins) / sizeof(in_pins[0]),
        .flags = { .in_en = 1 },
    };
    ESP_ERROR_CHECK(dedic_gpio_new_bundle(&in_cfg, &s_in_bundle));

    /* DAP_config.h uses fixed channel bits, so both bundles must start at
     * channel 0 (we are the only user of dedicated GPIO on this core). */
    uint32_t out_mask = 0, in_mask = 0;
    dedic_gpio_get_out_mask(s_out_bundle, &out_mask);
    dedic_gpio_get_in_mask(s_in_bundle, &in_mask);
    if (out_mask != 0x7 || in_mask != 0x3) {
        ESP_LOGE(TAG, "unexpected dedicated GPIO channel offsets out=0x%lx in=0x%lx",
                 (unsigned long)out_mask, (unsigned long)in_mask);
        abort();
    }

    /* Output enable must come from the GPIO_ENABLE register, so that SWDIO
     * can be turned around and unused pins tri-stated with one register write. */
    for (size_t i = 0; i < sizeof(out_pins) / sizeof(out_pins[0]); i++) {
        GPIO.func_out_sel_cfg[out_pins[i]].oen_sel = 1;
        gpio_input_enable(out_pins[i]);
        gpio_pullup_en(out_pins[i]);
    }
    gpio_pullup_en(PIN_DAP_TDO_SWO);

    od_pin_init(PIN_DAP_NRESET);
    od_pin_init(PIN_DAP_NTRST);

#if PIN_DAP_BUF_OE >= 0
    gpio_reset_pin(PIN_DAP_BUF_OE);
    gpio_set_direction(PIN_DAP_BUF_OE, GPIO_MODE_OUTPUT);
    gpio_set_level(PIN_DAP_BUF_OE, DAP_BUF_OE_ACTIVE_LEVEL);
#endif

    done = true;
    PORT_OFF();
    ESP_LOGI(TAG, "debug port ready on core %d (SWCLK=%d SWDIO=%d TDI=%d TDO=%d nRESET=%d)",
             esp_cpu_get_core_id(), PIN_DAP_SWCLK_TCK, PIN_DAP_SWDIO_TMS, PIN_DAP_TDI,
             PIN_DAP_TDO_SWO, PIN_DAP_NRESET);
}

void dap_port_set_mode(dap_port_mode_t mode)
{
    s_mode = mode;
}

dap_port_mode_t dap_port_get_mode(void)
{
    return s_mode;
}

void dap_port_led_connected(uint32_t on)
{
    s_connected = on;
}

void dap_port_led_running(uint32_t on)
{
    s_running = on;
}

uint32_t dap_port_get_connected(void)
{
    return s_connected;
}

uint32_t dap_port_get_running(void)
{
    return s_running;
}

void dap_port_target_reset(int assert_reset)
{
    dap_gpio_od(PIN_DAP_NRESET, assert_reset ? 0 : 1);
}

uint8_t dap_port_get_serial(char *str)
{
    uint8_t mac[6] = {0};
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    int n = snprintf(str, 60, "%02X%02X%02X%02X%02X%02X",
                     mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    return (uint8_t)(n + 1);
}

uint8_t dap_port_get_fw_version(char *str)
{
    const esp_app_desc_t *d = esp_app_get_description();
    strncpy(str, d->version, 59);
    str[59] = '\0';
    return (uint8_t)(strlen(str) + 1);
}
