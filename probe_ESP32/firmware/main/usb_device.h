/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdbool.h>
#include "esp_err.h"

esp_err_t usb_device_init(void);
bool usb_device_is_mounted(void);
