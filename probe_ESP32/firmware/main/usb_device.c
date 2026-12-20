/*
 * OmniProbe USB composite device
 *
 *   Interface 0     : CMSIS-DAP v2 (vendor class, bulk, WinUSB via MS OS 2.0)
 *   Interface 1 + 2 : CDC-ACM  "OmniProbe UART" (target UART, DTR/RTS reset)
 *   Interface 3 + 4 : CDC-ACM  "OmniProbe Logic Analyzer" (SUMP/OLS protocol)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "esp_log.h"
#include "esp_check.h"
#include "tinyusb.h"
#include "tinyusb_default_config.h"
#include "tusb.h"
#include "usb_device.h"

static const char *TAG = "usb";

enum {
    ITF_NUM_DAP = 0,
    ITF_NUM_CDC,
    ITF_NUM_CDC_DATA,
#if CONFIG_OP_LA_ENABLE
    ITF_NUM_LA,
    ITF_NUM_LA_DATA,
#endif
    ITF_NUM_TOTAL
};

enum {
    STRID_LANGID = 0,
    STRID_MANUFACTURER,
    STRID_PRODUCT,
    STRID_SERIAL,
    STRID_DAP_ITF,
    STRID_CDC_ITF,
    STRID_LA_ITF,
    STRID_COUNT
};

#define EP_DAP_OUT      0x01
#define EP_DAP_IN       0x81
#define EP_CDC_NOTIF    0x82
#define EP_CDC_OUT      0x03
#define EP_CDC_IN       0x83
#define EP_LA_NOTIF     0x84
#define EP_LA_OUT       0x05
#define EP_LA_IN        0x85

#define VENDOR_REQUEST_MICROSOFT 0x01

#if CONFIG_OP_LA_ENABLE
#define CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_VENDOR_DESC_LEN + 2 * TUD_CDC_DESC_LEN)
#else
#define CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_VENDOR_DESC_LEN + TUD_CDC_DESC_LEN)
#endif

static const tusb_desc_device_t s_device_desc = {
    .bLength            = sizeof(tusb_desc_device_t),
    .bDescriptorType    = TUSB_DESC_DEVICE,
    .bcdUSB             = 0x0210,               /* 2.1 -> host asks for BOS */
    .bDeviceClass       = TUSB_CLASS_MISC,      /* IAD composite */
    .bDeviceSubClass    = MISC_SUBCLASS_COMMON,
    .bDeviceProtocol    = MISC_PROTOCOL_IAD,
    .bMaxPacketSize0    = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor           = CONFIG_OP_USB_VID,
    .idProduct          = CONFIG_OP_USB_PID,
    .bcdDevice          = 0x0100,
    .iManufacturer      = STRID_MANUFACTURER,
    .iProduct           = STRID_PRODUCT,
    .iSerialNumber      = STRID_SERIAL,
    .bNumConfigurations = 1,
};

static const uint8_t s_config_desc[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_NUM_TOTAL, 0, CONFIG_TOTAL_LEN, 0x00, 500),
    TUD_VENDOR_DESCRIPTOR(ITF_NUM_DAP, STRID_DAP_ITF, EP_DAP_OUT, EP_DAP_IN, 64),
    TUD_CDC_DESCRIPTOR(ITF_NUM_CDC, STRID_CDC_ITF, EP_CDC_NOTIF, 8, EP_CDC_OUT, EP_CDC_IN, 64),
#if CONFIG_OP_LA_ENABLE
    TUD_CDC_DESCRIPTOR(ITF_NUM_LA, STRID_LA_ITF, EP_LA_NOTIF, 8, EP_LA_OUT, EP_LA_IN, 64),
#endif
};

static const char *s_strings[STRID_COUNT] = {
    [STRID_LANGID]       = (const char[]){ 0x09, 0x04 },
    [STRID_MANUFACTURER] = CONFIG_OP_USB_MANUFACTURER,
    [STRID_PRODUCT]      = CONFIG_OP_USB_PRODUCT,
    [STRID_SERIAL]       = NULL,                 /* NULL -> MAC based serial */
    [STRID_DAP_ITF]      = "OmniProbe CMSIS-DAP", /* OpenOCD/pyOCD look for "CMSIS-DAP" */
    [STRID_CDC_ITF]      = "OmniProbe UART",
    [STRID_LA_ITF]       = "OmniProbe Logic Analyzer",
};

/* ---------------------------------------------------------------------------
 * BOS + Microsoft OS 2.0 descriptors: WinUSB driver for the CMSIS-DAP
 * interface on Windows without INF file. GUID is the CMSIS-DAP v2 GUID.
 * ------------------------------------------------------------------------- */
#define MS_OS_20_DESC_LEN  0xB2
#define BOS_TOTAL_LEN      (TUD_BOS_DESC_LEN + TUD_BOS_MICROSOFT_OS_DESC_LEN)

static const uint8_t s_bos_desc[] = {
    TUD_BOS_DESCRIPTOR(BOS_TOTAL_LEN, 1),
    TUD_BOS_MS_OS_20_DESCRIPTOR(MS_OS_20_DESC_LEN, VENDOR_REQUEST_MICROSOFT),
};

