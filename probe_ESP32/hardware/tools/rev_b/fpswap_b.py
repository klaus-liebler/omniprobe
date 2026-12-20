"""Replace footprints on the board with the current library version (KiCad's "update from library" equivalent).

usage: kicad-python fpswap_b.py board.kicad_pcb REF [REF ...]
Keeps position, rotation, side, reference/value, schematic link (path, sheet), fields, lock state.
Pad nets are taken over by pad number; new pad numbers without an old counterpart get the net of the
schematic pin with that number (from build/netlist_b_new.json), mapped to the board net name.
Tracks and zones are not touched.
"""
import json
import os
import sys

import pcbnew

pcb, refs = sys.argv[1], sys.argv[2:]
here = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.abspath(os.path.join(here, "..", "..", "kicad", "lib", "omniprobe_lcsc.pretty"))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
nl = json.load(open(os.path.join(here, "..", "..", "build", "netlist_b_new.json")))
b = pcbnew.LoadBoard(pcb)
netnames = {n: b.FindNet(n) for n in []}


def board_net(name):
    for cand in (name, "/" + name):
        n = b.FindNet(cand)
        if n is not None:
            return n
    return None


loaded = {}
for ref in refs:                     # load all library footprints first (SWIG plugin object dies after Remove)
    lib, name = b.FindFootprintByReference(ref).GetFPIDAsString().split(":", 1)
    path = LIB if lib == "omniprobe_lcsc" else os.path.join(STOCK, lib + ".pretty")
    loaded[ref] = (name, pcbnew.FootprintLoad(path, name))
olds = {ref: b.FindFootprintByReference(ref) for ref in refs}
for ref in refs:
    old = olds[ref]
    name, new = loaded[ref]
    new.SetFPIDAsString(old.GetFPIDAsString())
    oldnets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
    flipped = old.IsFlipped()
    b.Add(new)
    if flipped:
        new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    new.SetPosition(old.GetPosition())
    new.SetOrientation(old.GetOrientation())
    new.SetReference(old.GetReference())
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    if hasattr(old, "GetSheetname"):
        new.SetSheetname(old.GetSheetname())
        new.SetSheetfile(old.GetSheetfile())
    for f in old.GetFields():
        nm = f.GetName()
        if nm in ("Reference", "Value", "Footprint"):
            continue
        nf = new.GetField(nm) if new.HasField(nm) else None
        if nf is None:
            nf = pcbnew.PCB_FIELD(new, new.GetNextFieldOrdinal() if hasattr(new, "GetNextFieldOrdinal") else 0, nm)
            new.Add(nf)
        nf.SetText(f.GetText())
        nf.SetVisible(False)
    new.SetLocked(old.IsLocked())
    # reference/value text style as before (on Fab, value hidden)
    for nf, of in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
        nf.SetLayer(of.GetLayer())
        nf.SetVisible(of.IsVisible())
    report = []
    sch = nl.get(ref, {}).get("num", {})
    for p in new.Pads():
        num = p.GetNumber()
        if not num:
            continue
        net = oldnets.get(num)
        if net is not None and net.GetNetCode() != 0:
            p.SetNet(net)
        elif sch.get(num):
            n = board_net(sch[num])
            if n is not None:
                p.SetNet(n)
                report.append("%s->%s" % (num, n.GetNetname()))
            else:
                report.append("%s: net %s not on board" % (num, sch[num]))
    print(ref, name, "pads", len(list(new.Pads())), ("new nets: " + ", ".join(sorted(set(report)))) if report else "")
for ref in refs:                     # remove the old ones only at the end
    b.Remove(olds[ref])
b.Save(pcb)
print("saved", pcb)
