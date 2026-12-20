"""Vergleicht die aus KiCad exportierte Netzliste mit model.py (jedes Bauteil, jeder Pin) und prueft Footprint-Pads.

usage: python check_sch.py <netlist.xml>
"""
import os, re, sys
import xml.etree.ElementTree as E
import model

HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
root = E.parse(sys.argv[1]).getroot()
got = {}
for n in root.iter("net"):
    for x in n:
        got[(x.get("ref"), x.get("pin"))] = n.get("name").lstrip("/")
pins = {}
for c in root.iter("comp"):
    ls = c.find("libsource")
    pins[c.get("ref")] = (ls.get("lib"), ls.get("part"), c.findtext("footprint"))
libpins = {}
for l in root.iter("libpart"):
    libpins[(l.get("lib"), l.get("part"))] = [(p.get("num"), p.get("name")) for p in l.iter("pin")]
errs, n = [], 0
w2h, h2w = {}, {}   # unbenannte lokale Netze heissen in KiCad Net-(...): eindeutige Zuordnung pruefen
for p in model.PARTS:
    ref = p["ref"]
    if ref not in pins:
        if not ref.startswith("H"):
            errs.append("fehlt: " + ref)
        continue
    lib, name, fp = pins[ref]
    lp = libpins.get((lib, name), [])
    for num, nm in lp:
        want = p["pins"][num] if num in p["pins"] else p["pins"].get(nm)
        have = got.get((ref, num), "")
        n += 1
        if want is None:
            if have and not have.startswith("unconnected-"):
                errs.append("%s.%s soll frei sein: %s" % (ref, num, have))
        elif not have or (want != have and not have.startswith("Net-(")) or w2h.setdefault(want, have) != have or h2w.setdefault(have, want) != want:
            errs.append("%s.%s soll %s, ist %s" % (ref, num, want, have))
    if fp != p["fp"]:
        errs.append("%s Footprint %s" % (ref, fp))
    ln, fn = p["fp"].split(":")
    path = os.path.join(HERE, "..", "kicad", "lib", ln + ".pretty", fn + ".kicad_mod") if ln == "omniprobe_lcsc" else \
        "%s/%s.pretty/%s.kicad_mod" % (FPDIR, ln, fn)
    if not os.path.exists(path):
        errs.append("%s Footprint fehlt: %s" % (ref, p["fp"])); continue
    pads = {a or b for a, b in re.findall(r'\(pad (?:"([^"]*)"|(\S+))', open(path, encoding="utf8").read())} - {""}
    miss = {a for a, _ in lp} - pads
    extra = pads - {a for a, _ in lp}
    if miss or extra:
        errs.append("%s Pads/Pins: ohne Pad %s, ohne Pin %s" % (ref, sorted(miss), sorted(extra)))
print("%d Pins verglichen" % n)
print("\n".join(errs) if errs else "Netzliste und Footprint-Pads stimmen mit dem Modell ueberein")
sys.exit(bool(errs))
