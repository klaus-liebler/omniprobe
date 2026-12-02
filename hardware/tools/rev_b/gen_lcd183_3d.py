"""3D model (STEP, coloured) of the 1.83in P&O P183B001-V4-CTP display incl. the FPC bent back under the display,
plugged into the JUSHUO AFC01-S18FCA-00 connector (J13).

usage: py gen_lcd183_3d.py <out.step>
Coordinates: origin = J13 footprint origin. Built in footprint coordinates (x right, y down) and exported with
model Y = -footprint y (KiCad convention), Z up (PCB top surface = 0).

Datasheet values (lcd_P183B001-V4-CTP.pdf p.9) - see hardware/build report:
  CG 37.34 x 44.43 x 1.80, R8; LCM/BL 31.72 x 39.23 x 1.89; VA 29.92 x 35.33 (3.62 from CG top, 3.71 left/right);
  total 4.0; FPC+PI 0.30 in the contact area; contact field 9.5 x 3.3, 18 x 0.5 pitch;
  bent: contact tip 24.52 above the CG bottom edge, bend 1.0-1.2 inside the CG edge.
Connector (afc01-s18fca_C262666.pdf): bottom contacts, height 2.0, front edge at footprint y = +4.375,
  FPC insertion depth 3.53 -> FPC tip at y = +0.845.
"""
import sys

import cadquery as cq

OUT = sys.argv[1]

# ---------------------------------------------------------------- geometry (footprint coords, mm)
TIP_Y = 4.375 - 3.53                 # FPC tip inside the connector
CG_W, CG_H, CG_T, CG_R = 37.34, 44.43, 1.80, 8.0
CG_BOT = TIP_Y + 24.52               # CG bottom edge (FPC side)
CG_TOP = CG_BOT - CG_H
CG_CY = (CG_TOP + CG_BOT) / 2
LCM_W, LCM_H, LCM_T = 31.72, 39.23, 1.89
VA_W, VA_H, VA_TOP = 29.92, 35.33, 3.62
Z_LCM = 2.5                          # display underside above the PCB
Z_TOP = Z_LCM + 4.0                  # total thickness 4.0
Z_CG = Z_TOP - CG_T
FPC_T, FPC_W = 0.12, 9.5
STIFF_T = 0.30 - FPC_T
CONT_L, PITCH, N = 3.3, 0.5, 18
Z_LOW = 0.60                         # FPC underside inside the connector (bottom contacts)
Z_UP = Z_LCM + 0.5                   # FPC leaves the LCM glass edge here (underside)
LCM_BOT = CG_CY + LCM_H / 2          # LCM edge on the FPC side
BEND_OUT = CG_BOT - 1.0              # outer face of the bend, 1.0 mm inside the CG edge
RC = ((Z_UP + FPC_T / 2) - (Z_LOW + FPC_T / 2)) / 2      # centre-line radius of the bend
BEND_CY = BEND_OUT - RC - FPC_T / 2  # bend axis (y)
BEND_CZ = (Z_UP + Z_LOW) / 2 + FPC_T / 2


def Y(y):
    return -y                        # footprint y -> model Y


def box(x0, x1, y0, y1, z0, z1, fillet=0.0):
    w, h, t = x1 - x0, y1 - y0, z1 - z0
    b = cq.Workplane("XY").box(w, h, t).translate(((x0 + x1) / 2, Y((y0 + y1) / 2), (z0 + z1) / 2))
    if fillet > 0:
        b = b.edges("|Z").fillet(fillet)
    return b


# glass, sensor/OCA, LCM, viewing area
cg = box(-CG_W / 2, CG_W / 2, CG_TOP, CG_BOT, Z_CG, Z_TOP, CG_R)
sensor = box(-31.32 / 2, 31.32 / 2, CG_CY - 38.14 / 2, CG_CY + 38.14 / 2, Z_LCM + LCM_T, Z_CG, 2.0)
lcm = box(-LCM_W / 2, LCM_W / 2, CG_CY - LCM_H / 2, LCM_BOT, Z_LCM, Z_LCM + LCM_T, 1.0)
va = box(-VA_W / 2, VA_W / 2, CG_TOP + VA_TOP, CG_TOP + VA_TOP + VA_H, Z_TOP, Z_TOP + 0.02, 5.0)

# FPC: upper leg (from under the LCM edge to the bend), bend, lower leg (to the connector)
x0, x1 = -FPC_W / 2, FPC_W / 2
upper = box(x0, x1, LCM_BOT - 2.0, BEND_CY, Z_UP, Z_UP + FPC_T)
ring = (cq.Workplane("YZ").circle(RC + FPC_T / 2).circle(RC - FPC_T / 2).extrude(FPC_W)
        .translate((x0, Y(BEND_CY), BEND_CZ)))
half = cq.Workplane("XY").box(FPC_W + 2, RC * 2 + 2, RC * 2 + 2).translate((0, Y(BEND_CY) - (RC + 1), BEND_CZ))
bend = ring.intersect(half)          # keep the half towards +y (footprint), i.e. outside
lower = box(x0, x1, TIP_Y, BEND_CY, Z_LOW, Z_LOW + FPC_T)
stiff = box(x0, x1, TIP_Y, TIP_Y + CONT_L, Z_LOW + FPC_T, Z_LOW + FPC_T + STIFF_T)
contacts = None
for i in range(N):
    cx = (N - 1) / 2 * PITCH - i * PITCH            # FPC pin 1 at +x (top view), see report
    c = box(cx - 0.15, cx + 0.15, TIP_Y, TIP_Y + CONT_L, Z_LOW - 0.02, Z_LOW)
    contacts = c if contacts is None else contacts.union(c)

asm = cq.Assembly(name="LCD_P183B001_1.83in_bent")
asm.add(cg, name="cover_glass", color=cq.Color(0.05, 0.05, 0.06, 1))
asm.add(sensor, name="touch_sensor", color=cq.Color(0.15, 0.15, 0.15, 1))
asm.add(lcm, name="lcm", color=cq.Color(0.75, 0.75, 0.78, 1))
asm.add(va, name="viewing_area", color=cq.Color(0.05, 0.08, 0.35, 1))
asm.add(upper.union(bend).union(lower), name="fpc", color=cq.Color(0.85, 0.55, 0.10, 1))
asm.add(stiff, name="stiffener", color=cq.Color(0.70, 0.45, 0.10, 1))
asm.add(contacts, name="contacts", color=cq.Color(0.95, 0.80, 0.25, 1))
asm.save(OUT)
print("saved", OUT)
print("CG footprint-y %.2f .. %.2f, x +-%.2f; tip y %.3f; bend axis y %.2f z %.2f r %.2f"
      % (CG_TOP, CG_BOT, CG_W / 2, TIP_Y, BEND_CY, BEND_CZ, RC))
