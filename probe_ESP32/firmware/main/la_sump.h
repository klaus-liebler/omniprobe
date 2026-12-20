/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdint.h>
#include "esp_err.h"

#define LA_NUM_CHANNELS 8

typedef enum {
    LA_STATE_IDLE = 0,
    LA_STATE_ARMED,       /* waiting for trigger */
    LA_STATE_CAPTURING,
    LA_STATE_SENDING,
} la_state_t;

/* Allocates the sample buffer, starts the LA task and the 2nd CDC port.
 * Call after usb_device_init(). */
esp_err_t la_init(void);
la_state_t la_get_state(void);
uint32_t la_get_rate(void);
