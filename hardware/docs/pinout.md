# OmniProbe – GPIO-Pinout und Steckverbinder (Rev. A)

Status: **verbindlich für Firmware** (Änderungen nur mit Hinweis an den Firmware-Thread).
MCU-Modul: **ESP32-S3-WROOM-1-N8R2** (8 MB Flash, 2 MB *Quad*-PSRAM).
Wichtig: Kein Octal-PSRAM-Modul (…R8) bestücken, sonst sind GPIO35–37 belegt.

Alle Target-Signale sind 3,3-V-Logik, direkt vom ESP32-S3 über 47-Ω-Serienwiderstände
und ESD-Arrays (ESDA6V1-5SC6) an alle Stecker parallel geführt. Es ist immer nur **ein**
Target gleichzeitig anzuschließen.

## GPIO-Zuordnung ESP32-S3

| GPIO | Netz | Richtung | Funktion / Hinweis |
|---|---|---|---|
| IO0  | BTN_BOOT   | In (PU 10k) | BOOT-Taster, nach dem Start als Taster „A/OK“ nutzbar (aktiv low) |
| IO1  | VREF_SENSE | ADC1_CH0 | Target-VTref über Teiler 100k/100k (V = 2 × ADC), 100 nF |
| IO2  | LA0        | In  | Logikanalysator Kanal 0 (J14.2, 100 Ω + ESD) |
| IO3  | PWR_ALERT  | In (PU 10k), aktiv low | Wired-OR: FLT beider Target-Schalter (TPS2051C) + ALERT des INA226 |
| IO4  | TCK_SWCLK  | Out | JTAG TCK / SWD SWCLK |
| IO5  | TMS_SWDIO  | I/O | JTAG TMS / SWD SWDIO (bidirektional) |
| IO6  | TDI        | Out | JTAG TDI |
| IO7  | TDO_SWO    | In  | JTAG TDO / SWD SWO (UART-RX für SWO über GPIO-Matrix) |
| IO8  | NRST       | Open-Drain | Target-Reset (ARM nRESET), aktiv low |
| IO9  | NTRST      | Open-Drain | JTAG nTRST, aktiv low |
| IO10 | T_RX       | Out (UART TX) | zum **RX des Targets** (VCP) |
| IO11 | T_TX       | In (UART RX)  | vom **TX des Targets** (VCP) |
| IO12 | T_EN       | Open-Drain | ESP-Target EN (Reset), aktiv low |
| IO13 | T_IO0      | Open-Drain | ESP-Target IO0/BOOT, aktiv low |
| IO14 | PWR_EN_5V  | Out (PD 100k) | Target-Versorgung 5 V einschalten (aktiv high) |
| IO15 | PWR_EN_3V3 | Out (PD 100k) | Target-Versorgung 3,3 V einschalten (aktiv high) |
| IO16 | I2C_SDA    | I/O (PU 4k7) | interner I²C: INA226 (Adresse 0x40) |
| IO17 | I2C_SCL    | Out (PU 4k7) | interner I²C |
| IO18 | LED_STATUS | Out | grüne Status-LED (aktiv high) |
| IO19 | USB_D-     | USB | natives USB (TinyUSB: CMSIS-DAP v2 + CDC) |
| IO20 | USB_D+     | USB | |
| IO21 | BTN_USER   | In (PU 10k) | Taster „B/Menü“ (aktiv low) |
| IO35 | QWIIC_SCL  | I/O (PU 4k7) | externer I²C (Qwiic), zweiter I²C-Controller |
| IO36 | LA1        | In  | Logikanalysator Kanal 1 (J14.3) |
| IO37 | LA2        | In  | Logikanalysator Kanal 2 (J14.4) |
| IO38 | LCD_BL     | Out (PWM) | Display-Hintergrundbeleuchtung (LEDC) |
| IO39 | LCD_SCK    | Out | Display SPI SCK |
| IO40 | LCD_MOSI   | Out | Display SPI MOSI |
| IO41 | LCD_DC     | Out | Display D/C |
| IO42 | LCD_CS     | Out | Display CS |
| IO43 | TXD0       | Out | UART0-Konsole TX (Testpad TP1) |
| IO44 | LA3        | In  | Logikanalysator Kanal 3 (J14.5). UART0-RX steht damit nicht mehr zur Verfügung |
| IO45 | –          | NC | Strapping (VDD_SPI), bewusst frei |
| IO46 | –          | NC | Strapping (Boot-Mode), bewusst frei |
| IO47 | QWIIC_SDA  | I/O (PU 4k7) | externer I²C (Qwiic) |
| IO48 | LCD_RST    | Out | Display Reset |
| EN   | CHIP_EN    | – | RESET-Taster, RC 10k/1µF |

