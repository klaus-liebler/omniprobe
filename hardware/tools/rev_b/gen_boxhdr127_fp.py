"""Uniform footprints for the Hanxia HX JN1.27-2xN TP H4.9 SMD box headers (1.27 mm, LCSC C42372553/55, C42455944).

Values from the series drawing (hardware/datasheets/hx_jn127_*.pdf, identical for 2x3/2x5/2x7):
  recommended land: pad 0.74 x 2.50, pitch 1.27, outer extent 6.50 -> row centres +-2.00
  body length = B + 6.3 with B = 1.27 * N (N = pins per row); body width 5.00 (shroud), 5.80 over the leads
  height 5.20; key slot 2.45 wide in the middle of one long wall.
Pin 1 bottom left, odd pins in the bottom row (y = +2.0), even pins in the top row - as in the EasyEDA imports.
Footprint names unchanged (board links stay); 3D model references kept.
usage: python gen_boxhdr127_fp.py
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "..", "kicad", "lib", "omniprobe_lcsc.pretty")
BACK = os.path.join(HERE, "..", "..", "build", "fp_backup")
PARTS = [  # (footprint name, pins per row, LCSC, 3D model)
    ("CONN-SMD_6P-P1.27-LS5.8", 3, "C42372553", "CONN-SMD_6P-P1.27-LS5.8.wrl"),
    ("IDC-SMD_10P-P1.27-3220-10-0300-00", 5, "C42372555", "IDC-SMD_10P-P1.27-3220-10-0300-00.wrl"),
    ("IDC-SMD_14P-P1.27_HXJN1.27-14P", 7, "C42455944", "IDC-SMD_14P-P1.27_HXJN1.27-14P.wrl"),
]
P, PW, PH, ROW = 1.27, 0.74, 2.50, 2.00
BW, LW = 5.00, 5.80          # body (shroud) width, width over the leads
KEY = 2.45
SILK, FAB, CRT = 0.15, 0.10, 0.05


def line(x0, y0, x1, y1, layer, w):
    return '  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.3f) (type solid)) (layer "%s"))\n' % (x0, y0, x1, y1, w, layer)


def rect(x0, y0, x1, y1, layer, w):
    return (line(x0, y0, x1, y0, layer, w) + line(x1, y0, x1, y1, layer, w) +
            line(x1, y1, x0, y1, layer, w) + line(x0, y1, x0, y0, layer, w))


def make(name, n, lcsc, model):
    L = P * n + 6.3
    hx, hy = L / 2, BW / 2
    xp = P * (n - 1) / 2                      # outermost pad centre
    s = '(footprint "%s"\n  (version 20240108)\n  (generator "gen_boxhdr127_fp")\n  (layer "F.Cu")\n' % name
    s += '  (descr "Hanxia HX JN1.27-2x%d TP H4.9, SMD box header 1.27 mm, %d pins (LCSC %s)")\n' % (n, 2 * n, lcsc)
    s += '  (tags "box header shrouded 1.27 SMD 2x%02d")\n' % n
    s += '  (property "Reference" "REF**" (at 0 %.2f 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n' % (-hy - 1.6)
    s += '  (property "Value" "%s" (at 0 %.2f 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n' % (name, hy + 2.6)
    s += '  (property "LCSC Part" "%s" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n' % lcsc
    s += '  (attr smd)\n'
    # fab: body + key slot + pin-1 chamfer
    s += rect(-hx, -hy, hx, hy, "F.Fab", FAB)
    s += line(-KEY / 2, hy, -KEY / 2, hy - 0.8, "F.Fab", FAB) + line(-KEY / 2, hy - 0.8, KEY / 2, hy - 0.8, "F.Fab", FAB)
    s += line(KEY / 2, hy - 0.8, KEY / 2, hy, "F.Fab", FAB)
    s += '  (fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
    # silk: body outline, interrupted where the pads leave the body (0.2 mm clearance)
    gap = xp + PW / 2 + 0.2 + SILK / 2
    for y in (-hy, hy):
        s += line(-hx, y, -gap, y, "F.SilkS", SILK) + line(gap, y, hx, y, "F.SilkS", SILK)
    s += line(-hx, -hy, -hx, hy, "F.SilkS", SILK) + line(hx, -hy, hx, hy, "F.SilkS", SILK)
    # key (polarisation slot, 2.45 mm, middle of the pin-1 wall): bracket between the pad rows, never over pads
    ky = ROW - PH / 2 - 0.2 - SILK / 2          # 0.2 mm above the bottom pad row
    s += line(-KEY / 2, ky, KEY / 2, ky, "F.SilkS", SILK)
    s += line(-KEY / 2, ky, -KEY / 2, ky - 0.45, "F.SilkS", SILK) + line(KEY / 2, ky, KEY / 2, ky - 0.45, "F.SilkS", SILK)
    # pin-1 mark: filled triangle below pad 1, outside the pad (pad ends at y = 2.0 + 1.25)
    x1 = -xp
    ty = ROW + PH / 2 + 0.35
    s += ('  (fp_poly (pts (xy %.3f %.3f) (xy %.3f %.3f) (xy %.3f %.3f)) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS"))\n'
          % (x1, ty, x1 - 0.5, ty + 0.8, x1 + 0.5, ty + 0.8))
    # courtyard: body (incl. leads) + 0.25, must contain the pads
    cy = max(ROW + PH / 2, LW / 2) + 0.25
    s += rect(-(hx + 0.25), -cy, hx + 0.25, cy, "F.CrtYd", CRT)
    # pads: odd bottom row (y=+ROW), even top row
    for i in range(n):
        x = -xp + i * P
        s += '  (pad "%d" smd rect (at %.3f %.3f) (size %.2f %.2f) (layers "F.Cu" "F.Paste" "F.Mask"))\n' % (2 * i + 1, x, ROW, PW, PH)
        s += '  (pad "%d" smd rect (at %.3f %.3f) (size %.2f %.2f) (layers "F.Cu" "F.Paste" "F.Mask"))\n' % (2 * i + 2, x, -ROW, PW, PH)
    s += '  (model "${KIPRJMOD}/lib/omniprobe_lcsc.3dshapes/%s"\n    (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n' % model
    return s, L


if __name__ == "__main__":
    os.makedirs(BACK, exist_ok=True)
    for name, n, lcsc, model in PARTS:
        path = os.path.join(LIB, name + ".kicad_mod")
        bk = os.path.join(BACK, name + ".kicad_mod")
        if os.path.exists(path) and not os.path.exists(bk):
            shutil.copy2(path, bk)
        txt, L = make(name, n, lcsc, model)
        open(path, "w", newline="\n").write(txt)
        print("%-40s 2x%02d body %.2f x %.2f, pads %d" % (name, n, L, BW, 2 * n))
