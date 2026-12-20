"""Stueckliste fuer JLCPCB aus model.py: docs/stueckliste.csv (Upload-Format) und docs/stueckliste.md (mit Teileklasse)."""
import collections
import csv
import os

import model

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
# LCSC: (Hersteller, Typ, JLCPCB-Klasse, Bestand bei JLCPCB), abgefragt am 20.12.2026
INFO = {
    "C21189": ("UNI-ROYAL", "0603WAF0000T5E", "Basic", 19842975), "C22775": ("UNI-ROYAL", "0603WAF1000T5E", "Basic", 12654675),
    "C21190": ("UNI-ROYAL", "0603WAF1001T5E", "Basic", 33570488), "C23162": ("UNI-ROYAL", "0603WAF4701T5E", "Basic", 23825296),
    "C23186": ("UNI-ROYAL", "0603WAF5101T5E", "Basic", 13013653), "C25804": ("UNI-ROYAL", "0603WAF1002T5E", "Basic", 47586602),
    "C22809": ("UNI-ROYAL", "0603WAF1502T5E", "Basic", 3041071), "C1653": ("Samsung", "CL10C220JB8NNNC", "Basic", 3120551),
    "C14663": ("YAGEO", "CC0603KRX7R9BB104", "Basic", 29182586), "C15849": ("Samsung", "CL10A105KB8NNNC", "Basic", 12819800),
    "C15850": ("Samsung", "CL21A106KAYNNNE", "Basic", 8768399), "C45783": ("Samsung", "CL21A226MAQNNNE", "Basic", 4309269),
    "C2286": ("KENTO", "KT-0603R", "Basic", 9495934), "C2289": ("KENTO", "KT-0603YG", "Extended", 55134),
    "C2288": ("KENTO", "KT-0603B", "Extended", 282261), "C318884": ("XKB", "TS-1187A-B-A-B", "Basic", 675382),
    "C429961": ("JILN", "321020SG0ABK00A01", "Extended", 9816), "C601936": ("JILN", "321006SG0ABK00A01", "Extended", 3725),
    "C126816": ("Littelfuse", "0805L020YR", "Extended", 3359), "C160404": ("JST", "SM04B-SRSS-TB(LF)(SN)", "Extended", 64879),
    "C165948": ("Korean Hroparts", "TYPE-C-31-M-12", "Extended", 235964), "C18221627": ("WCH", "CH347F", "Extended", 7796),
    "C20526": ("Changjing", "MMBT3904", "Basic", 3356073), "C207620": ("Silergy", "SY6280AAAC", "Extended", 56845),
    "C2682774": ("YXC", "X32258MSB4SI", "Extended", 176763), "C558418": ("TECH PUBLIC", "SRV05-4", "Extended", 522363),
    "C42372553": ("hanxia", "HX JN1.27-2x3 TP H4.9", "Extended", 7575), "C42372555": ("hanxia", "HX JN1.27-2x5 TP H4.9", "Extended", 2063),
    "C42455944": ("hanxia", "HX JN1.27-2x7 TP H4.9", "Extended", 13433), "C6186": ("AMS", "AMS1117-3.3", "Basic", 702921),
    "C7430445": ("Megastar", "ZX-SH1.0-3PWT", "Extended", 140489), "C7519": ("ST", "USBLC6-2SC6", "Extended", 41677),
    "C8598": ("Changjing", "B5819W SL", "Basic", 1513874),
}
rows = collections.OrderedDict()
for p in model.PARTS:
    if p["group"] == "mech" or p.get("dnp"):
        continue
    c = p.get("lcsc")
    if c not in INFO:
        raise SystemExit("%s: keine gepruefte LCSC-Nummer (%s)" % (p["ref"], c))
    rows.setdefault((c, p["fp"].split(":")[1]), []).append(p)
key = lambda kv: (INFO[kv[0][0]][2] != "Basic", kv[1][0]["ref"])
with open(os.path.join(DOCS, "stueckliste.csv"), "w", encoding="utf8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (c, fp), ps in sorted(rows.items(), key=key):
        w.writerow([INFO[c][1], ",".join(p["ref"] for p in ps), fp, c])
ext = sum(1 for (c, _) in rows if INFO[c][2] == "Extended")
with open(os.path.join(DOCS, "stueckliste.md"), "w", encoding="utf8", newline="\n") as f:
    f.write("# St\u00fcckliste CH347F-Variante\n\nErzeugt von `../tools/gen_bom.py`. Klasse und Bestand bei JLCPCB vom 20.12.2026. "
            "Nicht best\u00fcckt: C14, C15 (1u, C15849).\n\n%d Positionen, davon %d Basic und %d Extended.\n\n" % (len(rows), len(rows) - ext, ext))
    f.write("| Bauteile | Anzahl | Wert | Typ | LCSC | Klasse | Bestand |\n|---|---|---|---|---|---|---|\n")
    for (c, fp), ps in sorted(rows.items(), key=key):
        i = INFO[c]
        f.write("| %s | %d | %s | %s %s | %s | %s | %d |\n" % (", ".join(p["ref"] for p in ps), len(ps), " / ".join(dict.fromkeys(p["value"] for p in ps)), i[0], i[1], c, i[2], i[3]))
print("%d Positionen, %d Basic, %d Extended" % (len(rows), len(rows) - ext, ext))
