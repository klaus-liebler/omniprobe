"""Footprint + basic 3D model for the 1.47" ST7789 172x320 module (PCB 20.96 x 44 mm, 8-pin 2.54 header).

Module pin order seen from the front (display up, header at the bottom), left -> right:
  BL CS DC RES SDA SCL VDD GND   (square pad = GND)
Footprint pad numbers follow the OmniProbe J13 symbol: 1 GND, 2 VDD, 3 SCL, 4 SDA, 5 RES, 6 DC, 7 CS, 8 BL.
So pad 1 (square) is the right-most pin and the numbers increase to the left.

Mounting assumption: module plugged into a 1x08 female socket (8.5 mm) on the host board via its
male header (2.5 mm plastic) -> module PCB underside 11.0 mm above the host board.

usage: python3 gen_display_fp.py <kicad project dir>
writes <dir>/OmniProbe.pretty/<NAME>.kicad_mod and <dir>/OmniProbe.3dshapes/<NAME>.step
"""
import os
import sys

NAME = "LCD_1.47in_ST7789_172x320_Module_Socket"
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

# ------------------------------------------------------------------ dimensions (mm, from the vendor drawing)
W, H = 20.96, 44.0          # module PCB
T_PCB = 1.2
T_LCM = 1.56                # LCD stack on top of the PCB (2.76 total incl. PCB)
PITCH = 2.54
ROW_FROM_BOTTOM = 1.3       # pin row centre above the lower PCB edge
HOLE_X, HOLE_Y = 2.1, 2.0   # hole centres from the upper corners
HOLE_D_MODULE = 2.5
HOLE_D_HOST = 2.2           # NPTH on the host for M2 spacers (optional)
SOCKET_H = 8.5              # female socket body
MALE_H = 2.5                # male header plastic
Z_MOD = SOCKET_H + MALE_H   # module PCB underside above host
# glass / visible areas: (width, height, offset from left edge, offset from top edge)
LCM = (19.39, 36.28, (W - 19.39) / 2, 4.62)
GLASS = (19.19, 34.15, 0.88, 4.92)
VA = (17.79, 32.75, 1.58, 5.62)
AA = (17.39, 32.35, 1.78, 5.82)
# corner radii (read from drawing/photo, approximate)
R_PCB, R_LCM, R_GLASS, R_VA, R_AA = 1.0, 2.6, 2.5, 2.0, 1.8

# footprint frame: origin = pad 1 (GND, right-most pin), x right, y down
X0 = -(W / 2 + 3.5 * PITCH)   # module left edge
X1 = X0 + W
Y1 = ROW_FROM_BOTTOM          # module lower edge
Y0 = Y1 - H                   # module upper edge
pads = [(i + 1, -i * PITCH, 0.0) for i in range(8)]
holes = [(X0 + HOLE_X, Y0 + HOLE_Y), (X1 - HOLE_X, Y0 + HOLE_Y)]


def rect_of(spec):
    w, h, ox, oy = spec
    return X0 + ox, Y0 + oy, X0 + ox + w, Y0 + oy + h


