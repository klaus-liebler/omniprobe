"""Tiny schematic construction kit: grid-unit placement, wires, power symbols, labels,
automatic junctions/splitting and an independent connectivity check against model.py.

All coordinates are in grid units (1 u = 2.54 mm), y grows downwards (screen).
"""
import copy
import math
import os
import sys
import uuid as uuidlib

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Sym, dump, find, findall
import libsym
import model
import icsym

S = Sym
G = 2.54
NS = uuidlib.UUID("6f1f6a52-3c43-4e0b-9a52-6d756c74696c")
ROOT_UUID = str(uuidlib.uuid5(NS, "root-sheet-ch347"))
PROJECT = "omniprobe_ch347"


def uid(*k):
    return str(uuidlib.uuid5(NS, "/".join(map(str, k))))


def mm(v):
    return round(v * G, 4)


def rot(x, y, r):
    for _ in range(int(r // 90) % 4):
        x, y = y, -x
    return x, y


# ---------------------------------------------------------------- project library
PROJLIB = None
POWER_NETS = {"GND": "power:GND", "+3V3": "power:+3V3", "+1V8": "power:+1V8", "VBUS": "power:VBUS", "PWR_FLAG": "power:PWR_FLAG"}
CUSTOM_POWER = ["VOUT", "VREF", "3V3_EXT", "5V_EXT"]


def build_project_lib(outdir):
    global PROJLIB
    syms = []
    for name in icsym.SPECS:
        syms.append(icsym.make(name))
    base, _ = libsym.load("power:+3V3")
    for net in CUSTOM_POWER:
        s = copy.deepcopy(base)
        s[1] = net
        for p in findall(s, "property"):
            if p[1] == "Value":
                p[2] = net
            if p[1] in ("ki_description", "Description"):
                p[2] = "Power symbol %s" % net
        for sub in findall(s, "symbol"):
            sub[1] = sub[1].replace("+3V3", net)
            for pn in findall(sub, "pin"):
                find(pn, "name")[1] = ""
        syms.append(s)
    lib = [S("kicad_symbol_lib"), [S("version"), 20220914], [S("generator"), S("omniprobe_gen")]] + syms
    PROJLIB = os.path.abspath(os.path.join(outdir, "omniprobe_ch347.kicad_sym"))
    open(PROJLIB, "w", encoding="utf8").write(dump(lib) + "\n")
    for net in CUSTOM_POWER:
        POWER_NETS[net] = "OmniProbe:" + net


def load(lib_id):
    if lib_id.startswith("OmniProbe:"):
        return libsym.load(lib_id, libpath=PROJLIB)
    return libsym.load(lib_id)


# ---------------------------------------------------------------- sheet state
class Sheet:
    def __init__(self):
        self.syms = {}        # ref -> dict
        self.lib = {}
        self.wires = []       # ((x,y),(x,y))
        self.labels = []      # (net, (x,y), side, kind)
        self.powers = []      # (net, (x,y), rot, ref)
        self.ncs = []
        self.texts = []
        self.frames = []
        self.npwr = 0
        self.bare = set()
        self.parts = {p["ref"]: p for p in model.PARTS}

    # ------------------------------------------------ symbols
    def place(self, ref, at, rot_=0, anchor=None, mirror=None, props=None):
        prt = self.parts[ref]
        sym, pins = load(prt["lib"])
        self.lib[prt["lib"]] = sym
        nets = resolve(prt, pins)
        d = dict(ref=ref, prt=prt, sym=sym, pins=pins, nets=nets, rot=rot_, mirror=mirror, props=props or {})
        d["at"] = (0, 0)
        if anchor is not None:
            px, py = self._pinrel(d, anchor)
            d["at"] = (at[0] - px, at[1] - py)
        else:
            d["at"] = tuple(at)
        self.syms[ref] = d
        return d

    def _pinrel(self, d, key):
        p = self._findpin(d, key)
        x, y = p["x"] / G, -p["y"] / G
        if d["mirror"] == "x":
            y = -y
        if d["mirror"] == "y":
            x = -x
        return rot(x, y, d["rot"])

    def _findpin(self, d, key):
        key = str(key)
        hit = [p for p in d["pins"] if p["num"] == key] or [p for p in d["pins"] if p["name"] == key]
        if not hit:
            raise SystemExit("%s: no pin %s" % (d["ref"], key))
        locs = {(p["x"], p["y"]) for p in hit}
        if len(locs) > 1:
            raise SystemExit("%s: pin name %s ambiguous" % (d["ref"], key))
        return hit[0]

    def pin(self, ref, key):
        d = self.syms[ref]
        x, y = self._pinrel(d, key)
        return (round(d["at"][0] + x, 3), round(d["at"][1] + y, 3))

    def two(self, ref, p1, direction, props=None, length=None):
        """Place a 2-terminal part with pin 1 at p1 and pin 2 in `direction` (d/u/l/r)."""
        prt = self.parts[ref]
        lib = prt["lib"]
        # default orientation: R/C pin1 top -> pin2 below (d); LED/SW/JP pin1 left -> pin2 right (r)
        vert0 = lib in ("Device:R", "Device:C", "Device:C_Polarized", "Device:Polyfuse")
        table = {True: {"d": 0, "u": 180, "r": 90, "l": 270}, False: {"r": 0, "l": 180, "u": 90, "d": 270}}
        r = table[vert0][direction]
        first = [p for p in load(lib)[1] if p["num"] in ("1",)][0]["num"]
        self.place(ref, p1, r, anchor=first, props=props)
        return self.pin(ref, "2")

    # ------------------------------------------------ wiring
    def wire(self, *pts):
        pts = [tuple(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if a[0] != b[0] and a[1] != b[1]:
                raise SystemExit("diagonal wire %s %s" % (a, b))
            self.wires.append((a, b))
        return pts[-1]

    def hv(self, a, b):
        """horizontal first, then vertical"""
        return self.wire(a, (b[0], a[1]), b)

    def vh(self, a, b):
        return self.wire(a, (a[0], b[1]), b)

    def pwr(self, net, at, rot_=0, stub=None):
        """power symbol; stub = list of points from `at` to symbol location"""
        p = tuple(at)
        if stub:
            pts = [p] + [tuple(s) for s in stub]
            self.wire(*pts)
            p = pts[-1]
        if net == "GND" and rot_ == 0:
            pass
        self.npwr += 1
        self.powers.append((net, p, rot_, "#PWR%03d" % self.npwr))
        return p

    def gnd(self, at, stub=None, rot_=0, bare=False):
        """bare: symbol without the text GND (dense connector pinouts)"""
        p = self.pwr("GND", at, rot_, stub)
        if bare:
            self.bare.add(self.powers[-1][3])
        return p

    def flag(self, at, stub=None):
        p = tuple(at)
        if stub:
            pts = [p] + [tuple(x) for x in stub]
            self.wire(*pts)
            p = pts[-1]
        self.npwr += 1
        self.powers.append(("PWR_FLAG", p, 0, "#FLG%03d" % self.npwr))
        return p

    def label(self, net, at, side="r", stub=None, kind="label"):
        p = tuple(at)
        if stub:
            self.wire(p, tuple(stub))
            p = tuple(stub)
        self.labels.append((net, p, side, kind))
        return p

    def nc(self, at):
        self.ncs.append(tuple(at))

    def text(self, t, at, size=1.27, bold=False, just="left"):
        self.texts.append((t, tuple(at), size, bold, just))

    def frame(self, x0, y0, x1, y1, title):
        self.frames.append((x0, y0, x1, y1, title))


# ---------------------------------------------------------------- helpers
def resolve(part, pins):
    res = {}
    for key, net in part["pins"].items():
        hit = [p for p in pins if p["num"] == key] or [p for p in pins if p["name"] == key]
        if not hit:
            raise SystemExit("%s: pin %r not found" % (part["ref"], key))
        for p in hit:
            res[p["num"]] = net
    missing = sorted({p["num"] for p in pins} - set(res))
    if missing:
        raise SystemExit("%s: unassigned pins %s" % (part["ref"], missing))
    return res


def on_seg(p, a, b):
    """p strictly inside segment a-b"""
    if a[0] == b[0] == p[0]:
        return min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if a[1] == b[1] == p[1]:
        return min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False


def key(p):
    return (round(p[0], 3), round(p[1], 3))


# ---------------------------------------------------------------- connectivity + checks
def analyse(sh):
    """split wires at connection points, compute junctions, check nets against model."""
    items = []  # (point, kind, info)
    for ref, d in sh.syms.items():
        seen = set()
        for p in d["pins"]:
            pt = key(sh.pin(ref, p["num"]))
            items.append((pt, "pin", (ref, p["num"], d["nets"][p["num"]])))
    for net, p, r, ref in sh.powers:
        items.append((key(p), "flag" if net == "PWR_FLAG" else "pwr", net))
    for net, p, side, kind in sh.labels:
        items.append((key(p), "lbl", net))
    for p in sh.ncs:
        items.append((key(p), "nc", None))
    pts = {key(a) for w in sh.wires for a in w} | {it[0] for it in items}
    # split
    segs = []
    for a, b in sh.wires:
        a, b = key(a), key(b)
        inner = sorted([p for p in pts if on_seg(p, a, b)], key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
        chain = [a] + inner + [b]
        segs += list(zip(chain, chain[1:]))
    # dedupe / overlap check
    errs = []
    segset = set()
    for a, b in segs:
        k = tuple(sorted((a, b)))
        if k in segset:
            errs.append("overlapping wire %s" % (k,))
        segset.add(k)
    # union-find on points
    par = {}

    def f(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def u(a, b):
        par[f(a)] = f(b)

    for a, b in segset:
        u(a, b)
    deg = {}
    for a, b in segset:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    for pt, kind, info in items:
        f(pt)
    # label/power names join groups by name
    names = {}
    for pt, kind, info in items:
        if kind in ("pwr", "lbl"):
            names.setdefault(info, []).append(pt)
    for n, ps in names.items():
        for p in ps[1:]:
            u(ps[0], p)
    groups = {}
    for pt, kind, info in items:
        groups.setdefault(f(pt), []).append((kind, info, pt))
    # check
    for g, its in groups.items():
        lnames = {i for k, i, _ in its if k in ("pwr", "lbl")}
        mnets = {i[2] for k, i, _ in its if k == "pin"}
        if len(lnames) > 1:
            errs.append("names shorted: %s" % lnames)
        if len(mnets) > 1:
            errs.append("model nets shorted: %s at %s" % (mnets, [p for k, i, p in its if k == 'pin'][:3]))
        if lnames and mnets and lnames != mnets:
            errs.append("label %s on model net %s" % (lnames, mnets))
        pinc = [i for k, i, _ in its if k == "pin"]
        if None in mnets:
            if len(its) > 2 or not any(k == "nc" for k, _, _ in its):
                errs.append("NC pin %s not flagged / connected" % (pinc,))
        nwires = sum(1 for k, i, p in its if deg.get(p))
    # every model net must be one group
    netgroups = {}
    for pt, kind, info in items:
        if kind == "pin" and info[2]:
            netgroups.setdefault(info[2], set()).add(f(pt))
    for n, gs in netgroups.items():
        if len(gs) > 1:
            locs = []
            for gg in gs:
                locs.append([i[:2] for k, i, _ in groups[gg] if k == "pin"][:4])
            errs.append("net %s split into %d groups: %s" % (n, len(gs), locs))
    # dangling wire ends
    itempts = {it[0] for it in items}
    for p, dg in deg.items():
        if dg == 1 and p not in itempts:
            errs.append("dangling wire end at %s" % (p,))
    # isolated pins (not on wire, alone at point, no NC)
    cnt = {}
    for pt, kind, info in items:
        cnt.setdefault(pt, []).append(kind)
    for pt, kind, info in items:
        if kind == "pin" and info[2] is not None and not deg.get(pt) and len(cnt[pt]) == 1:
            errs.append("unconnected pin %s.%s (%s)" % info)
    # pins lying on wire interior of original (unsplit) wires but of another net -> caught by short check.
    # junctions: points with >=3 connections (wire ends + pins/pwr/lbl)
    junc = []
    for p in set(deg) :
        n = deg[p] + sum(1 for k in cnt.get(p, []) if k in ("pin", "pwr", "flag"))
        if n >= 3:
            junc.append(p)
    return sorted(segset), sorted(junc), errs


# ---------------------------------------------------------------- emit
def font(size=1.27, bold=False):
    f = [S("font"), [S("size"), size, size]]
    if bold:
        f.append(S("bold"))
    return f


def prop(name, value, x, y, ang=0, hide=False, justify=None, size=1.27):
    eff = [S("effects"), font(size)]
    if justify:
        eff.append([S("justify")] + [S(j) for j in justify])
    if hide:
        eff.append(S("hide"))
    return [S("property"), name, value, [S("at"), x, y, ang], eff]


def flipj(j):
    if not j:
        return j
    return [{"left": "right", "right": "left"}.get(x, x) for x in j]


def emit(sh, path, paper="A2", title="OmniProbe", date="2026-11-30", rev="B", comments=()):
    segs, junc, errs = analyse(sh)
    body = []
    for ref, d in sorted(sh.syms.items()):
        prt = d["prt"]
        ox, oy = d["at"]
        e = [S("symbol"), [S("lib_id"), prt["lib"]], [S("at"), mm(ox), mm(oy), d["rot"]]]
        if d["mirror"]:
            e.append([S("mirror"), S(d["mirror"])])
        e += [[S("unit"), 1], [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("yes" if prt.get("dnp") else "no")],
              [S("uuid"), uid("sym", ref)]]
        lp = {p[1]: p for p in findall(d["sym"], "property")}
        pr = d["props"]
        two = len({(p["x"], p["y"]) for p in d["pins"]}) == 2 and not prt["lib"].startswith("Connector")
        horiz = None
        if two:
            a, b = [sh.pin(ref, p["num"]) for p in d["pins"]][:2]
            horiz = a[1] == b[1]

        def place_field(name, idx):
            if name in pr:
                dx, dy, just = pr[name]
                return mm(ox + dx), mm(oy + dy), 0, just
            if two and horiz is not None:
                if horiz:
                    return mm(ox), mm(oy + (-1.0 if idx == 0 else 1.0)), 0, None
                return mm(ox + 0.8), mm(oy + (-0.5 if idx == 0 else 0.5)), 0, ["left"]
            p = lp.get(name)
            if p:
                at = find(p, "at")
                lx, ly = float(at[1]) / G, -float(at[2]) / G
                if d["mirror"] == "x":
                    ly = -ly
                if d["mirror"] == "y":
                    lx = -lx
                dx, dy = rot(lx, ly, d["rot"])
                eff = find(p, "effects")
                j = find(eff, "justify") if eff else None
                return mm(ox + dx), mm(oy + dy), 0, ([str(x) for x in j[1:]] if j else None)
            return mm(ox), mm(oy), 0, None

        rx, ry, ra, rj = place_field("ref", 0)
        vx, vy, va, vj = place_field("val", 1)
        ra = va = d["rot"] % 180   # field angle is stored in symbol frame: compensate -> horizontal text
        if d["rot"] in (90, 180) or d["mirror"] == "y":
            rj, vj = flipj(rj), flipj(vj)
        e.append(prop("Reference", ref, rx, ry, ra, justify=rj))
        e.append(prop("Value", prt["value"], vx, vy, va, justify=vj, hide=prt["lib"].startswith("Mechanical") and False))
        e.append(prop("Footprint", prt["fp"], mm(ox), mm(oy), 0, hide=True))
        e.append(prop("Datasheet", lp["Datasheet"][2] if "Datasheet" in lp else "~", mm(ox), mm(oy), 0, hide=True))
        if prt.get("lcsc"):
            e.append(prop("LCSC", prt["lcsc"], mm(ox), mm(oy), 0, hide=True))
        for pn in sorted({p["num"] for p in d["pins"]}):
            e.append([S("pin"), pn, [S("uuid"), uid("pin", ref, pn)]])
        e.append([S("instances"), [S("project"), PROJECT,
                  [S("path"), "/" + ROOT_UUID, [S("reference"), ref], [S("unit"), 1]]]])
        body.append(e)
    # power symbols
    for net, p, r, ref in sh.powers:
        lid = POWER_NETS[net]
        sym, _ = load(lid)
        sh.lib[lid] = sym
        x, y = p
        down = net in ("GND",)
        if net == "PWR_FLAG":
            down = False
        tx, ty = rot(0, 1.4 if down else -1.4, r)
        e = [S("symbol"), [S("lib_id"), lid], [S("at"), mm(x), mm(y), r], [S("unit"), 1],
             [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")], [S("uuid"), uid("sym", ref, net, p)],
             prop("Reference", ref, mm(x), mm(y), 0, hide=True),
             prop("Value", net, mm(x + tx), mm(y + ty), r % 180, hide=ref in sh.bare,
                  justify=flipj(["left"] if tx > 0.1 else ["right"] if tx < -0.1 else None) if r in (90, 180)
                  else (["left"] if tx > 0.1 else ["right"] if tx < -0.1 else None)),
             prop("Footprint", "", mm(x), mm(y), 0, hide=True), prop("Datasheet", "", mm(x), mm(y), 0, hide=True),
             [S("pin"), "1", [S("uuid"), uid("pin", ref, net, p)]],
             [S("instances"), [S("project"), PROJECT, [S("path"), "/" + ROOT_UUID, [S("reference"), ref], [S("unit"), 1]]]]]
        body.append(e)
    for i, (a, b) in enumerate(segs):
        body.append([S("wire"), [S("pts"), [S("xy"), mm(a[0]), mm(a[1])], [S("xy"), mm(b[0]), mm(b[1])]],
                     [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), uid("w", a, b)]])
    for p in junc:
        body.append([S("junction"), [S("at"), mm(p[0]), mm(p[1])], [S("diameter"), 0], [S("color"), 0, 0, 0, 0],
                     [S("uuid"), uid("j", p)]])
    for p in sh.ncs:
        body.append([S("no_connect"), [S("at"), mm(p[0]), mm(p[1])], [S("uuid"), uid("nc", p)]])
    for i, (net, p, side, kind) in enumerate(sh.labels):
        ang, just = {"r": (0, ["left", "bottom"]), "l": (180, ["right", "bottom"]),
                     "u": (90, ["left", "bottom"]), "d": (270, ["right", "bottom"])}[side]
        if kind == "global":
            gj = {"r": ["left"], "l": ["right"], "u": ["left"], "d": ["right"]}[side]
            body.append([S("global_label"), net, [S("shape"), S("bidirectional")], [S("at"), mm(p[0]), mm(p[1]), ang],
                         [S("fields_autoplaced")], [S("effects"), font(), [S("justify")] + [S(j) for j in gj]],
                         [S("uuid"), uid("gl", net, p)],
                         [S("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [S("at"), 0, 0, 0],
                          [S("effects"), font(), S("hide")]]])
        else:
            body.append([S("label"), net, [S("at"), mm(p[0]), mm(p[1]), ang], [S("fields_autoplaced")],
                         [S("effects"), font(), [S("justify")] + [S(j) for j in just]], [S("uuid"), uid("lbl", net, p)]])
    for i, (x0, y0, x1, y1, t) in enumerate(sh.frames):
        body.append([S("rectangle"), [S("start"), mm(x0), mm(y0)], [S("end"), mm(x1), mm(y1)],
                     [S("stroke"), [S("width"), 0.254], [S("type"), S("dash")], [S("color"), 0, 0, 0, 0]],
                     [S("fill"), [S("type"), S("none")]], [S("uuid"), uid("frame", i)]])
        body.append([S("text"), t, [S("at"), mm(x0 + 0.6), mm(y0 + 1.4), 0],
                     [S("effects"), font(2.0, True), [S("justify"), S("left"), S("bottom")]], [S("uuid"), uid("ft", i)]])
    for i, (t, p, size, bold, just) in enumerate(sh.texts):
        body.append([S("text"), t, [S("at"), mm(p[0]), mm(p[1]), 0],
                     [S("effects"), font(size, bold), [S("justify"), S(just), S("bottom")]], [S("uuid"), uid("txt", i, t)]])
    tb = [S("title_block"), [S("title"), title], [S("date"), date], [S("rev"), rev], [S("company"), "OmniProbe"]]
    for i, c in enumerate(comments):
        tb.append([S("comment"), i + 1, c])
    sch = [S("kicad_sch"), [S("version"), 20230121], [S("generator"), S("eeschema")],
           [S("uuid"), ROOT_UUID], [S("paper"), paper], tb,
           [S("lib_symbols")] + list(sh.lib.values())] + body + [[S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]]]
    open(path, "w", encoding="utf8").write(dump(sch) + "\n")
    return errs
