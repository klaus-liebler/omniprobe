/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdint.h>
#include "esp_err.h"

/* Starts the CMSIS-DAP command task (core 1). Call before usb_device_init(). */
esp_err_t dap_usb_init(void);

/* Number of DAP commands processed since boot (activity indicator) */
uint32_t dap_usb_get_command_count(void);
