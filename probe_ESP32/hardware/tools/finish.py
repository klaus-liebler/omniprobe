"""Post-route: add GND pours on F.Cu/In2/B.Cu, stitching vias, fill zones, save.

usage: python3 finish.py in.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import placement as PL

src, dst = sys.argv[1:3]
FANOUT_ONLY = len(sys.argv) > 3 and sys.argv[3] == "fanout"
b = pcbnew.LoadBoard(src)
mm = pcbnew.FromMM
OX = OY = 100.0
gnd = b.FindNet("GND")


def zone(layer, prio):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.25))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0.2, 0.2), (PL.W - 0.2, 0.2), (PL.W - 0.2, PL.H - 0.2), (0.2, PL.H - 0.2)):
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


have = {z.GetLayer() for z in b.Zones() if not z.GetIsRuleArea()}
for layer in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    if layer not in have and not FANOUT_ONLY:
        zone(layer, 0)

# GND stitching vias on a 4 mm grid wherever they fit (checked against copper of other nets)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
kx0, ky0, kx1, ky1 = PL.ANTENNA_KEEPOUT
added = 0
CLR = 0.25 + 0.3  # clearance + via radius
items = []
for t in b.GetTracks():
    items.append(t)
for fp in b.GetFootprints():
    for p in fp.Pads():
        items.append(p)


U1B = (0.6, 0.0, 19.4, 25.9)   # module body (no vias under the module)


def free(x, y):
    pt = pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
    if U1B[0] <= x <= U1B[2] and U1B[1] <= y <= U1B[3]:
        return False
    for it in items:
        same = it.GetNetname() == "GND"
        if it.Type() == pcbnew.PCB_VIA_T:
            gap = 0.6 + 0.3 if same else 0.3 + 0.2   # hole-to-hole for own vias
            sh = it.GetEffectiveShape(pcbnew.F_Cu)
        elif it.Type() == pcbnew.PCB_PAD_T:
            gap = 0.3 + 0.2                         # never on/into any pad
            sh = it.GetEffectiveShape()
        else:
            if same:
                continue                            # touching a GND track is fine
            gap = 0.3 + 0.2
            sh = it.GetEffectiveShape(it.GetLayer())
        if sh.Collide(pt, mm(gap)):
            return False
    for fp in b.GetFootprints():
        if fp.GetReference().startswith("H"):
            c = fp.GetPosition()
            if (pcbnew.ToMM(c.x) - OX - x) ** 2 + (pcbnew.ToMM(c.y) - OY - y) ** 2 < 3.8 ** 2:
                return False   # keep screw-head area clear
    return True


import math


def add_via(x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd)
    b.Add(v)
    items.append(v)


def seg_free(a, c):
    seg = pcbnew.SHAPE_SEGMENT(a, c, mm(0.25))
    for it in items:
        if it.GetNetname() == "GND":
            continue
        if it.Type() == pcbnew.PCB_PAD_T:
            if not it.IsOnLayer(pcbnew.F_Cu):
                continue
            sh = it.GetEffectiveShape()
        elif it.Type() == pcbnew.PCB_VIA_T:
            sh = it.GetEffectiveShape(pcbnew.F_Cu)
        else:
            if it.GetLayer() != pcbnew.F_Cu:
                continue
            sh = it.GetEffectiveShape(pcbnew.F_Cu)
        if sh.Collide(seg, mm(0.16)):
            return False
    return True


# fan-out: one via next to every GND SMD pad, joined by a short F.Cu track
fan = 0
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() != "GND" or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not p.IsOnLayer(pcbnew.F_Cu):
            continue
        c = p.GetPosition()
        cx, cy = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
        bb = p.GetBoundingBox()
        r0 = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2
        done = False
        for d in (r0 + 0.6, r0 + 0.9, r0 + 1.3, r0 + 1.8, r0 + 2.4, r0 + 3.0, r0 + 3.8, r0 + 4.6):
            fc = fp.GetPosition()
            a0 = math.atan2(pcbnew.ToMM(c.y - fc.y), pcbnew.ToMM(c.x - fc.x))
            for k in sorted(range(36), key=lambda k: abs(((2 * math.pi * k / 36 - a0 + math.pi) % (2 * math.pi)) - math.pi)):
                a = 2 * math.pi * k / 36
                x, y = cx + d * math.cos(a), cy + d * math.sin(a)
                vp = pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
                if 0.8 < x < PL.W - 0.8 and 0.8 < y < PL.H - 0.8 and not (kx0 <= x <= kx1 + 1 and ky0 <= y <= ky1 + 1) and free(x, y) and seg_free(c, vp):
                    add_via(x, y)
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(c); t.SetEnd(vp); t.SetWidth(mm(0.25)); t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd)
                    b.Add(t)
                    fan += 1
                    done = True
                    break
            if done:
                break
print("fanout vias:", fan)
if FANOUT_ONLY:
    for t in b.GetTracks():
        if t.GetNetname() == "GND":
            t.SetLocked(True)
    b.Save(dst)
    print("saved", dst)
    sys.exit(0)

y = 2.0
while y < PL.H - 1.5:
    x = 2.0
    while x < PL.W - 1.5:
        if not (kx0 <= x <= kx1 + 1 and ky0 <= y <= ky1 + 1) and free(x, y):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
            v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd)
            b.Add(v)
            items.append(v)
            added += 1
        x += 4.0
    y += 4.0
filler.Fill(b.Zones())

# connect every remaining copper island (with GND pads) to the GND plane
isl = 0
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetLayer() == pcbnew.In1_Cu:
        continue
    polys = z.GetFilledPolysList(z.GetLayer())
    vias = [it for it in items if it.Type() == pcbnew.PCB_VIA_T] + [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    for i in range(polys.OutlineCount()):
        ol = polys.Outline(i)
        if any(ol.PointInside(v.GetPosition()) for v in vias):
            continue
        bb = ol.BBox()
        x0, y0 = pcbnew.ToMM(bb.GetX()) - OX, pcbnew.ToMM(bb.GetY()) - OY
        x1, y1 = x0 + pcbnew.ToMM(bb.GetWidth()), y0 + pcbnew.ToMM(bb.GetHeight())
        placed_via = False
        yy = y0
        while yy <= y1 and not placed_via:
            xx = x0
            while xx <= x1:
                pts = [(xx + dx, yy + dy) for dx, dy in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45))]
                if all(ol.PointInside(pcbnew.VECTOR2I(mm(OX + px), mm(OY + py))) for px, py in pts) and free(xx, yy):
                    add_via(xx, yy)
                    isl += 1
                    placed_via = True
                    break
                xx += 0.25
            yy += 0.25
print("island vias:", isl)
filler.Fill(b.Zones())
b.Save(dst)
print("stitching vias:", added, "saved", dst)
