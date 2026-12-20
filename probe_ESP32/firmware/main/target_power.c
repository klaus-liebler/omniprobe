/*
 * Target power: 3.3 V / 5 V switch (2x TPS2051C), INA226 monitor, VTref ADC
 *
 * Rules
 *  - never both enables active; switching is break-before-make
 *  - PWR_ALERT (wired-OR /FLT of both switches) switches the target off
 *    immediately (ISR) and latches a fault until the next power request
 *  - switching on is refused if the target already has its own supply
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "esp_log.h"
#include "esp_check.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "hal/gpio_ll.h"
#include "nvs.h"
#include "board_config.h"
#include "target_power.h"

static const char *TAG = "power";

#define INA226_REG_CONFIG   0x00
#define INA226_REG_SHUNT    0x01
#define INA226_REG_BUS      0x02
#define INA226_REG_MANUF    0xFE
#define INA226_CONFIG_VALUE 0x4527  /* avg 16, 1.1 ms, shunt+bus continuous */

static SemaphoreHandle_t s_lock;
static volatile target_power_mode_t s_mode = TARGET_POWER_OFF;
static volatile bool s_fault;
static volatile bool s_fault_isr;
static target_power_mode_t s_selected = TARGET_POWER_3V3;

static i2c_master_bus_handle_t s_i2c_bus;
static i2c_master_dev_handle_t s_ina;
static bool s_ina_ok;

static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_adc_cali;
static adc_channel_t s_vtref_ch;

static volatile int s_vout_mv = -1;
static volatile int s_current_ma = -1;
static volatile int s_vtref_mv = -1;

/* ------------------------------------------------------------------------- */

static inline void IRAM_ATTR en_write(int pin, bool on)
{
    gpio_ll_set_level(&GPIO, pin, on ? PWR_EN_ACTIVE_LEVEL : !PWR_EN_ACTIVE_LEVEL);
}

static void IRAM_ATTR alert_isr(void *arg)
{
    (void)arg;
    if (s_mode != TARGET_POWER_OFF) {
        en_write(PIN_PWR_EN_3V3, false);
        en_write(PIN_PWR_EN_5V, false);
        s_fault_isr = true;
    }
}

static void apply_off(void)
{
    en_write(PIN_PWR_EN_3V3, false);
    en_write(PIN_PWR_EN_5V, false);
    s_mode = TARGET_POWER_OFF;
}

/* ------------------------------------------------------------------------- */

static esp_err_t ina_read(uint8_t reg, uint16_t *val)
{
    uint8_t buf[2];
    esp_err_t err = i2c_master_transmit_receive(s_ina, &reg, 1, buf, 2, 20);
    if (err == ESP_OK) {
        *val = (uint16_t)((buf[0] << 8) | buf[1]);
    }
    return err;
}

static esp_err_t ina_write(uint8_t reg, uint16_t val)
{
    uint8_t buf[3] = { reg, (uint8_t)(val >> 8), (uint8_t)val };
    return i2c_master_transmit(s_ina, buf, sizeof(buf), 20);
}

static void ina_init(void)
{
    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    if (i2c_new_master_bus(&bus_cfg, &s_i2c_bus) != ESP_OK) {
        ESP_LOGE(TAG, "I2C bus init failed");
        return;
    }
    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = INA226_I2C_ADDR,
        .scl_speed_hz = 400000,
    };
    if (i2c_master_bus_add_device(s_i2c_bus, &dev_cfg, &s_ina) != ESP_OK) {
        return;
    }
    uint16_t id = 0;
    if (ina_read(INA226_REG_MANUF, &id) != ESP_OK || id != 0x5449) {
        ESP_LOGW(TAG, "INA226 not found (id 0x%04x)", id);
        return;
    }
    s_ina_ok = (ina_write(INA226_REG_CONFIG, INA226_CONFIG_VALUE) == ESP_OK);
    ESP_LOGI(TAG, "INA226 %s", s_ina_ok ? "ready" : "config failed");
}

