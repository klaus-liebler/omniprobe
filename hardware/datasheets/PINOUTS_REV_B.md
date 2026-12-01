# OmniProbe Rev B – Pinbelegungen aus den Datenblättern

Stand 2026-11-30. Quelle: PDFs in diesem Ordner (nicht in git, siehe `.gitignore`). Pinnummern wörtlich aus den Pin-Tabellen.

## TI TPS2116DRLR – Power-Mux (SOT-583-8), `tps2116.pdf` (SLVSFG1A)

| Pin | Name | Funktion |
|---|---|---|
| 1 | GND | Masse |
| 2, 7 | VOUT | Ausgang |
| 3 | VIN1 | Eingang Kanal 1 |
| 4 | PR1 | Kanalwahl: PR1 > VREF → VIN1, PR1 < VREF → VIN2 |
| 5 | MODE | an VIN1 = Priority-Modus; an externe Spannung = Manual-Modus; low (+PR1 high) = Shutdown |
| 6 | VIN2 | Eingang Kanal 2 |
| 8 | ST | Open-Drain-Status, **low, wenn VIN1 nicht benutzt wird** |

- VIN 1,6–5,5 V (abs. max. 6 V), max. 2,5 A Dauerstrom, R_on 40 mΩ typ., Rückstromsperre bei VOUT > VINx.
- **VIN1-Priorität mit Auto-Umschaltung auf VIN2:** MODE an VIN1, Spannungsteiler VIN1 → PR1 → GND.
  VREF (PR1) = 1,00 V (0,92…1,08 V). Schwelle: **V_th = VREF · (1 + R_oben / R_unten)**.
  Beispiel VIN1 = 5 V USB, Schwelle ≈ 4,3 V: R_oben 330 kΩ, R_unten 100 kΩ (PR1-Leckstrom max. 0,1 µA). PR1 max. 5,5 V.
- MODE-Logik: high ≥ 1 V, low ≤ 0,35 V.
- Umschaltung break-before-make (Ausgangseinbruch für t_SW → C_OUT abhängig von Last); Softstart nur, wenn VOUT < 1 V.
- C_IN: 1 µF je Eingang „in den meisten Fällen ausreichend“; C_OUT ≥ 0,1 µF (für linearen Softstart); Beispiel im Datenblatt: 100 µF am Ausgang → 294 mA Einschaltstrom bei 5 V.
- ST: V_OL 0,1 V bei 1 mA, Pull-up nötig (Datenblatt-Test mit 10 kΩ).

## TI TPS63802DLAR – Buck-Boost (VSON-HR-10, 2 × 3 mm), `tps63802.pdf` (SLVSEU9D)

| Pin | Name | Funktion |
|---|---|---|
| 1 | EN | Enable, high = an; nicht offen lassen |
| 2 | MODE | low = Power-Save (PFM/PWM), high = Forced PWM; nicht offen lassen |
| 3 | AGND | Analogmasse |
| 4 | FB | Feedback |
| 5 | PG | Power-Good, Open-Drain |
| 6 | VOUT | Ausgang |
| 7 | L2 | Induktivität (Ausgangsseite) |
| 8 | GND | Leistungsmasse |
| 9 | L1 | Induktivität (Eingangsseite) |
| 10 | VIN | Eingang |

- VIN 1,3–5,5 V (Start erst ab > 1,8 V), VOUT 1,8–5,2 V, 2 A bei VIN ≥ 2,3 V / VOUT 3,3 V.
- **FB-Teiler:** V_FB = 500 mV, **R1 = R2 · (VOUT / V_FB − 1)**, R2 (FB→GND) ≤ 100 kΩ. Für **3,3 V: R1 = 511 kΩ, R2 = 91 kΩ** (Tabelle 10-5).
- PG: hochohmig ab 95 % VOUT, low unter 90 %; sinkt max. 1 mA; Pull-up an Schiene < 5,5 V; unbenutzt offen lassen.
- **L: 0,47 µH**, z. B. Coilcraft XFL4015-471ME (I_sat 5,4 A, 7,6 mΩ, 4×4×2) oder Toko DFE201612E (I_sat 5,5 A, 26 mΩ, 2,0×1,6×1,2). I_sat ≥ 1,2 × I_peak (Gl. 2).
- C_IN 10 µF (X5R/X7R, z. B. GRM188R60J106ME84), C_OUT 1 × 22 µF für VOUT ≤ 3,6 V (2 × 22 µF darüber), effektiv nach DC-Bias beachten.
- **EN an VIN:** ja – die Typical Application (Bild 10-1) verbindet EN mit VIN. MODE: für niedrigen Ruhestrom an GND (Power-Save), für konstante Frequenz an VIN (Forced PWM).
- Typ. Applikation 3,3 V: R3 = 100 kΩ Pull-up am PG.

