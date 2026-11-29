/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdbool.h>
#include "esp_err.h"

esp_err_t ui_init(void);
void ui_toast(const char *msg, bool error);
