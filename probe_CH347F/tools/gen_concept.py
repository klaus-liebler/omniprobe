"""Erzeugt Blockschaltbild und Platzierungskonzept (SVG) fuer die CH347F-Variante.

Die Rechtecke sind Huellen (Pads + Courtyard) der KiCad-10- bzw. omniprobe_lcsc-Footprints in mm.
Das Skript bricht ab, wenn sich Teile ueberlappen, aus der Platine ragen oder Loch-Sperrflaechen treffen.
"""
import itertools, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
W, H = 55.0, 38.0
C = {"arm": "#cfe2ff", "esp": "#ffe0b8", "usb": "#d9d9d9", "i2c": "#d5f0d0", "ui": "#f6d0de", "ic": "#eeeeee"}
P = [  # name, zweite Zeile, x, y, b, h, Gruppe
    ("Interfaces 20", "2x10 2,54 Wanne", 0.6, 0.4, 34.1, 9.9, "arm"),
    ("LEDs", "", 35.2, 1.0, 3.2, 8.0, "ui"),
    ("ESP32 PROG", "2x3 2,54 Wanne", 38.9, 0.4, 15.3, 9.3, "esp"),
    ("USB-C", "", 0.0, 10.8, 9.4, 10.6, "usb"),
    ("Qwiic", "", 48.4, 10.6, 6.6, 7.8, "i2c"),
    ("RPi", "SWD", 49.5, 18.9, 5.5, 5.4, "arm"),
    ("RPi", "UART", 49.5, 24.8, 5.5, 5.4, "arm"),
    ("STDC14", "2x7 1,27 Wanne", 7.1, 30.6, 15.7, 7.0, "arm"),
    ("Debug 10", "Cortex + ESP32", 23.2, 30.6, 13.2, 7.0, "arm"),
    ("ESP32 PROG", "2x3 1,27 Wanne", 36.8, 30.6, 10.6, 7.0, "esp"),
    ("LDO 3,3 V", "", 10.2, 11.0, 8.8, 7.2, "ic"),
    ("2x eFuse", "", 10.2, 19.0, 8.8, 5.0, "ic"),
    ("CH347F", "+ 8 MHz", 20.5, 13.5, 9.0, 8.0, "ic"),
    ("Auto-Reset", "EN / IO0", 31.0, 11.0, 11.0, 7.0, "ic"),
    ("BOOT", "", 43.0, 11.0, 4.5, 4.1, "ui"),
    ("RESET", "", 43.0, 15.6, 4.5, 4.1, "ui"),
    ("Serien-R + ESD", "JTAG / SWD", 10.2, 26.2, 17.5, 3.8, "ic"),
    ("Serien-R + ESD", "UART, EN, IO0", 28.5, 26.2, 18.0, 3.8, "ic"),
]
HOLES = [(3.5, H-3.5), (W-3.5, H-3.5)]  # M2, Sperrradius 3,5 mm
for a, b in itertools.combinations(P, 2):
    if a[2] < b[2]+b[4] and b[2] < a[2]+a[4] and a[3] < b[3]+b[5] and b[3] < a[3]+a[5]:
        raise SystemExit("Ueberlappung: %s / %s" % (a[0], b[0]))
for n, _, x, y, w, h, _g in P:
    if x < 0 or y < 0 or x+w > W+1e-6 or y+h > H+1e-6: raise SystemExit("ausserhalb: " + n)
    for cx, cy in HOLES:
        dx = cx-min(max(cx, x), x+w); dy = cy-min(max(cy, y), y+h)
        if dx*dx+dy*dy < 3.5**2: raise SystemExit("Lochsperrflaeche: " + n)
print("Platzierung ok, %g x %g mm, Huellen %.0f mm2 von %.0f mm2" % (W, H, sum(p[4]*p[5] for p in P), W*H))

def text(x, y, s, size, extra=""):
    return '<text x="%.1f" y="%.1f" font-size="%g" text-anchor="middle" %s>%s</text>' % (x, y, size, extra, s)
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="Arial, sans-serif" fill="#111"><rect width="100%%" height="100%%" fill="#fff"/>'

S, ox, oy = 18, 50, 50
o = [HEAD % (W*S+100, H*S+130, W*S+100, H*S+130), text(ox+W*S/2, 30, "Platzierungskonzept CH347F, %g x %g mm, Draufsicht, alle Teile oben" % (W, H), 18, 'font-weight="bold"')]
o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="20" fill="#f7fbf7" stroke="#111" stroke-width="3"/>' % (ox, oy, W*S, H*S))
for cx, cy in HOLES:
    o.append('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="#999" stroke-dasharray="4"/><circle cx="%g" cy="%g" r="%g" fill="#fff" stroke="#111"/>' % (ox+cx*S, oy+cy*S, 3.5*S, ox+cx*S, oy+cy*S, 1.1*S))
for n, t, x, y, w, h, g in P:
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#333" %s/>' % (ox+x*S, oy+y*S, w*S, h*S, C[g], 'stroke-dasharray="5"' if g == "ic" else ""))
    mx, my = ox+(x+w/2)*S, oy+(y+h/2)*S
    fs = min(15, w*S/(0.56*max(len(n), len(t))))
    o.append(text(mx, my+(-2 if t else 5), n, round(fs, 1), 'font-weight="bold"'))
    if t: o.append(text(mx, my+fs, t, round(fs*.9, 1)))
