/*
 * OmniProbe - ESP32-S3 debug probe
 *   CMSIS-DAP v2 (SWD/JTAG for ARM, JTAG for ESP32 via OpenOCD)
 *   USB-CDC UART bridge with esp-prog compatible auto-reset
 *   switchable target power 3.3 V / 5 V with fault shutdown
 *   8-channel logic analyzer (SUMP/OLS, sigrok/PulseView)
 *   IPS status display
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "esp_log.h"
#include "nvs_flash.h"
#include "board_config.h"
#include "target_power.h"
#include "uart_bridge.h"
#include "dap_usb.h"
#include "usb_device.h"
#include "ui.h"
#include "la_sump.h"

static const char *TAG = "main";

static void nvs_init(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
}

void app_main(void)
{
    ESP_LOGI(TAG, "%s HW rev %s starting", BOARD_NAME, BOARD_HW_REVISION);
    nvs_init();

    /* Power first: guarantees both target supplies are off early */
    ESP_ERROR_CHECK(target_power_init());
    ESP_ERROR_CHECK(uart_bridge_init());
    ESP_ERROR_CHECK(dap_usb_init());
    ESP_ERROR_CHECK(usb_device_init());
    ESP_ERROR_CHECK(uart_bridge_usb_init());
#if CONFIG_OP_LA_ENABLE
    if (la_init() != ESP_OK) {
        ESP_LOGE(TAG, "logic analyzer not available");
    }
#endif
    ESP_ERROR_CHECK(ui_init());

    ESP_LOGI(TAG, "ready");
}
