// OmniProbe Rev A - 3D-druckbares Gehaeuse (FDM, ohne Stuetzmaterial)
// ---------------------------------------------------------------------------
// Zwei Schalen + 3 Tasterkappen. Die Platine liegt in einer Tasche der
// Unterschale, M3-Schrauben gehen von unten durch Unterschale und Platine in
// Gewindeeinsaetze (heat-set) in den Domen des Deckels.
//
//   part = "base"     Unterschale   (drucken: Boden auf dem Bett)
//   part = "lid"      Deckel        (drucken: Oberseite auf dem Bett, siehe print_orient)
//   part = "buttons"  3 Tasterkappen (drucken: Kopf auf dem Bett)
//   part = "assembly" Zusammenbau mit Platinen-Dummy (nur Ansicht)
//   part = "collide"  Schnittmenge Gehaeuse/Bauteile (muss leer sein)
//
// Alle Platinendaten (Umriss, Loecher, Bauteile) kommen aus board_data.scad,
// erzeugt mit tools/gen_board_data.py aus hardware/exports/omniprobe_mechanical.json.
// Koordinaten: mm, Ursprung linke untere Platinenecke, y nach oben, z=0 Gehaeuseunterseite.

include <board_data.scad>

part = "assembly";        // [base, lid, buttons, assembly, exploded, collide]
print_orient = false;      // true: Deckel umgedreht + Teile auf z=0 fuer den Export

/* [Allgemein] */
wall      = 2.0;    // Wandstaerke
gap       = 0.4;    // Luft Platinenrand -> Innenwand
corner_r  = 1.5;    // Platinen-Eckradius (aus board_data: pcb_r)
floor_t   = 2.0;    // Bodenstaerke Unterschale
standoff_h = 3.5;   // Luft unter der Platine (THT-Pins ragen ca. 1.5 mm heraus)
top_t     = 1.6;    // Deckelstaerke

/* [Display] */
// Stammen Modulmasse und sichtbare Flaeche aus board_data.scad (display.module in der JSON),
// gelten diese; die folgenden Werte sind nur der Ersatz, falls dort nichts steht.
disp_socket_h  = 8.5;  // Buchsenleiste J13
disp_header_h  = 2.5;  // Kunststoff der Stiftleiste am Modul
disp_pcb_t     = 1.6;  // Modulplatine
disp_glass_t   = 2.0;  // LCD + Rahmen
disp_window    = [34.0, 19.0];
disp_air       = 0.4;  // Luft Glas -> Deckelunterseite (haelt das Modul in der Buchse)
disp_window_r  = 2.0;           // Eckradius sichtbare Flaeche (Ersatzwert)
disp_window_margin = 0.3;       // Fenster je Seite groesser als die sichtbare Flaeche
disp_window_offset = [0, 0];    // Feinkorrektur des Fensters
disp_window_chamfer = 1.0;

/* [Schrauben] */
fastening   = "insert";  // "insert" (M3 heat-set, z.B. 5.7 mm lang) | "tap" (M3 direkt in Kunststoff)
insert_d    = 4.0;       // Bohrung fuer Gewindeeinsatz
insert_l    = 6.0;
tap_d       = 2.6;
boss_d      = 7.0;
screw_d     = 3.4;       // Durchgang
head_d      = 6.2;       // Senkung fuer Zylinderkopf ISO 4762 / 7380
head_h      = 3.2;

/* [Steckeroeffnungen] */
pocket_margin = 0.6;     // Luft um den Courtyard
// [ref, Richtung]  "S"/"N"/"E"/"W" = Aussparung bis durch die Wand, "" = nur Fenster im Deckel
pockets = [
  ["J2","S"], ["J4","S"], ["J5","S"], ["J7","S"], ["J8","S"], ["J9","S"],
  ["J6","N"], ["J10","N"], ["J11","N"],
  ["J3",""], ["J14",""]
];
// seitliche Oeffnungen: [ref, Seite, Breite, z_unten (rel. Platinenoberseite), z_oben, Kerbe in Unterschale]
side_openings = [
  ["J1",  "W", 13.0, -2.1, 5.4, true],   // USB-C, Platz fuer Stecker-Umspritzung
  ["J12", "W",  9.0,  0.0, 5.0, false]   // Qwiic
];

