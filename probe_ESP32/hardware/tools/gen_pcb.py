"""Generate OmniProbe PCB (KiCad 7) from build/netlist.json + placement.py."""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import placement as PL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FPDIR = "/usr/share/kicad/footprints"
OX, OY = 100.0, 100.0
mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


nl = json.load(open(os.path.join(ROOT, "build", "netlist.json")))
board = pcbnew.BOARD()

# ---------------------------------------------------------------- stackup / rules
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.127)
ds.m_MinClearance = mm(0.127)
ds.m_ViasMinSize = mm(0.5)
ds.m_MinThroughDrill = mm(0.2)
ds.m_CopperEdgeClearance = mm(0.3)
ds.m_HoleToHoleMin = mm(0.25)
ds.m_HoleClearance = mm(0.2)
ds.SetBoardThickness(mm(1.6))
for lid, name in ((pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "In2.Sig")):
    board.SetLayerName(lid, name)

nc = ds.m_NetSettings
default = nc.m_DefaultNetClass
default.SetTrackWidth(mm(0.2))
default.SetClearance(mm(0.15))
default.SetViaDiameter(mm(0.6))
default.SetViaDrill(mm(0.3))
pwr = pcbnew.NETCLASS("Power")
pwr.SetTrackWidth(mm(0.5))
pwr.SetClearance(mm(0.2))
pwr.SetViaDiameter(mm(0.8))
pwr.SetViaDrill(mm(0.4))
nc.m_NetClasses["Power"] = pwr
POWER_NETS = ["VBUS", "+3V3", "TGT_3V3", "VOUT_SW", "VOUT", "GND"]

# ---------------------------------------------------------------- nets
netobj = {}


def net(name):
    if name not in netobj:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        if name in POWER_NETS:
            ni.SetNetClass(pwr)
        netobj[name] = ni
    return netobj[name]


# ---------------------------------------------------------------- footprints
for ref, d in sorted(nl.items()):
    lib, name = d["fp"].split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found " + d["fp"])
    fp.SetReference(ref)
    fp.SetValue(d["value"])
    fp.SetFPIDAsString(d["fp"])
    fp.SetPath(pcbnew.KIID_PATH("/" + d["uuid"]))
    board.Add(fp)
    x, y, rot = PL.P[ref][:3]
    if len(PL.P[ref]) > 3 and PL.P[ref][3] == "B":
        fp.Flip(fp.GetPosition(), False)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        num = pad.GetNumber()
        if num == "":
            continue
        n = d["pads"].get(num)
        if n:
            pad.SetNet(net(n))
    # keep reference small and on silk
    r = fp.Reference()
    r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    r.SetTextThickness(mm(0.12))
    fp.Value().SetVisible(False)

missing = set(nl) - set(PL.P)
if missing:
    raise SystemExit("unplaced: %s" % sorted(missing))

# ---------------------------------------------------------------- outline (rounded rectangle)
def seg(layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(a); s.SetEnd(b)
    s.SetLayer(layer); s.SetWidth(mm(w))
    board.Add(s)


def arc(layer, c, start, angle):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(c); s.SetStart(start); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
    s.SetLayer(layer); s.SetWidth(mm(0.1))
    board.Add(s)


Wd, Hd, Rr = PL.W, PL.H, 1.5
E = pcbnew.Edge_Cuts
seg(E, P(Rr, 0), P(Wd - Rr, 0)); seg(E, P(Wd, Rr), P(Wd, Hd - Rr))
seg(E, P(Wd - Rr, Hd), P(Rr, Hd)); seg(E, P(0, Hd - Rr), P(0, Rr))
arc(E, P(Wd - Rr, Rr), P(Wd - Rr, 0), 90)
arc(E, P(Wd - Rr, Hd - Rr), P(Wd, Hd - Rr), 90)
arc(E, P(Rr, Hd - Rr), P(Rr, Hd), 90)
arc(E, P(Rr, Rr), P(0, Rr), 90)


# ---------------------------------------------------------------- display outline + notes
x0, y0, x1, y1 = PL.DISPLAY_RECT
D = pcbnew.Dwgs_User
seg(D, P(x0, y0), P(x1, y0)); seg(D, P(x1, y0), P(x1, y1)); seg(D, P(x1, y1), P(x0, y1)); seg(D, P(x0, y1), P(x0, y0))


def text(layer, s, x, y, size=1.0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
    if mirror:
        t.SetMirrored(True)
    board.Add(t)


text(D, "LCD 1.47in ST7789 module (on J13 socket) - verify outline", (x0 + x1) / 2, (y0 + y1) / 2, 1.2)

# silkscreen connector labels
LBL = {
    "J2": ("STDC14", 38.4, 50.0), "J4": ("CORTEX10", 48.0, 50.7), "J5": ("ESP JTAG", 56.0, 50.7),
    "J7": ("ESP PROG", 63.5, 51.8), "J8": ("SWD", 71.0, 52.4), "J9": ("UART", 79.0, 52.4),
    "J6": ("ESP PROG", 45.0, 11.4), "J10": ("VREF CLK GND DIO RST SWO", 59.35, 5.2),
    "J11": ("VOUT GND TX RX EN IO0", 75.85, 5.2), "J3": ("ARM JTAG20", 84.6, 43.0),
    "J12": ("QWIIC", 7.6, 48.6), "SW1": ("BOOT", 11.5, 52.0), "SW2": ("RESET", 20.2, 52.0),
    "SW3": ("USER", 28.9, 52.0), "JP1": ("J3.19=VOUT", 86.0, 48.6),
}
for ref, (s, x, y) in LBL.items():
    text(pcbnew.F_SilkS, s, x, y, 0.8)
text(pcbnew.B_SilkS, "OmniProbe Rev A  CMSIS-DAP + ESP32 debug probe + logic analyzer", PL.W / 2, PL.H - 4, 1.2, mirror=True)
text(pcbnew.B_SilkS, "Target logic 3.3V only. VOUT 3.3V/5V, 0.5A limit", PL.W / 2, PL.H - 6.5, 1.0, mirror=True)

# ---------------------------------------------------------------- antenna keepout (all copper layers)
def rule_area(rect, layers, name):
    x0, y0, x1, y1 = rect
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
rule_area(PL.ANTENNA_KEEPOUT, CU, "antenna_keepout")
e = 0.4  # keep routing away from the board edge
for i, r in enumerate(((-1, -1, PL.W + 1, e), (-1, PL.H - e, PL.W + 1, PL.H + 1), (-1, -1, e, PL.H + 1), (PL.W - e, -1, PL.W + 1, PL.H + 1))):
    rule_area(r, CU, "edge_keepout_%d" % i)

def gnd_zone(layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net("GND"))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0.2, 0.2), (PL.W - 0.2, 0.2), (PL.W - 0.2, PL.H - 0.2), (0.2, PL.H - 0.2)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


gnd_zone(pcbnew.In1_Cu)

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "kicad", "omniprobe.kicad_pcb")
board.Save(out)
print("saved", out, "footprints", len(nl))
