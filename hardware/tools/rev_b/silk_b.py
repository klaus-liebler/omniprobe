"""OmniProbe Rev B silkscreen (Klaus' rules, 2026-11-30), option 2.

usage: kicad-python silk_b.py source.kicad_pcb out.kicad_pcb   (source = state before silk)

- All references / values / extra fields leave the silkscreen (-> F.Fab / B.Fab, value hidden).
- Top (F.Silkscreen): all connector names (1.5 x 1.2 mm knockout, stroke 0.2 mm, at the positions planned by
  lower_b.py), J15 pinout (1.5 knockout, fallback 1.0 mm without knockout), pin-1 dots of J10, J15, J14.
- Bottom (B.Silkscreen, mirrored, readable from below): pinouts of J10 and J14 (1.5 x 1.2 mm knockout).
Changes ONLY silkscreen/fab items; tracks, zones and placement stay untouched.
Board coordinates: origin top-left at (OX, OY) = (50, 50) mm.
"""
import json
import os
import sys

import pcbnew

pcb, out = sys.argv[1:3]
b = pcbnew.LoadBoard(pcb)
mm = pcbnew.FromMM
OX, OY, W = 50.0, 50.0, 45.0
H = round(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetHeight()) - 0.1, 2)
DISPLAY = (3.8, 6.6, 41.2, 51.0)
EDGE = 0.3

NAMES = {"J1": "USB", "J2": "STDC14", "J4": "CORTEX10", "J5": "ESP-JTAG", "J6": "ESP-PROG", "J7": "ESP-PROG",
         "J8": "PI SWD", "J9": "PI UART", "J12": "QWIIC", "J10": "SWD", "J15": "I2C", "J14": "LA"}
SHORT = {"VREF": "VREF", "TCK": "SWCLK", "TMS": "SWDIO", "NRST": "NRST", "TDO": "SWO", "GND": "GND",
         "+3V3": "3V3", "QWIIC_SDA": "SDA", "QWIIC_SCL": "SCL", "LA_5V": "5V", "LA_3V3": "3V3"}
for i in range(8):
    SHORT["LA%d" % i] = "LA%d" % i
PINLABEL = ["J10", "J15", "J14"]
PLAN = {}
SIZE, WIDTH, THICK = 1.5, 1.2, 0.2


def bb_mm(box):
    return (pcbnew.ToMM(box.GetX()) - OX, pcbnew.ToMM(box.GetY()) - OY,
            pcbnew.ToMM(box.GetRight()) - OX, pcbnew.ToMM(box.GetBottom()) - OY)


def hit(a, c, m=0.0):
    return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])


# ---------------------------------------------------------------- 1. refs/values/fields off the silkscreen
moved = 0
for fp in b.GetFootprints():
    fab = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
    for f in fp.GetFields():
        if f.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            moved += 1
            f.SetLayer(fab)
            f.SetVisible(False)
    fp.Reference().SetLayer(fab)
    fp.Value().SetLayer(fab)
    fp.Reference().SetVisible(True)
    fp.Value().SetVisible(False)
    for it in fp.GraphicalItems():
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) \
                and it.GetText() in ("%R", "${REFERENCE}", fp.GetReference()):
            it.SetLayer(fab)
            moved += 1

# ---------------------------------------------------------------- obstacles per side
fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
OBST = {"F": [], "B": []}
for fp in b.GetFootprints():
    for pad in fp.Pads():
        box = bb_mm(pad.GetBoundingBox())
        if pad.IsOnLayer(pcbnew.F_Cu) or pad.IsOnLayer(pcbnew.F_Mask):
            OBST["F"].append((box, "pad", 0.2))
        if pad.IsOnLayer(pcbnew.B_Cu) or pad.IsOnLayer(pcbnew.B_Mask) or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            OBST["B"].append((box, "pad", 0.2))
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_SilkS:
            OBST["F"].append((bb_mm(it.GetBoundingBox()), "silk", 0.2))
        elif it.GetLayer() == pcbnew.B_SilkS:
            OBST["B"].append((bb_mm(it.GetBoundingBox()), "silk", 0.2))
        elif it.GetLayer() == pcbnew.Edge_Cuts:          # D2 cutout
            box = bb_mm(it.GetBoundingBox())
            OBST["F"].append((box, "cutout", 0.4))
            OBST["B"].append((box, "cutout", 0.4))
    side = "B" if fp.IsFlipped() else "F"
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    if cy is not None and cy.OutlineCount():
        OBST[side].append((bb_mm(cy.BBox()), "body:" + fp.GetReference(), 0.05))
OBST["F"].append((DISPLAY, "display", 0.0))
BOARD = (EDGE, EDGE, W - EDGE, H - EDGE)
PLACED = {"F": [], "B": []}


def free(box, side, own=None):
    if box[0] < BOARD[0] or box[1] < BOARD[1] or box[2] > BOARD[2] or box[3] > BOARD[3]:
        return False
    for o, kind, m in OBST[side]:
        if own and kind == "body:" + own:
            continue
        if hit(box, o, m):
            return False
    return all(not hit(box, p, 0.2) for p in PLACED[side])


