"""Label-aware placement of everything below the display (Rev B, Klaus' option 2).

Each connector is placed together with the top-side silkscreen areas its labels need:
names 1.5 x 1.2 mm knockout (all connectors), J15 pin names 1.0 x 0.8 mm next to the pins.
The pinouts of J10 and J14 go to B.Silkscreen (silk_b.py) and need no space on top.
Small SMD parts of the lower area (ESD arrays, RGB driver) go under the display (<= 2.3 mm high)
via the normal packer in gen_pcb_b.py.
Randomised greedy packing on rectangles; planned name positions -> build/silk_plan_b.json.
"""
import json
import os
import random

import pcbnew

NAMES = {"J2": "STDC14", "J4": "CORTEX10", "J5": "ESP-JTAG", "J6": "ESP-PROG", "J7": "ESP-PROG",
         "J8": "PI SWD", "J9": "PI UART", "J12": "QWIIC", "J10": "SWD", "J15": "I2C", "J14": "LA"}
TOP = 51.6                     # first free y below the display (display ends at 51.0)
GAP = 0.3
M = 0.25                       # clearance between part rectangles


def overlap(a, b, m=0.1):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def measure(g, s, size, width, thick, rot, ko):
    t = pcbnew.PCB_TEXT(g.board)
    t.SetText(s)
    t.SetTextSize(pcbnew.VECTOR2I(g.mm(width), g.mm(size)))
    t.SetTextThickness(g.mm(thick))
    if ko:
        t.SetIsKnockout(True)
    long_ = pcbnew.ToMM(t.GetBoundingBox().GetWidth())
    short = size + thick + (0.4 if ko else 0.0)
    return (long_, short) if rot == 0 else (short, long_)


def shift(r, dx, dy):
    return (r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy)


