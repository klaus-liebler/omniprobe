# CH347F-Variante: Konzept zur Freigabe

Stand 20.12.2026, dritte Fassung. Steckerauswahl, 3,3-V-Logik und zwei M2-Löcher sind von Klaus freigegeben. Danach auf seinen Wunsch geändert: kein Umschalter, Target-Versorgung immer 3,3 V, 5 V nur an Interfaces 20. Schaltplan: `../hardware/docs/schaltplan.pdf`. Bilder werden von `../tools/gen_concept.py` erzeugt (SVG).

![Blockschaltbild](blockschaltbild.png)

![Platzierung](platzierung.png)

## Pinbelegung CH347F (QFN-28), geprüft gegen Datenblatt V1.4

| Pin | Funktion am Chip | Verwendung |
|---|---|---|
| 1, 2 | XI, XO | Quarz 8 MHz, 2x 22 pF |
| 3 | RST# | RC 4k7 / 100 nF |
| 4, 5 | TXD1, RXD1 | UART1: STDC14 und RPi UART |
| 6 | VIO | 3,3 V über 0 R |
| 7 | DTR1 / SCS1 | frei |
| 8 | ACT / SRST | LED „USB“ |
| 9 | TRST / GPIO3 | **NRST des Targets**, Open-Drain |
| 10 | DTR0 / GPIO2 | Auto-Reset |
| 11, 12 | SCL, SDA (auch CTS1, RTS1) | I2C |
| 13 bis 16 | SCS0, SCK, MISO, MOSI | frei |
| 17 | CTS0 / GPIO0 | LED „OpenOCD aktiv“ |
| 18 | RTS0 / GPIO1 | Auto-Reset |
| 19, 22 | TXD0, RXD0 | UART0: ESP32 PROG und Interfaces 20 |
| 20, 0 | GND | |
| 21 | VCC | 3,3 V |
| 23, 24, 25, 26 | TCK/SWCLK, TDO, TDI, TMS/SWDIO | JTAG / SWD |
| 27, 28 | UD-, UD+ | USB, ohne Serienwiderstände |

Abweichungen von der eingefügten KI-Recherche:

- Die GPIO-Liste dort stimmt nicht. Pin 18 ist RTS0/GPIO1 und wird für den Auto-Reset gebraucht. GPIO6 ist Pin 25 (TDI).
  Neben JTAG, beiden UARTs und Auto-Reset bleibt nur GPIO0 (Pin 17) frei, er trägt die Aktivitäts-LED.
  Die Target-Versorgung lässt sich deshalb nicht per Software schalten, sie ist immer an.
- `ch347 activity_led 6 1` steht nicht in der aktuellen OpenOCD-Doku. Dort heißt es `adapter gpio led 0 ...`.
- Die Produkt-ID des CH347F ist 0x55de, nicht 0x55dd (das ist der CH347T).
- Pin 8 (SRST) zieht laut OpenOCD-Doku ab dem USB-Start auf Low und hielte das Target im Reset, bis OpenOCD startet.
  Die Doku empfiehlt deshalb, NRST an Pin 9 zu legen (`adapter gpio srst 3`). So ist es hier vorgesehen.

## Stecker (Signale aus Sicht des Targets)

Auswahl von Klaus am 20.12.2026, alle anderen Stecker der ersten Fassung entfallen.

| Stecker | Bauform | Pinout |
|---|---|---|
| Interfaces 20 | 2x10 2,54 mm, Wanne | siehe unten |
| ESP32 PROG | 2x3 2,54 mm, Wanne (J6) | 1 EN, 2 VOUT, 3 TX, 4 GND, 5 RX, 6 IO0 |
| ESP32 PROG | 2x3 1,27 mm, SMD-Wanne | wie J6 |
| STDC14 | 2x7 1,27 mm, SMD-Wanne | wie Rev B, VCP an UART1 |
| Debug 10 (Cortex und ESP32) | 2x5 1,27 mm, SMD-Wanne | 1 VTref, 2 TMS/SWDIO, 3 GND, 4 TCK/SWCLK, 5 GND, 6 TDO/SWO, 7 NC, 8 TDI, 9 GND, 10 NRST |
| Qwiic | JST-SH 4-polig | 1 GND, 2 3V3, 3 SDA, 4 SCL |
| RPi SWD | JST-SH 3-polig | 1 SWCLK, 2 GND, 3 SWDIO |
| RPi UART | JST-SH 3-polig | 1 RX, 2 GND, 3 TX (UART1) |

### Interfaces 20

Pins 1 bis 15 sind wie bei J16 in Rev B belegt. Pin 16 führt fest 5 V, in Rev B lag dort VOUT (3,3 V oder 5 V). Die Pins 17 bis 20 kommen dazu.

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | RXD (UART0, Eingang des Debuggers, an TX des Targets) | 2 | GND |
| 3 | TXD (UART0, Ausgang des Debuggers, an RX des Targets) | 4 | +3V3 |
| 5 | VTref | 6 | SDA |
| 7 | TCK / SWCLK | 8 | SCL |
| 9 | GND | 10 | GND |
| 11 | TMS / SWDIO | 12 | +3V3 |
| 13 | NRST | 14 | VOUT |
| 15 | TDO / SWO | **16** | **5 V** (in Rev B VOUT) |
| **17** | **TDI** | **18** | **EN (ESP32)** |
| **19** | **GND** | **20** | **IO0 (ESP32)** |

- Weil hier UART0 zusammen mit EN und IO0 liegt, kann man auch über diesen Stecker einen ESP32 automatisch flashen.
- Der Stecker sieht aus wie ein ARM-JTAG 20, ist aber anders belegt. Am ARM-JTAG liegt auf Pin 4 GND, hier +3V3.
  Deshalb wird er deutlich beschriftet, und +3V3 bekommt wie in Rev B eine PTC-Sicherung.
