"""Generate simple rectangular IC symbols for parts missing in the stock library.

CH347F: pin numbers from WCH CH347 datasheet V1.4, table 4-1 to 4-7. The datasheet calls the
exposed pad "pin 0"; the KiCad footprint numbers it 29.
SY6280AAAC: same pinout as SY6280AAC (probe_ESP32/hardware/datasheets/PINOUTS_REV_B.md), no output discharge.
"""
from sexpr import parse

G = 2.54

SPECS = {
    "CH347F": dict(
        left=[("28", "UD+", "bidirectional"), ("27", "UD-", "bidirectional"), None,
              ("7", "DTR1/SCS1", "output"), ("13", "SCS0", "output"), ("14", "SCK", "output"), ("15", "MISO", "input"), ("16", "MOSI", "output"),
              None, ("1", "XI", "input"), ("2", "XO", "output"), None, None, None, None, ("3", "~{RST}", "input")],
        right=[("23", "TCK/SWDCLK", "output"), ("26", "TMS/SWDIO", "bidirectional"), ("25", "TDI", "output"), ("24", "TDO", "input"),
               ("9", "TRST/GPIO3", "bidirectional"), ("8", "ACT/SRST", "output"), None,
               ("19", "TXD0", "output"), ("22", "RXD0", "input"), ("10", "DTR0", "output"), ("18", "RTS0", "output"), ("17", "CTS0/GPIO0", "bidirectional"), None,
               ("4", "TXD1", "output"), ("5", "RXD1", "input"), ("11", "SCL/CTS1", "bidirectional"), ("12", "SDA/RTS1", "bidirectional")],
        top=[("21", "VCC", "power_in"), ("6", "VIO", "power_in")], bottom=[("20", "GND", "power_in"), ("29", "EP", "power_in")], hw=7, ref="U",
        desc="USB 2.0 High-Speed to 2x UART, JTAG/SWD, I2C, SPI (WCH CH347F, QFN-28)"),
    "SY6280AAAC": dict(
        left=[("5", "IN", "power_in"), None, ("4", "EN", "input")],
        right=[("1", "OUT", "passive"), None, ("3", "ISET", "passive")],
        bottom=[("2", "GND", "power_in")], hw=3, ref="U",
        desc="Load switch with current limit I=6800/RSET, no output discharge (Silergy SY6280AAAC)"),
    "SRV05-4": dict(
        left=[("1", "IO1", "passive"), ("3", "IO2", "passive"), ("5", "VP", "power_in")],
        right=[("4", "IO3", "passive"), ("6", "IO4", "passive"), ("2", "VN", "power_in")], hw=3, ref="U",
        desc="4-channel ESD clamp array, SOT-23-6, pinout as in the KiCad library symbol Power_Protection:SRV05-4"),
}


def _pin(num, name, etype, x, y, ang):
    return ('(pin %s line (at %.3f %.3f %d) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) '
            '(number "%s" (effects (font (size 1.27 1.27)))))' % (etype, x, y, ang, name, num))


def make(name):
    s = SPECS[name]
    left, right = s["left"], s.get("right", [])
    top, bottom = s.get("top", []), s.get("bottom", [])
    rows = max(len(left), len(right))
    hw = s["hw"] * G
    ytop = (rows - 1) / 2.0
    ytop = round(ytop) * G + G       # body top edge, on grid
    ybot = ytop - (rows + 1) * G
    pins = []
    for side, lst in (("l", left), ("r", right)):
        for i, p in enumerate(lst):
            if p is None:
                continue
            y = ytop - G - i * G
            if side == "l":
                pins.append(_pin(p[0], p[1], p[2], -hw - G, y, 0))
            else:
                pins.append(_pin(p[0], p[1], p[2], hw + G, y, 180))
    for lst, y, ang, sp in ((top, ytop + G, 270, s.get("tsp", 2)), (bottom, ybot - G, 90, 2)):
        n = len(lst)
        for i, p in enumerate(lst):
            x = (i - (n - 1) / 2.0) * sp * G
            x = round(x / G) * G
            pins.append(_pin(p[0], p[1], p[2], x, y, ang))
    hide = ' hide' if False else ''
    txt = ('(symbol "%s" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)'
           '(property "Reference" "%s" (at %.3f %.3f 0) (effects (font (size 1.27 1.27)) (justify left)))'
           '(property "Value" "%s" (at %.3f %.3f 0) (effects (font (size 1.27 1.27)) (justify left)))'
           '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
           '(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
           '(property "ki_description" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
           '(symbol "%s_0_1" (rectangle (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.254) (type default)) (fill (type background))))'
           '(symbol "%s_1_1" %s))'
           % (name, s["ref"], -hw, ytop + 1.27 + (G if top else 0), name, -hw, ybot - 1.27 - (G if bottom else 0),
              s["desc"], name, -hw, ytop, hw, ybot, name, " ".join(pins)))
    return parse(txt)[0]
