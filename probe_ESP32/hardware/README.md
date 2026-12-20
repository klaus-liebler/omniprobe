# OmniProbe – Hardware Rev A

ARM-CMSIS-DAP- und ESP32-Debugger mit kleinem Logikanalysator auf Basis ESP32-S3 (KiCad 7, lässt sich in KiCad 8/9 öffnen).

Status (2026-11-29): Rev-A-Entwurf. Schaltplan und Layout sind elektrisch vollständig und konsistent
(4 Lagen, 92 × 60 mm, geroutet, DRC: 0 offene Verbindungen, 0 Abstandsfehler). Das Layout ist aber ein
**Vorentwurf**: Das Platzierungskonzept wurde nach dem Routing überarbeitet (siehe unten), Platzierung und
Routing werden deshalb neu gemacht.

## Platzierungsstand 29.11.2026, 22:20 (`tools/replace_rev_a2.py`)

- Display (J13) liegt quer über der Platinenmitte, Modul x 24,5–68,5 / y 11,1–32,06 mm, Leiste links,
  Ecken gerundet (Modul r 1, Glas r 2,5, Sichtbereich r 2). Bild: `docs/placement_2026-11-29.png`.
- BOOT (SW1) und USER (SW3): flache SMD-Taster TL3342 mittig unter der linken und rechten Displayhälfte
  (35,5 / 36,6 und 57,5 / 36,6), RESET (SW2) unten links (20,25 / 55,65). Betätigung über gedruckte Stößel im Deckel.
- LEDs D1 (Status) und D2 (VOUT): 0603 von oben, zwischen den beiden Soft-Keys (44,5 und 48,5 / 36,6),
  gedruckte Lichtleiter im Deckel.
- ARM-JTAG-20 (J3) und JP1 entfernt, LA-Stecker J14 an die rechte Kante.
- Die Bauteile aus dem Tasterbereich (Target-Versorgung, Serienwiderstände, ESD) liegen jetzt unter dem
  Display (Modul 11 mm über der Platine).
- **Routing entfernt**, muss neu gemacht werden (alte Version liegt in der Git-Historie). Zonen bleiben.
- Referenzen/Werte auf dem Siebdruck ausgeblendet. Offen: Stecker-Beschriftung als Knockout-Text,
  IDC-Wannen für die 1,27-mm-Stecker. Gerber, STEP, BOM und PDF in `exports/` sind noch vom alten Stand.

## Stand des Feedbacks vom 29.11.2026

Erledigt:
- Blockschaltbild, Platzierungskonzept und Begründung der Platinengröße: `docs/omniprobe-concept.html`.
- Feedback als Regeln festgehalten (siehe Liste „Offen“), das Pinout in `docs/pinout.md` ist weiterhin gültig.

Offen (noch nicht in Schaltplan/Layout umgesetzt):
- **Schaltplan lesbar machen**: Funktionsblöcke mit Rahmen, lokale Drähte statt nur Labels (Labels nur zwischen
  Blöcken), Power-Symbole, alles im Raster. Angefangen: Baukasten `tools/schkit.py` (Platzierung im 2,54-mm-Raster,
  Drähte mit automatischen Junctions, Power-Symbole, eigene Verbindungsprüfung gegen `model.py`).
  Der Blockaufbau selbst (`gen_sch2.py`) fehlt noch; `kicad/omniprobe.kicad_sch` ist noch der alte, label-basierte Plan.
- **1,27-mm-Stecker als IDC-Wannenstecker** (kodiert, Verpolungsschutz) statt Stiftleisten: STDC14 (J2),
  Cortex-10 (J4), ESP-JTAG (J5), PROG 1,27 (J7). KiCad 7 hat dafür keine Footprints, eigene Footprints nötig.
- ~~ARM-JTAG-20 und JP1 entfallen~~ (erledigt, siehe oben). IO9 (NTRST) ist damit frei, z. B. für einen 5. LA-Kanal.
- ~~Taster~~ (erledigt, siehe oben): BOOT und USER nach Rückentscheidung als flache SMD-Taster mit gedruckten Stößeln, LEDs mit Lichtleitern.
- **Siebdruck**: keine Referenzen und Werte. Nur Stecker beschriften, als ausgesparte Schrift (Knockout) 1,5 mm hoch,
  1,2 mm breit. Normstecker nur mit Namen (z. B. „STDC14“), frei belegte Leisten zusätzlich mit Pinout.
- **Gehäuse**: Um die M3-Löcher sitzen Dome mit 7 mm Durchmesser, Umkreis 3,5 mm um jedes Loch frei von Bauteilen
  halten. Nach Änderungen an Löchern, Steckern, Display oder Platinengröße `exports/omniprobe_mechanical.json`
  aktualisieren (das Gehäuse liest daraus).

## Inhalt

