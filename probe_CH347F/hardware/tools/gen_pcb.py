"""Platine anlegen und Bauteile platzieren, kein Routing (Layout macht Klaus von Hand).

usage: "C:/Program Files/KiCad/10.0/bin/python.exe" gen_pcb.py <out.kicad_pcb>
Liest build/netlist.xml (aus build.sh), verknuepft die Footprints ueber die Symbol-UUIDs mit dem Schaltplan.
Ueberschreibt die Zieldatei: nur fuer den ersten Stand, nicht mehr nach Handarbeit in KiCad!
Koordinaten in mm ab linker oberer Platinenecke, y nach unten.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew

HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
STOCK = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
OX, OY, W, H, RC = 100.0, 80.0, 55.0, 38.0, 1.0
mm = pcbnew.FromMM
OUT = os.path.abspath(sys.argv[1])
if os.path.exists(OUT) and "--force" not in sys.argv:
    raise SystemExit("Ziel existiert schon (ggf. Handarbeit), Abbruch: " + OUT)


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ref: (x, y, Drehung)
PLACE = {
    # Stecker, Loecher
    "J16": (6.2, 6.6, 90), "J6": (46.85, 5.1, 0), "J1": (3.65, 17.88, 270), "J12": (51.7, 14.0, 90),
    "J8": (51.5, 20.8, 90), "J9": (51.5, 26.9, 90), "J2": (15.4, 34.1, 0), "J4": (30.2, 34.1, 0), "J7": (42.4, 34.1, 0),
    "H1": (3.5, 34.5, 0), "H2": (51.5, 34.5, 0),
    # LEDs zwischen den Wannen
    "D1": (35.9, 1.9, 90), "D2": (35.9, 5.0, 90), "D3": (35.9, 8.1, 90), "R7": (37.8, 1.9, 90), "R10": (37.8, 5.0, 90), "R11": (37.8, 8.1, 90),
    # USB
    "U1": (11.1, 17.95, 180), "C1": (10.9, 15.15, 0), "R1": (10.9, 13.4, 0), "R2": (10.9, 20.8, 0),
    # CH347F, Takt, Reset, Versorgung
    "U5": (26.0, 18.0, 0), "Y1": (19.6, 18.95, 270), "C8": (16.2, 17.5, 180), "C9": (20.2, 22.0, 180), "C13": (22.52, 20.5, 90),
    "R8": (23.9, 26.2, 0), "C10": (23.9, 27.8, 0), "R9": (23.9, 29.4, 0), "C11": (31.0, 16.1, 0), "C12": (34.65, 15.4, 0),
    # Serienwiderstaende
    "R21": (23.9, 13.2, 90), "R22": (25.5, 13.2, 90), "R23": (27.1, 13.2, 90), "R20": (28.7, 13.2, 90), "R26": (30.3, 13.2, 90),
    "R25": (31.0, 17.7, 0), "D4": (25.9, 22.4, 0), "R24": (26.0, 24.6, 180), "R27": (20.2, 23.9, 180), "R28": (20.2, 25.5, 180),
    # ESD
    "U6": (20.55, 12.7, 0), "C16": (16.9, 13.5, 0), "U7": (34.0, 12.6, 0), "C17": (38.9, 13.0, 0), "U8": (38.6, 26.6, 0), "C18": (34.9, 25.4, 0),
    # Auto-Reset, Taster
    "R14": (31.0, 19.3, 180), "R12": (31.0, 20.9, 0), "R15": (31.0, 22.5, 180), "R13": (31.0, 24.1, 0),
    "Q1": (35.0, 19.0, 0), "Q2": (35.0, 22.7, 0),
    "R16": (39.0, 16.0, 180), "C14": (39.0, 17.6, 0), "R18": (39.0, 19.2, 0), "R17": (39.0, 20.8, 180), "C15": (39.0, 22.4, 0), "R19": (39.0, 24.0, 0),
    "SW2": (43.6, 15.85, 90), "SW3": (43.6, 23.5, 90),
    "R29": (29.1, 25.9, 0), "R30": (29.1, 27.5, 0),
    # Versorgung
    "U2": (5.0, 26.9, 180), "C2": (11.25, 24.0, 0), "C3": (11.25, 26.9, 0), "C4": (11.0, 28.7, 0),
    "U3": (15.2, 22.0, 0), "C5": (15.15, 19.15, 180), "R3": (16.8, 24.75, 180), "C19": (14.15, 25.75, 270),
    "U4": (16.9, 27.9, 0), "C6": (14.15, 29.02, 90), "R4": (20.2, 27.1, 0), "C7": (20.45, 28.95, 180), "F1": (2.9, 11.4, 0),
}

board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
ds.SetAuxOrigin(P(0, 0))
ds.SetGridOrigin(P(0, 0))

root = ET.parse(os.path.join(HW, "build", "netlist.xml")).getroot()
netof, nets = {}, {}
for n in root.iter("net"):
    ni = pcbnew.NETINFO_ITEM(board, re.sub(r"(?<=.)/", "{slash}", n.get("name")))
    board.Add(ni)
    for nd in n.iter("node"):
        netof[nd.get("ref"), nd.get("pin")] = ni
fps = {}
for c in root.iter("comp"):
    ref, (lib, name) = c.get("ref"), c.findtext("footprint").split(":", 1)
    path = os.path.join(HW, "kicad", "lib", "omniprobe_lcsc.pretty") if lib == "omniprobe_lcsc" else os.path.join(STOCK, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetReference(ref)
    fp.SetValue(c.findtext("value"))
    fp.SetFPIDAsString(lib + ":" + name)
    fp.SetPath(pcbnew.KIID_PATH("/" + c.findtext("tstamps")))
    fp.SetSheetname("/")
    fp.SetSheetfile("omniprobe_ch347.kicad_sch")
    for f in c.iter("field"):
        if f.get("name") == "LCSC":
            fp.SetField("LCSC", f.text or "")
        if f.get("name") == "Datasheet":
            fp.SetField("Datasheet", f.text or "")
    if c.find("property[@name='dnp']") is not None:
        fp.SetDNP(True)
    for f in fp.GetFields():              # Siebdruck ohne Referenzen und Werte (Regel), Referenz steht auf F.Fab
        f.SetVisible(False)
        f.SetLayer(pcbnew.F_Fab)
    for it in fp.GraphicalItems():
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() == pcbnew.F_SilkS:
            it.SetLayer(pcbnew.F_Fab)
    if lib == "MountingHole":
        fp.SetExcludedFromBOM(False)
        fp.SetExcludedFromPosFiles(True)
    board.Add(fp)
    for pad in fp.Pads():
        ni = netof.get((ref, pad.GetNumber()))
        if ni:
            pad.SetNet(ni)
    x, y, r = PLACE[ref]
    fp.SetOrientationDegrees(r)
    fp.SetPosition(P(x, y))
    fps[ref] = fp
if set(PLACE) - set(fps):
    raise SystemExit("nicht in der Netzliste: %s" % (set(PLACE) - set(fps)))

for a, b in (((RC, 0), (W - RC, 0)), ((W, RC), (W, H - RC)), ((W - RC, H), (RC, H)), ((0, H - RC), (0, RC))):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)
k = RC * (1 - 0.5 ** 0.5)
for a, m, b in (((0, RC), (k, k), (RC, 0)), ((W - RC, 0), (W - k, k), (W, RC)), ((W, H - RC), (W - k, H - k), (W - RC, H)), ((RC, H), (k, H - k), (0, H - RC))):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*a), P(*m), P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)

# Steckernamen wie Rev B (silk_b.py): ausgestanzt, 1,5 x 1,2 mm, Strich 0,2 mm
LABELS = [("INTERFACES", 12.4, 11.45, 0), ("ESP-PROG", 41.3, 10.95, 0), ("USB", 14.3, 14.5, 90), ("STDC14", 6.35, 34.1, 90),
          ("DEBUG10", 31.0, 29.45, 0), ("ESP-PROG", 41.45, 29.45, 0), ("QWIIC", 47.55, 12.8, 90), ("PI SWD", 47.55, 19.2, 90), ("PI UART", 47.55, 26.7, 90)]
TB = []
for t_, x, y, r in LABELS:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(t_)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.5)))
    t.SetTextThickness(mm(0.2))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(r)
    t.SetPosition(P(x, y))
    t.SetIsKnockout(True)
    board.Add(t)
    ps = pcbnew.SHAPE_POLY_SET()          # echte Flaeche des ausgestanzten Textes
    t.TransformShapeToPolygon(ps, pcbnew.F_SilkS, 0, mm(0.01), pcbnew.ERROR_INSIDE)
    b = ps.BBox()
    TB.append((t_, [pcbnew.ToMM(b.GetX()) - OX, pcbnew.ToMM(b.GetY()) - OY, pcbnew.ToMM(b.GetRight()) - OX, pcbnew.ToMM(b.GetBottom()) - OY]))


# ---------------------------------------------------------------- Pruefung: Courtyard + Pads, Rand, Lochfreiraum
def box(fp):
    fp.BuildCourtyardCaches()
    bb = [fp.GetCourtyard(pcbnew.F_CrtYd).BBox()]
    v = [bb[0].GetX(), bb[0].GetY(), bb[0].GetRight(), bb[0].GetBottom()]
    for q in fp.Pads():
        b = q.GetBoundingBox()
        v = [min(v[0], b.GetX()), min(v[1], b.GetY()), max(v[2], b.GetRight()), max(v[3], b.GetBottom())]
    return [pcbnew.ToMM(v[0]) - OX, pcbnew.ToMM(v[1]) - OY, pcbnew.ToMM(v[2]) - OX, pcbnew.ToMM(v[3]) - OY]


B = {r: box(f) for r, f in fps.items()}
bad = 0
rs = sorted(B)
for i, r in enumerate(rs):
    a = B[r]
    for s in rs[i + 1:]:
        b = B[s]
        ov = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
        if ov[0] > 0.005 and ov[1] > 0.005:
            bad += 1
            print("Ueberlappung %s / %s  %.2f x %.2f" % (r, s, *ov))
    if r not in ("H1", "H2"):
        if r not in ("J1", "J12", "J8", "J9") and (a[0] < 0.2 or a[1] < 0.2 or a[2] > W - 0.2 or a[3] > H - 0.2):
            bad += 1
            print("Rand:", r, a)
        for h in ("H1", "H2"):
            cx, cy = PLACE[h][:2]
            dx, dy = cx - min(max(cx, a[0]), a[2]), cy - min(max(cy, a[1]), a[3])
            if dx * dx + dy * dy < 3.5 ** 2:
                bad += 1
                print("Lochfreiraum 3,5 mm:", r, h, round((dx * dx + dy * dy) ** 0.5, 2))
for i, (t_, a) in enumerate(TB):
    print("Text", t_, [round(v, 2) for v in a])
    for s, b in [(r, B[r]) for r in rs] + [(n + " (Text)", v) for n, v in TB[i + 1:]]:
        ov = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
        if ov[0] > 0.005 and ov[1] > 0.005:
            print("  Text %s im Courtyard von %s  %.2f x %.2f" % (t_, s, *ov))
pcbnew.SaveBoard(OUT, board)
print("%d Bauteile, %d Probleme" % (len(fps), bad))
