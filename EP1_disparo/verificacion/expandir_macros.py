# Copia de un Gerber de KiCad con las macros parametricas (RoundRect, RotRect) expandidas
# a una macro numerica por apertura: sin variables, sin aritmetica y sin comentarios.
# La geometria es la misma; solo cambia la forma de escribirla (para CAMtastic).
# Uso: python expandir_macros.py <entrada.gbr> <salida.gbr>
import re
import sys

src = open(sys.argv[1], encoding="ascii").read().split("\n")


def f(v):
    return ("%.6f" % v).rstrip("0").rstrip(".") if "." in ("%.6f" % v) else "%.6f" % v


def roundrect(p):
    r, xy = p[0], p[1:9]
    d = f(2 * r)
    pts = ",".join(f(v) for v in xy + xy[:2])
    lin = ["4,1,4," + pts + ",0"]
    for i in range(4):
        lin.append("1,1,%s,%s,%s" % (d, f(xy[2 * i]), f(xy[2 * i + 1])))
    for i in range(4):
        a = xy[2 * i:2 * i + 2]
        b = xy[(2 * i + 2) % 8:(2 * i + 2) % 8 + 2]
        lin.append("20,1,%s,%s,%s,%s,%s,0" % (d, f(a[0]), f(a[1]), f(b[0]), f(b[1])))
    return lin


def rotrect(p):
    return ["21,1,%s,%s,0,0,%s" % (f(p[0]), f(p[1]), f(p[2]))]


out, en_macro, n = [], False, 0
for lin in src:
    s = lin.strip()
    if s.startswith("%AMRoundRect") or s.startswith("%AMRotRect"):
        en_macro = not s.endswith("%")
        continue
    if en_macro:
        if s.endswith("%"):
            en_macro = False
        continue
    m = re.match(r"^%ADD(\d+)(RoundRect|RotRect),([^*]*)\*%$", s)
    if m:
        num, tipo = m.group(1), m.group(2)
        p = [float(v) for v in m.group(3).split("X")]
        cuerpo = roundrect(p) if tipo == "RoundRect" else rotrect(p)
        nombre = "EXP%s" % num
        out.append("%AM" + nombre + "*")
        for c in cuerpo[:-1]:
            out.append(c + "*")
        out.append(cuerpo[-1] + "*%")
        out.append("%ADD" + num + nombre + "*%")
        n += 1
        continue
    out.append(lin)

open(sys.argv[2], "w", encoding="ascii", newline="\n").write("\n".join(out))
print(sys.argv[1], "->", n, "aperturas expandidas")
