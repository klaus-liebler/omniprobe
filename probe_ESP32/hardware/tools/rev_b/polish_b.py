"""Small post-route fixes (Rev B): JLC min track width, silk text thickness, remove isolated zone islands, refill."""
import sys

import pcbnew

pcb = sys.argv[1]
b = pcbnew.LoadBoard(pcb)
mm = pcbnew.FromMM
nw = 0
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetWidth() < mm(0.127):
        t.SetWidth(mm(0.13)); nw += 1
nt = 0
for fp in b.GetFootprints():
    items = list(fp.GraphicalItems()) + list(fp.GetFields())
    for it in items:
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            if it.GetTextThickness() < mm(0.16):
                it.SetTextThickness(mm(0.16)); nt += 1
            if it.GetTextHeight() < mm(1.0):
                it.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(pcb)
print("tracks widened", nw, "silk texts", nt)
