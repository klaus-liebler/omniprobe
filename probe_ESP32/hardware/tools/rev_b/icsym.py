"""Generate simple rectangular IC symbols (KiCad 7 format) for parts missing in the stock library.

Pin numbers from the datasheets (protzklotz hardware/datasheets/PINOUTS_REV_B.md, 2026-11-30).
Each spec: name -> (left pins, right pins, bottom pins, half_width_grid); pin = (num, name, etype)
Pins are spaced 2.54 mm; coordinates in mm, symbol y up.
"""
from sexpr import parse

G = 2.54

SPECS = {
    # TPS2116DRL: 1 GND, 2/7 VOUT, 3 VIN1, 4 PR1, 5 MODE, 6 VIN2, 8 ST
    "TPS2116": dict(
        left=[("3", "VIN1", "power_in"), ("6", "VIN2", "power_in"), None, ("4", "PR1", "input"), ("5", "MODE", "input")],
        right=[("2", "VOUT", "power_out"), ("7", "VOUT", "passive"), None, ("8", "ST", "open_collector")],
        bottom=[("1", "GND", "power_in")], hw=4, ref="U",
        desc="2:1 power mux 1.6-5.5 V 2.5 A, priority VIN1 (TI TPS2116DRL)"),
    # TPS63802DLA: 1 EN, 2 MODE, 3 AGND, 4 FB, 5 PG, 6 VOUT, 7 L2, 8 GND, 9 L1, 10 VIN
    "TPS63802": dict(
        left=[None, ("10", "VIN", "power_in"), None, ("1", "EN", "input"), ("2", "MODE", "input")],
        right=[None, ("6", "VOUT", "power_out"), None, ("4", "FB", "input"), ("5", "PG", "open_collector")],
        top=[("9", "L1", "passive"), ("7", "L2", "passive")],
        bottom=[("3", "AGND", "power_in"), ("8", "GND", "power_in")], hw=4, ref="U", tsp=4,
        desc="Buck-boost 1.3-5.5 V in, 2 A (TI TPS63802DLA)"),
    # SY6280AAC: 1 OUT, 2 GND, 3 ISET, 4 EN, 5 IN
    "SY6280AAC": dict(
        left=[("5", "IN", "power_in"), None, ("4", "EN", "input")],
        right=[("1", "OUT", "passive"), None, ("3", "ISET", "passive")],
        bottom=[("2", "GND", "power_in")], hw=3, ref="U",
        desc="Load switch with current limit I=6800/RSET, 2.4-5.5 V (Silergy SY6280AAC)"),
    # SN74LVC125A PW: 1 1OE, 2 1A, 3 1Y, 4 2OE, 5 2A, 6 2Y, 7 GND, 8 3Y, 9 3A, 10 3OE, 11 4Y, 12 4A, 13 4OE, 14 VCC
    "SN74LVC125A": dict(
        left=[("2", "1A", "input"), ("5", "2A", "input"), ("9", "3A", "input"), ("12", "4A", "input"), None,
              ("1", "~{1OE}", "input"), ("4", "~{2OE}", "input"), ("10", "~{3OE}", "input"), ("13", "~{4OE}", "input")],
        right=[("3", "1Y", "tri_state"), ("6", "2Y", "tri_state"), ("8", "3Y", "tri_state"), ("11", "4Y", "tri_state")],
        top=[("14", "VCC", "power_in")], bottom=[("7", "GND", "power_in")], hw=4, ref="U",
        desc="Quad buffer, 3-state, 5 V tolerant inputs (TI SN74LVC125APW)"),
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
