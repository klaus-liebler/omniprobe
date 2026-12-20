"""Generate OmniProbe KiCad 7 schematic from model.py (label-based connectivity)."""
import copy
import math
import os
import sys
import uuid as uuidlib

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Sym, dump, find, findall, parse
import libsym
import model

OUT = sys.argv[1] if len(sys.argv) > 1 else "kicad"
PROJECT = "omniprobe"
NS = uuidlib.UUID("6f1f6a52-3c43-4e0b-9a52-6d756c74696c")
ROOT_UUID = str(uuidlib.uuid5(NS, "root-sheet"))


def uid(*k):
    return str(uuidlib.uuid5(NS, "/".join(map(str, k))))


def S(x):
    return Sym(x)


# ---------------------------------------------------------------- project library (patched symbols)
def build_project_lib():
    src, _ = libsym.load("Power_Management:TPS2051CDBV")
    sym = copy.deepcopy(src)
    sym[1] = "TPS2051CDBV"
    for sub in findall(sym, "symbol"):
        for p in findall(sub, "pin"):
            if find(p, "name")[1] == "OUT":
                p[1] = S("passive")  # two switch outputs share VOUT_SW
    for p in findall(sym, "property"):
        if p[1] == "Description" or p[1] == "ki_description":
            p[2] = "TPS2051C 0.5A current-limited switch (OUT pin as passive for paralleling)"
    lib = [S("kicad_symbol_lib"), [S("version"), 20220914], [S("generator"), S("omniprobe_gen")], sym]
    path = os.path.join(OUT, "omniprobe.kicad_sym")
    open(path, "w").write(dump(lib) + "\n")
    return path


PROJLIB = build_project_lib()


def load(lib_id):
    if lib_id.startswith("OmniProbe:"):
        return libsym.load(lib_id, libpath=os.path.abspath(PROJLIB))
    return libsym.load(lib_id)


# ---------------------------------------------------------------- resolve pins to nets
def resolve(part, pins):
    res = {}
    for key, net in part["pins"].items():
        hit = [p for p in pins if p["num"] == key]
        if not hit:
            hit = [p for p in pins if p["name"] == key]
        if not hit:
            raise SystemExit("%s: pin %r not found" % (part["ref"], key))
        for p in hit:
            res[p["num"]] = net
    unassigned = sorted({p["num"] for p in pins} - set(res))
    if unassigned:
        raise SystemExit("%s: unassigned pins %s" % (part["ref"], unassigned))
    return res


# ---------------------------------------------------------------- layout
G = 2.54
CH = 0.95  # approx label char width (mm) at 1.27mm font


def snap(v):
    return round(v / G) * G