static const uint8_t s_ms_os_20_desc[] = {
    /* Set header */
    U16_TO_U8S_LE(0x000A), U16_TO_U8S_LE(MS_OS_20_SET_HEADER_DESCRIPTOR),
    U32_TO_U8S_LE(0x06030000), U16_TO_U8S_LE(MS_OS_20_DESC_LEN),
    /* Configuration subset header */
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_CONFIGURATION),
    0, 0, U16_TO_U8S_LE(MS_OS_20_DESC_LEN - 0x0A),
    /* Function subset header: CMSIS-DAP interface */
    U16_TO_U8S_LE(0x0008), U16_TO_U8S_LE(MS_OS_20_SUBSET_HEADER_FUNCTION),
    ITF_NUM_DAP, 0, U16_TO_U8S_LE(MS_OS_20_DESC_LEN - 0x0A - 0x08),
    /* Compatible ID: WINUSB */
    U16_TO_U8S_LE(0x0014), U16_TO_U8S_LE(MS_OS_20_FEATURE_COMPATBLE_ID),
    'W', 'I', 'N', 'U', 'S', 'B', 0x00, 0x00,
    0, 0, 0, 0, 0, 0, 0, 0,
    /* Registry property: DeviceInterfaceGUIDs (REG_MULTI_SZ) */
    U16_TO_U8S_LE(0x0084), U16_TO_U8S_LE(MS_OS_20_FEATURE_REG_PROPERTY),
    U16_TO_U8S_LE(0x0007), U16_TO_U8S_LE(0x002A),
    'D', 0, 'e', 0, 'v', 0, 'i', 0, 'c', 0, 'e', 0, 'I', 0, 'n', 0, 't', 0, 'e', 0,
    'r', 0, 'f', 0, 'a', 0, 'c', 0, 'e', 0, 'G', 0, 'U', 0, 'I', 0, 'D', 0, 's', 0,
    0, 0,
    U16_TO_U8S_LE(0x0050),
    '{', 0, 'C', 0, 'D', 0, 'B', 0, '3', 0, 'B', 0, '5', 0, 'A', 0, 'D', 0, '-', 0,
    '2', 0, '9', 0, '3', 0, 'B', 0, '-', 0, '4', 0, '6', 0, '6', 0, '3', 0, '-', 0,
    'A', 0, 'A', 0, '3', 0, '6', 0, '-', 0, '1', 0, 'A', 0, 'A', 0, 'E', 0, '4', 0,
    '6', 0, '4', 0, '6', 0, '3', 0, '7', 0, '7', 0, '6', 0, '}', 0, 0, 0, 0, 0,
};

_Static_assert(sizeof(s_ms_os_20_desc) == MS_OS_20_DESC_LEN, "MS OS 2.0 descriptor length");
_Static_assert(sizeof(s_config_desc) == CONFIG_TOTAL_LEN, "config descriptor length");

uint8_t const *tud_descriptor_bos_cb(void)
{
    return s_bos_desc;
}

bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage, tusb_control_request_t const *request)
{
    if (stage != CONTROL_STAGE_SETUP) {
        return true;
    }
    if (request->bmRequestType_bit.type == TUSB_REQ_TYPE_VENDOR &&
        request->bRequest == VENDOR_REQUEST_MICROSOFT &&
        request->wIndex == 7) {
        uint16_t total_len;
        memcpy(&total_len, s_ms_os_20_desc + 8, 2);
        return tud_control_xfer(rhport, request, (void *)(uintptr_t)s_ms_os_20_desc, total_len);
    }
    return false;   /* stall unknown requests */
}

/* ------------------------------------------------------------------------- */

static volatile bool s_mounted;

static void usb_event_cb(tinyusb_event_t *event, void *arg)
{
    (void)arg;
    switch (event->id) {
    case TINYUSB_EVENT_ATTACHED:
        s_mounted = true;
        break;
    case TINYUSB_EVENT_DETACHED:
        s_mounted = false;
        break;
    default:
        break;
    }
}

bool usb_device_is_mounted(void)
{
    return s_mounted && tud_mounted();
}

esp_err_t usb_device_init(void)
{
    tinyusb_config_t cfg = TINYUSB_DEFAULT_CONFIG(usb_event_cb);
    cfg.descriptor.device = &s_device_desc;
    cfg.descriptor.full_speed_config = s_config_desc;
    cfg.descriptor.string = s_strings;
    cfg.descriptor.string_count = STRID_COUNT;
    /* USB stack on core 0; core 1 is reserved for SWD/JTAG bit-banging */
    cfg.task.xCoreID = 0;
    cfg.task.priority = 5;
    cfg.task.size = 4096;

    ESP_RETURN_ON_ERROR(tinyusb_driver_install(&cfg), TAG, "tinyusb install");
    ESP_LOGI(TAG, "USB composite (CMSIS-DAP v2 + CDC) started, VID:PID %04X:%04X",
             CONFIG_OP_USB_VID, CONFIG_OP_USB_PID);
    return ESP_OK;
}