static void ina_update(void)
{
    if (!s_ina_ok) {
        return;
    }
    uint16_t shunt, bus;
    if (ina_read(INA226_REG_SHUNT, &shunt) == ESP_OK &&
        ina_read(INA226_REG_BUS, &bus) == ESP_OK) {
        /* shunt LSB 2.5 uV -> I[mA] = raw * 2.5 / R[mOhm] */
        int32_t sh = (int16_t)shunt;
        int32_t ma = (sh * 25) / (10 * INA226_SHUNT_MOHM);
        s_current_ma = ma < 0 ? 0 : (int)ma;
        s_vout_mv = (int)((bus * 125UL) / 100UL);  /* 1.25 mV LSB */
    }
}

/* ------------------------------------------------------------------------- */

static void adc_init(void)
{
    adc_unit_t unit;
    if (adc_oneshot_io_to_channel(PIN_VTREF_ADC, &unit, &s_vtref_ch) != ESP_OK) {
        ESP_LOGE(TAG, "VTref pin %d is not an ADC pin", PIN_VTREF_ADC);
        return;
    }
    adc_oneshot_unit_init_cfg_t ucfg = { .unit_id = unit };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&ucfg, &s_adc));
    adc_oneshot_chan_cfg_t ccfg = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc, s_vtref_ch, &ccfg));
    adc_cali_curve_fitting_config_t cal = {
        .unit_id = unit, .chan = s_vtref_ch, .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cal, &s_adc_cali) != ESP_OK) {
        s_adc_cali = NULL;
    }
}

static void adc_update(void)
{
    if (!s_adc) {
        return;
    }
    int sum = 0, n = 0;
    for (int i = 0; i < 8; i++) {
        int raw, mv;
        if (adc_oneshot_read(s_adc, s_vtref_ch, &raw) != ESP_OK) {
            continue;
        }
        if (s_adc_cali && adc_cali_raw_to_voltage(s_adc_cali, raw, &mv) == ESP_OK) {
            sum += mv;
        } else {
            sum += raw * 3100 / 4095;
        }
        n++;
    }
    if (n) {
        s_vtref_mv = (sum / n) * VTREF_DIVIDER_NUM / VTREF_DIVIDER_DEN;
    }
}

/* ------------------------------------------------------------------------- */

