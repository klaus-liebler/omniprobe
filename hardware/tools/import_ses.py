"""Import a Specctra SES (from Freerouting) into a KiCad board without the GUI.

usage: python3 import_ses.py in.kicad_pcb routes.ses out.kicad_pcb
"""
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import find, findall, parse

src, ses, dst = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
tree = parse(open(ses).read())[0]
routes = find(tree, "routes")
res = find(routes, "resolution")
unit, div = str(res[1]), float(res[2])
scale_nm = {"um": 1000.0, "mm": 1e6, "mil": 25400.0, "inch": 25.4e6}[unit] / div

LAYERS = {}
for lid in range(pcbnew.PCB_LAYER_ID_COUNT):
    if pcbnew.IsCopperLayer(lid):
        LAYERS[b.GetLayerName(lid)] = lid
        LAYERS[pcbnew.LayerName(lid)] = lid


def P(x, y):
    return pcbnew.VECTOR2I(int(round(float(x) * scale_nm)), int(round(-float(y) * scale_nm)))


# via padstacks: name -> (diameter, drill) parsed from KiCad naming "Via[0-3]_600:300_um"
def via_dims(name):
    m = re.search(r"_(\d+):(\d+)_um", name)
    return int(m.group(1)) * 1000, int(m.group(2)) * 1000


ntrack = nvia = 0
for netitem in findall(find(routes, "network_out"), "net"):
    name = netitem[1]
    net = b.FindNet(name)
    if net is None:
        print("unknown net", name)
        continue
    for w in findall(netitem, "wire"):
        path = find(w, "path")
        layer = LAYERS[str(path[1])]
        width = int(round(float(path[2]) * scale_nm))
        pts = path[3:]
        for i in range(0, len(pts) - 2, 2):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(P(pts[i], pts[i + 1]))
            t.SetEnd(P(pts[i + 2], pts[i + 3]))
            t.SetWidth(width)
            t.SetLayer(layer)
            t.SetNet(net)
            b.Add(t)
            ntrack += 1
    for v in findall(netitem, "via"):
        d, drill = via_dims(str(v[1]))
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(P(v[2], v[3]))
        via.SetWidth(d)
        via.SetDrill(drill)
        via.SetNet(net)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        b.Add(via)
        nvia += 1
b.Save(dst)
print("tracks", ntrack, "vias", nvia, "->", dst)
