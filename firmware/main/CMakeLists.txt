idf_component_register(
    SRCS "main.c" "usb_device.c" "dap_usb.c" "uart_bridge.c" "target_power.c"
         "display.c" "font_data.c" "ui.c" "la_sump.c"
    INCLUDE_DIRS "."
    REQUIRES board cmsis_dap
    PRIV_REQUIRES nvs_flash esp_driver_gpio esp_driver_uart esp_driver_spi esp_driver_i2c
                  esp_driver_ledc esp_lcd esp_adc esp_timer esp_hw_support hal
                  esp_tinyusb
)