/* [Taster und LEDs] */
// [ref, Art]: "cap"    = flacher Taster, gedruckte Kappe (button_cap) wird von innen eingesetzt
//             "direct" = 6x6-Taster mit langem Betaetiger, ragt selbst durch das Loch
buttons    = [["SW1", "direct"], ["SW2", "direct"], ["SW3", "direct"]];  // Vorgabe: keine gedruckten Kappen
sw_h       = 2.5;   // Hoehe TL3342 inkl. Betaetiger (nur fuer "cap")
btn_direct_hole_d = 4.2;  // Loch fuer runden 3,5-mm-Betaetiger
btn_hole_d = 5.0;
btn_stem_d = 4.4;
btn_flange_d = 7.0;
btn_proud  = 1.0;   // Ueberstand Kappe ueber Deckel
leds       = ["D1", "D2"];
led_hole_d = 2.5;
led_tubes  = false; // Lichtschaechte (gedruckte Lichtleiter) - Vorgabe: aus, nur Loch
led_tube_od = 3.6;
led_tube_air = 1.0; // Abstand Schacht -> Platine

/* [Beschriftung (vertieft in der Oberseite)] */
engrave = 0.4;
// [text, ref, dx, dy, size, rot]: Position relativ zur Courtyard-Mitte des Bauteils ref
// ("" = absolut ab Platinenecke). Fehlt das Bauteil auf der Platine, entfaellt die Beschriftung.
labels = [
  ["OmniProbe", "", 15.5, 40.0, 3.6, 0],
  ["BOOT", "SW1", 0, 5.8, 2.2, 0], ["RST", "SW2", 0, 5.8, 2.2, 0], ["USER", "SW3", 0, 5.8, 2.2, 0],
  ["STDC14", "J2", 0, 6.5, 1.6, 0], ["CTX10", "J4", 0, 6.5, 1.6, 0], ["JTAG", "J5", 0, 6.5, 1.6, 0],
  ["PROG", "J7", 0, 6.5, 1.6, 0], ["SWD", "J8", 0, 7.6, 1.6, 0], ["UART", "J9", 0, 7.6, 1.6, 0],
  ["LA", "J14", 0, -10.0, 2.2, 0], ["ARM20", "J3", -6.9, 0, 2.0, 90]
];
feet = true;          // Vertiefungen fuer Gummifuesse (8 mm) unten
feet_d = 8.4;
feet_depth = 0.6;
feet_pos = [[14, 12], [78, 12], [14, 48], [78, 48]];

$fn = 48;

// ---------------------------------------------------------------- abgeleitet
has_mod = !is_undef(disp_visible);
D_z    = has_mod ? disp_module_z : disp_socket_h + disp_header_h;   // Modul-Unterseite ueber Platine
D_pcb  = has_mod ? disp_module_pcb_t : disp_pcb_t;
D_lcd  = has_mod ? disp_module_lcd_t : disp_glass_t;
W_size = has_mod ? [disp_visible[2] + 2 * disp_window_margin, disp_visible[3] + 2 * disp_window_margin] : disp_window;
W_r    = (has_mod && !is_undef(disp_visible_r) ? disp_visible_r : disp_window_r) + disp_window_margin;
inner_clear = D_z + D_pcb + D_lcd + disp_air;
z_pcb_bot = floor_t + standoff_h;
z_pcb_top = z_pcb_bot + pcb_t;
z_split   = z_pcb_top;                    // Trennebene = Platinenoberseite
z_inner   = z_pcb_top + inner_clear;      // Deckelunterseite
z_top     = z_inner + top_t;              // Gehaeuseoberseite
outer_w = pcb_w + 2 * (gap + wall);
outer_h = pcb_h + 2 * (gap + wall);
BIG = 50;
eps = 0.01;

