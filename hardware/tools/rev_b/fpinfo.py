"""Print courtyard bbox (mm, rot 0, relative to footprint origin) and height hint of all Rev B footprints."""
import json
import os
import sys

import pcbnew

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
LCSC = os.path.join(ROOT, "kicad", "lib", "omniprobe_lcsc.pretty")


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    path = LCSC if lib == "omniprobe_lcsc" else os.path.join(STOCK, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit("footprint not found " + fpid)
    return fp


def cy_bbox(fp):
    b = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            sh = fp.GetCourtyard(layer)
        except Exception:
            sh = None
        if sh is not None and sh.OutlineCount():
            bb = sh.BBox()
            b = bb if b is None else b.Merge(bb) or b
    if b is None:
        b = fp.GetBoundingBox(False)
    return (pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))


if __name__ == "__main__":
    nl = json.load(open(os.path.join(ROOT, "build", "netlist_b.json")))
    seen = {}
    for ref, d in sorted(nl.items()):
        if d["fp"] in seen:
            continue
        fp = load_fp(d["fp"])
        fp.BuildCourtyardCaches() if hasattr(fp, "BuildCourtyardCaches") else None
        seen[d["fp"]] = cy_bbox(fp)
        x0, y0, x1, y1 = seen[d["fp"]]
        print("%-6s %-70s x %.2f..%.2f (%.2f) y %.2f..%.2f (%.2f)" % (ref, d["fp"], x0, x1, x1 - x0, y0, y1, y1 - y0))