## Silergy SY6280AAC – Stromlimit-Lastschalter (SOT-23-5), `sy6280aac_C55136.pdf`

| Pin | Name | Funktion |
|---|---|---|
| 1 | OUT | Ausgang |
| 2 | GND | Masse |
| 3 | ISET | R_SET nach GND: **I_lim (A) = 6800 / R_SET (Ω)** |
| 4 | EN | **active high**, nicht offen lassen |
| 5 | IN | Eingang |

- **Kein Fault-Flag-Pin** – nur ISET.
- VIN 2,4–5,5 V (abs. max. 6 V), R_on 80 mΩ typ., I_lim einstellbar 0,4…2 A (R_SET 6,8 kΩ → 1 A, ±25 %); bei Kurzschluss Foldback auf 50 %, Übertemperatur-Abschaltung 130 °C, Neustart bei 110 °C.
- **OUT > IN im Aus-Zustand:** erlaubt, keine Body-Diode, Rückstrom wird blockiert. Achtung: Ausgang wird im Aus-Zustand aktiv entladen (R_DIS).
- C_IN 10 µF keramisch „strongly recommended“.

## MICRONE ME6211C18M5G-N – LDO 1,8 V (SOT-23-5), `me6211_C82942.pdf` (Familiendatenblatt)

| Pin | Name |
|---|---|
| 1 | VIN |
| 2 | VSS (GND) |
| 3 | CE |
| 4 | NC |
| 5 | VOUT |

- **Bestätigt: 1 = VIN, 2 = GND, 3 = CE, 4 = NC, 5 = VOUT.** CE high ≥ 1,0 V, low ≤ 0,5 V; I_max 300 mA (bei VIN = VOUT + 1 V); C_IN = C_L = 1 µF im Testaufbau.

## TI SN74LVC125A (PW, TSSOP-14), `sn74lvc125a.pdf` (SCAS290T)

| Pin | Name | Pin | Name |
|---|---|---|---|
| 1 | 1OE̅ | 8 | 3Y |
| 2 | 1A | 9 | 3A |
| 3 | 1Y | 10 | 3OE̅ |
| 4 | 2OE̅ | 11 | 4Y |
| 5 | 2A | 12 | 4A |
| 6 | 2Y | 13 | 4OE̅ |
| 7 | GND | 14 | VCC |

OE̅ active low (low = Ausgang aktiv). VCC und Eingänge bis 6,5 V abs. max. (5-V-tolerante Eingänge).

## TI SN74AHCT1G125 (DBV/DCK, 5 Pins), `sn74ahct1g125.pdf`

| Pin | Name |
|---|---|
| 1 | OE̅ |
| 2 | A |
| 3 | GND |
| 4 | Y |
| 5 | VCC |

VCC 4,5–5,5 V, TTL-Eingang V_IH 2 V / V_IL 0,8 V → laut Datenblatt ideal zum Hochsetzen 3,3 V → 5 V (für SK6812-DIN).

## Espressif ESP32-S3-MINI-1-N4R2, `esp32-s3-mini-1_datasheet_en.pdf` (v1.7)

