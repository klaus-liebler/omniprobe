"""Load KiCad library symbols, flatten 'extends', report pins."""
import copy
import math
import os
from sexpr import parse, find, findall, Sym

SYMDIR = "C:/Program Files/KiCad/10.0/share/kicad/symbols"
_cache = {}


def _lib(libname):
    if libname not in _cache:
        path = libname if os.path.isabs(libname) else os.path.join(SYMDIR, libname + ".kicad_sym")
        tree = parse(open(path, encoding="utf8").read())[0]
        _cache[libname] = {s[1]: s for s in findall(tree, "symbol")}
    return _cache[libname]


def load(lib_id, libpath=None, pin_type_override=None):
    """Return (embedded_symbol_sexpr, pins). lib_id='Lib:Name'."""
    libname, name = lib_id.split(":", 1)
    lib = _lib(libpath or libname)
    sym = copy.deepcopy(lib[name])
    ext = find(sym, "extends")
    if ext:
        parent = copy.deepcopy(lib[ext[1]])
        pname = parent[1]
        child_props = {p[1]: p for p in findall(sym, "property")}
        new = [Sym("symbol"), lib_id]
        for item in parent[2:]:
            if isinstance(item, list) and item and item[0] == "property" and item[1] in child_props:
                new.append(child_props.pop(item[1]))
            elif isinstance(item, list) and item and item[0] == "symbol":
                item[1] = item[1].replace(pname, name, 1)
                new.append(item)
            else:
                new.append(item)
        # remaining child-only properties go before sub-symbols
        idx = next(i for i, x in enumerate(new) if isinstance(x, list) and x and x[0] == "symbol")
        for p in child_props.values():
            new.insert(idx, p)
        sym = new
    else:
        sym[1] = lib_id
    pins = []
    for sub in findall(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        unit = int(parts[1])
        for p in findall(sub, "pin"):
            at = find(p, "at")
            num = find(p, "number")[1]
            nm = find(p, "name")[1]
            if pin_type_override and num in pin_type_override:
                p[1] = Sym(pin_type_override[num])
            pins.append(dict(num=num, name=nm, type=str(p[1]), x=float(at[1]), y=float(at[2]),
                             ang=float(at[3]) if len(at) > 3 else 0.0, unit=unit,
                             length=float(find(p, "length")[1]) if find(p, "length") else 2.54))
    return sym, pins


def bbox(sym):
    """Approximate body bbox (symbol coords) from rectangles/polylines/pins."""
    xs, ys = [], []

    def walk(e):
        if isinstance(e, list) and e:
            if e[0] in ("start", "end", "xy", "center") and len(e) >= 3:
                try:
                    xs.append(float(e[1])); ys.append(float(e[2]))
                except ValueError:
                    pass
            if e[0] == "pin":
                at = find(e, "at")
                xs.append(float(at[1])); ys.append(float(at[2]))
            if e[0] == "property":
                return
            for x in e:
                walk(x)
    walk(sym)
    if not xs:
        return (-2.54, -2.54, 2.54, 2.54)
    return (min(xs), min(ys), max(xs), max(ys))