Display: ST7789 IPS (Standard 1,47" 172×320, Modul mit 8-pol Leiste), SPI-Mode 0/3, nur MOSI.

## Strom- und Messpfad Target

```
VBUS(5V) ──> TPS2051C (U4, EN=IO14) ──┐
                                      ├─ VOUT_SW ── R_SHUNT 0,1Ω ── VOUT ──> Stecker
TGT_3V3 (AP2112K, U3) ─> TPS2051C (U5, EN=IO15) ┘      (INA226: Vin+=VOUT_SW, Vin-=VOUT, Vbus=VOUT)
```

- TPS2051C: 0,5 A Strombegrenzung, Rückstromsperre (5 V schiebt nicht in den 3,3-V-Pfad), Abschaltung bei Kurzschluss, FLT open-drain.
  Footprint-kompatibel: TPS2065C (1 A).
- **Firmware-Regel: nie beide EN gleichzeitig high.** Umschalten: erst aus, ≥ 10 ms warten, dann anderes EN.
- INA226: Shunt 0,1 Ω → Messbereich ±819 mA, Auflösung 25 µA; Bus-Spannung = VOUT.
- VREF (Target-VTref) und VOUT sind getrennte Netze. VREF wird nur gemessen.

## Steckverbinder (Signale aus Sicht des Targets)

Netze: TCK, TMS, TDI, TDO, NRST, NTRST, T_RX (zum Target-RX), T_TX (vom Target-TX), T_EN, T_IO0, VREF, VOUT, GND.

| Ref | Stecker | Pinout |
|---|---|---|
| J2 | **STDC14** (STM32, 2×7 1,27 mm) | 1 NC, 2 NC, 3 VREF, 4 TMS/SWDIO, 5 GND, 6 TCK/SWCLK, 7 GND, 8 TDO/SWO, 9 NC, 10 TDI, 11 GND, 12 NRST, 13 T_RX (VCP_RX), 14 T_TX (VCP_TX) |
| J3 | **ARM JTAG 20** (2×10 2,54 mm, Wanne) | 1 VREF, 2 NC, 3 NTRST, 5 TDI, 7 TMS, 9 TCK, 11 NC (RTCK), 13 TDO, 15 NRST, 17 NC, 19 VOUT über Lötbrücke JP1 (offen), alle geraden 4–20 GND |
| J4 | **ARM Cortex Debug 10** (2×5 1,27 mm) | 1 VREF, 2 SWDIO/TMS, 3 GND, 4 SWCLK/TCK, 5 GND, 6 SWO/TDO, 7 NC (Key), 8 TDI, 9 GND, 10 NRST |
| J5 | **ESP-Prog JTAG** (2×5 1,27 mm) | 1 VOUT, 2 TMS, 3 GND, 4 TCK, 5 GND, 6 TDO, 7 GND, 8 TDI, 9 GND, 10 NC |
| J6 | **ESP-Prog PROG** (2×3 2,54 mm, Wanne) | 1 T_EN, 2 VOUT, 3 T_TX (ESP_TXD), 4 GND, 5 T_RX (ESP_RXD), 6 T_IO0 |
| J7 | **ESP-Prog PROG** (2×3 1,27 mm) | wie J6 |
| J8 | **Raspberry Pi SWD** (JST-SH 3-pol) | 1 SWCLK, 2 GND, 3 SWDIO |
| J9 | **Raspberry Pi UART** (JST-SH 3-pol) | 1 T_RX (Target-RX), 2 GND, 3 T_TX (Target-TX) |
| J10 | **SWD-Stiftleiste** 1×6 2,54 mm (Nucleo-CN4-Pinout) | 1 VREF, 2 SWCLK, 3 GND, 4 SWDIO, 5 NRST, 6 SWO |
| J11 | **ESP-Stiftleiste** 1×6 2,54 mm | 1 VOUT, 2 GND, 3 TX (Target-TX), 4 RX (Target-RX), 5 EN, 6 IO0 |
| J12 | **Qwiic** (JST-SH 4-pol) | 1 GND, 2 3V3, 3 QWIIC_SDA, 4 QWIIC_SCL |
| J13 | Display (1×8 2,54 mm) | 1 GND, 2 3V3, 3 LCD_SCK, 4 LCD_MOSI, 5 LCD_RST, 6 LCD_DC, 7 LCD_CS, 8 LCD_BL |
| J14 | **Logikanalysator** 1×6 2,54 mm | 1 GND, 2 LA0, 3 LA1, 4 LA2, 5 LA3, 6 GND (3,3-V-Eingänge, nicht 5-V-tolerant) |
| J1 | USB-C (USB 2.0, CC 5k1) | Versorgung + natives USB des ESP32-S3 |

ESP32-Targets über JTAG: TMS→MTMS (ESP32: IO14), TCK→MTCK (IO13), TDI→MTDI (IO12), TDO→MTDO (IO15).

## Bedienung

- SW1 BOOT (IO0), SW2 RESET (EN), SW3 USER (IO21)
- LED D1 grün: Status (IO18); LED D2 rot: VOUT aktiv (hart verdrahtet)
- Testpad TP1: UART0-TX (Boot-Log)

## Logikanalysator

- 4 dedizierte Eingänge an J14 (IO2, IO36, IO37, IO44), jeweils 100 Ω in Serie + ESDA6V1-5SC6.
- Zusätzlich lassen sich alle 10 Target-Leitungen (IO4–IO13) passiv mitlesen. Dazu müssen sie als Eingang konfiguriert sein.
- Für schnelles Abtasten empfiehlt sich die LCD_CAM-Peripherie des ESP32-S3 im Kameramodus (bis 16 Bit parallel per GPIO-Matrix), alternativ RMT bzw. dedizierte GPIO.

## Mechanik

Befestigung: 4× M3 (Bohrung 3,2 mm) bei (3,5 | 29,9), (88,5 | 3,5), (3,5 | 56,5), (88,5 | 56,5) mm. Platine 92 × 60 mm.
Details: `exports/MECHANICAL.md`.
