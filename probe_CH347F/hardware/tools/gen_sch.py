"""Schaltplan CH347F-Variante: Funktionsbloecke, lokale Draehte, Labels nur zwischen Bloecken.

usage: python gen_sch.py <kicad dir> [symbol dir]   (ueberschreibt omniprobe_ch347.kicad_sch!)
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
import model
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


POWER = {"+3V3", "VBUS", "VOUT", "VREF", "3V3_EXT", "5V_EXT"}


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
    setf(ref, F(-1, ymin - 2.2))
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
                dx = -1 if side == "l" else 1
                ends = []
                for k in range(i, j + 1):
                    p0 = lst[k][0]
                    ends.append(sh.wire(p0, (p0[0] + dx, p0[1])))
                if len(ends) > 1:
                    sh.wire(ends[0], ends[-1])
                sh.gnd(ends[-1], rot_=270 if side == "l" else 90, bare=True)
                i = j + 1
                continue
            if n is None:
                sh.nc(pt)
            else:       # auch Versorgungen als Label, damit die Pins dicht untereinander lesbar bleiben
                sh.label(n, pt, side, stub=(pt[0] + (-2 if side == "l" else 2), pt[1]))
            i += 1
    for pt, num in sides["d"]:
        term(pt, d["nets"][num], "d", 0)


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


# Blatt A4: nutzbar x 5..112, y 5..77; Schriftfeld ab x 70, y 66
# ================================================================ USB-C
B(5, 5, 37, 27, "USB-C, ESD")
sh.place("J1", p(5, 10))
vb = sh.pin("J1", "A4")
sh.wire(vb, (p(18, 0)[0], vb[1]))
sh.pwr("VBUS", (p(12, 0)[0], vb[1]))
sh.flag((p(15, 0)[0], vb[1]))
sh.gnd(sh.two("C1", (p(18, 0)[0], vb[1]), "d"))
r1 = sh.two("R1", sh.pin("J1", "A5"), "r")
r2 = sh.two("R2", sh.pin("J1", "B5"), "r")
gx = p(15, 0)[0]
sh.wire(r1, (gx, r1[1]), (gx, r2[1]), r2)
sh.gnd((gx, r2[1]))
dn_a, dn_b = sh.pin("J1", "A7"), sh.pin("J1", "B7")
dp_a, dp_b = sh.pin("J1", "A6"), sh.pin("J1", "B6")
sh.place("U1", p(25, 10), 180)
sh.wire(dn_a, sh.pin("U1", "4"))
tx = p(12, 0)[0]
sh.wire(dn_b, (tx, dn_b[1]), (tx, dn_a[1]))
jx = p(22, 0)[0]
sh.wire(dp_a, (jx, dp_a[1]), (jx, sh.pin("U1", "6")[1]), sh.pin("U1", "6"))
sh.wire(dp_b, (tx, dp_b[1]), (tx, dp_a[1]))
sh.label("USB_DN", (p(19, 0)[0], dn_a[1]), "r")
sh.label("USB_DP", (p(18, 0)[0], dp_a[1]), "r")
for k, n_ in (("3", "USB_DN"), ("1", "USB_DP")):
    q = sh.pin("U1", k)
    sh.label(n_, q, "r", stub=(q[0] + 1, q[1]))
sh.gnd(sh.pin("U1", "2"), rot_=180)
sh.pwr("VBUS", sh.pin("U1", "5"), 180)
for k in ("A8", "B8"):
    sh.nc(sh.pin("J1", k))
gs, sd = sh.pin("J1", "A1"), sh.pin("J1", "SH")
sh.wire(sd, (sd[0], sd[1] + 1), (gs[0], gs[1] + 1), gs)
sh.gnd((gs[0], gs[1] + 1))
sh.flag((gs[0] + 2, gs[1] + 1))
sh.wire((gs[0], gs[1] + 1), (gs[0] + 2, gs[1] + 1))


def down(ref, at, net_top=None):
    """2-Pol senkrecht, Pin 1 oben an `at`, unten GND"""
    if net_top:
        sh.pwr(net_top, at)
    sh.gnd(sh.two(ref, at, "d"))


def led_down(r, d, at, top):
    """Versorgung - R - LED senkrecht, gibt den Kathodenpunkt zurueck"""
    sh.pwr(top, at)
    e = sh.two(r, at, "d")
    sh.place(d, e, 90, anchor="2")
    return sh.pin(d, "1")


# ================================================================ Versorgung
B(38, 5, 95, 27, "Versorgung: 3,3 V, Target-Ausgang VOUT (immer 3,3 V), 5 V nur an J16")
LY = 5
sh.place("U2", p(11, LY))
vi, vo = sh.pin("U2", "VI"), sh.pin("U2", "VO")
sh.wire(p(1.5, LY), vi)
sh.pwr("VBUS", p(1.5, LY))
sh.gnd(sh.two("C2", p(4, LY), "d"))
sh.gnd(sh.pin("U2", "GND"))
sh.wire(vo, p(23, LY))
sh.gnd(sh.two("C3", p(15, LY), "d"))
sh.gnd(sh.two("C4", p(18.5, LY), "d"))
sh.pwr("+3V3", p(21.5, LY))
f = sh.two("F1", p(23, LY), "r")
sh.wire(f, p(31.5, LY))
sh.flag(p(27.5, LY))
sh.pwr("3V3_EXT", p(31.5, LY))
for u_, x, vin_, ri, cin, cout, vout_ in (("U4", 12, "+3V3", "R4", "C6", "C7", "VOUT"), ("U3", 42, "VBUS", "R3", "C5", "C19", "5V_EXT")):
    sh.place(u_, p(x, 14))
    pin_, pen, ise, o_ = (sh.pin(u_, k) for k in ("IN", "EN", "ISET", "OUT"))
    y = pin_[1]
    sh.wire(pin_, (pin_[0] - 6.5, y))
    sh.pwr(vin_, (pin_[0] - 6.5, y))
    sh.gnd(sh.two(cin, (pin_[0] - 4.5, y), "d"))
    sh.wire(pen, (pen[0] - 1, pen[1]), (pen[0] - 1, y))
    sh.gnd(sh.pin(u_, "GND"))
    sh.wire(ise, (ise[0] + 1, ise[1]))
    sh.gnd(sh.two(ri, (ise[0] + 1, ise[1]), "d"))
    sh.wire(o_, (o_[0] + (9.5 if vout_ == "VOUT" else 7), y))
    sh.flag((o_[0] + 3, y))
    sh.gnd(sh.two(cout, (o_[0] + 5, y), "d"))
    sh.pwr(vout_, (o_[0] + 7, y))
    if vout_ == "VOUT":
        r7 = sh.two("R7", (o_[0] + 9.5, y), "d")
        sh.place("D1", r7, 90, anchor="2")
        sh.gnd(sh.pin("D1", "1"))
for i, t in enumerate(("VOUT (J16, J6, J7): immer an, Ilim = 6800 / 16k = 0,43 A (+/-25 %)", "5V_EXT: nur J16 Pin 16, immer an, gleiche Grenze",
                       "3V3_EXT: Qwiic und J16, PTC")):
    sh.text(t, p(35, 3.2 + 1.2 * i), 0.9)

# ================================================================ Serienwiderstaende
B(96, 5, 112, 27, "Serienwiderst\u00e4nde")
for i, ref in enumerate(("R20", "R21", "R22", "R23", "R25", "R26", "R27", "R28")):
    y = 3.5 + 2 * i
    a, b = (sh.parts[ref]["pins"][k] for k in "12")
    sh.label(a, p(5.5, y), "l", stub=p(5, y))
    e = sh.two(ref, p(5.5, y), "r")
    sh.label(b, e, "r", stub=(e[0] + 1, e[1]))
sh.label("NRST_IO", p(4, 19.5), "l")
sh.two("D4", p(4, 19.5), "r")
d = sh.pin("D4", "2")
e = sh.two("R24", (d[0] + 1, d[1]), "r")
sh.wire(d, (d[0] + 1, d[1]))
sh.label("NRST", e, "r", stub=(e[0] + 1, e[1]))

# ================================================================ CH347F
B(5, 28, 54, 55, "CH347F (VIO fest 3,3 V), Takt, Reset, LEDs")
sh.place("U5", p(25, 14))
top = sh.pin("U5", "21")[1]
sh.syms["U5"]["at"] = (OX + 25, sh.syms["U5"]["at"][1] + (OY + 5 - top))
for num, n_ in (("28", "USB_DP"), ("27", "USB_DN")):
    term(sh.pin("U5", num), n_, "l", 1)
for num in ("23", "26", "25", "24", "9", "8", "19", "22", "10", "18", "17", "4", "5", "11", "12"):
    term(sh.pin("U5", num), sh.syms["U5"]["nets"][num], "r", 1)
for num in ("7", "13", "14", "15", "16"):
    sh.nc(sh.pin("U5", num))
g1, g2 = sh.pin("U5", "20"), sh.pin("U5", "29")
sh.wire(g1, g2)
sh.gnd(g1)
# Takt
xi, xo = sh.pin("U5", "1"), sh.pin("U5", "2")
xc = xi[0] - 6
sh.place("Y1", (xc, xi[1] + 0.5), 270)
yt, yb = sh.pin("Y1", "1"), sh.pin("Y1", "3")
if yt[1] > yb[1]:
    sh.place("Y1", (xc, xi[1] + 0.5), 90)
    yt, yb = sh.pin("Y1", "1"), sh.pin("Y1", "3")
sh.wire(xi, (xi[0] - 4, xi[1]), (xi[0] - 4, yt[1]), yt)
sh.wire(xo, (xo[0] - 4, xo[1]), (xo[0] - 4, yb[1]), yb)
for cap, pt in (("C8", yt), ("C9", yb)):
    sh.wire(pt, (pt[0] - 3, pt[1]))
    sh.gnd(sh.two(cap, (pt[0] - 3, pt[1]), "l"), rot_=270)
yg = sh.pin("Y1", "2")
sh.gnd(yg, rot_=270 if yg[0] < xc else 90)
# Reset
rs = sh.pin("U5", "3")
sh.wire(rs, (rs[0] - 5, rs[1]))
pullup("R8", (rs[0] - 2, rs[1]))
sh.gnd(sh.two("C10", (rs[0] - 5, rs[1]), "d"))
# Versorgung
vcc, vio = sh.pin("U5", "21"), sh.pin("U5", "6")
TY = OY + 4
sh.wire(vcc, (vcc[0], TY), (vcc[0] - 20, TY))
sh.pwr("+3V3", (vcc[0] - 20, TY))
sh.gnd(sh.two("C11", (vcc[0] - 14, TY), "d"))
sh.gnd(sh.two("C12", (vcc[0] - 18, TY), "d"))
sh.wire(vio, (vio[0], TY), (vio[0] + 14, TY))
sh.flag((vio[0] + 3, TY))
sh.gnd(sh.two("C13", (vio[0] + 12, TY), "d"))
e9 = sh.two("R9", (vio[0] + 14, TY), "r")
sh.wire(e9, (e9[0] + 1, TY))
sh.pwr("+3V3", (e9[0] + 1, TY))
for r_, d_, n_, x in (("R10", "D2", "LED_USB", 40), ("R11", "D3", "LED_OCD", 40)):
    y = 13 if d_ == "D2" else 19
    sh.pwr("+3V3", p(x - 1, y))
    e = sh.two(r_, p(x - 1, y), "r")
    sh.place(d_, e, 180, anchor="2")
    k = sh.pin(d_, "1")
    sh.label(n_, k, "r")
for i, t in enumerate(("Pin 8 zieht ab USB-Start auf Low, daher NRST an", "Pin 9: adapter gpio srst 3. Pins 11/12 = I2C.", "OpenOCD-LED: adapter gpio led 0 -active-low")):
    sh.text(t, p(32, 24.4 + 1.0 * i), 0.9)

# ================================================================ Auto-Reset
B(55, 28, 90, 55, "Auto-Reset ESP32 (UART0), Taster")
for q_, rb, rpu, rc, cc, sw, rs_, y in (("Q1", "R12", "R14", "R16", "C14", "SW2", "R18", 7), ("Q2", "R13", "R15", "R17", "C15", "SW3", "R19", 18.5)):
    nets = sh.parts[q_]["pins"]
    sh.place(q_, p(13, y + 2))
    bs, em, co = (sh.pin(q_, k) for k in "BEC")
    sh.place(q_, (OX + 13, OY + y + (sh.syms[q_]["at"][1] - co[1])))
    bs, em, co = (sh.pin(q_, k) for k in "BEC")
    by = bs[1] - OY
    sh.label(sh.parts[rb]["pins"]["1"], p(4, by), "l")
    sh.wire(p(4, by), p(7, by))
    pullup(rpu, p(5, by))
    e = sh.two(rb, p(7, by), "r")
    sh.wire(e, bs)
    sh.label(nets["E"], em, "r", stub=(em[0] + 1, em[1]))
    sh.wire(co, p(28, y))
    pullup(rc, p(17, y))
    sh.gnd(sh.two(cc, p(20.5, y), "d"))
    sh.gnd(sh.two(sw, p(25.5, y), "d"))
    sh.label(nets["C"], p(21, y), "r")
    e = sh.two(rs_, p(28, y), "r")
    sh.label(sh.parts[rs_]["pins"]["2"], e, "r", stub=(e[0] + 1, e[1]))
sh.text("DTR0/RTS0 = 1/1 und 0/0: Ruhe, 1/0: EN Low, 0/1: IO0 Low. R14/R15: Pins beim Einschalten High", p(1, 26), 0.9)

# ================================================================ Schutz
B(91, 28, 112, 55, "Klemmung auf 3,3 V / GND")
for u_, y in (("U6", 5.5), ("U7", 12), ("U8", 18.5)):
    sh.place(u_, p(10.5, y))
    for k in ("1", "3", "5", "4", "6", "2"):
        q = sh.pin(u_, k)
        term(q, sh.syms[u_]["nets"][k], "l" if q[0] < OX + 10.5 else "r", 1)
    setf(u_, {"ref": (-3, -2.6, ["left"]), "val": (-1, -2.6, ["left"])})
sh.wire(p(2, 22), p(14, 22))
sh.pwr("+3V3", p(2, 22))
for i, c_ in enumerate(("C16", "C17", "C18")):
    sh.gnd(sh.two(c_, p(4 + 5 * i, 22), "d"))

# ================================================================ Stecker
B(5, 56, 69, 77, "Target-Steckverbinder")
conn("J16", p(8.5, 10))
conn("J2", p(25.5, 8))
conn("J4", p(42.5, 7))
conn("J8", p(25, 16))
conn("J9", p(34, 16))
conn("J12", p(45, 14))
sh.place("H1", p(53, 4))
sh.place("H2", p(58, 4))
sh.flag(p(58, 9))
sh.wire(p(58, 9), p(54, 9))
sh.pwr("VREF", p(54, 9))
for i, t in enumerate(("J16: Pins 1-16 wie J16 in Rev B,", "aber Pin 16 fest 5 V. Pin 1 = RXD,", "Pin 3 = TXD aus Sicht des", "Debuggers. Kein ARM-JTAG 20!", "",
                       "J4: Pin 1 ist nur VTref.", "", "Netznamen aus Sicht des Targets:", "Tx_RX geht zum RX, Tx_TX", "kommt vom TX des Targets.")):
    if t:
        sh.text(t, p(50.5, 11 + i), 0.9)
B(70, 56, 112, 65, "ESP32 PROG, I2C")
conn("J6", p(8, 6))
conn("J7", p(23, 6))
for ref, n_, x in (("R29", "I2C_SDA", 33), ("R30", "I2C_SCL", 37.5)):
    pullup(ref, p(x, 6.5))
    sh.label(n_, p(x, 6.5), "r", stub=p(x, 7.5))

# ================================================================ Feldpositionen
UP = {"ref": (-0.3, -0.9, ["right"]), "val": (0.1, -0.9, ["left"])}       # beides ueber dem waagerechten Teil
DN = {"ref": (-0.2, 1.0, ["right"]), "val": (0.2, 1.0, ["left"])}
setf("J1", F(2.5, 10))
setf("U1", F(1.2, 3.4))
for u_ in ("U3", "U4"):
    setf(u_, F(-3, -3.7))
setf("U5", F(2.5, 10.4))
setf("U2", F(-2, -2.8))
for r_ in ("R1", "R20", "R21", "R22", "R23", "R24", "R25", "R26", "R27", "R28", "D4", "R18", "R19", "R9"):
    setf(r_, UP)
for r_ in ("R2", "R12", "R13", "R10", "R11"):
    setf(r_, DN)
setf("D4", {"ref": (0, -0.8, None), "val": (0, 1.0, None)})
for d_ in ("D2", "D3"):
    setf(d_, {"ref": (0, -1.0, None), "val": (0.8, 1.2, None)})
for q_ in ("Q1", "Q2"):
    setf(q_, F(1.6, -0.5))
for s_ in ("SW2", "SW3"):
    setf(s_, {"ref": (1.0, -0.5, ["left"]), "val": (1.0, 0.5, ["left"])})
setf("D1", {"ref": (1.0, -0.5, ["left"]), "val": (1.0, 0.5, ["left"])})
setf("C8", {"ref": (-0.9, -0.7, ["right"]), "val": (0.9, -0.7, ["left"])})
setf("C9", {"ref": (-0.9, 1.1, ["right"]), "val": (0.9, 1.1, ["left"])})
setf("F1", {"ref": (0, -1.2, None), "val": (0, 1.3, None)})
setf("Y1", F(-1.5, -4.2))
for i in (1, 2):
    setf("H%d" % i, F(1.2, -0.5))

errs = schkit.emit(sh, os.path.join(OUT, "omniprobe_ch347.kicad_sch"), paper="A4", title="OmniProbe CH347F", date="2026-12-20", rev="A",
                   comments=("Universeller STM32/ESP32-Debugger mit CH347F",))
missing = set(P) - set(sh.syms)
for e in errs:
    print("ERR", e)
print("missing parts:", sorted(missing))
print("ok" if not errs and not missing else "%d problems" % (len(errs) + len(missing)))
