#!/bin/bash
# Full pipeline: schematic -> PCB -> fanout -> Freerouting -> import -> pours -> DRC
# needs: KiCad 7 python (pcbnew), java, xvfb-run, FREEROUTING_JAR=/path/freerouting-1.9.0.jar
set -e
cd "$(dirname "$0")/.."
mkdir -p build
python3 tools/gen_sch.py kicad
kicad-cli sch export netlist -o build/check.net kicad/omniprobe.kicad_sch >/dev/null
python3 tools/check_net.py build/check.net build/netlist.json
python3 tools/gen_pcb.py build/placed.kicad_pcb
python3 tools/finish.py build/placed.kicad_pcb build/fanned.kicad_pcb fanout
python3 tools/route.py build/fanned.kicad_pcb x
xvfb-run -a java -jar "$FREEROUTING_JAR" -de build/ml.dsn -do build/ml.ses -mp 30 -mt 1 -da > build/fr.log 2>&1
python3 tools/import_ses.py build/fanned.kicad_pcb build/ml.ses build/routed.kicad_pcb
python3 tools/finish.py build/routed.kicad_pcb kicad/omniprobe.kicad_pcb
python3 tools/drc.py kicad/omniprobe.kicad_pcb build/drc.rpt
