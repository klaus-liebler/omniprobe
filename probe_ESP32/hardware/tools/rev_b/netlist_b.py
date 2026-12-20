"""Rev B: model_b.PARTS -> build/netlist_b.json (pin number -> net, via the schematic symbols).

usage: python netlist_b.py <symbol dir> <out.json>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import libsym

libsym.SYMDIR = sys.argv[1]
import schkit
import model_b as model

here = os.path.dirname(os.path.abspath(__file__))
schkit.PROJLIB = os.path.abspath(os.path.join(here, "..", "..", "kicad", "omniprobe.kicad_sym"))

out = {}
for prt in model.PARTS:
    _, pins = schkit.load(prt["lib"])
    nets = schkit.resolve(prt, pins)
    names = {}
    for p in pins:
        names.setdefault(p["name"], nets[p["num"]])
    fp = prt["fp"]
    if fp == "Package_SO:VSSOP-10_3x3mm_P0.5mm":
        fp = "Package_SO:MSOP-10_3x3mm_P0.5mm"   # KiCad 10 name for the INA226 DGS land pattern
    out[prt["ref"]] = dict(fp=fp, value=prt["value"], group=prt["group"], num=nets, name=names,
                           lcsc=prt.get("lcsc", ""), dnp=bool(prt.get("dnp")))
json.dump(out, open(sys.argv[2], "w"), indent=1, sort_keys=True)
print("parts:", len(out))