| Pfad | Inhalt |
|---|---|
| `kicad/omniprobe.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad-Projekt (Schaltplan A2, Platine 4 Lagen) |
| `kicad/omniprobe.kicad_sym` + `sym-lib-table` | Projekt-Symbol (TPS2051C mit OUT als passive, für Parallelschaltung) |
| `kicad/OmniProbe.pretty`, `kicad/OmniProbe.3dshapes`, `fp-lib-table` | Projekt-Footprint + STEP des Displaymoduls 1,47" ST7789 (J13), erzeugt von `tools/gen_display_fp.py` |
| `docs/pinout.md` | **Verbindliches GPIO-Pinout und Stecker-Pinouts** |
| `exports/` | Schaltplan-PDF, Gerber + Bohrdaten (ZIP), Bestückungsdaten (pos.csv), Stückliste (CSV), STEP, Renderbilder, `MECHANICAL.md` / `omniprobe_mechanical.json` für das Gehäuse |
| `tools/` | Generator-Skripte: `model.py` (Bauteile + Netze), `placement.py`, `gen_sch.py`, `gen_pcb.py`, `route.py` (DSN-Export), `import_ses.py`, `finish.py` (GND-Fanout, Flächen, Stitching), `drc.py`, `check_net.py`, `build_all.sh` (komplette Pipeline) |

Schaltplan und Platine werden aus `tools/model.py` erzeugt; die Platine ist über die Symbol-UUIDs mit dem
Schaltplan verknüpft („Platine aus Schaltplan aktualisieren“ funktioniert). Wer lieber in KiCad weiterarbeitet,
kann die Skripte ignorieren.

```
cd probe_ESP32/hardware
python3 tools/gen_sch.py kicad && kicad-cli sch export netlist -o build/check.net kicad/omniprobe.kicad_sch
python3 tools/check_net.py build/check.net build/netlist.json     # Schaltplan == Modell?
FREEROUTING_JAR=/pfad/freerouting-1.9.0.jar tools/build_all.sh    # alles inkl. Autorouting + DRC
```

Achtung: `build_all.sh` überschreibt `kicad/omniprobe.kicad_pcb`. Wer das Layout von Hand in KiCad nachbearbeitet, sollte die Skripte danach nicht mehr laufen lassen.

## Architektur

- **MCU** ESP32-S3-WROOM-1-N8R2, natives USB (TinyUSB: CMSIS-DAP v2 + CDC), Antenne bündig an der Oberkante mit Sperrfläche auf allen Lagen.
- **Versorgung** USB-C (5k1 an CC, USBLC6 ESD) → AP2112K-3.3 für das System.
- **Target-Versorgung VOUT**: 5 V direkt aus VBUS oder 3,3 V aus eigenem AP2112K, jeweils über einen
  strombegrenzten Schalter TPS2051C (0,5 A, Kurzschlussabschaltung, Rückstromsperre, FLT-Ausgang).
  Das ist die geforderte eFuse-Funktion; footprint-kompatibel ist TPS2065C für 1 A.
  Dahinter 0,1-Ω-Shunt + INA226 → Spannung/Strom/Leistung des Targets aufs Display.
- **Target-Logik immer 3,3 V**, alle Leitungen über 47 Ω + ESD-Array (ESDA6V1-5SC6) parallel an alle Stecker.
- **VTref** jedes Steckers wird nur gemessen (Teiler 100k/100k an IO1), VOUT liegt nur auf den ESP-Steckern
  (wie bei ESP-Prog) und optional per Lötbrücke JP1 auf ARM-20 Pin 19 (Segger-Konvention).
- **Display** 1,47" ST7789 IPS (172×320) über SPI auf 8-pol Buchsenleiste J13 (das Modul liegt über der Platinenmitte).
- **Logikanalysator**: J14 mit 4 Eingängen (100 Ω + ESD). Die 10 Target-Leitungen kann die Firmware zusätzlich mitlesen.
- **Mechanik**: 4× M3, keine Bauteile auf der Unterseite.

## Stecker

STDC14, ARM-JTAG-20 (Wanne), Cortex-Debug-10, ESP-Prog-JTAG (2×5 1,27), ESP-Prog-PROG 2×3 in 2,54 (Wanne) und 1,27,
Raspberry-Pi-Debug SWD und UART (JST-SH 3-pol), SWD-Stiftleiste im Nucleo-CN4-Pinout, ESP-UART-Stiftleiste,
Qwiic, Logikanalysator-Leiste, USB-C. Pinouts: `docs/pinout.md`.

## Offene Punkte / bitte prüfen

1. **Display-Modul** (festgelegt 29.11.): 1,47" ST7789 172×320, Platine 20,96 × 44 mm, Leiste von vorn gesehen
   BL CS DC RES SDA SCL VDD GND (eckiges Pad = GND = Pin 1). Footprint `OmniProbe:LCD_1.47in_ST7789_172x320_Module_Socket`
   mit Buchsenleiste 8,5 mm, Modulunterseite 11 mm über der Platine, optionale M2-Löcher für Abstandshalter,
   Sichtbereich auf Dwgs.User. Die Platine (`.kicad_pcb`) nutzt noch die alte Buchsenleiste; „Platine aus Schaltplan
   aktualisieren“ tauscht den Footprint beim Neu-Platzieren.
2. Footprint für STDC14: generische 2×7 1,27-mm-SMD-Stiftleiste (passt für Samtec FTSH-107-01-L-DV-K, ohne Kodierung).
3. Siebdruck: einige Referenzen überlappen sich bzw. liegen auf Pads (DRC-Warnungen). Vor der Bestellung in KiCad kurz aufräumen.
4. Antenne: Die Sperrfläche oben links (34 × 6 mm) frei halten, auch im Gehäuse kein Metall in der Nähe.
5. JLCPCB-taugliche Regeln: 0,127 mm Leiterbahn/Abstand, Via 0,3/0,6 mm, 4 Lagen (In1 = GND-Fläche).
