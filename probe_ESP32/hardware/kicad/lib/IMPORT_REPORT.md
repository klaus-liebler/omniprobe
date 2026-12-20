# OmniProbe Rev B – LCSC/EasyEDA-Bibliotheksimport

Stand: 2026-11-30, Rechner protzklotz, `C:\repos\omniprobe`, Branch `main` (nichts committet).

## 1. Repo und KiCad

- KiCad-Projekt: `hardware/kicad/omniprobe.kicad_pro` (+ `.kicad_sch`, `.kicad_pcb`).
- Bestehende projektlokale Bibliotheken (Konvention „neben dem Projekt“):
  `OmniProbe.pretty`, `OmniProbe.3dshapes`, `omniprobe.kicad_sym`, `fp-lib-table`, `sym-lib-table` (alles `${KIPRJMOD}`-relativ).
- Neue Bibliothek: `hardware/kicad/lib/omniprobe_lcsc.{kicad_sym,pretty,3dshapes}`, Nickname `omniprobe_lcsc`,
  in `fp-lib-table` und `sym-lib-table` als `${KIPRJMOD}/lib/omniprobe_lcsc.*` eingetragen.
- KiCad 10.0.0 (`C:\Program Files\KiCad\10.0`), Stock-Footprints: `C:\Program Files\KiCad\10.0\share\kicad\footprints`, 3D: `...\share\kicad\3dmodels` (nur `.step`).
- Werkzeug: `easyeda2kicad` 1.0.1 in `C:\repos\omniprobe\.venv-tools` (`.venv-tools/` und `.easyeda_cache/` in `.gitignore` ergänzt).
- Aufruf: `easyeda2kicad --full --lcsc_id=<ID> --output C:/repos/omniprobe/hardware/kicad/lib/omniprobe_lcsc --overwrite --project-relative` (cwd `hardware/kicad`). `--output` muss absolut sein, sonst bricht `--project-relative` ab.
- Prüfung: `kicad-cli fp upgrade` lädt alle 15 Footprints, `kicad-cli sym upgrade` alle 15 Symbole fehlerfrei. Die Dateien liegen noch im alten easyeda2kicad-Format (`(module …)`, Symbol-Version 20211014); KiCad 10 liest sie und konvertiert beim Speichern.

## 2. KiCad-10-Stockbibliothek

