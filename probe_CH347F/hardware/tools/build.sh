#!/bin/sh
# Schaltplan erzeugen, pruefen und als PDF ausgeben. Nur solange der Plan nicht von Hand in KiCad bearbeitet wurde!
set -e
cd "$(dirname "$0")"
KC="${KICAD_CLI:-/c/Program Files/KiCad/10.0/bin/kicad-cli.exe}"
# Optional anderes Ziel neben ../kicad, z.B. ./build.sh ../stage, solange das Projekt in KiCad offen ist
DST="${1:-../kicad}"
if ls "$DST"/~*.lck >/dev/null 2>&1; then echo "Projekt ist in KiCad offen, Abbruch"; exit 1; fi
if [ "$DST" != ../kicad ]; then mkdir -p "$DST"; cp -r ../kicad/*.kicad_pro ../kicad/*-lib-table ../kicad/lib "$DST/"; fi
python gen_sch.py "$DST"
cd "$DST"; mkdir -p ../build ../docs
"$KC" sch upgrade omniprobe_ch347.kicad_sch >/dev/null
"$KC" sym upgrade omniprobe_ch347.kicad_sym >/dev/null
# Parallel, aber jeder Lauf auf eigener Kopie: kicad-cli schreibt sonst gleichzeitig in dieselbe .kicad_pro
for j in erc pdf net; do rm -rf "../build/$j"; mkdir -p "../build/$j"; cp -r *.kicad_pro *.kicad_sch *.kicad_sym *-lib-table lib "../build/$j/"; done
"$KC" sch erc --severity-all -o ../build/erc.rpt ../build/erc/omniprobe_ch347.kicad_sch >/dev/null & A=$!
"$KC" sch export pdf -o ../docs/schaltplan.pdf ../build/pdf/omniprobe_ch347.kicad_sch >/dev/null & B=$!
"$KC" sch export netlist --format kicadxml -o ../build/netlist.xml ../build/net/omniprobe_ch347.kicad_sch >/dev/null & C=$!
wait $A; wait $B; wait $C
grep 'ERC messages' ../build/erc.rpt
python ../tools/check_sch.py ../build/netlist.xml
