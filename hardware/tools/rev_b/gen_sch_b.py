"""OmniProbe Rev B schematic, readable layout (functional blocks, local wiring, labels between blocks).

usage: python3 gen_sch2.py <kicad dir> [symbol dir]
Connectivity comes from model.py; schkit.analyse() checks the drawing against it before writing.
Coordinates in grid units (2.54 mm), y down.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import libsym

OUT = sys.argv[1] if len(sys.argv) > 1 else "kicad"
if len(sys.argv) > 2:
    libsym.SYMDIR = sys.argv[2]
import schkit
import model_b as model
from schkit import Sheet

schkit.build_project_lib(OUT)
sh = Sheet()
P = {p["ref"]: p for p in model.PARTS}


def net(ref, key):
    d = sh.syms[ref]
    num = sh._findpin(d, key)["num"]
    return d["nets"][num]


def F(dx, dy, just="left", gap=1):
    """ref at (dx,dy), value one line below, relative to symbol origin"""
    return {"ref": (dx, dy, [just]), "val": (dx, dy + gap, [just])}


def setf(ref, props):
    sh.syms[ref]["props"] = props


POWER = {"+3V3", "VBUS", "VOUT", "VREF", "VSYS"}


def term(pt, n, side, stub=2):
    """terminate pin at pt with net n towards side (l/r/u/d): label, power symbol, GND or NC"""
    x, y = pt
    dx, dy = {"l": (-1, 0), "r": (1, 0), "u": (0, -1), "d": (0, 1)}[side]
    end = (x + dx * stub, y + dy * stub)
    if n is None:
        sh.nc(pt)
    elif n == "GND":
        sh.wire(pt, end)
        sh.gnd(end, rot_={"l": 270, "r": 90, "d": 0, "u": 180}[side])
    elif n in POWER:
        sh.wire(pt, end)
        sh.pwr(n, end, {"l": 90, "r": 270, "u": 0, "d": 180}[side])
    else:
        sh.label(n, pt, side, stub=end)


def conn(ref, at):
    """connector: every pin terminated outward; adjacent GND pins share one symbol"""
    sh.place(ref, at)
    d = sh.syms[ref]
    ymin = min(sh.pin(ref, p["num"])[1] for p in d["pins"]) - at[1]
    setf(ref, F(-1, ymin - 2.5))
    pins = {}
    for p in d["pins"]:
        pins.setdefault(p["num"], p)
    sides = {"l": [], "r": [], "d": []}
    for num in pins:
        pt = sh.pin(ref, num)
        if num == "MP":
            sides["d"].append((pt, num))
        else:
            sides["l" if pt[0] < at[0] else "r"].append((pt, num))
    for side in ("l", "r"):
        lst = sorted(sides[side], key=lambda t: t[0][1])
        i = 0
        while i < len(lst):
            pt, num = lst[i]
            n = d["nets"][num]
            if n == "GND":
                j = i
                while j + 1 < len(lst) and d["nets"][lst[j + 1][1]] == "GND" and lst[j + 1][0][1] == lst[j][0][1] + 1:
                    j += 1
                dx = -2 if side == "l" else 2
                ends = []
                for k in range(i, j + 1):
                    p0 = lst[k][0]
                    ends.append(sh.wire(p0, (p0[0] + dx, p0[1])))
                if len(ends) > 1:
                    sh.wire(ends[0], ends[-1])
                sh.gnd(ends[-1], rot_=270 if side == "l" else 90)
                i = j + 1
                continue
            term(pt, n, side, 2 if (n in POWER or n is None) else 5)
            i += 1
    for pt, num in sides["d"]:
        term(pt, d["nets"][num], "d", 1)


OX, OY = 0, 0


def B(x0, y0, x1, y1, title):
    """start a block: frame in global coords, local origin at its top-left"""
    global OX, OY
    sh.frame(x0, y0, x1, y1, title)
    OX, OY = x0, y0


def p(x, y):
    return (OX + x, OY + y)


def vcap(ref, top, net_top=None, gnd=True):
    """vertical 2-pin part, pin 1 at `top` (global), optional power symbol on top, GND below"""
    if net_top:
        sh.pwr(net_top, top)
    b = sh.two(ref, top, "d")
    if gnd:
        sh.gnd(b)
    return b


def pullup(ref, at_line, net="+3V3"):
    """resistor standing on a horizontal line point, pin 1 or 2 to `net` above"""
    d = sh.parts[ref]["pins"]
    top_pin = "1" if d["1"] == net else "2"
    sh.place(ref, (at_line[0], at_line[1] - 1.5), 0 if top_pin == "1" else 180)
    sh.pwr(net, sh.pin(ref, top_pin))


# ================================================================ A: USB-C
B(5, 9, 48, 36, "USB-C, ESD")
sh.place("J1", p(7, 13))
vb = sh.pin("J1", "A4")
sh.wire(vb, (p(21, 0)[0], vb[1]))
sh.pwr("VBUS", (p(15, 0)[0], vb[1]), stub=[(p(15, 0)[0], vb[1] - 2)])
sh.flag((p(18, 0)[0], vb[1]), stub=[(p(18, 0)[0], vb[1] - 2)])
sh.gnd(sh.two("C1", (p(21, 0)[0], vb[1]), "d"))
r1 = sh.two("R1", sh.pin("J1", "A5"), "r")
r2 = sh.two("R2", sh.pin("J1", "B5"), "r")
sh.wire(r1, (p(17, 0)[0], r1[1]), (p(17, 0)[0], r2[1]), r2)
sh.gnd((p(17, 0)[0], r2[1]))
dn_a, dn_b = sh.pin("J1", "A7"), sh.pin("J1", "B7")
dp_a, dp_b = sh.pin("J1", "A6"), sh.pin("J1", "B6")
sh.place("U7", p(25, 13), 180)
sh.wire(dn_a, sh.pin("U7", "4"))
sh.wire(dn_b, (p(14, 0)[0], dn_b[1]), (p(14, 0)[0], dn_a[1]))
sh.wire(dp_a, (p(21, 0)[0], dp_a[1]), (p(21, 0)[0], sh.pin("U7", "6")[1]), sh.pin("U7", "6"))
sh.wire(dp_b, (p(14, 0)[0], dp_b[1]), (p(14, 0)[0], dp_a[1]))
sh.label("USB_DN", (p(18, 0)[0], dn_a[1]), "r")
sh.label("USB_DP", (p(18, 0)[0], dp_a[1]), "r")
sh.label("USB_DN", sh.pin("U7", "3"), "r", stub=(p(35, 0)[0], sh.pin("U7", "3")[1]))
sh.label("USB_DP", sh.pin("U7", "1"), "r", stub=(p(35, 0)[0], sh.pin("U7", "1")[1]))
g = sh.pin("U7", "2")
sh.wire(g, (g[0], g[1] - 1))
sh.gnd((g[0], g[1] - 1), rot_=180)
v = sh.pin("U7", "5")
sh.pwr("VBUS", v, 180, stub=[(v[0], v[1] + 1)])
for k in ("A8", "B8"):
    sh.nc(sh.pin("J1", k))
gs, sd = sh.pin("J1", "A1"), sh.pin("J1", "SH")
sh.wire(sd, (sd[0], sd[1] + 1), (gs[0], gs[1] + 1), gs)
sh.gnd((gs[0], gs[1] + 1))
sh.flag((gs[0] + 2, gs[1] + 1))
sh.wire((gs[0], gs[1] + 1), (gs[0] + 2, gs[1] + 1))

# ================================================================ B: power path, buck-boost
B(50, 9, 135, 76, "Versorgung: Power-Mux (USB vor Target), Buck-Boost 3V3")
# TPS2116
sh.place("U2", p(20, 12))
v1, v2 = sh.pin("U2", "3"), sh.pin("U2", "6")
pr, md = sh.pin("U2", "4"), sh.pin("U2", "5")
term(v1, "VBUS", "l")
term(md, "VBUS", "l")
sh.label("VOUT_SW", v2, "l", stub=(v2[0] - 2, v2[1]))
# PR1 divider: VBUS - R3 - PR1 - R4 - GND, left of the mux
dx = p(6, 0)[0]
sh.pwr("VBUS", (dx, pr[1] - 5))
sh.two("R3", (dx, pr[1] - 5), "d")
sh.wire((dx, pr[1] - 2), (dx, pr[1]), pr)
sh.gnd(sh.two("R4", (dx, pr[1]), "d"))
vcap("C21", p(2, 8), "VBUS")
sh.gnd(sh.pin("U2", "1"))
o2, o7 = sh.pin("U2", "2"), sh.pin("U2", "7")
sh.wire(o7, (o7[0] + 1, o7[1]), (o2[0] + 1, o2[1]))
sh.wire(o2, (o2[0] + 14, o2[1]))
sh.gnd(sh.two("C3", (o2[0] + 5, o2[1]), "d"))
sh.pwr("VSYS", (o2[0] + 14, o2[1]))
sh.flag((o2[0] + 10, o2[1]), stub=[(o2[0] + 10, o2[1] - 2)])
sh.nc(sh.pin("U2", "8"))
sh.text("Schwelle VIN1: 1,0 V x (1 + R3/R4) = 4,3 V; MODE an VIN1 = VIN1 hat Vorrang", p(3, 23), 1.0)
# TPS63802
sh.place("U3", p(22, 42))
vi, en, mo = sh.pin("U3", "VIN"), sh.pin("U3", "EN"), sh.pin("U3", "MODE")
sh.wire(vi, (p(4, 0)[0], vi[1]))
sh.pwr("VSYS", (p(4, 0)[0], vi[1]))
sh.gnd(sh.two("C4", (p(9, 0)[0], vi[1]), "d"))
sh.wire(en, (en[0] - 2, en[1]), (en[0] - 2, vi[1]))
term(mo, "GND", "l")
l1, l2 = sh.pin("U3", "L1"), sh.pin("U3", "L2")
sh.place("L1", (l1[0], l1[1] - 3), 90, anchor="1")
lp1, lp2 = sh.pin("L1", "1"), sh.pin("L1", "2")
sh.wire(l1, lp1)
sh.wire(lp2, (l2[0], lp2[1]), l2)
sh.gnd(sh.pin("U3", "AGND"))
sh.gnd(sh.pin("U3", "GND"))
vo, fb = sh.pin("U3", "VOUT"), sh.pin("U3", "FB")
sh.nc(sh.pin("U3", "PG"))
sh.wire(vo, (vo[0] + 16, vo[1]))
rx = vo[0] + 3
sh.two("R6", (rx, vo[1]), "d")
sh.wire(fb, (rx, fb[1]))
sh.gnd(sh.two("R7", (rx, fb[1] + 1), "d"))
sh.wire((rx, fb[1]), (rx, fb[1] + 1))
sh.gnd(sh.two("C5", (vo[0] + 8, vo[1]), "d"))
sh.gnd(sh.two("C6", (vo[0] + 11, vo[1]), "d"))
sh.pwr("+3V3", (vo[0] + 16, vo[1]))
sh.text("VOUT = 0,5 V x (1 + R6/R7) = 3,31 V; MODE = GND: Power-Save", p(3, 58), 1.0)
sh.text("L1: 0,47 uH, Isat >= 5,4 A; Layout nach TI-Datenblatt", p(3, 59.5), 1.0)

# ================================================================ C: ESP32-S3-MINI-1
B(137, 9, 215, 76, "ESP32-S3-MINI-1-N4R2, Reset, BOOT, RGB-Status")
sh.place("U1", p(38, 32))
RAIL = OY + 8
p3 = sh.pin("U1", "3V3")
sh.wire(p3, (p3[0], RAIL))
sh.wire(p(14, 8), p(50, 8))
sh.pwr("+3V3", p(14, 8))
sh.gnd(sh.two("C13", p(46, 8), "d"))
sh.gnd(sh.two("C14", p(50, 8), "d"))
sh.gnd(sh.pin("U1", "GND"))
# EN: RC, reset key, label (above the GPIO stack)
pe = sh.pin("U1", "EN")
ENY = OY + 13
sh.wire(pe, (pe[0] - 2, pe[1]), (pe[0] - 2, ENY), p(4, 13))
sh.wire(sh.two("R16", p(26, 8), "d"), (p(26, 0)[0], ENY))
sh.gnd(sh.two("C15", p(21, 13), "d"))
sh.gnd(sh.two("SW2", p(4, 13), "d"))
sh.label("CHIP_EN", p(11, 13), "r")
# IO0: pull-up + BOOT key
p0 = sh.pin("U1", "IO0")
sh.wire(p0, (p(4, 0)[0], p0[1]))
pullup("R17", (p(17, 0)[0], p0[1]))
sh.gnd(sh.two("SW1", (p(4, 0)[0], p0[1]), "d"))
# TXD0 / RXD0 test pads
for pin_, ref, x in (("TXD0", "TP1", 47), ("RXD0", "TP2", 50)):
    q = sh.pin("U1", pin_)
    sh.wire(q, (p(x, 0)[0], q[1]), (p(x, 0)[0], q[1] - 4))
    sh.place(ref, (p(x, 0)[0], q[1] - 4))
FIXED = {"GND", "3V3", "EN", "IO0", "TXD0", "RXD0"}
seen = set()
for pp in sh.syms["U1"]["pins"]:
    if pp["name"] in FIXED or pp["num"] in seen:
        continue
    seen.add(pp["num"])
    pt = sh.pin("U1", pp["num"])
    term(pt, sh.syms["U1"]["nets"][pp["num"]], "l" if pt[0] < OX + 38 else "r", 3)
# RGB status: 74AHCT1G125 (5 V) -> SK6812MINI-E under the BOOT key
sh.place("U14", p(22, 58))
a_, y_ = sh.pin("U14", "2"), sh.pin("U14", "4")
sh.label("LED_STATUS", a_, "l", stub=(a_[0] - 2, a_[1]))
oe = sh.pin("U14", "1")
sh.wire(oe, (oe[0], oe[1] - 1))
sh.gnd((oe[0], oe[1] - 1), rot_=180)
vc = sh.pin("U14", "5")
sh.pwr("VBUS", vc, stub=[(vc[0], vc[1] - 1)])
sh.gnd(sh.pin("U14", "3"))
vcap("C20", p(10, 50), "VBUS")
e_ = sh.two("R18", y_, "r")
sh.place("D2", (e_[0] + 4, e_[1]), anchor="DIN")
sh.wire(e_, sh.pin("D2", "DIN"))
sh.pwr("VBUS", sh.pin("D2", "VDD"))
sh.gnd(sh.pin("D2", "VSS"))
sh.nc(sh.pin("D2", "DOUT"))
vcap("C19", p(64, 52), "VBUS")
sh.text("D2 reverse mount unter der Kailh-Choc-Taste (Platinenausschnitt)", p(3, 66), 1.0)

# ================================================================ D: display, level shifter, backlight, buzzer
B(217, 9, 326, 76, "Display 1.83in ST7789P3 + Touch (3,3 V), Backlight, Summer")
sh.text("CS des Displays fest an GND", p(3, 36), 1.0)
# FPC connector
conn("J13", p(62, 24))
vcap("C17", p(78, 8), "+3V3")
sh.text("C17 direkt an J13", p(76, 14), 1.0)
pullup("R19", p(90, 20))
sh.label("I2C_SDA", p(90, 20), "r", stub=p(96, 20))
sh.wire(p(88, 20), p(90, 20))
sh.label("I2C_SDA", p(88, 20), "l")
pullup("R20", p(90, 26))
sh.label("I2C_SCL", p(90, 26), "r", stub=p(96, 26))
sh.wire(p(88, 26), p(90, 26))
sh.label("I2C_SCL", p(88, 26), "l")
sh.text("I2C: INA226 + Touch, TP_RST an CHIP_EN", p(84, 30), 1.0)
# backlight low side
sh.label("LCD_LEDK", p(20, 44), "l", stub=p(17, 44))
sh.two("R21", p(20, 44), "d")
sh.place("Q1", sh.pin("R21", "2"), anchor="D")
sh.gnd(sh.pin("Q1", "S"))
gq = sh.pin("Q1", "G")
sh.wire(gq, (gq[0] - 2, gq[1]))
r22 = sh.two("R22", (gq[0] - 5, gq[1]), "r")
sh.label("LCD_BL", (gq[0] - 5, gq[1]), "l", stub=(gq[0] - 7, gq[1]))
sh.gnd(sh.two("R23", (gq[0] - 2, gq[1]), "d"))
sh.text("R21: (3,3 - 2,9 V) / 6,8 R = max. 59 mA", p(3, 62), 1.0)
# buzzer
bx = OX + 48
sh.pwr("+3V3", (bx, OY + 40))
bp = sh.two("R47", (bx, OY + 40), "d")
sh.place("BZ1", bp, anchor="+")
bm = sh.pin("BZ1", "-")
sh.wire(bp, (bx + 8, bp[1]))
sh.place("D1", (bx + 8, bp[1]), 270, anchor="K")
da = sh.pin("D1", "A")
sh.wire(bm, (bx, da[1]), da)
sh.place("Q2", (bx, da[1] + 2), anchor="D")
sh.wire((bx, da[1]), (bx, da[1] + 2))
sh.gnd(sh.pin("Q2", "S"))
gq = sh.pin("Q2", "G")
sh.wire(gq, (gq[0] - 2, gq[1]))
sh.two("R24", (gq[0] - 5, gq[1]), "r")
sh.label("BUZZER", (gq[0] - 5, gq[1]), "l", stub=(gq[0] - 7, gq[1]))
sh.gnd(sh.two("R25", (gq[0] - 2, gq[1]), "d"))
sh.text("BZ1 MLT-8530: 3,6 V, 16 Ohm, 2,7 kHz; R47 begrenzt den Spulenstrom", p(36, 66), 1.0)

# ================================================================ E: target supply
B(5, 78, 125, 128, "Target-Versorgung: Schalter 5V / 3V3, Strommessung INA226, VTref")
sh.place("U5", p(20, 12))
sh.place("U6", p(20, 28))
for u_, vin_, en_net, rr, ri in (("U5", "VBUS", "PWR_EN_5V", "R10", "R8"), ("U6", "+3V3", "PWR_EN_3V3", "R11", "R9")):
    term(sh.pin(u_, "IN"), vin_, "l")
    pen = sh.pin(u_, "EN")
    sh.label(en_net, pen, "l", stub=(pen[0] - 6, pen[1]))
    sh.gnd(sh.two(rr, (pen[0] - 3, pen[1]), "d"))
    sh.gnd(sh.pin(u_, "GND"))
    iset = sh.pin(u_, "ISET")
    sh.wire(iset, (iset[0] + 2, iset[1]))
    sh.gnd(sh.two(ri, (iset[0] + 2, iset[1]), "d"))
vcap("C9", p(5, 20), "+3V3")
sh.text("C9 an U6 IN", p(6.5, 23), 1.0)
o5, o6 = sh.pin("U5", "OUT"), sh.pin("U6", "OUT")
JX = o5[0] + 6
MAINY = OY + 20
sh.wire(o5, (JX, o5[1]), (JX, o6[1]), o6)
sh.wire((JX, MAINY), (JX + 10, MAINY))
sh.flag((JX + 2, MAINY), stub=[(JX + 2, MAINY - 2)])
sh.gnd(sh.two("C2", (JX + 5, MAINY), "d"))
sh.label("VOUT_SW", (JX + 7, MAINY), "u", stub=(JX + 7, MAINY - 3))
r12 = sh.two("R12", (JX + 10, MAINY), "r")
sh.wire(r12, (OX + 110, MAINY))
sh.pwr("VOUT", (OX + 110, MAINY))
sh.gnd(sh.two("C11", (OX + 104, MAINY), "d"))
sh.text("R12: Kelvin-Abgriff an den Shunt-Pads", (JX + 6, MAINY + 4), 1.0)
sh.text("Schalter aus: Rueckstrom gesperrt (OUT > IN erlaubt). Nie beide an.", p(3, 44), 1.0)
sh.text("Ilim = 6800 / R8,R9 = 0,5 A", p(3, 45.5), 1.0)
# INA226 below the line, taps to both shunt ends
sh.place("U8", (JX + 16, MAINY + 16))
vp, vm, vbus = sh.pin("U8", "Vin+"), sh.pin("U8", "Vin-"), sh.pin("U8", "Vbus")
sh.wire(vp, (JX + 9, vp[1]), (JX + 9, MAINY))
sh.wire(vm, (JX + 14, vm[1]), (JX + 14, MAINY))
sh.wire(vbus, (vbus[0] - 2, vbus[1]))
sh.pwr("VOUT", (vbus[0] - 2, vbus[1]))
vs = sh.pin("U8", "VS")
sh.wire(vs, (vs[0], vs[1] - 2), (vs[0] + 12, vs[1] - 2))
sh.pwr("+3V3", (vs[0] + 4, vs[1] - 2))
sh.gnd(sh.two("C10", (vs[0] + 12, vs[1] - 2), "d"))
sh.gnd(sh.pin("U8", "GND"))
a1, a0 = sh.pin("U8", "A1"), sh.pin("U8", "A0")
sh.wire(a1, (a1[0] + 2, a1[1]), (a1[0] + 2, a0[1]), a0)
sh.wire((a1[0] + 2, a0[1]), (a1[0] + 3, a0[1]))
sh.gnd((a1[0] + 3, a0[1]), rot_=90)
for pin_, n_ in (("SDA", "I2C_SDA"), ("SCL", "I2C_SCL")):
    q = sh.pin("U8", pin_)
    sh.label(n_, q, "r", stub=(q[0] + 3, q[1]))
al = sh.pin("U8", "~{Alert}")
sh.label("PWR_ALERT", al, "r", stub=(al[0] + 16, al[1]))
pullup("R13", (al[0] + 12, al[1]))
sh.text("INA226 Adresse 0x40, misst in beide Richtungen", (JX + 10, MAINY + 26), 1.0)
# VTref divider
vx = OX + 104
sh.pwr("VREF", (vx, OY + 30))
m = sh.two("R14", (vx, OY + 30), "d")
sh.gnd(sh.two("R15", m, "d"))
sh.wire(m, (vx + 4, m[1]))
sh.gnd(sh.two("C12", (vx + 4, m[1]), "d"))
sh.label("VREF_SENSE", m, "l", stub=(vx - 4, m[1]))

# ================================================================ F: target signals
B(127, 78, 230, 128, "Target-Signale: 100R Serie + Klemmung 3V3/GND")


def esd_group(rows, esd, x0, y0, cap=None):
    """rows: list of (series resistor ref or None, net at the ESD pin) for IO1.. of the ESD array"""
    if "SRV05" in sh.parts[esd]["lib"]:
        return srv_group(rows, esd, x0, y0, cap)
    sh.place(esd, (x0 + 22, y0 + 14), mirror="y")
    d = sh.syms[esd]
    for i, (ref, n) in enumerate(rows):
        io = sh.pin(esd, "IO%d" % (i + 1))
        y = y0 + 2 * i
        if ref:
            a = sh.parts[ref]["pins"]["1"]
            sh.label(a, (x0, y), "l", stub=(x0 - 3, y))
            sh.wire((x0, y), (x0 + 1, y))
            e = sh.two(ref, (x0 + 1, y), "r")
            sh.wire(e, (io[0], y), io)
            sh.label(n, (x0 + 7, y), "r")
        elif n is None:
            sh.nc(io)
        elif n == "GND":
            sh.wire(io, (io[0], io[1] - 1))
            sh.gnd((io[0], io[1] - 1), rot_=180)
        else:
            sh.wire(io, (io[0], y), (x0 + 9, y))
            if n in POWER:
                sh.pwr(n, (x0 + 9, y), 90)
            else:
                sh.label(n, (x0 + 9, y), "l")
    pins = {p["name"] for p in d["pins"]}
    sh.gnd(sh.pin(esd, "VN" if "VN" in pins else "GND"))
    if "VP" in pins:
        vp = sh.pin(esd, "VP")
        sh.wire(vp, (vp[0], vp[1] - 2), (vp[0] + 4, vp[1] - 2))
        sh.pwr("+3V3", (vp[0], vp[1] - 2))
        sh.gnd(sh.two(cap, (vp[0] + 4, vp[1] - 2), "d"))


def srv_group(rows, esd, x0, y0, cap):
    """SRV05-4 (IO1/IO2 left, IO3/IO4 right): series resistors in a column, the array beside them, joined by labels"""
    for i, (ref, n) in enumerate(rows):
        if not ref:
            continue
        y = y0 + 2 * i
        a = sh.parts[ref]["pins"]["1"]
        sh.label(a, (x0, y), "l", stub=(x0 - 3, y))
        sh.wire((x0, y), (x0 + 1, y))
        e = sh.two(ref, (x0 + 1, y), "r")
        sh.label(n, e, "r", stub=(e[0] + 4, e[1]))
    cx, cy = x0 + 22, y0 + 6
    sh.place(esd, (cx, cy))
    for i, (ref, n) in enumerate(rows):
        io = sh.pin(esd, "IO%d" % (i + 1))
        side = "l" if io[0] < cx else "r"
        if n is None:
            sh.nc(io)
        elif n in POWER or n == "GND":
            term(io, n, side, 2)
        else:
            sh.label(n, io, side, stub=(io[0] + (-3 if side == "l" else 3), io[1]))
    sh.gnd(sh.pin(esd, "VN"))
    vp = sh.pin(esd, "VP")
    sh.wire(vp, (vp[0], vp[1] - 1), (vp[0] + 4, vp[1] - 1))
    sh.pwr("+3V3", (vp[0], vp[1] - 1))
    sh.gnd(sh.two(cap, (vp[0] + 4, vp[1] - 1), "d"))


esd_group([("R26", "TCK"), ("R27", "TMS"), ("R28", "TDI"), ("R29", "TDO")], "U10", OX + 12, OY + 8, "C22")
esd_group([("R30", "NRST"), ("R31", "T_RX"), ("R32", "T_TX"), ("R33", "T_EN")], "U11", OX + 62, OY + 8, "C23")
sh.label("TIO0_IO", p(9, 38), "l", stub=p(6, 38))
sh.wire(p(9, 38), p(10, 38))
e34 = sh.two("R34", p(10, 38), "r")
sh.label("T_IO0", e34, "r", stub=(e34[0] + 4, e34[1]))
sh.text("R34 -> T_IO0, Klemmung in U13 (Block Logikanalysator)", p(3, 41.5), 1.0)
sh.text("Serienwiderstaende nahe ESP32, Klemm-Arrays nahe den Steckern", p(3, 44), 1.0)

# ================================================================ H: logic analyzer
B(232, 78, 326, 128, "Logikanalysator: 8 Kanaele, 1k + Klemmung (5-V-tolerant), 2x08 mit 5V / 3V3")
esd_group([("R39", "LA2"), ("R40", "LA3"), ("R41", "LA4"), ("R42", "LA5")], "U12", OX + 10, OY + 5, "C24")
esd_group([("R43", "LA6"), ("R44", "LA7"), (None, "T_IO0"), (None, None)], "U13", OX + 44, OY + 5, "C25")
esd_group([("R37", "LA0"), ("R38", "LA1"), (None, "VREF"), (None, "GND"), (None, "GND")], "U15", OX + 10, OY + 22)
conn("J14", p(80, 14))
for ref, src, dst, x in (("F1", "VBUS", "LA_5V", 72), ("F2", "+3V3", "LA_3V3", 78)):
    sh.pwr(src, p(x, 30))
    e = sh.two(ref, p(x, 30), "d")
    sh.label(dst, e, "r", stub=(e[0], e[1] + 2))
for i, ref in enumerate(("R45", "R46")):
    x = OX + 44 + 8 * i
    sh.label("LA%d_IO" % i, (x, OY + 36), "u", stub=(x, OY + 35))
    sh.gnd(sh.two(ref, (x, OY + 36), "d"))
sh.text("5-V-Logik: max. ca. 1 mA Einspeisung je Kanal ueber 1k; LA0/LA1 nur TVS nach GND (Analog-Option)", p(3, 44), 1.0)
sh.text("Analog-Option LA0/LA1 (ADC1): R45/R46 10k bestuecken, R37/R38 auf 22k -> 0..10 V", p(3, 46), 1.0)
sh.text("5 V nur bei USB-Versorgung; F1/F2 PTC 0,2 A", p(60, 40), 1.0)

# ================================================================ G: target connectors
B(5, 130, 230, 165, "Target-Steckverbinder")
x = OX + 12
for ref in ("J2", "J4", "J5", "J6", "J7"):
    conn(ref, (x, OY + 18))
    x += 26
for ref in ("J8", "J9", "J10"):
    conn(ref, (x + 4, OY + 18))
    x += 18

# ================================================================ Q: Qwiic / I2C, mechanics
B(232, 130, 326, 165, "Qwiic / I2C (2,54-mm-Buchse), Befestigung")
conn("J12", p(14, 12))
for ref, n_, y in (("R35", "QWIIC_SDA", 10), ("R36", "QWIIC_SCL", 16)):
    pullup(ref, p(34, y))
    sh.label(n_, p(34, y), "r", stub=p(40, y))
    sh.wire(p(30, y), p(34, y))
    sh.label(n_, p(30, y), "l")
conn("J15", p(60, 12))
for i in range(4):
    sh.place("H%d" % (i + 1), p(10 + 10 * i, 28))

# ================================================================ field placement
setf("J1", F(3, 10.5))
setf("R1", {"ref": (-0.3, -0.9, ["right"]), "val": (0.3, -0.9, ["left"])})
setf("R2", {"ref": (-0.3, 1.5, ["right"]), "val": (0.3, 1.5, ["left"])})
setf("U7", F(2, 2.5))
for u_ in ("U2", "U3"):
    setf(u_, F(-5, -5.5))
for u_ in ("U5", "U6"):
    setf(u_, F(-4, -3.5))
setf("U8", F(1.5, 6.5))
setf("U1", F(3, -14.5))
sh.syms["U1"]["props"]["val"] = (3, 14.5, ["left"])
for u_ in ("U10", "U11", "U12", "U13", "U15"):
    setf(u_, F(3, 1.5))
for i in list(range(26, 34)) + list(range(37, 45)):
    setf("R%d" % i, {"ref": (-0.3, -0.9, ["right"]), "val": (0.3, -0.9, ["left"])})
setf("U3", F(-5, 6.5))
setf("L1", {"ref": (0, -2.5, None), "val": (0, -1.5, None)})
setf("TP1", {"ref": (0.8, -2.2, ["left"]), "val": (0.8, -1.2, ["left"])})
setf("TP2", {"ref": (0.8, -2.2, ["left"]), "val": (0.8, -1.2, ["left"])})
setf("U14", F(-6, -6))
setf("D2", F(4, -3.5))
for q_ in ("Q1", "Q2"):
    setf(q_, F(3, -0.5))
setf("BZ1", F(1.5, -0.5))
setf("F1", {"ref": (0.8, -0.5, ["left"]), "val": (0.8, 0.5, ["left"])})
setf("F2", {"ref": (0.8, -0.5, ["left"]), "val": (0.8, 0.5, ["left"])})
for i in range(4):
    setf("H%d" % (i + 1), F(1.5, -0.3))

errs = schkit.emit(sh, os.path.join(OUT, "omniprobe.kicad_sch"), paper="A1",
                   comments=("Rev B: Funktionsbloecke, lokale Verdrahtung, Labels nur zwischen Bloecken",))
missing = set(P) - set(sh.syms)
for e in errs:
    print("ERR", e)
print("missing parts:", sorted(missing))
print("ok" if not errs and not missing else "%d problems" % (len(errs) + len(missing)))
