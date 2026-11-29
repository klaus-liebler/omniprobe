# OmniProbe – Mechanik-Daten (Rev A)

Koordinaten in mm, Ursprung = linke obere Platinenecke, x nach rechts, y nach unten (Draufsicht). Platine 92 x 60 mm, 1,6 mm dick, Eckradius 1,5 mm. **Keine Bauteile auf der Unterseite.**

Display: Umriss (x0,y0,x1,y1) = (24.5, 10.0, 68.5, 36.0), getragen von J13 (Buchsenleiste 1x8 2,54 mm, 8,5 mm hoch). Das 1,47"-Modul liegt also ca. 8,5 mm + Modulpins über der Platine. Der Umriss ist angenommen, bitte am echten Modul prüfen.
Antennen-Sperrfläche (kein Metall im Gehäuse in der Nähe): (0.0, 0.0, 34.0, 6.0), die Antenne liegt bündig an der Oberkante.

| Ref | Bauteil | x (Footprint-Ursprung) | y | Rot° | Courtyard x0,y0,x1,y1 |
|---|---|---|---|---|---|
| D1 | green STATUS | 21 | 47 | 0 | 19.52, 46.27, 22.48, 47.73 |
| D2 | red VOUT | 69.2 | 45.6 | 0 | 67.72, 44.87, 70.68, 46.33 |
| H1 | M3 | 3.5 | 29.9 | 0 | 0.04, 26.44, 6.95, 33.36 |
| H2 | M3 | 88.5 | 3.5 | 0 | 85.04, 0.04, 91.95, 6.96 |
| H3 | M3 | 3.5 | 56.5 | 0 | 0.04, 53.04, 6.95, 59.96 |
| H4 | M3 | 88.5 | 56.5 | 0 | 85.04, 53.04, 91.95, 59.96 |
| J1 | USB-C (HRO TYPE-C-31-M-12) | 3.4 | 39 | 270 | -0.75, 33.68, 8.67, 44.32 |
| JP1 | VOUT->J3.19 | 88 | 45.5 | 90 | 86.75, 43.85, 89.25, 47.15 |
| J2 | STDC14 (STM32) | 38.4 | 55.5 | 90 | 33.45, 51.2, 43.35, 59.8 |
| J3 | ARM JTAG 20 | 84.6 | 13 | 0 | 80.92, 7.4, 90.82, 41.46 |
| J4 | Cortex Debug 10 | 48 | 55.5 | 90 | 44.3, 51.2, 51.7, 59.8 |
| J5 | ESP-Prog JTAG | 56 | 55.5 | 90 | 52.3, 51.2, 59.7, 59.8 |
| J6 | ESP-Prog PROG 2.54 | 45 | 4.6 | 270 | 34.31, 0.92, 50.6, 10.82 |
| J7 | ESP-Prog PROG 1.27 | 63.5 | 55.5 | 90 | 61.05, 51.2, 65.95, 59.8 |
| J8 | RPi SWD | 71 | 56.6 | 0 | 67.6, 53.32, 74.4, 59.88 |
| J9 | RPi UART | 79 | 56.6 | 0 | 75.6, 53.32, 82.4, 59.88 |
| J10 | SWD (Nucleo CN4) | 53 | 2.6 | 90 | 51.2, 0.8, 67.5, 4.4 |
| J11 | ESP UART | 69.5 | 2.6 | 90 | 67.7, 0.8, 84, 4.4 |
| J12 | Qwiic | 3.3 | 48.6 | 270 | 0.02, 44.7, 6.58, 52.5 |
| J13 | LCD ST7789 1.47in | 27 | 12 | 0 | 25.2, 10.2, 28.75, 31.55 |
| J14 | Logic Analyzer | 75 | 13 | 0 | 73.2, 11.2, 76.8, 27.5 |
| SW1 | BOOT | 11.5 | 55.6 | 0 | 7.25, 52.6, 15.75, 58.6 |
| SW2 | RESET | 20.2 | 55.6 | 0 | 15.95, 52.6, 24.45, 58.6 |
| SW3 | USER | 28.9 | 55.6 | 0 | 24.65, 52.6, 33.15, 58.6 |
| U1 | ESP32-S3-WROOM-1-N8R2 | 10 | 12.75 | 0 | -14, -15, 34, 26.2 |

Hinweis: x/y ist der KiCad-Footprint-Ursprung (bei Stiftleisten/Wannen = Pin 1, bei SMD-Teilen = Mitte). Für Gehäuseausschnitte besser den Courtyard-Rahmen nehmen.

Stecköffnungen: J1 USB-C zeigt nach links (linke Kante). J8/J9 (JST-SH) zeigen nach unten, J12 Qwiic nach links. Alle Stiftleisten bzw. Wannen sind vertikal (Stecken von oben). Taster SW1 bis SW3 sind TL3342 (Höhe ca. 2,5 mm), LEDs 0603 (D1 Status, D2 VOUT).

Die 3D-Daten liegen in `omniprobe.step` (ohne 3D-Modelle der Bauteile, da diese in KiCad 7 im Container nicht installiert sind).