def make_text(s, x, y, side, rot, knockout, size=SIZE, width=WIDTH, thick=THICK):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(width), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    if side == "B":
        t.SetMirrored(True)
    t.SetTextAngleDegrees(rot)
    t.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    if knockout:
        t.SetIsKnockout(True)
    return t


def text_box(t, knockout):
    """ink box: KiCad's text bbox includes line spacing, so the height is taken from size + stroke (+ knockout margin)"""
    box = bb_mm(t.GetBoundingBox())
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    rot = int(round(t.GetTextAngleDegrees())) % 180
    long_ = (box[2] - box[0]) if rot == 0 else (box[3] - box[1])
    short = pcbnew.ToMM(t.GetTextHeight() + t.GetTextThickness()) + (0.4 if knockout else 0.0)
    w, h = (long_, short) if rot == 0 else (short, long_)
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def comp_box(fp):
    box = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        cy = fp.GetCourtyard(layer)
        if cy is not None and cy.OutlineCount():
            c = bb_mm(cy.BBox())
            box = c if box is None else (min(box[0], c[0]), min(box[1], c[1]), max(box[2], c[2]), max(box[3], c[3]))
    for pad in fp.Pads():
        p = bb_mm(pad.GetBoundingBox())
        box = p if box is None else (min(box[0], p[0]), min(box[1], p[1]), max(box[2], p[2]), max(box[3], p[3]))
    return box


report, fails = [], []


def add(t, box, side, what):
    b.Add(t)
    PLACED[side].append(box)
    p = t.GetPosition()
    report.append("%s %-24s (%.1f, %.1f) rot %d" % ("oben " if side == "F" else "unten", what,
                  pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY, int(t.GetTextAngleDegrees())))


def place_label(ref, s, side, rots=(0, 90)):
    fp = fps[ref]
    cb = comp_box(fp)
    cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
    for rot in rots:
        tb = text_box(make_text(s, 0, 0, side, rot, True), True)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        cands = []
        pl = PLAN.get(ref)
        if pl and side == "F" and int(pl[2]) == rot:
            cands.append((pl[0], pl[1]))
        if side == "B":       # bottom: the connector body is on the other side -> try right under it first
            cands += [(cx, cy), (cx, cy - th), (cx, cy + th), (cx, cy - 2 * th), (cx, cy + 2 * th)]
            for k in range(1, 8):
                for s_ in (-1, 1):
                    cands += [(cx + s_ * k * 0.5, cy), (cx, cy + s_ * k * 0.5)]
        for d in [0.3 + 0.25 * i for i in range(10)]:
            cands += [(cx, cb[3] + d + th / 2), (cx, cb[1] - d - th / 2),
                      (cb[0] - d - tw / 2, cy), (cb[2] + d + tw / 2, cy)]
            for f in (-0.25, 0.25, -0.5, 0.5):
                cands += [(cx + f * tw, cb[3] + d + th / 2), (cx + f * tw, cb[1] - d - th / 2),
                          (cb[0] - d - tw / 2, cy + f * th * 2), (cb[2] + d + tw / 2, cy + f * th * 2)]
        for x, y in cands:
            t = make_text(s, x, y, side, rot, True)
            box = text_box(t, True)
            if free(box, side, own=ref if side == "B" else None):
                add(t, box, side, "%s %s" % (ref, s))
                return True
    fails.append("%s label '%s' (%s) found no free spot" % (ref, s, side))
    return False