lx = ox
for g, s in (("arm", "ARM / STM32"), ("esp", "ESP32"), ("i2c", "I2C"), ("usb", "USB"), ("ui", "Bedienung"), ("ic", "Elektronik (Richtflaeche)")):
    o.append('<rect x="%d" y="%d" width="18" height="18" fill="%s" stroke="#333"/><text x="%d" y="%d" font-size="15">%s</text>' % (lx, oy+H*S+25, C[g], lx+25, oy+H*S+39, s)); lx += 160
open(os.path.join(OUT, "platzierung.svg"), "w", encoding="utf8").write("\n".join(o)+"</svg>")

o = [HEAD % (1200, 760, 1200, 760), '<defs><marker id="a" orient="auto-start-reverse" markerWidth="8" markerHeight="8" refX="7" refY="4"><path d="M0,0 8,4 0,8z"/></marker></defs>',
     text(600, 32, "Blockschaltbild CH347F-Variante", 20, 'font-weight="bold"')]
def box(x, y, w, h, g, *lines):
    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="6" fill="%s" stroke="#333"/>' % (x, y, w, h, C[g]))
    y0 = y+h/2-(len(lines)-1)*9.5+5
    for i, l in enumerate(lines): o.append(text(x+w/2, y0+i*19, l, 15 if i == 0 else 13, 'font-weight="bold"' if i == 0 else ""))
def arr(x1, y1, x2, y2, s="", both=False):
    o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#111" stroke-width="1.6" marker-end="url(#a)" %s/>' % (x1, y1, x2, y2, 'marker-start="url(#a)"' if both else ""))
    if s: o.append(text((x1+x2)/2 + (0 if y1 == y2 else 48), (y1+y2)/2-(7 if y1 == y2 else -4), s, 12))
box(30, 250, 130, 80, "usb", "USB-C", "ESD USBLC6", "CC 2x 5k1")
box(290, 130, 210, 400, "ic", "CH347F", "QFN-28, 8 MHz", "VCC = VIO = 3,3 V", "", "USB 2.0 High-Speed")
arr(160, 290, 290, 290, "D+ / D-", True)
box(30, 570, 130, 60, "ic", "LDO 3,3 V", "aus VBUS"); arr(95, 330, 95, 570, "5 V")
box(290, 570, 210, 60, "ic", "2x SY6280, immer an", "je ca. 0,4 A Grenze"); arr(160, 590, 290, 590, "3,3 V")
o.append('<path d="M60,330 V550 H12 V660 H330 V632" fill="none" stroke="#111" stroke-width="1.6" marker-end="url(#a)"/>'); o.append(text(230, 654, "5 V (VBUS)", 12))
box(620, 130, 170, 90, "ic", "Schutz", "100 R + SRV05-4"); arr(500, 175, 620, 175, "JTAG / SWD", True)
box(620, 235, 170, 60, "ic", "Schutz", "100 R + SRV05-4"); arr(500, 265, 620, 265, "UART1", True)
box(620, 310, 170, 60, "ic", "Schutz", "100 R + SRV05-4"); arr(500, 340, 620, 340, "UART0", True)
box(620, 385, 170, 60, "ic", "Auto-Reset", "2x NPN + Taster"); arr(500, 415, 620, 415, "DTR0 / RTS0")
box(620, 460, 170, 60, "i2c", "I2C", "Pull-ups 4k7"); arr(500, 490, 620, 490, "SCL / SDA", True)
box(290, 60, 210, 45, "ui", "LEDs: USB, OpenOCD, VOUT"); arr(395, 130, 395, 105)
box(920, 60, 250, 110, "arm", "Interfaces 20, 2,54 mm", "JTAG/SWD, UART0, EN, IO0,", "I2C, VTref, 3V3, VOUT, 5 V")
box(920, 185, 250, 110, "arm", "ARM / STM32", "STDC14 1,27 (mit UART1)", "RPi SWD, RPi UART (JST-SH)", "Debug 10 1,27 (auch ESP32-JTAG)")
box(920, 330, 250, 115, "esp", "ESP32 PROG", "2x3 2,54 mm", "2x3 1,27 mm")
box(920, 460, 250, 60, "i2c", "Qwiic", "JST-SH 4-polig")
arr(790, 145, 920, 120, "", True); arr(790, 205, 920, 220, "", True); arr(790, 265, 920, 265, "", True)
arr(790, 340, 920, 345, "", True); arr(790, 425, 920, 425); o.append(text(885, 418, "EN / IO0", 12)); arr(790, 490, 920, 490, "", True)
o.append('<path d="M790,325 H850 V155 H920 M850,155 V490 M790,400 H850" fill="none" stroke="#555" stroke-width="1.4" stroke-dasharray="6 4"/>')
o.append(text(1045, 48, "gestrichelt: UART0, EN/IO0 und I2C am 20er", 12))
box(920, 545, 250, 55, "ui", "VOUT, immer 3,3 V", "Interfaces 20 und ESP32 PROG"); arr(500, 585, 920, 585, "3,3 V")
box(920, 615, 250, 55, "ui", "5 V", "nur Interfaces 20, Pin 16"); arr(500, 620, 920, 620, "5 V")
open(os.path.join(OUT, "blockschaltbild.svg"), "w", encoding="utf8").write("\n".join(o)+"</svg>")
