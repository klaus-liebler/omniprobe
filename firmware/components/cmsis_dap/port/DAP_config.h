/*
 * CMSIS-DAP configuration for OmniProbe (ESP32-S3)
 *
 * Pin access uses the ESP32-S3 "dedicated GPIO" CPU instructions
 * (ee.wr_mask_gpio_out / ee.get_gpio_in), which toggle a pin in a single
 * CPU cycle. The bundles are created by dap_port_init(), which must run on
 * the same CPU core as the task that calls DAP_ExecuteCommand().
 *
 * Out bundle channels: 0 = SWCLK/TCK, 1 = SWDIO/TMS, 2 = TDI
 * In  bundle channels: 0 = SWDIO/TMS, 1 = TDO
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __DAP_CONFIG_H__
#define __DAP_CONFIG_H__

#include <stdint.h>
#include <string.h>
#include "sdkconfig.h"
#include "cmsis_compiler.h"
#include "board_config.h"
#include "soc/gpio_struct.h"
#include "hal/dedic_gpio_cpu_ll.h"
#include "esp_cpu.h"
#include "dap_port.h"

/* ---- Debug unit information ------------------------------------------- */
#define CPU_CLOCK               (CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ * 1000000U)
#define IO_PORT_WRITE_CYCLES    2U      /* dedicated GPIO write + loop overhead */
#define DELAY_SLOW_CYCLES       3U      /* addi + taken bnez                    */

#define DAP_SWD                 1
#define DAP_JTAG                1
#define DAP_JTAG_DEV_CNT        8U
#define DAP_DEFAULT_PORT        1U      /* 1 = SWD, 2 = JTAG */
#define DAP_DEFAULT_SWJ_CLOCK   1000000U

/* ESP32-S3 USB is full speed -> 64 byte bulk packets */
#define DAP_PACKET_SIZE         64U
#define DAP_PACKET_COUNT        16U

#define SWO_UART                0
#define SWO_UART_DRIVER         0
#define SWO_UART_MAX_BAUDRATE   10000000U
#define SWO_MANCHESTER          0
#define SWO_BUFFER_SIZE         4096U
#define SWO_STREAM              0

#define TIMESTAMP_CLOCK         CPU_CLOCK

#define DAP_UART                0
#define DAP_UART_DRIVER         1
#define DAP_UART_RX_BUFFER_SIZE 1024U
#define DAP_UART_TX_BUFFER_SIZE 1024U
#define DAP_UART_USB_COM_PORT   0

#define TARGET_FIXED            0

/* ---- Identification strings (USB strings are used, these are optional) - */
__STATIC_INLINE uint8_t DAP_GetVendorString (char *str) {
  strcpy(str, "OmniProbe");
  return (uint8_t)(strlen(str) + 1U);
}
__STATIC_INLINE uint8_t DAP_GetProductString (char *str) {
  strcpy(str, "OmniProbe CMSIS-DAP");
  return (uint8_t)(strlen(str) + 1U);
}
__STATIC_INLINE uint8_t DAP_GetSerNumString (char *str) {
  return dap_port_get_serial(str);
}
__STATIC_INLINE uint8_t DAP_GetTargetDeviceVendorString (char *str) { (void)str; return 0U; }
__STATIC_INLINE uint8_t DAP_GetTargetDeviceNameString   (char *str) { (void)str; return 0U; }
__STATIC_INLINE uint8_t DAP_GetTargetBoardVendorString  (char *str) { (void)str; return 0U; }
__STATIC_INLINE uint8_t DAP_GetTargetBoardNameString    (char *str) { (void)str; return 0U; }
__STATIC_INLINE uint8_t DAP_GetProductFirmwareVersionString (char *str) {
  return dap_port_get_fw_version(str);
}

/* ---- Fast pin helpers ---------------------------------------------------- */
#define DAP_OUT_SWCLK   (1U << 0)
#define DAP_OUT_SWDIO   (1U << 1)
#define DAP_OUT_TDI     (1U << 2)
#define DAP_IN_SWDIO    (1U << 0)
#define DAP_IN_TDO      (1U << 1)

/* Output enable of a GPIO (GPIO matrix out signal uses GPIO_ENABLE reg) */
__STATIC_FORCEINLINE void dap_gpio_oe(int pin, int en) {
  if (pin < 32) {
    if (en) { GPIO.enable_w1ts = (1UL << pin); } else { GPIO.enable_w1tc = (1UL << pin); }
  } else {
    if (en) { GPIO.enable1_w1ts.val = (1UL << (pin - 32)); } else { GPIO.enable1_w1tc.val = (1UL << (pin - 32)); }
  }
}

/* Plain GPIO level for the slow open-drain signals (nRESET, nTRST) */
__STATIC_FORCEINLINE uint32_t dap_gpio_in(int pin) {
  if (pin < 0) return 1U;
  if (pin < 32) return (GPIO.in >> pin) & 1U;
  return (GPIO.in1.val >> (pin - 32)) & 1U;
}

/* Open drain emulation: drive low = output enabled with level 0,
 * release = output disabled (external pull-up). */
__STATIC_FORCEINLINE void dap_gpio_od(int pin, uint32_t release) {
  if (pin < 0) return;
  dap_gpio_oe(pin, release ? 0 : 1);
}

/* ---- Port setup ---------------------------------------------------------- */
__STATIC_INLINE void PORT_JTAG_SETUP (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWCLK | DAP_OUT_SWDIO | DAP_OUT_TDI,
                               DAP_OUT_SWCLK | DAP_OUT_SWDIO | DAP_OUT_TDI);
  dap_gpio_oe(PIN_DAP_SWCLK_TCK, 1);
  dap_gpio_oe(PIN_DAP_SWDIO_TMS, 1);
  dap_gpio_oe(PIN_DAP_TDI, 1);
  dap_gpio_oe(PIN_DAP_TDO_SWO, 0);
  dap_gpio_od(PIN_DAP_NTRST, 1);
  dap_gpio_od(PIN_DAP_NRESET, 1);
  dap_port_set_mode(DAP_PORT_MODE_JTAG);
}