- Beim Debug 10 führt der ESP-Prog-Stecker an Pin 1 eine Versorgung. Hier ist Pin 1 nur VTref, ein ESP32-Board wird
  über ESP32 PROG oder sein eigenes USB versorgt. Pin 7 (bei ESP-Prog GND) bleibt wegen der Cortex-Norm frei.

## Boardgröße: 55 x 38 mm

- **Breite:** Unten liegen die drei 1,27-mm-Wannen (39,5 mm) zwischen zwei Ecken mit M2-Loch (je 7 mm). Das ergibt rund 55 mm.
  Oben passen die 20-polige Wanne (34,1 mm) und ESP32 PROG (15,3 mm) in dieselbe Breite.
- **Höhe:** 10 mm obere Steckerreihe, rund 20 mm für USB-C und Elektronik, 7 mm untere Ecken, zusammen rund 38 mm.
- Gegenüber der ersten Fassung (70 x 44 mm) sind das 32 % weniger Fläche, gegenüber Rev A (92 x 60 mm) 62 % weniger.
- Dafür gibt es nur noch zwei Befestigungslöcher an der Unterkante. Oben muss das Gehäuse die Platine stützen,
  weil dort die großen Wannen gesteckt werden.
- Für die Elektronik bleiben etwa 38 x 20 mm. Das ist eng, aber nach den Richtflächen machbar.
- Vorgesehen sind 4 Lagen mit durchgehender Massefläche (USB High-Speed, 90 Ohm) und alle Bauteile auf der Oberseite.

Die Hüllmaße stammen aus den Footprints von KiCad 10 und `omniprobe_lcsc`. Die Taster sind angenommen,
die Elektronikblöcke sind Richtflächen. Das Skript prüft Überlappungen, Platinenrand und Loch-Sperrflächen.

### Stand der Platine (20.12.2026)

`../hardware/kicad/omniprobe_ch347.kicad_pcb` enthält Umriss, Bauteile, Netze und Steckernamen im Siebdruck, aber kein Routing.
Das Layout macht Klaus von Hand. `../hardware/tools/gen_pcb.py` hat nur den ersten Stand erzeugt und überschreibt die Datei nicht ohne `--force`.

![Bestückung](../hardware/docs/platzierung.png)

## Schaltungsdetails

- **Target-Versorgung:** VOUT ist immer 3,3 V und immer an. 5 V gibt es nur an Interfaces 20, Pin 16. Beide Ausgänge haben je einen
  SY6280AAAC mit ca. 0,4 A Grenze (+/-25 %). Wer beide voll belastet, überschreitet einen USB-Port mit 500 mA.
  Eine Rückspeisung bei eingeschaltetem Ausgang ist nicht geprüft, deshalb gilt: Ein Target mit eigener Versorgung gehört nicht an VOUT oder 5 V.
- **LDO:** VOUT, 3V3_EXT und der CH347F hängen am AMS1117. Bei voller Last fallen dort rund 1 W ab, er braucht im Layout Kupferfläche.
- **NRST:** über eine Schottky-Diode, damit die Leitung nur nach Low gezogen wird, auch wenn Pin 9 auf High treibt.
- **Schutz:** 100 R in Serie und SRV05-4 wie in Rev B. Der Serienwiderstand in SWDIO entspricht auch der OpenOCD-Empfehlung.
- **Auto-Reset:** klassische Schaltung mit zwei NPN. DTR0 und RTS0 bekommen Pull-ups nach 3,3 V, weil der Chip beim Einschalten
  Low an diesen Pins als Konfiguration liest und ein unversorgtes Target sie herunterziehen könnte.
- **VIO nicht an VTref:** VTref kann 5 V führen (VIO maximal 3,6 V), und ohne Target hätte VIO keine Spannung.
- **1,8 V:** Pin 18 bleibt immer auf 3,3 V, Pin 10 folgt VIO. Bei VIO = 1,8 V würde der einfache Auto-Reset
  im Ruhezustand ansprechen. Eine 1,8-V-Option braucht deshalb LDO, Schalter und Pegelwandler zusätzlich.

## Software

- Der `ch347`-Treiber mit CH347F und SWD ist im Quellcode von Mainline-OpenOCD und in Espressifs Fork (master) enthalten,
  nicht aber in OpenOCD 0.12.0. Ob Espressifs fertige Windows-Pakete ihn eingebaut haben, ist noch zu testen.
- SWD bis 5 MHz mit Chipversion 1.1, JTAG bis 30 Mbit/s laut Datenblatt.
- SWO: Der Pin ist verdrahtet, der OpenOCD-Treiber des CH347 hat aber keine Trace-Funktion.
- STM32CubeProgrammer, ST-Link-Tools und CMSIS-DAP-Programme sprechen den CH347F nicht an.

## Teile

CH347F: LCSC C18221627, bei JLCPCB „Extended“. Wannen, USB-C, Qwiic, JST, Taster, SY6280 und SRV05-4 sind aus Rev B übernommen.
LDO und NPN sind JLCPCB-Basic-Teile.

## Quellen

[CH347-Datenblatt V1.4](https://mt-system.ru/upload/poluprovodniki/CH347DS1.PDF),
[OpenOCD-Doku](https://openocd.org/doc/html/Debug-Adapter-Configuration.html),
[Espressif ch347.c](https://github.com/espressif/openocd-esp32/blob/master/src/jtag/drivers/ch347.c),
[JLCPCB C18221627](https://jlcpcb.com/partdetail/C18221627)
