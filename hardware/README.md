# OmniProbe – Hardware Rev A

ARM-CMSIS-DAP- und ESP32-Debugger mit kleinem Logikanalysator auf Basis ESP32-S3 (KiCad 7, lässt sich in KiCad 8/9 öffnen).

Status: Schaltplan und Layout fertig, 4 Lagen, 92 × 60 mm, vollständig geroutet (Freerouting), DRC: 0 offene Verbindungen, 0 Abstandsfehler. Verbleibend sind nur Siebdruck-Hinweise.

## Inhalt

| Pfad | Inhalt |
|---|---|
| `kicad/omniprobe.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad-Projekt (Schaltplan A2, Platine 4 Lagen) |
| `kicad/omniprobe.kicad_sym` + `sym-lib-table` | Projekt-Symbol (TPS2051C mit OUT als passive, für Parallelschaltung) |
| `docs/pinout.md` | **Verbindliches GPIO-Pinout und Stecker-Pinouts** |
| `exports/` | Schaltplan-PDF, Gerber + Bohrdaten (ZIP), Bestückungsdaten (pos.csv), Stückliste (CSV), STEP, Renderbilder, `MECHANICAL.md` / `omniprobe_mechanical.json` für das Gehäuse |
| `tools/` | Generator-Skripte: `model.py` (Bauteile + Netze), `placement.py`, `gen_sch.py`, `gen_pcb.py`, `route.py` (DSN-Export), `import_ses.py`, `finish.py` (GND-Fanout, Flächen, Stitching), `drc.py`, `check_net.py`, `build_all.sh` (komplette Pipeline) |

Schaltplan und Platine werden aus `tools/model.py` erzeugt; die Platine ist über die Symbol-UUIDs mit dem
Schaltplan verknüpft („Platine aus Schaltplan aktualisieren“ funktioniert). Wer lieber in KiCad weiterarbeitet,
kann die Skripte ignorieren.

```
cd omniprobe-hw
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

1. **Display-Modul**: Annahme 1,47" 172×320 ST7789 mit 8-pol Leiste (GND VCC SCL SDA RES DC CS BLK).
   Die Pinreihenfolge variiert je nach Händler und muss vor der Bestellung mit dem konkreten Modul abgeglichen werden.
   Bauteile unter dem Display sind flach (SMD); der Umriss steht auf Dwgs.User.
2. Footprint für STDC14: generische 2×7 1,27-mm-SMD-Stiftleiste (passt für Samtec FTSH-107-01-L-DV-K, ohne Kodierung).
3. Siebdruck: einige Referenzen überlappen sich bzw. liegen auf Pads (DRC-Warnungen). Vor der Bestellung in KiCad kurz aufräumen.
4. Antenne: Die Sperrfläche oben links (34 × 6 mm) frei halten, auch im Gehäuse kein Metall in der Nähe.
5. JLCPCB-taugliche Regeln: 0,127 mm Leiterbahn/Abstand, Via 0,3/0,6 mm, 4 Lagen (In1 = GND-Fläche).
