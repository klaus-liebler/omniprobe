/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"

typedef struct {
    uint32_t baud;
    uint8_t data_bits, parity, stop_bits;   /* CDC encoding */
    uint32_t rx_bytes;                      /* target -> host */
    uint32_t tx_bytes;                      /* host -> target */
    bool dtr, rts, port_open;
    bool target_in_reset;
    uint32_t reset_count;
} uart_bridge_status_t;

esp_err_t uart_bridge_init(void);       /* UART + EN/BOOT pins       */
esp_err_t uart_bridge_usb_init(void);   /* CDC-ACM, after USB driver */
void uart_bridge_reset_target(bool into_bootloader);
void uart_bridge_get_status(uart_bridge_status_t *st);
