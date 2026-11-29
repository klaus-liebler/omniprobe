"""Export a Specctra DSN for Freerouting (In1 = GND plane, power net class).

usage: python3 route.py in.kicad_pcb x
"""
import os
import re
import subprocess
import sys

import pcbnew

pcb, outpcb = sys.argv[1:3]
passes = sys.argv[3] if len(sys.argv) > 3 else "30"
B = os.path.join(os.path.dirname(os.path.abspath(pcb)), "..", "build")
dsn, ses = os.path.join(B, "ml.dsn"), os.path.join(B, "ml.ses")

b = pcbnew.LoadBoard(pcb)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
assert pcbnew.ExportSpecctraDSN(b, dsn)
t = open(dsn).read()
POWER = ["VBUS", "+3V3", "TGT_3V3", "VOUT_SW", "VOUT"]
m = re.search(r'\(class kicad_default ""(.*?)\(circuit', t, re.S)
keep = [n for n in m.group(1).split() if n not in POWER]
t = t[:m.start(1)] + " " + " ".join(keep) + "\n      " + t[m.end(1):]
t = t.replace("(class Power\n", "(class Power " + " ".join(POWER) + "\n")
t = t.replace("(width 500)", "(width 300)").replace("(clearance 200.1)", "(clearance 150.1)")
# inner layer 1 is the solid GND plane: not used for routing
t = re.sub(r"\(layer GND\n      \(type signal\)", "(layer GND\n      (type power)", t)
open(dsn, "w").write(t)

print("DSN exported:", dsn)
