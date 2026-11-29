# cmsis_dap component

`Source/DAP.c`, `Source/SW_DP.c`, `Source/JTAG_DP.c` and `Include/DAP.h` are taken
unchanged from [ARM-software/CMSIS-DAP](https://github.com/ARM-software/CMSIS-DAP)
(commit 12636590eec66fae2d1bba4518749426ad5a4595, CMSIS-DAP 2.1.2, Apache-2.0, see `LICENSE`),
with one change in `DAP.h`: an Xtensa implementation of `PIN_DELAY_SLOW()`.

`port/` contains the ESP32-S3 specific `DAP_config.h` (pin access via dedicated GPIO)
and `dap_port.c`; `include/cmsis_compiler.h` is a minimal stand-in for the CMSIS core header.
