"""Export Specctra DSN for Freerouting (Rev B): In1 = GND plane (not routed), power tracks 0.3 mm for fine-pitch pads.

usage: kicad-python dsn_b.py board.kicad_pcb out.dsn
"""
import re
import sys

import pcbnew

pcb, dsn = sys.argv[1:3]
b = pcbnew.LoadBoard(pcb)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
assert pcbnew.ExportSpecctraDSN(b, dsn)
t = open(dsn).read()
t = re.sub(r"\(layer In1\.GND\s*\(type signal\)", "(layer In1.GND\n      (type power)", t)
t = t.replace("(width 500)", "(width 300)")
open(dsn, "w").write(t)
print("DSN", dsn, "power-layer" if "(type power)" in t else "NO power layer")