def layout(g):
    W, H = g.W, g.H
    issues = []
    plan = {}
    fixed = []

    def name_opts(ref, cb, sides, rot90=False):
        out = []
        rots = ((0, 90) if rot90 else (0,))
        if ref in ("J12", "J8", "J9"):
            rots = (90, 0)          # edge connectors: vertical name saves width
        for rot in rots:
            w, h = measure(g, NAMES[ref], 1.5, 1.2, 0.2, rot, True)
            cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
            d = {"below": (cx - w / 2, cb[3] + GAP, cx + w / 2, cb[3] + GAP + h),
                 "above": (cx - w / 2, cb[1] - GAP - h, cx + w / 2, cb[1] - GAP),
                 "right": (cb[2] + GAP, cy - h / 2, cb[2] + GAP + w, cy + h / 2),
                 "left": (cb[0] - GAP - w, cy - h / 2, cb[0] - GAP, cy + h / 2)}
            out += [(d[s], rot) for s in sides]
        return out

    # ------------------------------------------------ fixed: bottom row + names, holes, SW2
    yb = H - 0.35 - 3.75
    for ref, x in (("J2", 8.25), ("J4", 23.15), ("J5", 36.95)):
        g.put(ref, x, yb, 0)
        nr, _ = name_opts(ref, g.placed[ref], ("above",))[0]
        fixed += [(g.placed[ref], "part"), (nr, "label")]
        plan[ref] = [(nr[0] + nr[2]) / 2, (nr[1] + nr[3]) / 2, 0]
    hy = H - 11.8
    g.put("H3", 2.3, hy, 0, "o")
    g.put("H4", 42.7, hy, 0, "o")
    for h in ("H3", "H4", "SW2"):
        fixed.append((g.placed[h], "part"))

    # ------------------------------------------------ block shapes (relative to the courtyard centre)
    def shape(ref, rot, extra=None, sides=(), rot90=False):
        g.put(ref, 0, 0, rot)
        cb = g.placed[ref]
        ex = extra(cb) if extra else []
        names = name_opts(ref, cb, sides, rot90) if ref in NAMES else [(None, 0)]
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        return dict(ref=ref, rot=rot, cb=shift(cb, -cx, -cy), ex=[shift(r, -cx, -cy) for r in ex],
                    names=[(shift(r, -cx, -cy) if r else None, ro) for r, ro in names])

    def j15_extra(cb):        # vertical 1x04 -> pin names right of the pins
        w, h = measure(g, "GND", 1.0, 0.8, 0.16, 0, False)
        return [(cb[2] + 0.05, cb[1] + 0.3, cb[2] + GAP + w + 0.3, cb[3] - 0.3)]

    def j15h_extra(cb):       # horizontal 1x04 -> pin names (rot 90) above the pins
        w, h = measure(g, "GND", 1.0, 0.8, 0.16, 90, False)
        return [(cb[0] + 0.3, cb[1] - GAP - h - 0.3, cb[2] - 0.3, cb[1] - 0.05)]

    ALL4 = ("below", "above", "right", "left")
    edge = {ref: g.mouth_rot(ref, sig, "l") for ref, sig in
            (("J12", ["1", "2", "3", "4"]), ("J8", ["1", "2", "3"]), ("J9", ["1", "2", "3"]))}
    blocks = {
        "J14": [shape("J14", 0, None, ("above", "left"), True)],
        "J12": [shape("J12", edge["J12"], None, ("right",), True)],
        "J8": [shape("J8", edge["J8"], None, ("right",), True)],
        "J9": [shape("J9", edge["J9"], None, ("right",), True)],
        "SW1": [shape("SW1", 0)],
        "J6": [shape("J6", r, None, ALL4, True) for r in (0, 90)],
        "J7": [shape("J7", r, None, ALL4, True) for r in (90, 0)],
        "BZ1": [shape("BZ1", 0)],
        "J10": [shape("J10", r, None, ALL4, True) for r in (90, 0)],
        "J15": [shape("J15", 0, j15_extra, ("below", "above", "left"), True),
                shape("J15", 90, j15h_extra, ("below", "right", "left"), True)],
    }

    def inside(r):
        return r[0] >= 0.3 and r[1] >= TOP and r[2] <= W - 0.3 and r[3] <= H - 0.3

    def ok(r, occ, kind):
        if not inside(r):
            return False
        for o, k in occ:
            if overlap(r, o, M if (k == "part" or kind == "part") else 0.2):
                return False
        return True

    def grid(a, b, s=0.5):
        n = int((b - a) / s) + 1
        return [round(a + i * s, 3) for i in range(max(n, 0))]

    def place_all(order, rng):
        occ = list(fixed)
        res = {}
        for ref in order:
            done = False
            for s in blocks[ref]:
                cb = s["cb"]
                w, h = cb[2] - cb[0], cb[3] - cb[1]
                if ref in ("J12", "J8", "J9"):
                    xs = [0.35 + w / 2]
                elif ref == "J14":
                    xs = [W - 0.3 - w / 2]
                else:
                    xs = grid(0.3 + w / 2, W - 0.3 - w / 2)
                ys = grid(TOP + h / 2, H - 0.3 - h / 2)
                if rng.random() < 0.5:
                    ys = ys[::-1]
                if rng.random() < 0.5:
                    xs = xs[::-1]
                for y in ys:
                    for x in xs:
                        c = shift(cb, x, y)
                        if not ok(c, occ, "part"):
                            continue
                        ex = [shift(r, x, y) for r in s["ex"]]
                        if not all(ok(r, occ, "label") for r in ex):
                            continue
                        nm = None
                        for r, rot in s["names"]:
                            if r is None:
                                nm = (None, 0)
                                break
                            rr = shift(r, x, y)
                            if ok(rr, occ + [(e, "label") for e in ex], "label"):
                                nm = (rr, rot)
                                break
                        if nm is None:
                            continue
                        occ += [(c, "part")] + [(e, "label") for e in ex] + ([(nm[0], "label")] if nm[0] else [])
                        res[ref] = (s, x, y, nm)
                        done = True
                        break
                    if done:
                        break
                if done:
                    break
            if not done:
                return None, ref
        return res, None

    rng = random.Random(1)
    base = ["J14", "J12", "J8", "J9", "SW1", "J6", "J7", "BZ1", "J10", "J15"]
    best, fails = None, {}
    for attempt in range(int(os.environ.get("OMNI_TRIES", "300"))):
        order = list(base) if attempt == 0 else base[:1] + rng.sample(base[1:], len(base) - 1)
        res, fail = place_all(order, rng)
        if res:
            best = res
            break
        fails[fail] = fails.get(fail, 0) + 1
    if best is None:
        issues.append("lower layout: H=%.1f too short (unplaceable counts %s)" % (H, fails))
        return {"issues": issues, "plan": plan, "ok": False}
    for ref, (s, x, y, nm) in best.items():
        g.put(ref, x, y, s["rot"])
        if nm[0]:
            r = nm[0]
            plan[ref] = [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2, nm[1]]
    sc = g.placed["SW1"]
    g.put("D2", (sc[0] + sc[2]) / 2, (sc[1] + sc[3]) / 2 + 4.7, 0, "c", bottom=True)
    json.dump(plan, open(os.path.join(g.ROOT, "build", "silk_plan_b.json"), "w"), indent=1)
    return {"issues": issues, "plan": plan, "ok": True}
