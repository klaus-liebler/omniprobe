/*
 * OmniProbe CMSIS-DAP port glue (ESP32-S3)
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    DAP_PORT_MODE_OFF = 0,
    DAP_PORT_MODE_SWD,
    DAP_PORT_MODE_JTAG,
} dap_port_mode_t;

/* Creates the dedicated GPIO bundles. Must be called on the CPU core that
 * executes DAP commands (called via DAP_Setup()). */
void dap_port_init(void);

void dap_port_set_mode(dap_port_mode_t mode);
dap_port_mode_t dap_port_get_mode(void);

void dap_port_led_connected(uint32_t on);
void dap_port_led_running(uint32_t on);
uint32_t dap_port_get_connected(void);
uint32_t dap_port_get_running(void);

/* Assert / release ARM nRESET (open drain) outside of a debug session */
void dap_port_target_reset(int assert_reset);

uint8_t dap_port_get_serial(char *str);
uint8_t dap_port_get_fw_version(char *str);

#ifdef __cplusplus
}
#endif
