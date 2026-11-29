/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdbool.h>
#include "esp_err.h"

typedef enum {
    TARGET_POWER_OFF = 0,
    TARGET_POWER_3V3 = 1,
    TARGET_POWER_5V  = 2,
} target_power_mode_t;

typedef struct {
    target_power_mode_t mode;       /* currently applied             */
    target_power_mode_t selected;   /* voltage used by "power on"    */
    bool fault;                     /* latched overcurrent / short   */
    bool monitor_ok;                /* INA226 present                */
    int vout_mv;                    /* VOUT from INA226, -1 unknown  */
    int current_ma;                 /* target current, -1 unknown    */
    int vtref_mv;                   /* target VTref, -1 unknown      */
} target_power_status_t;

esp_err_t target_power_init(void);

/* Switch to mode. ESP_ERR_INVALID_STATE: target has own supply,
 * ESP_FAIL: fault right after switching on. */
esp_err_t target_power_set(target_power_mode_t mode);
esp_err_t target_power_toggle(void);                 /* OFF <-> selected */
void target_power_select(target_power_mode_t mode);  /* preselect 3V3/5V */
target_power_mode_t target_power_get_selected(void);
void target_power_get_status(target_power_status_t *st);
