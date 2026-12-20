"""Rev A placement update (2026-11-29, Klaus feedback):
- J3 (ARM20) and JP1 removed, J14 (logic analyzer) moved to the right edge
- J13 -> OmniProbe display module footprint, module landscape over the board centre, header on the left
- SW1 BOOT / SW3 USER: SMD TL3342, centred below the left / right half of the display (printed plungers)
- SW2 RESET: SMD TL3342 bottom left (printed plunger)
- D1/D2: 0603 top-view between the soft keys (printed light pipes)
- parts in the button area moved up below the (raised) display module
- old routing removed (placement changed substantially), zones kept and refilled
- reference/value hidden on silkscreen
usage: python3 replace_rev_a2.py in.kicad_pcb out.kicad_pcb
"""
import os
import sys

import pcbnew

src, dst = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
PRETTY = os.path.join(HERE, "..", "kicad", "OmniProbe.pretty")
SYS = "/usr/share/kicad/footprints"
b = pcbnew.LoadBoard(src)
bb = b.GetBoardEdgesBoundingBox()
OX, OY = bb.GetX(), bb.GetY()


def P(x, y):
    return pcbnew.VECTOR2I(int(OX + x * 1e6), int(OY + y * 1e6))


KEEP = []  # removed items must stay referenced, or SWIG frees them twice


def fp(ref):
    for f in b.GetFootprints():
        if f.GetReference() == ref:
            return f
    return None


PLUG = pcbnew.IO_MGR.PluginFind(pcbnew.IO_MGR.KICAD_SEXP)


def replace(ref, lib, name, x, y, rot):
    old = fp(ref)
    new = PLUG.FootprintLoad(os.path.abspath(lib), name)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetFPID(pcbnew.LIB_ID("OmniProbe" if "OmniProbe" in lib else os.path.basename(lib).replace(".pretty", ""), name))
    b.Remove(old)
    KEEP.append(old)
    b.Add(new)
    new.SetOrientationDegrees(rot)
    new.SetPosition(P(x, y))
    for p in new.Pads():
        if p.GetNumber() in nets:
            p.SetNet(nets[p.GetNumber()])
    return new


# --- removed parts
for ref in ("J3", "JP1"):
    f = fp(ref)
    if f:
        b.Remove(f)
        KEEP.append(f)

# --- display: module outline x 24.5..68.5, y 11.1..32.06 (clears the J6 shroud), header on the left
replace("J13", PRETTY, "LCD_1.47in_ST7789_172x320_Module_Socket", 25.85, 30.52, 270)
# --- buttons: flat SMD tactiles (TL3342) with printed plungers in the case
# BOOT / USER centred below the left / right half of the display
replace("SW1", SYS + "/Button_Switch_SMD.pretty", "SW_SPST_TL3342", 35.5, 36.6, 0)
replace("SW3", SYS + "/Button_Switch_SMD.pretty", "SW_SPST_TL3342", 57.5, 36.6, 0)
# RESET: bottom-left area, plunger through the lid
replace("SW2", SYS + "/Button_Switch_SMD.pretty", "SW_SPST_TL3342", 20.25, 55.65, 0)
# --- LEDs: 0603 top view between the soft keys, printed light pipes in the lid
replace("D1", SYS + "/LED_SMD.pretty", "LED_0603_1608Metric", 44.5, 36.6, 0)
replace("D2", SYS + "/LED_SMD.pretty", "LED_0603_1608Metric", 48.5, 36.6, 0)

# --- logic analyzer header to the right edge (former ARM20 position)
fp("J14").SetPosition(P(88.05, 15.05))

# --- clear the button area: move the middle band (target power + signal conditioning) under the display
MOVE = ["C4", "C6", "C7", "C8", "C9", "R3", "R4", "R5", "R6", "R7", "R8", "U4", "U5", "U6", "U8", "U9",
        "R16", "R17", "R18", "R19", "R20", "R21", "R22", "R23"]
for ref in MOVE:
    f = fp(ref)
    pos = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(pos.x, pos.y - int(18e6)))

# --- small clearance fixes next to the display socket / module holes
for ref, dx, dy in (("C9", 1.5, -1.05), ("U10", 1.0, 0)):
    f = fp(ref)
    pos = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(pos.x + int(dx * 1e6), pos.y + int(dy * 1e6)))

# --- stale drawings: old display outline/note, labels of moved/removed parts
STALE = {"BOOT", "RESET", "USER", "ARM JTAG20", "J3.19=VOUT"}
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Dwgs_User or (d.GetClass() in ("PTEXT", "PCB_TEXT") and d.GetText() in STALE):
        b.Remove(d)
        KEEP.append(d)

# --- routing removed (re-route after placement review)
for t in list(b.GetTracks()):
    b.Remove(t)
    KEEP.append(t)

# --- silkscreen: no reference / value
for f in b.GetFootprints():
    for fld in (f.Reference(), f.Value()):
        if fld.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            fld.SetVisible(False)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst)
print("saved", dst)
os._exit(0)