function has(ref) = len([for (p = pcb_parts) if (p[0] == ref) p]) > 0;
function part_of(ref) = [for (p = pcb_parts) if (p[0] == ref) p][0];
function cy(ref) = part_of(ref)[4];            // Courtyard [x0,y0,x1,y1]
function ctr(ref) = [(cy(ref)[0] + cy(ref)[2]) / 2, (cy(ref)[1] + cy(ref)[3]) / 2];

echo(str("Gehaeuse aussen: ", outer_w, " x ", outer_h, " x ", z_top, " mm"));
echo(str("Schraube: M3 x ", ceil(z_pcb_bot - head_h + pcb_t + 4), " .. ", floor(z_pcb_bot - head_h + pcb_t + insert_l + 1), " mm (empfohlen M3x10)"));

// ---------------------------------------------------------------- 2D-Helfer
module board2d(d = 0)
  offset(r = pcb_r + d) offset(delta = -pcb_r) square([pcb_w, pcb_h]);

module rrect2d(sz, r) {   // zentriertes Rechteck mit Eckradius r
  rr = max(min(r, sz[0] / 2 - eps, sz[1] / 2 - eps), 0);
  if (rr > 0) offset(r = rr) square([sz[0] - 2 * rr, sz[1] - 2 * rr], center = true);
  else square(sz, center = true);
}

module rect2d(b, m = 0) translate([b[0] - m, b[1] - m]) square([b[2] - b[0] + 2 * m, b[3] - b[1] + 2 * m]);

module zslab(z0, z1) translate([0, 0, z0]) linear_extrude(z1 - z0) children();

// ---------------------------------------------------------------- Unterschale
module base() {
  difference() {
    union() {
      difference() {
        zslab(0, z_split) board2d(gap + wall);
        zslab(floor_t, z_split + 1) board2d(gap);
      }
      for (h = pcb_holes) translate([h[1], h[2], 0]) cylinder(d = boss_d, h = z_pcb_bot);
    }
    for (h = pcb_holes) translate([h[1], h[2], 0]) {
      translate([0, 0, -1]) cylinder(d = screw_d, h = z_pcb_bot + 2);
      translate([0, 0, -1]) cylinder(d = head_d, h = head_h + 1);
    }
    // Kerben fuer seitliche Stecker (z. B. USB-C-Umspritzung)
    for (o = side_openings) if (o[5] && has(o[0])) side_cut(o, z_pcb_top + o[3], z_split + 1);
    if (feet) for (f = feet_pos) translate([f[0], f[1], -1]) cylinder(d = feet_d, h = feet_depth + 1);
  }
}

// ---------------------------------------------------------------- Deckel
module side_cut(o, z0, z1) {   // nur durch die Wand, nicht ins Innere (Dome bleiben heil)
  c = ctr(o[0]);
  if (o[1] == "W") translate([-BIG, c[1] - o[2] / 2, z0]) cube([BIG + 0.5, o[2], z1 - z0]);
  if (o[1] == "E") translate([pcb_w - 0.5, c[1] - o[2] / 2, z0]) cube([BIG, o[2], z1 - z0]);
  if (o[1] == "S") translate([c[0] - o[2] / 2, -BIG, z0]) cube([o[2], BIG + 0.5, z1 - z0]);
  if (o[1] == "N") translate([c[0] - o[2] / 2, pcb_h - 0.5, z0]) cube([o[2], BIG, z1 - z0]);
}

module pocket2d(p) {
  b = cy(p[0]);
  m = pocket_margin;
  e = [b[0] - m - (p[1] == "W" ? BIG : 0), b[1] - m - (p[1] == "S" ? BIG : 0),
       b[2] + m + (p[1] == "E" ? BIG : 0), b[3] + m + (p[1] == "N" ? BIG : 0)];
  rect2d(e);
}

// Alle Aussparungen einer Kante werden zu einer zusammengefasst (keine duennen Stege)
module edge_group2d(side) {
  g = [for (p = pockets) if (p[1] == side && has(p[0])) cy(p[0])];
  if (len(g) > 0) {
    m = pocket_margin;
    x0 = min([for (b = g) b[0]]) - m; x1 = max([for (b = g) b[2]]) + m;
    y0 = min([for (b = g) b[1]]) - m; y1 = max([for (b = g) b[3]]) + m;
    if (side == "S") rect2d([x0, -BIG, x1, y1]);
    if (side == "N") rect2d([x0, y0, x1, pcb_h + BIG]);
    if (side == "W") rect2d([-BIG, y0, x1, y1]);
    if (side == "E") rect2d([x0, y0, pcb_w + BIG, y1]);
  }
}

