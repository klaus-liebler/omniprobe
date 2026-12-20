# OmniProbe Firmware (ESP-IDF)

Firmware für den OmniProbe-Debugger auf Basis ESP32-S3 (ESP32-S3-WROOM-1-N8R2, Hardware Rev. A).

| Funktion | Umsetzung |
|---|---|
| ARM SWD / JTAG | CMSIS-DAP v2 (USB Bulk, WinUSB ohne Treiber), ARM-Referenzcode 2.1.2, Pins über *Dedicated GPIO* (1-Takt-Zugriff) |
| ESP32 JTAG | derselbe CMSIS-DAP im JTAG-Modus, OpenOCD `interface/cmsis-dap.cfg` |
| ESP32 UART + Auto-Reset | USB-CDC „OmniProbe UART“, DTR/RTS → EN/BOOT wie esp-prog (esptool-kompatibel) |
| Target-Versorgung | 3,3 V oder 5 V (TPS2051C), Break-before-make, Abschaltung bei FLT, Strom/Spannung per INA226 |
| Logic Analyzer | 8 Kanäle, bis 10 MS/s, 96 KiB Puffer, SUMP/OLS über zweiten USB-CDC → sigrok/PulseView |
| Anzeige | ST7789-IPS (Standard 1,47" 172×320), Status von USB, Versorgung, VTref, DAP, UART |

## Pinbelegung

Alle GPIOs stehen ausschließlich in
[`components/board/include/board_config.h`](components/board/include/board_config.h)
(Quelle: `hardware/docs/pinout.md`, Rev. A). Bei einer neuen Hardware-Revision nur diese Datei anpassen.

## Bauen und Flashen

```bash
# ESP-IDF >= 5.3 (getestet mit v5.4.1)
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor   # erstes Flashen: BOOT halten + RESET (USB-DFU/ROM-Bootloader)
```

Fertiges Image (Standardeinstellungen, Hardware Rev. A): `prebuilt/omniprobe-revA-merged.bin`
```bash
esptool.py --chip esp32s3 -p /dev/ttyACM0 write_flash 0x0 prebuilt/omniprobe-revA-merged.bin
```

`esp_tinyusb` (^3.0) wird vom Component Manager automatisch geladen. Einstellungen unter
`idf.py menuconfig` → **OmniProbe** (USB VID/PID, Standard-Baudrate, EN-Verzögerung, Display-Typ, Power-Optionen).

Die Log-Konsole von OmniProbe liegt auf UART0 TX (IO43, Testpad), weil der native USB-Port von TinyUSB belegt ist. IO44 ist Logic-Analyzer-Eingang LA3.

## Benutzung

### ARM (STM32, RP2040, nRF, …)

```bash
openocd -f interface/cmsis-dap.cfg -c "transport select swd" -f target/stm32f4x.cfg
pyocd list            # erkennt "OmniProbe CMSIS-DAP"
```
STM32CubeIDE/Keil/IAR: Debug-Probe „CMSIS-DAP“ wählen.

### ESP32 über JTAG (Stecker J5, ESP-Prog-Layout)

```bash
openocd -f interface/cmsis-dap.cfg -c "adapter speed 5000" -f target/esp32.cfg
```
(OpenOCD von Espressif, `openocd-esp32`).

### ESP32 über UART (Stecker J6/J7/J11)

```bash
esptool.py -p /dev/ttyACM0 flash_id     # Windows: COMx
idf.py -p /dev/ttyACM0 flash monitor
```
DTR/RTS steuern EN und IO0 genau wie beim esp-prog:

| DTR | RTS | EN | IO0 |
|---|---|---|---|
| 0 | 0 | 1 | 1 |
| 1 | 1 | 1 | 1 |
| 0 | 1 | **0** | 1 |
| 1 | 0 | 1 | **0** |

Die Freigabe von EN wird um `OP_EN_RELEASE_DELAY_MS` (Standard 10 ms) verzögert. Das bildet das RC-Glied der
klassischen Transistorschaltung nach; ohne diese Verzögerung würde esptool das Target nicht zuverlässig in den
Download-Modus bringen.

### Logic Analyzer (PulseView / sigrok)

OmniProbe meldet zwei serielle Ports: „OmniProbe UART“ (Target-UART) und „OmniProbe Logic Analyzer“.
In PulseView: *Connect to Device* → Treiber **Openbench Logic Sniffer & SUMP compatibles (ols)** →
Schnittstelle *Serial Port* → den Logic-Analyzer-Port wählen (Baudrate egal) → *Scan for devices* → „OmniProbe LA“.

```bash
sigrok-cli -d ols:conn=/dev/ttyACM1 --config samplerate=1m --samples 50000 -o capture.sr
```

- 8 Kanäle, Abtastrate bis 10 MHz (100 MHz / Teiler), max. 98 304 Samples (`OP_LA_BUFFER_KB`).
- Trigger: OLS-Basistrigger (bis 4 Stufen, Maske/Wert, Pre-/Post-Trigger-Verhältnis).
- Kanalbelegung (`PIN_LA_CH0..7` in `board_config.h`): CH0–CH3 = Logic-Analyzer-Stecker J14 (LA0 IO2, LA1 IO36,
  LA2 IO37, LA3 IO44), CH4 = SWCLK/TCK, CH5 = SWDIO/TMS, CH6 = UART zum Target, CH7 = UART vom Target.
  CH4–CH7 werden nur gelesen, so lässt sich der SWD- oder UART-Verkehr zum Target mitschneiden.
- v1 tastet per Software ab (Core 0, Dedicated GPIO, Zyklenzähler); Interrupts sind dabei in Scheiben von 4 ms gesperrt.
  Beim Warten auf einen Trigger können deshalb im Pre-Trigger-Teil kleine Lücken entstehen. Eine spätere Version kann
  auf LCD_CAM + DMA (bis ca. 40 MS/s) umgestellt werden.

### Tasten (Softkeys)

Die beiden 6×6-mm-Taster unter der linken und rechten Displayhälfte sind Softkeys; ihre aktuelle Funktion steht in
der untersten Displayzeile. Der linke ist der BOOT-Taster (IO0) und dient nach dem Start als normale Taste.
RESET (EN) startet nur den ESP32-S3 von OmniProbe selbst neu.

| Taste | kurz | lang (1,5 s) |
|---|---|---|
| links (BOOT, IO0) | Target-Versorgung ein/aus (vorgewählte Spannung) | – |
| rechts (USER, IO21) | Target-Reset (ARM nRESET + ESP EN) | Vorwahl 3V3 ↔ 5V umschalten (nur wenn aus) |

Sicherheitsregeln der Versorgung:
- Nach dem Einschalten von OmniProbe ist die Target-Versorgung immer **aus** (optional änderbar).
- Einschalten wird verweigert, wenn das Target schon eine eigene Spannung hat (VTref oder VOUT > 1 V).
- 3V3 und 5V sind nie gleichzeitig aktiv (≥ 20 ms Pause beim Umschalten).
- Meldet ein TPS2051C einen Fehler (PWR_ALERT), wird sofort im Interrupt abgeschaltet; die Anzeige zeigt *FAULT*,
  bis die Versorgung neu eingeschaltet wird.

### Versorgung per Host-Befehl (CMSIS-DAP Vendor Commands)

| Befehl | Request | Response |
|---|---|---|
| `0x80` Power-Status | `80` | `80 mode fault vout_lo vout_hi ma_lo ma_hi vtref_lo vtref_hi` |
| `0x81` Power setzen | `81 mode` (0=aus, 1=3V3, 2=5V) | wie 0x80, `fault` Bit 7 = abgelehnt |

Beispiel mit OpenOCD: `cmsis-dap cmd 81 01` (3V3 ein), `cmsis-dap cmd 80` (Status).

## Aufbau

```
components/board/         board_config.h  (einzige Stelle mit GPIO-Nummern)
components/cmsis_dap/     ARM CMSIS-DAP 2.1.2 (Apache-2.0) + ESP32-S3-Port (DAP_config.h, dap_port.c)
main/usb_device.c         USB-Composite-Deskriptoren, BOS + MS-OS-2.0 (WinUSB)
main/dap_usb.c            CMSIS-DAP v2 Transport, Task auf Core 1, Vendor-Befehle
main/uart_bridge.c        CDC <-> UART1, DTR/RTS Auto-Reset
main/target_power.c       Versorgung, INA226, VTref-ADC, Fault-Interrupt
main/la_sump.c            Logic Analyzer (SUMP/OLS-Protokoll, Abtastschleife im IRAM)
main/display.c, ui.c      ST7789-Treiber (zeilenweise, ohne Framebuffer), Statusbild, Tasten, LED
tools/gen_font.py         erzeugt main/font_data.c aus DejaVu Sans Mono
```

## Noch offen / auf Hardware zu prüfen

- USB-PID: `0x303A:0x4F10` ist ein Platzhalter. Für Geräte, die weitergegeben werden, bei Espressif eine PID
  beantragen (kostenlos für ESP-basierte Produkte) und in menuconfig eintragen.
- Display-Ausrichtung/Offsets sind für gängige 1,47"-Module gesetzt; ggf. „Rotate by 180°“ in menuconfig.
- Erreichbarer SWD-Takt: ca. 10–15 MHz erwartet, mit Logikanalysator verifizieren.
- SWO-Capture (IO7 als UART-RX) und die Qwiic-Schnittstelle sind vorbereitet, aber noch nicht implementiert.
