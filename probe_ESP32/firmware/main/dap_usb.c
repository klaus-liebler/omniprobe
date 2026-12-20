/*
 * CMSIS-DAP v2 transport: TinyUSB vendor interface <-> DAP_ExecuteCommand()
 *
 * Every 64 byte bulk OUT packet is one DAP request. Requests are queued and
 * executed by a dedicated task pinned to core 1 (the dedicated-GPIO bundles
 * are bound to that core). DAP_TransferAbort is handled directly in the USB
 * callback so a long running transfer can be interrupted.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_log.h"
#include "tusb.h"
#include "DAP_config.h"
#include "DAP.h"
#include "dap_usb.h"
#include "target_power.h"

static const char *TAG = "dap";

#define DAP_TASK_CORE   1
#define DAP_TASK_PRIO   10

typedef struct {
    uint16_t len;
    uint8_t data[DAP_PACKET_SIZE];
} dap_packet_t;

static QueueHandle_t s_req_queue;
static TaskHandle_t s_dap_task;
static volatile uint32_t s_cmd_count;

/* OmniProbe vendor commands (ID_DAP_Vendor0 = 0x80 ...) */
#define OP_CMD_POWER_GET    (ID_DAP_Vendor0 + 0)   /* -> status, mode, mV, mA */
#define OP_CMD_POWER_SET    (ID_DAP_Vendor0 + 1)   /* <- mode (0=off,1=3V3,2=5V) */

static void put_u16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static uint32_t fill_power_status(uint8_t *response)
{
    target_power_status_t st;
    target_power_get_status(&st);
    response[1] = (uint8_t)st.mode;
    response[2] = st.fault ? 1 : 0;
    put_u16(&response[3], (uint16_t)(st.vout_mv < 0 ? 0 : st.vout_mv));
    put_u16(&response[5], (uint16_t)(st.current_ma < 0 ? 0 : st.current_ma));
    put_u16(&response[7], (uint16_t)(st.vtref_mv < 0 ? 0 : st.vtref_mv));
    return 9;
}

/* Overrides the weak default in DAP.c.
 * Returns: (request length << 16) | response length */
uint32_t DAP_ProcessVendorCommand(const uint8_t *request, uint8_t *response)
{
    response[0] = request[0];
    switch (request[0]) {
    case OP_CMD_POWER_GET: {
        uint32_t n = fill_power_status(response);
        return (1U << 16) | n;
    }
    case OP_CMD_POWER_SET: {
        esp_err_t err = target_power_set((target_power_mode_t)request[1]);
        uint32_t n = fill_power_status(response);
        if (err != ESP_OK) {
            response[2] |= 0x80;    /* request refused */
        }
        return (2U << 16) | n;
    }
    default:
        response[0] = ID_DAP_Invalid;
        return (1U << 16) | 1U;
    }
}

/* Called from the TinyUSB task (core 0) for every received bulk packet */
#if CFG_TUD_API_V0_19_COMPAT
void tud_vendor_rx_cb(uint8_t idx, const uint8_t *buffer, uint16_t bufsize)
#else
void tud_vendor_rx_cb(uint8_t idx, const uint8_t *buffer, uint32_t bufsize)
#endif
{
    (void)idx;
    if (buffer == NULL || bufsize == 0) {
        return;
    }
    if (buffer[0] == ID_DAP_TransferAbort) {
        DAP_TransferAbort = 1U;
        return;
    }
    dap_packet_t pkt;
    pkt.len = (uint16_t)(bufsize > DAP_PACKET_SIZE ? DAP_PACKET_SIZE : bufsize);
    memcpy(pkt.data, buffer, pkt.len);
    if (xQueueSend(s_req_queue, &pkt, 0) != pdTRUE) {
        ESP_LOGW(TAG, "request queue full, packet dropped");
    }
}

void tud_vendor_tx_cb(uint8_t idx, uint32_t sent_bytes)
{
    (void)idx;
    (void)sent_bytes;
    if (s_dap_task) {
        xTaskNotifyGive(s_dap_task);
    }
}

static void send_response(const uint8_t *data, uint32_t len)
{
    /* Wait until the IN endpoint is free; the host polls continuously
     * while it waits for a response, so this is short. */
    int tries = 0;
    while (tud_vendor_write_available() == 0) {
        if (!tud_vendor_mounted()) {
            return;
        }
        ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(10));
        if (++tries > 500) {
            ESP_LOGW(TAG, "IN endpoint stuck, response dropped");
            return;
        }
    }
    (void)ulTaskNotifyTake(pdTRUE, 0);
    tud_vendor_write(data, len);
}

static void dap_task(void *arg)
{
    (void)arg;
    static dap_packet_t req;
    static uint8_t resp[DAP_PACKET_SIZE];

    DAP_Setup();    /* creates the dedicated GPIO bundles on this core */

    for (;;) {
        if (xQueueReceive(s_req_queue, &req, portMAX_DELAY) != pdTRUE) {
            continue;
        }
        memset(resp, 0, sizeof(resp));
        uint32_t n = DAP_ExecuteCommand(req.data, resp) & 0xFFFFU;
        if (n > DAP_PACKET_SIZE) {
            n = DAP_PACKET_SIZE;
        }
        s_cmd_count++;
        send_response(resp, n);
    }
}

uint32_t dap_usb_get_command_count(void)
{
    return s_cmd_count;
}

esp_err_t dap_usb_init(void)
{
    s_req_queue = xQueueCreate(DAP_PACKET_COUNT + 4, sizeof(dap_packet_t));
    if (!s_req_queue) {
        return ESP_ERR_NO_MEM;
    }
    BaseType_t ok = xTaskCreatePinnedToCore(dap_task, "dap", 4096, NULL,
                                            DAP_TASK_PRIO, &s_dap_task, DAP_TASK_CORE);
    return ok == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}