def rot(x, y, r):
    """symbol-local schematic coords (y down) rotated by r degrees (KiCad CCW)."""
    for _ in range(int(r // 90) % 4):
        x, y = y, -x
    return x, y


def pinpos(p, r):
    return rot(p["x"], -p["y"], r)


def outward(p, r=0):
    a = math.radians(p["ang"])
    dx, dy = -round(math.cos(a)), round(math.sin(a))  # schematic coords (y down)
    return rot(dx, dy, r)


def extent(part, sym, pins, netmap, rr=0):
    x0, y0, x1, y1 = libsym.bbox(sym)
    cs = [rot(x, -y, rr) for x, y in ((x0, y0), (x1, y1))]
    l, r = min(c[0] for c in cs), max(c[0] for c in cs)
    t, b = min(c[1] for c in cs), max(c[1] for c in cs)
    for p in pins:
        net = netmap.get(p["num"])
        L = 2.54 + (len(net) * CH + 1.5 if net else 1)
        dx, dy = outward(p, rr)
        px, py = pinpos(p, rr)
        if dx > 0: r = max(r, px + L)
        if dx < 0: l = min(l, px - L)
        if dy > 0: b = max(b, py + L)
        if dy < 0: t = min(t, py - L)
    return l - 1.5, t - 3, r + 1.5, b + 3


items = []
lib_symbols = {}
placed = []

parts = model.PARTS
loaded = {}
for prt in parts:
    sym, pins = load(prt["lib"])
    lib_symbols[prt["lib"]] = sym
    loaded[prt["ref"]] = (sym, pins, resolve(prt, pins))

PAPER = "A2"
PAPER_W, PAPER_H = 594, 420
MARGIN = 12
order = ["usb", "pwr", "tpwr", "mcu", "sig", "conn", "ui", "la"]
BLOCK_W = {"usb": 120, "pwr": 80, "tpwr": 200, "mcu": 200, "sig": 150, "conn": 290, "ui": 120, "la": 120}
texts = []
blocks = []
for grp in order:
    gparts = [p for p in parts if p["group"] == grp]
    cx, cy, rh, bw = 0, 7, 0, 0
    pl = []
    for prt in gparts:
        sym, pins, nm = loaded[prt["ref"]]
        rr = prt.get("rot", 90 if prt["lib"] in ("Device:R", "Device:C", "Device:LED") else 0)
        l, t, r, b = extent(prt, sym, pins, nm, rr)
        w, h = r - l, b - t
        if cx + w > BLOCK_W[grp] and cx > 0:
            cx, cy, rh = 0, cy + rh, 0
        pl.append((prt, cx - l, cy - t, rr))
        cx += w
        bw = max(bw, cx)
        rh = max(rh, h)
    blocks.append((grp, pl, bw, cy + rh))
placed = []
bx, by, brh = MARGIN, MARGIN, 0
for grp, pl, bw, bh in blocks:
    if bx + bw > PAPER_W - MARGIN:
        bx, by, brh = MARGIN, by + brh + 8, 0
    texts.append((model.GROUP_TITLES[grp], bx, by + 4))
    for prt, x, y, rr in pl:
        placed.append((prt, snap(bx + x), snap(by + y), rr))
    bx += bw + 12
    brh = max(brh, bh)
print("sheet used height", round(by + brh))

# ---------------------------------------------------------------- emit symbols, wires, labels
def font(size=1.27):
    return [S("font"), [S("size"), size, size]]


def prop(name, value, x, y, ang=0, hide=False, justify=None):
    eff = [S("effects"), font()]
    if justify:
        eff.append([S("justify")] + [S(j) for j in justify])
    if hide:
        eff.append(S("hide"))
    return [S("property"), name, value, [S("at"), x, y, ang], eff]


body = []
for prt, ox, oy, rr in placed:
    sym, pins, nm = loaded[prt["ref"]]
    ref = prt["ref"]
    su = uid("sym", ref)
    e = [S("symbol"), [S("lib_id"), prt["lib"]], [S("at"), ox, oy, rr], [S("unit"), 1],
         [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")], [S("uuid"), su]]
    lp = {p[1]: p for p in findall(sym, "property")}

    def lpos(name, default):
        p = lp.get(name)
        if p:
            at = find(p, "at")
            dx, dy = rot(float(at[1]), -float(at[2]), rr)
            a = (float(at[3]) if len(at) > 3 else 0) + rr
            return ox + dx, oy + dy, a % 180
        return default

    rx, ry, ra = lpos("Reference", (ox, oy - 5, 0))
    vx, vy, va = lpos("Value", (ox, oy + 5, 0))
    e.append(prop("Reference", ref, rx, ry, ra))
    e.append(prop("Value", prt["value"], vx, vy, va))
    e.append(prop("Footprint", prt["fp"], ox, oy, 0, hide=True))
    e.append(prop("Datasheet", lp["Datasheet"][2] if "Datasheet" in lp else "~", ox, oy, 0, hide=True))
    for p in sorted({p["num"] for p in pins}):
        e.append([S("pin"), p, [S("uuid"), uid("pin", ref, p)]])
    e.append([S("instances"), [S("project"), PROJECT,
              [S("path"), "/" + ROOT_UUID, [S("reference"), ref], [S("unit"), 1]]]])
    body.append(e)

    done = set()
    for p in pins:
        qx, qy = pinpos(p, rr)
        px, py = ox + qx, oy + qy
        key = (round(px, 2), round(py, 2))
        if key in done:
            continue
        done.add(key)
        net = nm[p["num"]]
        if net is None:
            body.append([S("no_connect"), [S("at"), px, py], [S("uuid"), uid("nc", ref, p["num"])]])
            continue
        dx, dy = outward(p, rr)
        ex, ey = px + dx * 2.54, py + dy * 2.54
        body.append([S("wire"), [S("pts"), [S("xy"), px, py], [S("xy"), ex, ey]],
                     [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), uid("w", ref, p["num"])]])
        if dx > 0: ang, just = 0, ["left", "bottom"]
        elif dx < 0: ang, just = 180, ["right", "bottom"]
        elif dy < 0: ang, just = 90, ["left", "bottom"]
        else: ang, just = 270, ["right", "bottom"]
        body.append([S("label"), net, [S("at"), ex, ey, ang], [S("fields_autoplaced")],
                     [S("effects"), font(), [S("justify")] + [S(j) for j in just]],
                     [S("uuid"), uid("lbl", ref, p["num"])]])

# power flags
pf_sym, pf_pins = libsym.load("power:PWR_FLAG")
lib_symbols["power:PWR_FLAG"] = pf_sym
fx = PAPER_W - 120
fy = PAPER_H - 40
for i, net in enumerate(model.PWR_FLAGS):
    ref = "#FLG%02d" % (i + 1)
    x, y = fx + i * 25, fy
    body.append([S("symbol"), [S("lib_id"), "power:PWR_FLAG"], [S("at"), x, y, 0], [S("unit"), 1],
                 [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")], [S("uuid"), uid("sym", ref)],
                 prop("Reference", ref, x, y - 1.9, 0, hide=True), prop("Value", "PWR_FLAG", x, y - 3.8, 0),
                 prop("Footprint", "", x, y, 0, hide=True), prop("Datasheet", "~", x, y, 0, hide=True),
                 [S("pin"), "1", [S("uuid"), uid("pin", ref, 1)]],
                 [S("instances"), [S("project"), PROJECT, [S("path"), "/" + ROOT_UUID, [S("reference"), ref], [S("unit"), 1]]]]])
    body.append([S("wire"), [S("pts"), [S("xy"), x, y], [S("xy"), x, y + 2.54]],
                 [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), uid("w", ref)]])
    body.append([S("label"), net, [S("at"), x, y + 2.54, 270], [S("fields_autoplaced")],
                 [S("effects"), font(), [S("justify"), S("right"), S("bottom")]], [S("uuid"), uid("lbl", ref)]])

for i, (t, x, y) in enumerate(texts):
    body.append([S("text"), t, [S("exclude_from_sim"), S("no")] if False else None, [S("at"), x, y, 0],
                 [S("effects"), font(2.5), [S("justify"), S("left"), S("bottom")]], [S("uuid"), uid("txt", i)]])
body = [[x for x in e if x is not None] for e in body]

notes = ("OmniProbe Rev A - CMSIS-DAP + ESP32 Debugger auf ESP32-S3. Alle Target-Signale 3,3 V. "
         "Pinout siehe docs/pinout.md. U4/U5 nie gleichzeitig einschalten.")
body.append([S("text"), notes, [S("at"), MARGIN, PAPER_H - 12, 0],
             [S("effects"), font(1.8), [S("justify"), S("left"), S("bottom")]], [S("uuid"), uid("txt", "notes")]])

sch = [S("kicad_sch"), [S("version"), 20230121], [S("generator"), S("eeschema")],
       [S("uuid"), ROOT_UUID], [S("paper"), PAPER],
       [S("title_block"), [S("title"), "OmniProbe - ARM/ESP32 Debug Probe"], [S("date"), "2026-11-29"],
        [S("rev"), "A"], [S("company"), "OmniProbe"], [S("comment"), 1, "ESP32-S3, CMSIS-DAP, ESP-Prog compatible"]],
       [S("lib_symbols")] + list(lib_symbols.values())] + body + \
      [[S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]]]

open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w").write(dump(sch) + "\n")

# netlist for PCB step
import json
nets = {}
for prt, ox, oy, rr in placed:
    nets[prt["ref"]] = dict(fp=prt["fp"], value=prt["value"], uuid=uid("sym", prt["ref"]),
                            pads={k: v for k, v in loaded[prt["ref"]][2].items()})
json.dump(nets, open(os.path.join(OUT, "..", "build", "netlist.json"), "w"), indent=1)
print("parts:", len(placed))