| Bauteil | Stock-Footprint | 3D |
|---|---|---|
| 1,27-mm-SMD-**Box**header 2x03/05/07 | **nicht vorhanden** (nur Tag-Connect-Footprints in `Connector.pretty`, kein Samtec FTSH/CNC 3220) | – |
| 1,27-mm-Stiftleiste SMD | `Connector_PinHeader_1.27mm:PinHeader_2x03/2x05/2x07_P1.27mm_Vertical_SMD` | step |
| 1,27-mm-Buchse SMD | `Connector_PinSocket_1.27mm:PinSocket_2x03/2x05/2x07_P1.27mm_Vertical_SMD` | step |
| ESP32-S3-MINI-1 | **nicht vorhanden** (nur S2-MINI-1, S3-WROOM-1/1U/2, C6-MINI-1) | – |
| TPS2116 (DRL) | `Package_TO_SOT_SMD:SOT-583-8` | step |
| TPS63802 (DLA, VSON-HR-10 2x3) | kein passender Footprint (nur `Texas_VSON-HR-8_1.5x2mm`, `Texas_S-PVSON-N10`) | – |
| SY6280 | `Package_TO_SOT_SMD:SOT-23-5` | step |
| JST SM03B/SM04B-SRSS-TB | `Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal`, `…SM04B…_1x04-1MP…` | step |
| USB-C HRO TYPE-C-31-M-12 | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` | **fehlt** (Referenz vorhanden, Datei nicht installiert) |
| FPC 18p 0,5 mm | `Connector_FFC-FPC:Hirose_FH12-18S-0.5SH_1x18-1MP_P0.50mm_Horizontal` (+ Amphenol F32Q/F32R, TE 1-1734839-8) | step (Hirose) |
| IDC 2x03 2,54 mm | `Connector_IDC:IDC-Header_2x03_P2.54mm_Vertical` (+ `_SMD`) | step |

## 3. Import je LCSC-ID

EasyEDA-API lieferte nach 3 Abrufen HTTP 403 (Rate-Limit); mit Backoff-Retry kamen alle bis auf eine ID durch.
Alle Footprints verweisen auf `${KIPRJMOD}/lib/omniprobe_lcsc.3dshapes/<name>.wrl`, Offset 0/0/0, Rotation 0/0/0; zu jedem WRL gibt es ein STEP.

| LCSC | Teil | Ergebnis | Symbol | Footprint | 3D |
|---|---|---|---|---|---|
| C42455944 | hanxia JN1.27 2x7 | ok | HXJN1.27-2X7TPH4.9 | IDC-SMD_14P-P1.27_HXJN1.27-14P | wrl+step |
| C42372555 | hanxia JN1.27 2x5 | ok | HXJN1.27-2X5TPH4.9 | IDC-SMD_10P-P1.27-3220-10-0300-00 | wrl+step |
| C42372553 | hanxia JN1.27 2x3 | ok | HXJN1.27-2X3TPH4.9 | CONN-SMD_6P-P1.27-LS5.8 | wrl+step |
| C3013941 | ESP32-S3-MINI-1-N4R2 | ok | ESP32-S3-MINI-1-N4R2 | BULETM-SMD_ESP32-S3-MINI-1-N8 (73 Pads) | wrl+step |
| C262666 | JUSHUO AFC01-S18FCA-00 | ok | AFC01-S18FCA-00 | FPC-SMD_18P-P0.50_JS_AFC01-S18FCA-00 (20 Pads) | wrl+step |
| C19191551 | ROCPU TPB01-142L4 | ok | TPB01-142L4_C19191551 | SW-TH_TPB01-142LX | wrl+step |
| C393942 | SHOU HAN TS24CA | ok | TS24CA | SW-SMD_2P-TS24CA | wrl+step |
| C94599 | Huaneng MLT-8530 | ok | MLT-8530 | BUZ-SMD_4P-L8.5-W8.5-P8.50-BR | BUZ-SMD_4P-L8.5-W8.5-H3.0 wrl+step |
| C7430445 | Megastar ZX-SH1.0-3PWT | ok | ZX-SH1.0-3PWT | CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT | wrl+step |
| C160404 | JST SM04B-SRSS-TB | ok | SM04B-SRSS-TB | CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN | CONN-SMD_SR1.00-WS-4P wrl+step |
| C3235557 | TPS2116DRLR | ok | TPS2116DRLR | SOT-583-8_L2.1-W1.6-P0.50-LS1.6-BL | wrl+step |
| C2845237 | TPS63802DLAR | ok | TPS63802DLAR | VSON-10_L3.0-W2.0-P0.50-TL | wrl+step |
| C55136 | SY6280AAC | ok | SY6280AAC | SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL | SOT-23-5_L2.9-W1.6-H1.1-LS2.8-P0.95 wrl+step |
| C601936 | JILN 2x3 2,54 Box | ok | 321006SG0ABK00A01 | IDC-TH_321006SG0ABK00A01 (THT) | wrl+step |
| C165948 | TYPE-C-31-M-12 | ok | TYPE-C-31-M-12 | USB-C_SMD-TYPE-C-31-M-12_1 (18 Pads) | wrl+step |
| C7588645 | CR4020-R47N | **fehlgeschlagen** | – | – | – |

C7588645: API antwortet `{'success': False, 'code': 404, 'message': 'Component not found'}` – bei EasyEDA gibt es für diese ID keine CAD-Daten. Alternative: anderes 4x4-mm-Induktivitäts-Footprint (z. B. Stock `Inductor_SMD:L_Changjiang_FNR4020S`, `L_Sunlord_SWPA4020S` oder `L_Cenker_CKCS4020` – vor Verwendung gegen Datenblatt prüfen) oder anderes LCSC-Teil mit EasyEDA-Daten.

Nebenbefund: easyeda2kicad konnte den API-Cache wegen Windows-Codepage (`charmap`) nicht schreiben – nur Warnung, ohne Auswirkung.

## 4. Detailanalyse

Koordinaten in mm, Footprint-Ursprung = Mitte, KiCad-y nach unten. Höhe aus WRL-Bounding-Box (WRL-Einheit 2,54 mm, umgerechnet), z = 0 ist Leiterplattenoberseite.

### Box-Header hanxia JN1.27 (alle SMD, 2 Reihen, Pitch 1,27 mm)

| | 2x7 C42455944 | 2x5 C42372555 | 2x3 C42372553 |
|---|---|---|---|
| Pads | 14 | 10 | 6 |
| Padgröße | 0,74 x 2,50 | 0,65 x 2,77 | 0,74 x 2,50 |
| Padmitten x | -3,81…+3,81 | -2,54…+2,54 | -1,27…+1,27 |
| Padmitten y | ±2,00 | ±2,02 | ±2,00 |
| Kupfer gesamt | x ±4,18, y ±3,25 | x ±2,865, y ±3,405 | x ±1,64, y ±3,25 |
| Silk-Körper | ±7,60 x ±2,50 | ±6,48 x ±2,54 | ±5,05 x ±2,50 |
| Courtyard | ±7,59 x ±2,50 | ±6,35 x ±2,50 | ±5,05 x ±2,50 |
| 3D-Körper (WRL) | 15,20 x 5,80 | 12,70 x 5,50 | 10,11 x 5,80 |
| Höhe über LP (WRL) | 5,20 | 5,20 | 5,20 |
| Modell-Offset/Rot. | 0/0/0, 0/0/0 | 0/0/0, 0/0/0 | 0/0/0, 0/0/0 |

- Pinnummerierung: Pin 1 bei (-x, **+y**), ungerade Pins in der Reihe y = +2, gerade in y = -2 (Pin 1 unten links in Draufsicht). Kodierschlitz/Pin-1-Markierung (Silk-Punkt/Dreieck) unten links.
- Teilebezeichnung „H4.9“ = 4,9 mm Gehäusehöhe; WRL zeigt 5,2 mm (inkl. Pin-/Padanteil). STEP-Boxen enthalten Konstruktionspunkte (z -0,3…5,1) und sind ungenauer.
- **Courtyard zu klein**: in y nur ±2,5 mm, die Pads reichen bis ±3,25 / ±3,405 mm und der Körper bis ±2,9 mm. Vor dem Platzieren Courtyard auf ca. ±3,6 mm (y) vergrößern, sonst greift die DRC-Abstandsprüfung nicht.
- Das **STEP** des 2x5 (C42372555) ist nicht zentriert (x 0…12,7, y -0,2…5,3); der Footprint verweist auf das WRL, das passt. Wer auf `.step` umstellt (für MCAD-Export), braucht dort Offset ca. (-6,35, -2,55 [Vorzeichen prüfen]).

### ROCPU TPB01-142L4 (C19191551), THT-Taster mit LED

- 6 Pads THT rund 1,6 mm, Bohrung 1,0 mm, plus ein unbenanntes Loch (-2,54 / 0), 1,0/1,0 mm, als *plated* `thru_hole` ohne Nummer angelegt (vermutlich Positionierstift → besser `np_thru_hole`).
- Pads: 1 (-2,54/-2,54), 2 (-2,54/+2,54), 3 (+2,54/-2,54), 4 (+2,54/+2,54), **L1 (0/-2,70) = LED „+“ (Anode)**, **L2 (0/+2,70) = LED „−“ (Kathode)**.
- Symbol: Pins 1–4 Schalter (Symbol zeigt nur die Nummern; welche Paare intern verbunden sind, muss das Datenblatt klären – üblich: je zwei gegenüberliegende Pins gleich), L1 „+“, L2 „−“.
- Padmitten x ±2,54, y ±2,70; Kupfer x ±3,34, y ±3,50.
- Silk ±5,5 x ±5,5, Courtyard ±5,55 x ±5,80; 3D-Körper 11,1 x 11,6 mm.
- **Höhe**: WRL z -5,0…+10,8 mm → 10,8 mm über LP (inkl. Kappe), Pins 5,0 mm unter LP-Oberseite.
- Modell-Offset 0/0/0, Rotation 0/0/0.

### SHOU HAN TS24CA (C393942), seitlicher SMD-Taster

- Pads 1 (-1,70/+0,97) und 2 (+1,70/+0,97): SMD rechteckig 0,6 x 1,2 (Rotation 180°) = Schaltkontakte.
- Pads 3 (+2,12/-0,97) und 4 (-2,12/-0,97): SMD Custom-Polygone (ca. 1,05 x 1,3, L-förmig) = Halte-/Gehäuselaschen (Symbol hat Pins 1–4 ohne Namen).
- Zwei unbenannte Löcher (±0,85/-0,32), 0,7/0,7 mm, als *plated* `thru_hole` (vermutlich Positionierzapfen → besser `np_thru_hole`).
- Kupfer x ±2,12, y -0,97…+1,57; Silk x ±2,28, y -2,43…+1,07; Courtyard x -2,28…+2,27, y -2,55…+1,12.
- 3D (WRL): 4,7 x 3,63 mm, z -0,4…+1,77 mm (Höhe 1,77 mm über LP); Betätiger ragt nach -y (Platinenkante).
- Modell-Offset 0/0/0, Rotation 0/0/0.

### Weitere Footprints (Kurzdaten)

| Footprint | Pads | Courtyard (mm) | 3D-Körper (WRL) |
|---|---|---|---|
| BULETM-SMD_ESP32-S3-MINI-1-N8 | 73 | x ±7,7, y -12,78…+7,72 | 15,4 x 20,5, H 2,42 |
| FPC-SMD_18P-P0.50_JS_AFC01-S18FCA-00 | 18 + 2 MP | x ±6,7, y -0,98…+4,37 | 13,4 x 6,1, H 2,02 |
| CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT | 3 + 2 MP | x ±2,67, y -1,6…+2,7 | 5,36 x 5,05, H 3,14 |
| CONN-SMD_4P-P1.00_SM04B-SRSS-TB-LF-SN | 4 + 2 MP | x ±3,0, y -1,78…+2,47 | – |
| IDC-TH_321006SG0ABK00A01 | 6 THT | x ±7,67, y ±4,65 | 15,22 x 8,9, H 9,0 |
| SOT-583-8_L2.1-W1.6-P0.50-LS1.6-BL | 8 | ±1,05 x ±0,6 | H 0,585 |
| VSON-10_L3.0-W2.0-P0.50-TL | 10 (kein EP) | x -0,93…+1,07, y ±1,5 | 2,0 x 3,0, H 0,95 |
| SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL | 5 | ±1,45 x ±0,78 | – |
| USB-C_SMD-TYPE-C-31-M-12_1 | 18 | x ±4,47, y -2,26…+5,09 | 8,94 x 7,9, z -0,85…+3,25 |
| BUZ-SMD_4P-L8.5-W8.5-P8.50-BR | 4 | ±4,25 x ±4,25 | – |

Allgemein: Die EasyEDA-„Courtyards“ sind meist nur die Körperkontur und schließen die Pads nicht ein (z. B. SOT-23-5, SOT-583, Box-Header). Vor dem Layout prüfen bzw. vergrößern. Unbenannte Montagelöcher sind teils als durchkontaktierte Löcher angelegt.

## 5. Nachträge (Taster/LED-Auswahl)

| LCSC | Teil | Symbol | Footprint | Bemerkung |
|---|---|---|---|---|
| C400229 | Kailh Choc V1 CPG135001D01 | CPG135001D01 | KEY-TH_CPG135001D0X | Ursprung ≠ Schaltermitte; Mitte (Ø-3,5-Zapfen) bei (−2,5/+4,85); Körper 15 × 15, H 8 mm, Pins 3 mm unter LP |
| C5149201 | SK6812MINI-E | SK6812MINI-E_C5149201 | LED-SMD_4P-L3.2-W2.8-LS5.9_SK6812MINI-E | Pads 1,7 × 0,8 bei (±2,70/±0,73); **Platinenausschnitt (Edge.Cuts ≈ 3,2 × 2,8) fehlt** |
| C965555 | WS2812B-2020 | WS2812B-2020 | LED-SMD_4P-L2.0-W2.0-TL_WS2812B-2020 | nach Auswahl Choc + SK6812MINI-E nicht mehr benötigt |
| C2858608 | Panasonic EVPADK04K | EVPADK04K | SW-SMD_6P-L10.2-W9.8-P1.60-TL | nach Auswahl nicht mehr benötigt |

## 6. Nachbearbeitung (2026-11-30)

- Courtyards der Box-Header neu (Pads bzw. Körper + 0,25 mm, auf 0,05 aufgerundet):
  2x7 `IDC-SMD_14P-P1.27_HXJN1.27-14P` ±7,85 × ±3,50; 2x5 `IDC-SMD_10P-P1.27-3220-10-0300-00` ±6,75 × ±3,70; 2x3 `CONN-SMD_6P-P1.27-LS5.8` ±5,35 × ±3,50.
- `LED-SMD_4P-L3.2-W2.8-LS5.9_SK6812MINI-E`: Edge.Cuts-Ausschnitt 3,40 × 3,00 mm zentriert (Gehäuse 3,2 × 2,8 ± 0,1 laut Datenblatt; die empfohlene Öffnung steht dort nur als Zeichnung, nicht als Text), Courtyard ±3,80 × ±1,75 (umschließt die Pads). Reverse Mount: Footprint auf der Unterseite platzieren (Pads auf B.Cu), LED-Körper ragt durch den Ausschnitt nach oben.
- Alle 19 Footprints mit `kicad-cli fp upgrade` erfolgreich geladen.