static void save_selected(void)
{
    nvs_handle_t h;
    if (nvs_open("omniprobe", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_u8(h, "pwr_sel", (uint8_t)s_selected);
        nvs_set_u8(h, "pwr_on", s_mode != TARGET_POWER_OFF);
        nvs_commit(h);
        nvs_close(h);
    }
}

esp_err_t target_power_set(target_power_mode_t mode)
{
    if (mode > TARGET_POWER_5V) {
        return ESP_ERR_INVALID_ARG;
    }
    esp_err_t ret = ESP_OK;
    xSemaphoreTake(s_lock, portMAX_DELAY);

    if (mode == TARGET_POWER_OFF) {
        apply_off();
        s_fault = false;
        s_fault_isr = false;
        goto out;
    }

    s_selected = mode;
    if (mode == s_mode) {
        goto out;
    }

    /* Coming from OFF: is the target already powered by someone else? */
    if (s_mode == TARGET_POWER_OFF && CONFIG_OP_PWR_EXT_VOLTAGE_LOCKOUT_MV > 0) {
        adc_update();
        ina_update();
        if (s_vtref_mv > CONFIG_OP_PWR_EXT_VOLTAGE_LOCKOUT_MV ||
            s_vout_mv > CONFIG_OP_PWR_EXT_VOLTAGE_LOCKOUT_MV) {
            ESP_LOGW(TAG, "target already powered (VTref %d mV, VOUT %d mV), refusing",
                     s_vtref_mv, s_vout_mv);
            ret = ESP_ERR_INVALID_STATE;
            goto out;
        }
    }

    /* break before make */
    if (s_mode != TARGET_POWER_OFF) {
        apply_off();
        vTaskDelay(pdMS_TO_TICKS(PWR_SWITCH_DEAD_MS));
    }

    s_fault = false;
    s_fault_isr = false;
    s_mode = mode;
    en_write(mode == TARGET_POWER_3V3 ? PIN_PWR_EN_3V3 : PIN_PWR_EN_5V, true);
    ESP_LOGI(TAG, "target power %s", mode == TARGET_POWER_3V3 ? "3V3" : "5V");

    vTaskDelay(pdMS_TO_TICKS(CONFIG_OP_PWR_SOFTSTART_CHECK_MS));
    if (s_fault_isr || gpio_get_level(PIN_PWR_ALERT) == 0) {
        apply_off();
        s_fault = true;
        ESP_LOGE(TAG, "power fault right after switching on (short circuit?)");
        ret = ESP_FAIL;
    }

out:
    save_selected();
    xSemaphoreGive(s_lock);
    return ret;
}

target_power_mode_t target_power_get_selected(void)
{
    return s_selected;
}

void target_power_select(target_power_mode_t mode)
{
    if (mode == TARGET_POWER_3V3 || mode == TARGET_POWER_5V) {
        s_selected = mode;
        save_selected();
    }
}

esp_err_t target_power_toggle(void)
{
    return target_power_set(s_mode == TARGET_POWER_OFF ? s_selected : TARGET_POWER_OFF);
}

void target_power_get_status(target_power_status_t *st)
{
    st->mode = s_mode;
    st->selected = s_selected;
    st->fault = s_fault;
    st->vout_mv = s_vout_mv;
    st->current_ma = s_current_ma;
    st->vtref_mv = s_vtref_mv;
    st->monitor_ok = s_ina_ok;
}

static void power_task(void *arg)
{
    (void)arg;
    for (;;) {
        if (s_fault_isr && s_mode != TARGET_POWER_OFF) {
            xSemaphoreTake(s_lock, portMAX_DELAY);
            apply_off();
            s_fault = true;
            s_fault_isr = false;
            xSemaphoreGive(s_lock);
            ESP_LOGE(TAG, "power alert: target switched off (overcurrent / short)");
        }
        ina_update();
        adc_update();
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}

esp_err_t target_power_init(void)
{
    s_lock = xSemaphoreCreateMutex();

    /* Enables first, both off */
    gpio_config_t out = {
        .pin_bit_mask = (1ULL << PIN_PWR_EN_3V3) | (1ULL << PIN_PWR_EN_5V),
        .mode = GPIO_MODE_OUTPUT,
    };
    en_write(PIN_PWR_EN_3V3, false);
    en_write(PIN_PWR_EN_5V, false);
    ESP_ERROR_CHECK(gpio_config(&out));
    apply_off();

    gpio_config_t alert = {
        .pin_bit_mask = 1ULL << PIN_PWR_ALERT,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .intr_type = GPIO_INTR_NEGEDGE,
    };
    ESP_ERROR_CHECK(gpio_config(&alert));
    esp_err_t err = gpio_install_isr_service(0);
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) {
        return err;
    }
    ESP_ERROR_CHECK(gpio_isr_handler_add(PIN_PWR_ALERT, alert_isr, NULL));

    ina_init();
    adc_init();

    uint8_t sel = TARGET_POWER_3V3, on = 0;
    nvs_handle_t h;
    if (nvs_open("omniprobe", NVS_READONLY, &h) == ESP_OK) {
        nvs_get_u8(h, "pwr_sel", &sel);
        nvs_get_u8(h, "pwr_on", &on);
        nvs_close(h);
    }
    s_selected = (sel == TARGET_POWER_5V) ? TARGET_POWER_5V : TARGET_POWER_3V3;

    xTaskCreatePinnedToCore(power_task, "power", 3072, NULL, 6, NULL, 0);

#if CONFIG_OP_PWR_RESTORE_ON_BOOT
    if (on) {
        target_power_set(s_selected);
    }
#else
    (void)on;
#endif
    return ESP_OK;
}