def place_pin_labels(ref, nets, side):
    fp = fps[ref]
    pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()))
    cb = comp_box(fp)
    cx, cyc = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
    horiz_row = (cb[2] - cb[0]) > (cb[3] - cb[1])
    ok = 0
    if ref == "J14":
        return row_labels(ref, nets, side, pads)
    for pad in pads:
        pb = bb_mm(pad.GetBoundingBox())
        px, py = (pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2
        n = nets.get(pad.GetNumber())
        s = SHORT.get(n, n or "")
        done = False
        for rot, size, width, thick, ko in [(r_, SIZE, WIDTH, THICK, True) for r_ in ((90, 0) if horiz_row else (0, 90))] +                 [(r_, 1.0, 0.8, 0.16, False) for r_ in ((90, 0) if horiz_row else (0, 90))]:
            tb = text_box(make_text(s, 0, 0, side, rot, ko, size, width, thick), ko)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            hw, hh = (pb[2] - pb[0]) / 2, (pb[3] - pb[1]) / 2
            if horiz_row:     # prefer the side towards the board centre; pad-near first, then outside the courtyard
                cands = [(px, py + hh + 0.35 + th / 2), (px, py - hh - 0.35 - th / 2),
                         (px, cb[3] + 0.3 + th / 2), (px, cb[1] - 0.3 - th / 2)]
                if py > H / 2:
                    cands = [cands[1], cands[0], cands[3], cands[2]]
            else:
                cands = [(px + hw + 0.35 + tw / 2, py), (px - hw - 0.35 - tw / 2, py),
                         (cb[2] + 0.3 + tw / 2, py), (cb[0] - 0.3 - tw / 2, py)]
                if px < cx:
                    cands = [cands[1], cands[0], cands[3], cands[2]]
            for x, y in cands:
                t = make_text(s, x, y, side, rot, ko, size, width, thick)
                box = text_box(t, ko)
                if free(box, side, own=ref):
                    add(t, box, side, "%s pin %s %s%s" % (ref, pad.GetNumber(), s, "" if ko else " (1,0 mm)"))
                    ok += 1
                    done = True
                    break
            if done:
                break
        if not done:
            fails.append("%s pin %s label '%s' (%s) found no free spot" % (ref, pad.GetNumber(), s, side))
    return ok, len(pads)


def row_labels(ref, nets, side, pads):
    """2-row socket at the board edge: one text per row, 'odd even' (reads in column order from below)"""
    byn = {p.GetNumber(): p for p in pads}
    ok = 0
    for k in range(len(pads) // 2):
        po, pe = byn[str(2 * k + 1)], byn[str(2 * k + 2)]
        s = "%s %s" % (SHORT.get(nets[po.GetNumber()], nets[po.GetNumber()]), SHORT.get(nets[pe.GetNumber()], nets[pe.GetNumber()]))
        pb = bb_mm(pe.GetBoundingBox())
        ob = bb_mm(po.GetBoundingBox())
        py = (pb[1] + pb[3]) / 2
        inward = -1 if (ob[0] + ob[2]) > (pb[0] + pb[2]) else 1      # side of the even column away from the odd one
        edge = pb[0] if inward < 0 else pb[2]
        done = False
        # 1.5 mm knockout first; pin names may fall back to 1.0 mm without knockout (Klaus' rule 4)
        for size, width, thick, ko in ((SIZE, WIDTH, THICK, True), (1.0, 0.8, 0.16, False)):
            tb = text_box(make_text(s, 0, 0, side, 0, ko, size, width, thick), ko)
            tw = tb[2] - tb[0]
            for d in (0.35, 0.6, 0.9, 1.3, 1.8, 2.4, 3.0, 3.6, 4.2, 4.8, 5.5):
                x = edge + inward * (d + tw / 2)
                t = make_text(s, x, py, side, 0, ko, size, width, thick)
                box = text_box(t, ko)
                if free(box, side, own=ref):
                    add(t, box, side, "%s pins %s/%s %s%s" % (ref, po.GetNumber(), pe.GetNumber(), s, "" if ko else " (1,0 mm)"))
                    ok += 2
                    done = True
                    break
            if done:
                break
        if not done:
            fails.append("%s row %d label '%s' (%s) found no free spot" % (ref, k + 1, s, side))
    return ok, len(pads)


def pin1_dot(ref, sides=("F", "B")):
    fp = fps[ref]
    p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0]
    pb = bb_mm(p1.GetBoundingBox())
    px, py = (pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2
    for side in sides:
        offs = []
        for e in (0.6, 1.0, 1.5, 2.0):
            hw, hh = (pb[2] - pb[0]) / 2 + e, (pb[3] - pb[1]) / 2 + e
            offs += [(-hw, 0), (hw, 0), (0, -hh), (0, hh), (-hw, -hh), (hw, -hh), (-hw, hh), (hw, hh)]
        for dx, dy in offs:
            x, y = px + dx, py + dy
            box = (x - 0.3, y - 0.3, x + 0.3, y + 0.3)
            if free(box, side, own=ref):
                c = pcbnew.PCB_SHAPE(b)
                c.SetShape(pcbnew.SHAPE_T_CIRCLE)
                c.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
                c.SetCenter(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
                c.SetEnd(pcbnew.VECTOR2I(mm(OX + x + 0.2), mm(OY + y)))
                c.SetWidth(mm(0.2))
                c.SetFilled(True)
                b.Add(c)
                PLACED[side].append(box)
                report.append("%s %-24s (%.1f, %.1f)" % ("oben " if side == "F" else "unten", ref + " Pin-1-Punkt", x, y))
                break
        else:
            fails.append("%s pin-1 dot (%s) found no free spot" % (ref, side))


nl = json.load(open(os.path.join(os.path.dirname(os.path.abspath(out)), "..", "build", "netlist_b.json")))
PLAN.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(out)), "..", "build", "silk_plan_b.json"))))
counts = {}
# top: names + J15 pinout + pin-1 dots
place_label("J1", "USB", "F")
for ref in ["J2", "J4", "J5", "J12", "J8", "J9", "J6", "J7", "J10", "J15", "J14"]:
    place_label(ref, NAMES[ref], "F")
counts["J15"] = place_pin_labels("J15", nl["J15"]["num"], "F")
for ref in PINLABEL:
    pin1_dot(ref, ("F",))
# bottom: pinouts of J10 and J14
for ref in ("J14", "J10"):
    pin1_dot(ref, ("B",))
    counts[ref] = place_pin_labels(ref, nl[ref]["num"], "B")

b.Save(out)
print("texts/fields moved off silk:", moved)
for r, (ok, n) in counts.items():
    print("PINS %s %d/%d" % (r, ok, n))
for r in report:
    print("SET", r)
for f in fails:
    print("FAIL", f)