def f(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def line(x0, y0, x1, y1, layer, w=0.1):
    return '  (fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s"))' % (
        f(x0), f(y0), f(x1), f(y1), f(w), layer)


def rect(x0, y0, x1, y1, layer, w=0.1):
    return '  (fp_rect (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill none) (layer "%s"))' % (
        f(x0), f(y0), f(x1), f(y1), f(w), layer)


def rrect(x0, y0, x1, y1, r, layer, w=0.1):
    """rounded rectangle as 4 lines + 4 arcs (KiCad 7 fp_arc start/mid/end)"""
    import math
    out = [line(x0 + r, y0, x1 - r, y0, layer, w), line(x1, y0 + r, x1, y1 - r, layer, w),
           line(x1 - r, y1, x0 + r, y1, layer, w), line(x0, y1 - r, x0, y0 + r, layer, w)]
    k = r * (1 - math.sqrt(0.5))
    for (sx, sy, mx, my, ex, ey) in ((x0, y0 + r, x0 + k, y0 + k, x0 + r, y0),
                                     (x1 - r, y0, x1 - k, y0 + k, x1, y0 + r),
                                     (x1, y1 - r, x1 - k, y1 - k, x1 - r, y1),
                                     (x0 + r, y1, x0 + k, y1 - k, x0, y1 - r)):
        out.append('  (fp_arc (start %s %s) (mid %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s"))'
                   % (f(sx), f(sy), f(mx), f(my), f(ex), f(ey), f(w), layer))
    return "\n".join(out)


def text(kind, val, x, y, layer, size=1.0, hide=False):
    return ('  (fp_text %s "%s" (at %s %s) (layer "%s")%s\n    (effects (font (size %s %s) (thickness %s))))'
            % (kind, val, f(x), f(y), layer, " hide" if hide else "", f(size), f(size), f(size * 0.15)))


def footprint():
    L = ['(footprint "%s" (version 20221018) (generator omniprobe_gen)' % NAME,
         '  (layer "F.Cu")',
         '  (descr "1.47in ST7789 172x320 IPS module (PCB 20.96x44 mm, 8-pin 2.54 mm header BL CS DC RES SDA SCL VDD GND), '
         'plugged into a 1x08 2.54 mm female socket, module underside 11 mm above the board. Optional M2 holes for spacers.")',
         '  (tags "LCD TFT ST7789 1.47 172x320 display module socket")',
         '  (attr through_hole)']
    cx = (X0 + X1) / 2
    L.append(text("reference", "REF**", cx, Y0 + 10, "F.Fab"))
    L.append(text("value", NAME, cx, Y0 + 12, "F.Fab", 0.8))
    L.append(text("user", "${REFERENCE}", cx, -2.6, "F.Fab", 0.8))
    # fab: module outline with chamfered pin-1 marker, glass, active area
    L.append(rrect(X0, Y0, X1, Y1, R_PCB, "F.Fab"))
    L.append(rrect(*rect_of(GLASS), R_GLASS, "F.Fab"))
    L.append(rrect(*rect_of(AA), R_AA, "F.Fab", 0.05))
    L.append(line(1.27, -1.27, 1.27, 1.27, "F.Fab"))
    # socket body on fab
    L.append(rect(-7 * PITCH - 1.27, -1.27, 1.27, 1.27, "F.Fab"))
    # user drawing: visible area for the enclosure window + height note
    L.append(rrect(*rect_of(VA), R_VA, "Dwgs.User", 0.12))
    L.append(text("user", "Sichtbereich %.2f x %.2f" % VA[:2], cx, (rect_of(VA)[1] + rect_of(VA)[3]) / 2, "Dwgs.User", 1.0))
    L.append(rrect(X0, Y0, X1, Y1, R_PCB, "Dwgs.User", 0.12))
    L.append(text("user", "Modulunterseite 11 mm ueber Platine", cx, Y0 + 14.5, "Dwgs.User", 0.8))
    L.append(text("user", "Bauteile darunter max. 9 mm hoch", cx, Y0 + 16, "Dwgs.User", 0.8))
    # courtyard: socket only (the module sits 11 mm higher; parts below it are allowed)
    L.append(rect(-7 * PITCH - 1.52, -1.52, 1.52, 1.52, "F.CrtYd", 0.05))
    for x, y in holes:
        L.append('  (fp_circle (center %s %s) (end %s %s) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))'
                 % (f(x), f(y), f(x + 2.2), f(y)))
    # pads
    for n, x, y in pads:
        shape = "rect" if n == 1 else "circle"
        L.append('  (pad "%d" thru_hole %s (at %s %s) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"))'
                 % (n, shape, f(x), f(y)))
    for x, y in holes:
        L.append('  (pad "" np_thru_hole circle (at %s %s) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))'
                 % (f(x), f(y), f(HOLE_D_HOST), f(HOLE_D_HOST), f(HOLE_D_HOST)))
    L.append('  (model "${KIPRJMOD}/OmniProbe.3dshapes/%s.step"' % NAME)
    L.append('    (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    L.append(")")
    return "\n".join(L) + "\n"


def model(path):
    import cadquery as cq

    def box(x0, y0, x1, y1, z0, z1, r=0.0):
        # footprint frame (y down) -> 3D frame (y up); r = vertical edge fillet
        b = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        if r > 0:
            b = b.edges("|Z").fillet(r)
        return b.translate((x0, -y1, z0))

    assy = cq.Assembly(name=NAME)
    sock_x0, sock_x1 = -7 * PITCH - 1.27, 1.27
    assy.add(box(sock_x0, -1.27, sock_x1, 1.27, 0, SOCKET_H), name="female_socket", color=cq.Color(0.1, 0.1, 0.1))
    assy.add(box(sock_x0, -1.27, sock_x1, 1.27, SOCKET_H, Z_MOD), name="male_header", color=cq.Color(0.1, 0.1, 0.1))
    pins = None
    for n, x, y in pads:
        p = box(x - 0.32, y - 0.32, x + 0.32, y + 0.32, -3.0, Z_MOD + T_PCB + 1.5)
        pins = p if pins is None else pins.union(p)
    assy.add(pins, name="pins", color=cq.Color(0.85, 0.7, 0.3))
    pcb = box(X0, Y0, X1, Y1, Z_MOD, Z_MOD + T_PCB, R_PCB)
    for x, y in holes:
        pcb = pcb.cut(cq.Workplane("XY").circle(HOLE_D_MODULE / 2).extrude(T_PCB + 1).translate((x, -y, Z_MOD - 0.5)))
    for n, x, y in pads:
        pcb = pcb.cut(cq.Workplane("XY").circle(0.5).extrude(T_PCB + 1).translate((x, -y, Z_MOD - 0.5)))
    assy.add(pcb, name="module_pcb", color=cq.Color(0.1, 0.25, 0.65))
    zt = Z_MOD + T_PCB
    assy.add(box(*rect_of(LCM), zt, zt + T_LCM - 0.2, R_LCM), name="lcm", color=cq.Color(0.85, 0.85, 0.85))
    assy.add(box(*rect_of(GLASS), zt + T_LCM - 0.2, zt + T_LCM - 0.02, R_GLASS), name="glass", color=cq.Color(0.15, 0.15, 0.18))
    assy.add(box(*rect_of(VA), zt + T_LCM - 0.02, zt + T_LCM, R_VA), name="visible_area", color=cq.Color(0.02, 0.02, 0.05))
    # FPC fold below the glass and back-side components (approximate)
    gx0, gy0, gx1, gy1 = rect_of(GLASS)
    assy.add(box(gx0 + 3, gy1, gx1 - 3, gy1 + 1.2, zt, zt + 0.3), name="fpc", color=cq.Color(0.8, 0.55, 0.1))
    assy.add(box(X0 + 5, Y0 + 3.5, X1 - 5, Y0 + 9, Z_MOD - 0.85, Z_MOD), name="back_parts", color=cq.Color(0.2, 0.2, 0.2))
    assy.save(path, exportType="STEP")
    return assy


if __name__ == "__main__":
    pretty = os.path.join(OUT, "OmniProbe.pretty")
    shapes = os.path.join(OUT, "OmniProbe.3dshapes")
    os.makedirs(pretty, exist_ok=True)
    os.makedirs(shapes, exist_ok=True)
    open(os.path.join(pretty, NAME + ".kicad_mod"), "w").write(footprint())
    model(os.path.join(shapes, NAME + ".step"))
    print("written", NAME)
