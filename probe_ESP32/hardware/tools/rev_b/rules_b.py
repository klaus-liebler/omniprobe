"""Write JLCPCB 4-layer rules + net classes into omniprobe.kicad_pro and omniprobe.kicad_dru (Rev B)."""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
pro = os.path.join(ROOT, "kicad", "omniprobe.kicad_pro")
d = json.load(open(pro, encoding="utf-8"))

r = d["board"]["design_settings"]["rules"]
r.update({
    "min_track_width": 0.127, "min_clearance": 0.127,
    "min_via_diameter": 0.45, "min_via_annular_width": 0.13, "min_through_hole_diameter": 0.3,
    "min_hole_to_hole": 0.5, "min_hole_clearance": 0.254, "min_copper_edge_clearance": 0.3,
    "min_text_height": 1.0, "min_text_thickness": 0.153, "min_resolved_spokes": 1,
})
dset = d["board"]["design_settings"]
dset.setdefault("defaults", {})
dset["defaults"]["solder_mask_min_width"] = 0.1
dset["defaults"]["pads"] = dset["defaults"].get("pads", {})
dset["defaults"]["solder_mask_clearance"] = 0.0 if "solder_mask_clearance" in dset["defaults"] else 0.0

base = dict(d["net_settings"]["classes"][0])


def cls(name, tw, cl, vd, vdr, prio, **kw):
    c = dict(base)
    c.update(name=name, track_width=tw, clearance=cl, via_diameter=vd, via_drill=vdr, priority=prio)
    c.update(kw)
    return c


d["net_settings"]["classes"] = [
    cls("Default", 0.2, 0.15, 0.6, 0.3, 2147483647),
    cls("Power", 0.5, 0.2, 0.6, 0.3, 0),
    cls("USB", 0.2, 0.15, 0.6, 0.3, 1, diff_pair_width=0.2, diff_pair_gap=0.2),
]
pats = ["VBUS", "VSYS", "+3V3", "VOUT", "VOUT_SW", "LA_5V", "LA_3V3", "BB_L1", "BB_L2"]
d["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": p} for p in pats] + \
    [{"netclass": "USB", "pattern": "USB_D*"}]
json.dump(d, open(pro, "w", encoding="utf-8"), indent=2)

open(os.path.join(ROOT, "kicad", "omniprobe.kicad_dru"), "w").write("""(version 1)
# JLCPCB 4-layer standard capabilities (OmniProbe Rev B)
(rule "JLC track width" (constraint track_width (min 0.127mm)))
(rule "JLC copper clearance" (constraint clearance (min 0.127mm)))
(rule "JLC via" (condition "A.Type == 'Via'")
  (constraint hole_size (min 0.3mm)) (constraint via_diameter (min 0.45mm)) (constraint annular_width (min 0.13mm)))
(rule "JLC PTH hole" (condition "A.isPlated()") (constraint hole_size (min 0.3mm)))
(rule "JLC hole to hole" (constraint hole_to_hole (min 0.5mm)))
(rule "JLC hole to copper" (constraint hole_clearance (min 0.254mm)))
(rule "JLC copper to edge" (constraint edge_clearance (min 0.3mm)))
(rule "JLC silk" (layer "?.Silkscreen") (constraint text_height (min 1.0mm)) (constraint text_thickness (min 0.153mm)))
(rule "JLC solder mask web" (constraint solder_mask_expansion (min 0mm)))
""")
print("rules written")
