"""Import Freerouting SES, add GND pours (F.Cu/B.Cu) and In2 supply pours, fill zones, save (Rev B).

usage: kicad-python finish_b.py board.kicad_pcb routes.ses
"""
import sys

import pcbnew

pcb, ses = sys.argv[1:3]
b = pcbnew.LoadBoard(pcb)
OX, OY, W = 50.0, 50.0, 45.0
mm = pcbnew.FromMM
H = round(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetHeight()), 2)
assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"
ds = b.GetDesignSettings()                 # JLCPCB 4-layer (mirrors kicad_pro / kicad_dru)
ds.m_TrackMinWidth = mm(0.127)
ds.m_MinClearance = mm(0.127)
ds.m_ViasMinSize = mm(0.45)
ds.m_ViasMinAnnularWidth = mm(0.13)
ds.m_MinThroughDrill = mm(0.3)
ds.m_HoleToHoleMin = mm(0.5)
ds.m_HoleClearance = mm(0.254)
ds.m_CopperEdgeClearance = mm(0.3)
ds.m_MinSilkTextHeight = mm(1.0)
ds.m_MinSilkTextThickness = mm(0.153)
ds.m_SolderMaskExpansion = 0
ds.m_SolderMaskMinWidth = mm(0.1)


def zone(layer, netname, rect, prio=0, name=""):
    xa, ya, xb, yb = rect
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)):
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


full = (0.3, 0.3, W - 0.3, H - 0.3)
zone(pcbnew.F_Cu, "GND", full, 0, "GND_F")
zone(pcbnew.B_Cu, "GND", full, 0, "GND_B")
zone(pcbnew.In2_Cu, "+3V3", full, 0, "3V3_In2")
zone(pcbnew.In2_Cu, "VSYS", (0.5, 11.5, 21.0, 37.0), 1, "VSYS_In2")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(pcb)
nt = sum(1 for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T)
nv = sum(1 for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T)
print("tracks", nt, "vias", nv, "saved", pcb)
