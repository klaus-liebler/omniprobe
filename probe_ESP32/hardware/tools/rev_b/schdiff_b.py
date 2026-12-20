"""Semantic diff of two KiCad schematics (symbols, values, positions, wires, labels, texts, junctions, no-connects).

usage: python schdiff_b.py a.kicad_sch b.kicad_sch
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, find, findall


def r(v):
    return round(float(v), 2)


def load(path):
    t = parse(open(path, encoding="utf-8").read())[0]
    syms, pwr = {}, set()
    for s in findall(t, "symbol"):
        lib = find(s, "lib_id")[1]
        at = find(s, "at")
        props = {p[1]: p[2] for p in findall(s, "property")}
        mir = find(s, "mirror")
        dnp = find(s, "dnp")
        key = props.get("Reference", "?")
        rec = dict(lib=lib, value=props.get("Value"), fp=props.get("Footprint"), at=(r(at[1]), r(at[2]), r(at[3]) if len(at) > 3 else 0),
                   mirror=str(mir[1]) if mir else "", dnp=str(dnp[1]) if dnp else "no",
                   extra=sorted(k for k in props if k not in ("Reference", "Value", "Footprint", "Datasheet", "Description", "ki_keywords", "ki_fp_filters")))
        if key.startswith("#"):
            pwr.add((lib, props.get("Value"), rec["at"][:2]))
        else:
            syms[key] = rec
    wires = set()
    for w in findall(t, "wire"):
        pts = find(w, "pts")
        xy = [(r(p[1]), r(p[2])) for p in findall(pts, "xy")]
        wires.add(tuple(sorted(xy)))
    labels = set()
    for kind in ("label", "global_label", "hierarchical_label"):
        for l in findall(t, kind):
            at = find(l, "at")
            labels.add((kind, l[1], r(at[1]), r(at[2])))
    texts = set()
    for x in findall(t, "text"):
        texts.add(x[1])
    junc = {(r(find(j, "at")[1]), r(find(j, "at")[2])) for j in findall(t, "junction")}
    nc = {(r(find(j, "at")[1]), r(find(j, "at")[2])) for j in findall(t, "no_connect")}
    return dict(syms=syms, pwr=pwr, wires=wires, labels=labels, texts=texts, junc=junc, nc=nc)


def merge_wires(ws):
    """normalise: split into unit segments is too costly; compare as point coverage on the grid"""
    cov = set()
    for (a, b) in ws:
        (x0, y0), (x1, y1) = a, b
        n = int(round(max(abs(x1 - x0), abs(y1 - y0)) / 1.27)) or 1
        for i in range(n):
            p = (round(x0 + (x1 - x0) * i / n, 2), round(y0 + (y1 - y0) * i / n, 2))
            q = (round(x0 + (x1 - x0) * (i + 1) / n, 2), round(y0 + (y1 - y0) * (i + 1) / n, 2))
            cov.add(tuple(sorted((p, q))))
    return cov


def diff(a, b):
    A, B = load(a), load(b)
    out = []
    sa, sb = A["syms"], B["syms"]
    for k in sorted(set(sa) - set(sb)):
        out.append("symbol removed: %s (%s %s)" % (k, sa[k]["lib"], sa[k]["value"]))
    for k in sorted(set(sb) - set(sa)):
        out.append("symbol added: %s (%s %s) at %s" % (k, sb[k]["lib"], sb[k]["value"], sb[k]["at"]))
    for k in sorted(set(sa) & set(sb)):
        for f in ("lib", "value", "fp", "at", "mirror", "dnp", "extra"):
            if sa[k][f] != sb[k][f]:
                out.append("%s %s: %s -> %s" % (k, f, sa[k][f], sb[k][f]))
    pa, pb = A["pwr"], B["pwr"]
    out += ["power symbol removed: %s" % (x,) for x in sorted(pa - pb)]
    out += ["power symbol added: %s" % (x,) for x in sorted(pb - pa)]
    wa, wb = merge_wires(A["wires"]), merge_wires(B["wires"])
    if wa != wb:
        out.append("wires: %d grid segments removed, %d added" % (len(wa - wb), len(wb - wa)))
        out += ["  wire removed near %s" % (x[0],) for x in sorted(wa - wb)[:8]]
        out += ["  wire added near %s" % (x[0],) for x in sorted(wb - wa)[:8]]
    out += ["label removed: %s" % (x,) for x in sorted(A["labels"] - B["labels"])]
    out += ["label added: %s" % (x,) for x in sorted(B["labels"] - A["labels"])]
    out += ["text removed: %r" % x for x in sorted(A["texts"] - B["texts"])]
    out += ["text added: %r" % x for x in sorted(B["texts"] - A["texts"])]
    for k in ("junc", "nc"):
        if A[k] != B[k]:
            out.append("%s: %d removed, %d added" % (k, len(A[k] - B[k]), len(B[k] - A[k])))
    return out


if __name__ == "__main__":
    d = diff(sys.argv[1], sys.argv[2])
    print("\n".join(d) if d else "identisch")
    print("-- %d Unterschiede" % len(d))