| Pad | Name | Pad | Name | Pad | Name |
|---|---|---|---|---|---|
| 1, 2 | GND | 17 | IO13 | 32 | IO36 |
| 3 | 3V3 | 18 | IO14 | 33 | IO37 |
| 4 | IO0 | 19 | IO15 | 34 | IO38 |
| 5 | IO1 | 20 | IO16 | 35 | IO39 (MTCK) |
| 6 | IO2 | 21 | IO17 | 36 | IO40 (MTDO) |
| 7 | IO3 | 22 | IO18 | 37 | IO41 (MTDI) |
| 8 | IO4 | 23 | IO19 (USB_D−) | 38 | IO42 (MTMS) |
| 9 | IO5 | 24 | IO20 (USB_D+) | 39 | TXD0 (GPIO43) |
| 10 | IO6 | 25 | IO21 | 40 | RXD0 (GPIO44) |
| 11 | IO7 | 26 | IO26 | 41 | IO45 |
| 12 | IO8 | 27 | IO47 | 42, 43 | GND |
| 13 | IO9 | 28 | IO33 | 44 | IO46 |
| 14 | IO10 | 29 | IO34 | 45 | EN |
| 15 | IO11 | 30 | IO48 | 46–65 | GND |
| 16 | IO12 | 31 | IO35 | | |

- **N4R2:** „IO26 connects to the embedded PSRAM and is not available for other uses“ → **Pad 26 (GPIO26) nicht nutzbar.** (IO33–IO37 bleiben bei Quad-PSRAM frei; laut Fußnote bestimmt ein eFuse-Bit die Default-Funktion von Pad 28/29 und 31–33.)
- **Strapping-Pins:** GPIO0 (Boot-Modus, weak pull-up, 1), GPIO46 (Boot-Modus + ROM-Ausgabe, weak pull-down, 0), GPIO45 (VDD_SPI, weak pull-down, 0), GPIO3 (JTAG-Quelle, floating).
- EN: high = an, nicht offen lassen.

## Kailh Choc V1 CPG135001D01 (LCSC C400229), `kailh_choc_cpg135001d01_C400229.pdf`

- SPST, Push-on; Pins 1 und 2 = Schalterkontakte (keine LED im Schalter; die LED kommt separat darunter).
- Rating 12 V AC/DC max., 10 mA max.; Kontaktwiderstand ≤ 200 mΩ; Prellen ≤ 5 ms.
- Footprint `omniprobe_lcsc:KEY-TH_CPG135001D0X`: Pads 1 (−2,5/−1,05), 2 (+2,5/+1,05), mittlerer Zapfen Ø 3,5 bei (−2,5/+4,85) = Schaltermitte, Seitenzapfen Ø 2,0 bei (−8,0/+4,85) und (+3,0/+4,85); Körper 15 × 15 mm, 8 mm über LP, 3 mm Pins darunter.

## OPSCO SK6812MINI-E (LCSC C5149201), `sk6812mini-e_C5149201.pdf`

| Pin | Name |
|---|---|
| 1 | GND |
| 2 | DIN |
| 3 | VDD |
| 4 | DOUT |

- **VDD 3,7–5,5 V** – bei 3,3 V außerhalb der Spezifikation → mit 5 V versorgen und DIN per SN74AHCT1G125 auf 5-V-Pegel heben.
- 12 mA je Farbe, Gehäuse 3,2 × 2,8 × 1,78 mm, Reverse-Mount (Platinenausschnitt nötig, im EasyEDA-Footprint fehlt Edge.Cuts).

## Huaneng MLT-8530 (LCSC C94599), `mlt-8530_C94599.pdf`

- Elektromagnetischer SMD-Summer: **Nennspannung 3,6 V₀-p** (Betrieb 2,5–4,5 V₀-p), **Strom max. 95 mA** (2700 Hz, 50 % Rechteck, 5 V₀-p), **Resonanz 2700 Hz**, Spule 16 ± 3 Ω, ≥ 80 dB in 10 cm.
- Treiber laut Datenblatt: Transistor, Rechteck 50 % bei Resonanzfrequenz (Freilaufdiode üblich).
- Pins: Datenblatt nennt „3 soldering pads“ (nur als Zeichnung, nicht als Text auswertbar). EasyEDA-Symbol: Pin 1 = „+“, Pins 2/3/4 ohne Namen; Footprint hat 4 Pads 2,4 × 2,4 bei (±3,6/±3,6). Welches Pad „−“ ist, vor dem Layout an der Zeichnung prüfen.

## Display 1,83″ 240 × 284 ST7789P3 (Touch)

Kein Datenblatt im Repo `C:\repos\omniprobe` (einzige PDF: `hardware/exports/omniprobe_schematic.pdf`).
