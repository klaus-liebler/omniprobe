/*
 * OmniProbe - central board / pin configuration
 *
 * THIS IS THE ONLY PLACE WHERE GPIO NUMBERS ARE DEFINED.
 * All drivers (CMSIS-DAP, UART bridge, power, display, buttons) take their
 * pins from here. When the PCB pinout changes, only edit this file.
 *
 * Source: hardware pinout Rev. A (hardware/docs/pinout.md),
 * module ESP32-S3-WROOM-1-N8R2 (quad PSRAM, GPIO35..37 usable).
 *   - GPIO19/20 are USB D-/D+ (native USB-OTG, used by TinyUSB)
 *   - GPIO0/3/45/46 are strapping pins -> only buttons / inputs
 *   - GPIO43 is UART0 TX (OmniProbe's own log console, test pad);
 *     GPIO44 (RXD0) is used as logic analyzer input LA3
 *
 * Use -1 for signals that are not populated on a given board revision.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#define BOARD_NAME                  "OmniProbe"
#define BOARD_HW_REVISION           "A"

/* ------------------------------------------------------------------------
 * Debug port (shared by all debug connectors: STDC14, ARM JTAG-20,
 * SWD pin header, ESP-Prog JTAG 2x5). Logic level is always 3.3 V.
 * SWCLK/TCK, SWDIO/TMS and TDI are driven via the ESP32-S3 "dedicated GPIO"
 * CPU instructions (through the GPIO matrix) for maximum speed.
 * All connectors are wired in parallel (47 R series + ESD).
 * ------------------------------------------------------------------------ */
#define PIN_DAP_SWCLK_TCK           4
#define PIN_DAP_SWDIO_TMS           5
#define PIN_DAP_TDI                 6
#define PIN_DAP_TDO_SWO             7
#define PIN_DAP_NRESET              8       /* open drain, active low         */
#define PIN_DAP_NTRST               9       /* open drain, active low         */

/* Optional series-resistor/buffer output enable for the debug port
 * (e.g. 74LVC2T45 /OE or a bus switch). -1 = always connected. */
#define PIN_DAP_BUF_OE              -1
#define DAP_BUF_OE_ACTIVE_LEVEL     0

/* ------------------------------------------------------------------------
 * Target UART (ESP-Prog style: TX, RX, EN, BOOT/IO0)
 * Directions as seen from OmniProbe: TXD goes to target RXD.
 * ------------------------------------------------------------------------ */
#define TARGET_UART_NUM             1       /* UART_NUM_1 */
#define PIN_TGT_UART_TXD            10      /* net T_RX -> target RX */
#define PIN_TGT_UART_RXD            11      /* net T_TX <- target TX */
#define PIN_TGT_UART_RTS            -1      /* optional HW flow control      */
#define PIN_TGT_UART_CTS            -1

/* EN (CHIP_PU) and BOOT (GPIO0/GPIO9) of an ESP32 target.
 * TGT_RESET_DRIVE_OPEN_DRAIN = 1: pin is driven low / released (Hi-Z),
 *   target-side pull-ups do the rest (default, safe for 3.3 V logic).
 * = 0: pin drives an NPN/N-MOSFET gate, active level = 1 pulls target low. */
#define PIN_TGT_EN                  12
#define PIN_TGT_BOOT                13
#define TGT_RESET_DRIVE_OPEN_DRAIN  1

/* ------------------------------------------------------------------------
 * Target power path (Rev. A)
 *   VBUS 5V  -> TPS2051C (EN = PWR_EN_5V)  --+
 *   3V3 LDO  -> TPS2051C (EN = PWR_EN_3V3) --+-- 0.1R shunt (INA226) -- VOUT
 *   PWR_ALERT: wired-OR of both TPS2051C /FLT and INA226 ALERT, active low.
 * The firmware guarantees break-before-make (>= PWR_SWITCH_DEAD_MS).
 * ------------------------------------------------------------------------ */
#define PIN_PWR_EN_3V3              15
#define PIN_PWR_EN_5V               14
#define PWR_EN_ACTIVE_LEVEL         1
#define PIN_PWR_ALERT               3       /* strapping pin, input only     */
#define PWR_SWITCH_DEAD_MS          20
#define PWR_CURRENT_LIMIT_MA        500     /* TPS2051C; TPS2065C = 1000     */

/* INA226 on the internal I2C bus: VOUT and target current */
#define PIN_I2C_SDA                 16
#define PIN_I2C_SCL                 17
#define INA226_I2C_ADDR             0x40
#define INA226_SHUNT_MOHM           100     /* 0.1 R                         */

/* Target VTref sense (only measured, never driven) */
#define PIN_VTREF_ADC               1       /* ADC1_CH0 */
#define VTREF_DIVIDER_NUM           2       /* Vtarget = Vadc * NUM / DEN    */
#define VTREF_DIVIDER_DEN           1       /* 100k/100k divider             */

/* Qwiic (external I2C), not used by the firmware yet */
#define PIN_QWIIC_SDA               47
#define PIN_QWIIC_SCL               35


/* ------------------------------------------------------------------------
 * Logic analyzer inputs (8 channels, read via dedicated GPIO on core 0)
 * CH0..3: dedicated LA inputs on header J14 (100 R + ESD, 3.3 V only)
 * CH4..7: target signals, only read (sniff SWD and the target UART)
 * Note: IO44 (RXD0) is LA3, so OmniProbe's UART0 console is TX only.
 * ------------------------------------------------------------------------ */
#define PIN_LA_CH0                  2       /* J14 LA0 */
#define PIN_LA_CH1                  36      /* J14 LA1 */
#define PIN_LA_CH2                  37      /* J14 LA2 */
#define PIN_LA_CH3                  44      /* J14 LA3 */
#define PIN_LA_CH4                  PIN_DAP_SWCLK_TCK
#define PIN_LA_CH5                  PIN_DAP_SWDIO_TMS
#define PIN_LA_CH6                  PIN_TGT_UART_TXD    /* T_RX: to target   */
#define PIN_LA_CH7                  PIN_TGT_UART_RXD    /* T_TX: from target */

/* ------------------------------------------------------------------------
 * IPS display (ST7789 over SPI). Resolution / offsets are set in menuconfig
 * (OmniProbe -> Display), because they depend on the glass that is used.
 * ------------------------------------------------------------------------ */
#define LCD_SPI_HOST                SPI2_HOST
#define PIN_LCD_SCLK                39
#define PIN_LCD_MOSI                40
#define PIN_LCD_CS                  42
#define PIN_LCD_DC                  41
#define PIN_LCD_RST                 48
#define PIN_LCD_BL                  38      /* LEDC PWM */
#define LCD_BL_ACTIVE_LEVEL         1

/* ------------------------------------------------------------------------
 * User interface
 * ------------------------------------------------------------------------ */
#define PIN_BTN_A                   0       /* SW1 BOOT  "A/OK", active low  */
#define PIN_BTN_B                   21      /* SW3 USER  "B/Menu", active low */
#define PIN_LED_STATUS              18      /* green status LED              */
#define LED_ACTIVE_LEVEL            1