module pockets2d() {
  for (p = pockets) if (p[1] == "" && has(p[0])) pocket2d(p);
  for (sd = ["S", "N", "W", "E"]) edge_group2d(sd);
}

function disp_center() = has_mod ? [disp_visible[0] + disp_window_offset[0], disp_visible[1] + disp_window_offset[1]]
                        : [(display_outline[0] + display_outline[2]) / 2 + disp_window_offset[0],
                           (display_outline[1] + display_outline[3]) / 2 + disp_window_offset[1]];

module lid() {
  difference() {
    union() {
      difference() {
        zslab(z_split, z_top) board2d(gap + wall);
        zslab(z_split - 1, z_inner) board2d(gap);
        zslab(z_split - 1, z_top + 1) pockets2d();
      }
      // Dome fuer die Schrauben
      for (h = pcb_holes) translate([h[1], h[2], z_pcb_top]) cylinder(d = boss_d, h = z_inner - z_pcb_top + eps);
      // Lichtschaechte
      if (led_tubes) for (l = leds) if (has(l)) translate([ctr(l)[0], ctr(l)[1], z_pcb_top + led_tube_air])
        cylinder(d = led_tube_od, h = z_inner - z_pcb_top - led_tube_air + eps);
    }
    // Displayfenster mit Fase aussen
    dc = disp_center();
    translate([dc[0], dc[1], 0]) {
      translate([0, 0, z_inner - 1]) linear_extrude(top_t + 2) rrect2d(W_size, W_r);
      hull() {
        translate([0, 0, z_top - disp_window_chamfer]) linear_extrude(eps) rrect2d(W_size, W_r);
        translate([0, 0, z_top + 1]) linear_extrude(eps)
          rrect2d([W_size[0] + 2 * disp_window_chamfer + 2, W_size[1] + 2 * disp_window_chamfer + 2], W_r + disp_window_chamfer + 1);
      }
    }
    // Schraubloecher / Einsaetze
    for (h = pcb_holes) translate([h[1], h[2], z_pcb_top - 1]) {
      if (fastening == "insert") {
        cylinder(d = insert_d, h = insert_l + 1);
        cylinder(d = tap_d, h = insert_l + 3);
      } else cylinder(d = tap_d, h = insert_l + 3);
    }
    // seitliche Stecker
    for (o = side_openings) if (has(o[0])) side_cut(o, z_split - 1, z_pcb_top + o[4]);
    // Taster
    for (b = buttons) if (has(b[0])) translate([ctr(b[0])[0], ctr(b[0])[1], z_inner - 1])
      cylinder(d = b[1] == "direct" ? btn_direct_hole_d : btn_hole_d, h = top_t + 2);
    // LEDs
    for (l = leds) if (has(l)) translate([ctr(l)[0], ctr(l)[1], z_pcb_top]) cylinder(d = led_hole_d, h = z_top);
    // Beschriftung
    for (t = labels) if (t[1] == "" || has(t[1]))
      translate([(t[1] == "" ? 0 : ctr(t[1])[0]) + t[2], (t[1] == "" ? 0 : ctr(t[1])[1]) + t[3], z_top - engrave])
      rotate(t[5]) linear_extrude(engrave + 1)
      text(t[0], size = t[4], font = "DejaVu Sans:style=Bold", halign = "center", valign = "center");
  }
}

