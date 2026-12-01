"""OmniProbe Rev B PCB from build/netlist_b.json (KiCad 10 pcbnew).

usage: "C:/Program Files/KiCad/10.0/bin/python.exe" gen_pcb_b.py [out.kicad_pcb]
Board 45 x 89 mm, origin top-left at (OX, OY) in KiCad coordinates, y down. 4 layers.
Only the In1 GND plane is created here (routing); outer GND pours / In2 supply pours are added by finish_b.py.
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
LCSC = os.path.join(ROOT, "kicad", "lib", "omniprobe_lcsc.pretty")
OX, OY = 50.0, 50.0
W, H, RC = 45.0, float(os.environ.get("OMNI_H", "89")), 1.0
mm = pcbnew.FromMM
DISPLAY = (3.8, 6.6, 41.2, 51.0)
ANTENNA = (24.2, 0.0, 39.8, 5.4)          # ESP32-S3-MINI-1 antenna (top 5.1 mm of the module), all layers


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


nl = json.load(open(os.path.join(ROOT, "build", "netlist_b.json")))
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetLayerName(pcbnew.In1_Cu, "In1.GND")
board.SetLayerName(pcbnew.In2_Cu, "In2.PWR")
ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
ds.SetAuxOrigin(P(0, 0))
ds.SetGridOrigin(P(0, 0))

# ---------------------------------------------------------------- nets
netobj = {}


def net(name):
    if name not in netobj:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netobj[name] = ni
    return netobj[name]


# ---------------------------------------------------------------- footprints
def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    path = LCSC if lib == "omniprobe_lcsc" else os.path.join(STOCK, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit("footprint not found " + fpid)
    return fp


SPECIAL = {
    # pad number -> symbol pin key (number or "name:<pin name>"), None = no net

    "J13": {"19": "name:GND", "20": "name:GND"},
    "BZ1": {"1": "name:+", "2": "name:-", "3": None, "4": None},                  # pad 2 = '-' : verify vs drawing
    "SW2": {"3": None, "4": None},                                                # TS24CA shell tabs
}
issues = []
fps = {}
FP_OVERRIDE = {
    # EasyEDA USB-C footprint has overlapping custom pads (A4B9/A1B12) -> KiCad stock HRO footprint
    # (none: pad numbers of the library footprints now match the symbols 1:1)
}
for ref, d in sorted(nl.items()):
    d["fp"] = FP_OVERRIDE.get(ref, d["fp"])
    fp = load_fp(d["fp"])
    fp.SetReference(ref)
    fp.SetValue(d["value"])
    fp.SetFPIDAsString(d["fp"])
    if d.get("lcsc"):
        fp.SetField("LCSC", d["lcsc"]) if hasattr(fp, "SetField") else None
    if d.get("dnp"):
        fp.SetDNP(True) if hasattr(fp, "SetDNP") else None
    board.Add(fp)
    sp = SPECIAL.get(ref, {})
    for pad in fp.Pads():
        num = pad.GetNumber()
        if num == "":
            continue
        k = sp.get(num, num) if num in sp else num
        if k is None:
            continue
        if k.startswith("name:"):
            n = d["name"].get(k[5:])
        else:
            n = d["num"].get(k, "__missing__")
        if n == "__missing__":
            issues.append("%s pad %s: no symbol pin" % (ref, num))
            continue
        if n:
            pad.SetNet(net(n))
    r = fp.Reference()
    r.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    r.SetTextThickness(mm(0.153))
    fp.Value().SetVisible(False)
    for it in fp.GraphicalItems():
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            it.SetTextThickness(max(it.GetTextThickness(), mm(0.153)))
            if it.GetTextHeight() < mm(1.0):
                it.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    fps[ref] = fp


# ---------------------------------------------------------------- placement helpers
def cbox(fp):
    fp.BuildCourtyardCaches() if hasattr(fp, "BuildCourtyardCaches") else None
    b = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        sh = fp.GetCourtyard(layer)
        if sh is not None and sh.OutlineCount():
            bb = sh.BBox()
            v = (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())
            b = v if b is None else (min(b[0], v[0]), min(b[1], v[1]), max(b[2], v[2]), max(b[3], v[3]))
    if b is None:
        bb = fp.GetBoundingBox(False)
        b = (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())
    m = mm(0.2)    # EasyEDA courtyards often do not enclose the pads
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        b = (min(b[0], bb.GetX() - m), min(b[1], bb.GetY() - m), max(b[2], bb.GetRight() + m), max(b[3], bb.GetBottom() + m))
    return tuple(pcbnew.ToMM(v) for v in (b[0] - mm(OX), b[1] - mm(OY), b[2] - mm(OX), b[3] - mm(OY)))


placed = {}


def put(ref, x, y, rot=0, mode="c", bottom=False):
    fp = fps[ref]
    if bottom and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT) if hasattr(pcbnew, "FLIP_DIRECTION_LEFT_RIGHT") else fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(x, y))
    if mode == "c":
        b = cbox(fp)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        fp.SetPosition(P(x + (x - cx), y + (y - cy)))
    placed[ref] = cbox(fp)


def mouth_rot(ref, sig, direction):
    """rotation so that the connector mouth (opposite the signal pads) faces direction l/r/u/d"""
    fp = fps[ref]
    fp.SetOrientationDegrees(0)
    fp.SetPosition(P(0, 0))
    pads = [p for p in fp.Pads() if p.GetNumber() in sig]
    sx = sum(pcbnew.ToMM(p.GetPosition().x) - OX for p in pads) / len(pads)
    sy = sum(pcbnew.ToMM(p.GetPosition().y) - OY for p in pads) / len(pads)
    # mouth vector at rot 0 = -(signal centroid)
    mx, my = -sx, -sy
    m0 = ("r" if mx > 0 else "l") if abs(mx) > abs(my) else ("d" if my > 0 else "u")
    order = ["u", "l", "d", "r"]      # KiCad +90 deg = counter-clockwise on screen
    return 90 * ((order.index(direction) - order.index(m0)) % 4)


# ---------------------------------------------------------------- fixed placement (board mm, courtyard centres)
put("H1", 2.3, 2.3, 0, "o")
put("H2", 42.7, 2.3, 0, "o")
put("J1", 10.5, 3.7, mouth_rot("J1", ["A5", "B5"], "u"))
put("U1", 32.0, 10.3, 0)
put("U7", 10.5, 10.6, 0)
put("U2", 7.0, 15.0, 0)
put("U3", 8.5, 21.5, 0)
put("L1", 14.0, 21.5, 0)
put("U4", 6.0, 31.0, 0)
put("U5", 23.0, 27.5, 0)
put("U6", 23.0, 31.5, 0)
put("R12", 29.0, 29.5, 90)
put("U8", 35.5, 30.5, 0)
put("J13", 22.5, 46.5, 0)
put("U9", 33.5, 46.5, 0)
put("SW2", 42.7, 52.0, 270, "o")

import lower_b  # noqa: E402  (label-aware layout below the display)
LOWER = lower_b.layout(sys.modules[__name__])
issues += LOWER["issues"]

# ---------------------------------------------------------------- packing of the small parts
REGIONS = {
    "usb": [(3, 7.6, 22, 12.5)],
    "pwr": [(1, 12.5, 20.5, 37)],
    "mcu": [(21, 20.9, 44, 26.5)],
    "tpwr": [(19, 24.5, 44, 37)],
    "sig": [(1, 36.5, 44, 43.5)],
    "ui": [(1, 43, 44, 51.2)],
    "la": [(1, 36.5, 44, 51.2)],
    "qwiic": [(1, 36.5, 44, 51.2)],
}
FALLBACK = [(1, 6.8, 44, 51.2)]
KEEP = [ANTENNA]


def overlap(a, b, m=0.1):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def fits(box, region):
    return box[0] >= region[0] and box[1] >= region[1] and box[2] <= region[2] and box[3] <= region[3]


def pack(ref, regions):
    fp = fps[ref]
    for reg in regions:
        y = reg[1]
        while y < reg[3]:
            x = reg[0]
            while x < reg[2]:
                for rot in (0, 90):
                    fp.SetOrientationDegrees(rot)
                    fp.SetPosition(P(0, 0))
                    b0 = cbox(fp)
                    w, h = b0[2] - b0[0], b0[3] - b0[1]
                    box = (x, y, x + w, y + h)
                    if not fits(box, reg):
                        continue
                    if any(overlap(box, o) for o in placed.values()) or any(overlap(box, k, 0) for k in KEEP):
                        continue
                    fp.SetPosition(P(x - b0[0], y - b0[1]))
                    placed[ref] = cbox(fp)
                    return True
                x += 0.25
            y += 0.25
    return False


rest = [r for r in sorted(nl, key=lambda r: (nl[r]["group"], r)) if r not in placed]
for ref in rest:
    g = nl[ref]["group"]
    if not pack(ref, REGIONS.get(g, []) + FALLBACK):
        issues.append("could not place %s" % ref)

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


E = pcbnew.Edge_Cuts
seg(E, P(RC, 0), P(W - RC, 0)); seg(E, P(W, RC), P(W, H - RC))
seg(E, P(W - RC, H), P(RC, H)); seg(E, P(0, H - RC), P(0, RC))
arc(E, P(W - RC, RC), P(W - RC, 0), 90)
arc(E, P(W - RC, H - RC), P(W, H - RC), 90)
arc(E, P(RC, H - RC), P(RC, H), 90)
arc(E, P(RC, RC), P(0, RC), 90)

x0, y0, x1, y1 = DISPLAY
D = pcbnew.Dwgs_User
seg(D, P(x0, y0), P(x1, y0)); seg(D, P(x1, y0), P(x1, y1)); seg(D, P(x1, y1), P(x0, y1)); seg(D, P(x0, y1), P(x0, y0))


def text(layer, s, x, y, size=1.0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.153, size * 0.15)))
    if mirror:
        t.SetMirrored(True)
    board.Add(t)


text(D, "Display 1.83in 240x284 (Glas 37.34 x 44.43), Bauteile darunter <= 2.3 mm", 22.5, 28.0, 1.0)
text(pcbnew.B_SilkS, "OmniProbe Rev B", 22.5, 40.0, 1.5, mirror=True)


# ---------------------------------------------------------------- keepouts + In1 GND plane
def rule_area(rect, layers, name, pour=True):
    xa, ya, xb, yb = rect
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowZoneFills(True) if hasattr(z, "SetDoNotAllowZoneFills") else z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
rule_area(ANTENNA, CU, "antenna_keepout")


def zone(layer, netname, rect, prio=0, name=""):
    xa, ya, xb, yb = rect
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    if name:
        z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


zone(pcbnew.In1_Cu, "GND", (0.3, 0.3, W - 0.3, H - 0.3), 0, "GND_In1")

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "kicad", "omniprobe.kicad_pcb")
board.Save(out)
# overlap report (courtyard bboxes, same side)
refs = sorted(placed)
for i, a in enumerate(refs):
    for b in refs[i + 1:]:
        if fps[a].IsFlipped() != fps[b].IsFlipped():
            continue
        if overlap(placed[a], placed[b], -0.01):
            issues.append("courtyard overlap %s / %s" % (a, b))
for r in refs:
    bx = placed[r]
    if bx[0] < 0 or bx[1] < -0.2 or bx[2] > W + 0.6 or bx[3] > H:
        issues.append("%s outside board %s" % (r, tuple(round(v, 2) for v in bx)))
json.dump({r: [round(v, 2) for v in placed[r]] + [fps[r].GetOrientationDegrees(), fps[r].IsFlipped()] for r in refs},
          open(os.path.join(ROOT, "build", "placement_b.json"), "w"), indent=0)
for s in issues:
    print("ISSUE", s)
print("saved", out, "footprints", len(fps), "nets", len(netobj))