__STATIC_INLINE void PORT_SWD_SETUP (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWCLK | DAP_OUT_SWDIO,
                               DAP_OUT_SWCLK | DAP_OUT_SWDIO);
  dap_gpio_oe(PIN_DAP_SWCLK_TCK, 1);
  dap_gpio_oe(PIN_DAP_SWDIO_TMS, 1);
  dap_gpio_oe(PIN_DAP_TDI, 0);
  dap_gpio_oe(PIN_DAP_TDO_SWO, 0);
  dap_gpio_od(PIN_DAP_NTRST, 1);
  dap_gpio_od(PIN_DAP_NRESET, 1);
  dap_port_set_mode(DAP_PORT_MODE_SWD);
}

__STATIC_INLINE void PORT_OFF (void) {
  dap_gpio_oe(PIN_DAP_SWCLK_TCK, 0);
  dap_gpio_oe(PIN_DAP_SWDIO_TMS, 0);
  dap_gpio_oe(PIN_DAP_TDI, 0);
  dap_gpio_oe(PIN_DAP_TDO_SWO, 0);
  dap_gpio_od(PIN_DAP_NTRST, 1);
  dap_gpio_od(PIN_DAP_NRESET, 1);
  dap_port_set_mode(DAP_PORT_MODE_OFF);
}

/* ---- SWCLK/TCK ----------------------------------------------------------- */
__STATIC_FORCEINLINE uint32_t PIN_SWCLK_TCK_IN (void) {
  return (dedic_gpio_cpu_ll_read_out() & DAP_OUT_SWCLK) ? 1U : 0U;
}
__STATIC_FORCEINLINE void PIN_SWCLK_TCK_SET (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWCLK, DAP_OUT_SWCLK);
}
__STATIC_FORCEINLINE void PIN_SWCLK_TCK_CLR (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWCLK, 0);
}

/* ---- SWDIO/TMS ----------------------------------------------------------- */
__STATIC_FORCEINLINE uint32_t PIN_SWDIO_TMS_IN (void) {
  return (dedic_gpio_cpu_ll_read_in() & DAP_IN_SWDIO) ? 1U : 0U;
}
__STATIC_FORCEINLINE void PIN_SWDIO_TMS_SET (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWDIO, DAP_OUT_SWDIO);
}
__STATIC_FORCEINLINE void PIN_SWDIO_TMS_CLR (void) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWDIO, 0);
}
__STATIC_FORCEINLINE uint32_t PIN_SWDIO_IN (void) {
  return (dedic_gpio_cpu_ll_read_in() & DAP_IN_SWDIO) ? 1U : 0U;
}
__STATIC_FORCEINLINE void PIN_SWDIO_OUT (uint32_t bit) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_SWDIO, (bit & 1U) ? DAP_OUT_SWDIO : 0U);
}
__STATIC_FORCEINLINE void PIN_SWDIO_OUT_ENABLE (void) {
  dap_gpio_oe(PIN_DAP_SWDIO_TMS, 1);
}
__STATIC_FORCEINLINE void PIN_SWDIO_OUT_DISABLE (void) {
  dap_gpio_oe(PIN_DAP_SWDIO_TMS, 0);
}

/* ---- TDI / TDO ----------------------------------------------------------- */
__STATIC_FORCEINLINE uint32_t PIN_TDI_IN (void) {
  return (dedic_gpio_cpu_ll_read_out() & DAP_OUT_TDI) ? 1U : 0U;
}
__STATIC_FORCEINLINE void PIN_TDI_OUT (uint32_t bit) {
  dedic_gpio_cpu_ll_write_mask(DAP_OUT_TDI, (bit & 1U) ? DAP_OUT_TDI : 0U);
}
__STATIC_FORCEINLINE uint32_t PIN_TDO_IN (void) {
  return (dedic_gpio_cpu_ll_read_in() & DAP_IN_TDO) ? 1U : 0U;
}

/* ---- nTRST / nRESET (open drain) ---------------------------------------- */
__STATIC_FORCEINLINE uint32_t PIN_nTRST_IN (void) {
  return dap_gpio_in(PIN_DAP_NTRST);
}
__STATIC_FORCEINLINE void PIN_nTRST_OUT (uint32_t bit) {
  dap_gpio_od(PIN_DAP_NTRST, bit & 1U);
}
__STATIC_FORCEINLINE uint32_t PIN_nRESET_IN (void) {
  return dap_gpio_in(PIN_DAP_NRESET);
}
__STATIC_FORCEINLINE void PIN_nRESET_OUT (uint32_t bit) {
  dap_gpio_od(PIN_DAP_NRESET, bit & 1U);
}

/* ---- LEDs ---------------------------------------------------------------- */
__STATIC_INLINE void LED_CONNECTED_OUT (uint32_t bit) { dap_port_led_connected(bit); }
__STATIC_INLINE void LED_RUNNING_OUT   (uint32_t bit) { dap_port_led_running(bit); }

/* ---- Timestamp ----------------------------------------------------------- */
__STATIC_INLINE uint32_t TIMESTAMP_GET (void) {
  return (uint32_t)esp_cpu_get_cycle_count();
}

/* ---- Init ---------------------------------------------------------------- */
__STATIC_INLINE void DAP_SETUP (void) {
  dap_port_init();
}

__STATIC_INLINE uint8_t RESET_TARGET (void) {
  return (0U);
}

#endif /* __DAP_CONFIG_H__ */