// ---------------------------------------------------------------- Tasterkappen
cone_h = (btn_flange_d - btn_stem_d) / 2;          // 45-Grad-Uebergang, druckbar ohne Stuetzen
flange_t = 1.0;
btn_rest_gap = 0.4;                                // Luft Kappe -> Deckel im Ruhezustand
module button_cap() {
  // lokale z: 0 = Unterkante (liegt auf dem Taster)
  z_sw = z_pcb_top + sw_h;
  cone_top = z_inner - btn_rest_gap;
  L = z_top + btn_proud - z_sw;
  stem0 = cone_top - z_sw;
  cylinder(d = 3.0, h = stem0 - cone_h - flange_t + eps);
  translate([0, 0, stem0 - cone_h - flange_t]) cylinder(d = btn_flange_d, h = flange_t + eps);
  translate([0, 0, stem0 - cone_h]) cylinder(d1 = btn_flange_d, d2 = btn_stem_d, h = cone_h + eps);
  translate([0, 0, stem0]) cylinder(d = btn_stem_d, h = L - stem0);
}

caps = [for (b = buttons) if (b[1] == "cap" && has(b[0])) b[0]];
module buttons_placed() for (b = caps) translate([ctr(b)[0], ctr(b)[1], z_pcb_top + sw_h]) button_cap();

// ---------------------------------------------------------------- Platinen-Dummy
part_h = [["J1",3.3],["J2",5.0],["J3",9.1],["J4",5.0],["J5",5.0],["J6",9.1],["J7",5.0],["J8",3.0],["J9",3.0],
          ["J10",8.5],["J11",8.5],["J12",3.0],["J13",disp_socket_h],["J14",8.5],["SW1",sw_h],["SW2",sw_h],["SW3",sw_h],
          ["D1",0.8],["D2",0.8],["JP1",0.1],["U1",3.2]];
function ph(ref) = [for (p = part_h) if (p[0] == ref) p[1]][0];

ce = part == "collide" ? 0.05 : 0;   // Beruehrflaechen nicht als Kollision zaehlen
module pcb_dummy() {
  color("darkgreen") difference() {
    zslab(z_pcb_bot + ce, z_pcb_top - ce) board2d(0);
    for (h = pcb_holes) translate([h[1], h[2], 0]) cylinder(d = h[3], h = 50);
  }
  for (p = pcb_parts) if (ph(p[0]) != undef) {
    b = p[0] == "U1" ? [1, 34.5, 19, 60] : (p[0] == "J1" ? [-0.75, 16.5, 6.6, 25.5] : (p[0] == "J12" ? [0.0, 8.0, 4.3, 14.8] : p[4]));
    color(p[0][0] == "J" ? "dimgray" : "silver") zslab(z_pcb_top + ce, z_pcb_top + ph(p[0])) rect2d(b, p[0] == "U1" || p[0] == "J1" || p[0] == "J12" ? 0 : -0.5);
  }
  // Displaymodul
  zd = z_pcb_top + D_z;
  mo = has_mod ? [disp_module[0] - disp_module[2] / 2, disp_module[1] - disp_module[3] / 2,
                  disp_module[0] + disp_module[2] / 2, disp_module[1] + disp_module[3] / 2] : display_outline;
  color("royalblue") zslab(zd, zd + D_pcb) rect2d(mo);
  color("black") translate([disp_center()[0] - W_size[0] / 2 - 0.7, disp_center()[1] - W_size[1] / 2 - 0.7, zd + D_pcb])
    cube([W_size[0] + 1.4, W_size[1] + 1.4, D_lcd]);
}

// ---------------------------------------------------------------- Ausgabe
if (part == "base") base();
if (part == "lid") {
  if (print_orient) translate([0, 0, z_top]) mirror([0, 0, 1]) lid(); else lid();
}
if (part == "buttons") {
  if (print_orient) {
    if (len(caps) > 0) for (i = [0 : len(caps) - 1]) translate([i * 10, 0, z_top + btn_proud - z_pcb_top - sw_h]) mirror([0, 0, 1]) button_cap();
  } else buttons_placed();
}
if (part == "assembly") {
  color("lightgray") base();
  pcb_dummy();
  color("orange", 0.55) lid();
  color("white") buttons_placed();
}
if (part == "exploded") {
  color("lightgray") base();
  translate([0, 0, 12]) pcb_dummy();
  translate([0, 0, 40]) { color("orange") lid(); color("white") buttons_placed(); }
}
if (part == "collide") {
  intersection() { union() { base(); lid(); } pcb_dummy(); }
}
