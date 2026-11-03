# Compara dos archivos Excellon (decimal vs entero 3.3 mm) agujero por agujero.
# Uso: python comparar_taladros.py <decimal.drl> <entero.drl>
import re
import sys


def leer(ruta, entero):
    herr, actual, hits = {}, None, []
    for lin in open(ruta, encoding="ascii"):
        lin = lin.strip()
        m = re.match(r"^T(\d+)C([\d.]+)$", lin)
        if m:
            herr[m.group(1)] = float(m.group(2))
            continue
        m = re.match(r"^T(\d+)$", lin)
        if m:
            actual = herr[m.group(1)]
            continue
        if lin.startswith("X") or lin.startswith("G85") or "G85" in lin:
            coords = re.findall(r"([XY])(-?[\d.]+)", lin)
            vals = []
            for _, v in coords:
                vals.append(int(v) / 1000.0 if entero else float(v))
            hits.append((actual, tuple(round(x, 3) for x in vals), "G85" in lin))
    return sorted(hits)


a = leer(sys.argv[1], False)
b = leer(sys.argv[2], True)
print("decimal:", len(a), "agujeros; entero:", len(b), "agujeros")
print("ranuras G85:", sum(1 for h in a if h[2]))
print("IDENTICOS" if a == b else "DIFERENTES")
if a != b:
    sa, sb = set(a), set(b)
    print("solo decimal:", sorted(sa - sb)[:10])
    print("solo entero:", sorted(sb - sa)[:10])
    sys.exit(1)
