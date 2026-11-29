# ARM CMSIS-DAP firmware (Apache-2.0) + OmniProbe ESP32-S3 port
idf_component_register(
    SRCS "Source/DAP.c" "Source/SW_DP.c" "Source/JTAG_DP.c" "port/dap_port.c"
    INCLUDE_DIRS "Include" "include" "port"
    REQUIRES board esp_driver_gpio esp_hw_support hal soc
    PRIV_REQUIRES esp_app_format log
)

# Bit-banging code must always be fast, also in debug (-Og) builds
set_source_files_properties("Source/DAP.c" "Source/SW_DP.c" "Source/JTAG_DP.c"
    PROPERTIES COMPILE_OPTIONS "-O2;-Wno-unused-parameter;-Wno-unused-variable;-Wno-implicit-fallthrough")
