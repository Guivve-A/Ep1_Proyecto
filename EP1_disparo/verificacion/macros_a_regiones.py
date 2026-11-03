# Copia de un Gerber de KiCad donde cada flash (D03) de una apertura macro RoundRect o
# RotRect se reemplaza por una region G36/G37 con el mismo contorno exacto:
#   RoundRect = rectangulo (semiejes a, b) dilatado por un disco de radio r,
#               esquinas como poligono inscrito de 32 lados por cuarto (0,3 um).
#   RotRect   = rectangulo L x W (solo rotacion 0, se verifica).
# Solo para que CAMtastic conecte esos pads; no es el archivo de fabricacion.
# Uso: python macros_a_regiones.py <entrada.gbr> <salida.gbr> [--flash]
import math
import re
import sys

SEG = 32  # r = 0,25 mm -> error de cuerda 0,3 um

lineas = open(sys.argv[1], encoding="ascii").read().split("\n")
ESC = 1e6  # formato 4.6 en mm

geom = {}  # Dnn -> ("rr", a, b, r) o ("rect", a, b)
for s in lineas:
    m = re.match(r"^%ADD(\d+)RoundRect,([^*]*)\*%$", s.strip())
    if m:
        p = [float(v) for v in m.group(2).split("X")]
        r, xs, ys = p[0], p[1:9:2], p[2:9:2]
        a, b = max(abs(v) for v in xs), max(abs(v) for v in ys)
        # esquinas alineadas a los ejes y centradas
        assert sorted(round(abs(v), 6) for v in xs) == [round(a, 6)] * 4, s
        assert sorted(round(abs(v), 6) for v in ys) == [round(b, 6)] * 4, s
        geom["D" + m.group(1)] = ("rr", a, b, r)
    m = re.match(r"^%ADD(\d+)RotRect,([^*]*)\*%$", s.strip())
    if m:
        L, W, rot = [float(v) for v in m.group(2).split("X")]
        assert rot == 0.0, s
        geom["D" + m.group(1)] = ("rect", L / 2, W / 2)


circ = next("D" + m.group(1) for m in (re.match(r"^%ADD(\d+)C,", s.strip()) for s in lineas) if m)
# --flash: agrega en el centro de cada pad convertido un flash con la apertura circular
# mas chica del archivo (solo para cobre).
CON_FLASH = "--flash" in sys.argv
circulos = sorted((float(m.group(2)), "D" + m.group(1)) for m in
                  (re.match(r"^%ADD(\d+)C,([\d.]+)\*%", s.strip()) for s in lineas) if m)
dmin, cmin = circulos[0]


def n(v):
    return str(int(round(v * ESC)))


def region(cx, cy, g):
    o = ["G36*"]
    if g[0] == "rect":
        _, a, b = g
        pts = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b), (cx - a, cy - b)]
        o.append("G01*")
        o.append("X%sY%sD02*" % (n(pts[0][0]), n(pts[0][1])))
        for x, y in pts[1:]:
            o.append("X%sY%sD01*" % (n(x), n(y)))
    else:
        # Esquinas como poligono inscrito de SEG lados por cuarto de circulo (sin arcos:
        # pygerber pinta mal los arcos dentro de regiones). Error de cuerda r(1-cos(pi/4/SEG)).
        _, a, b, r = g
        pts = []
        for (ccx, ccy, a0) in ((cx + a, cy - b, -90), (cx + a, cy + b, 0),
                               (cx - a, cy + b, 90), (cx - a, cy - b, 180)):
            for k in range(SEG + 1):
                t = math.radians(a0 + 90.0 * k / SEG)
                pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
        pts.append(pts[0])
        o.append("G01*")
        o.append("X%sY%sD02*" % (n(pts[0][0]), n(pts[0][1])))
        for px, py in pts[1:]:
            o.append("X%sY%sD01*" % (n(px), n(py)))
    o.append("G37*")
    o.append("G01*")
    return o


out, ap, x, y, cambiados = [], None, 0, 0, 0
for lin in lineas:
    s = lin.strip()
    m = re.match(r"^(D\d+)\*$", s)
    if m and int(m.group(1)[1:]) >= 10:
        ap = m.group(1)
    m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?D03\*$", s)
    if m and ap in geom:
        if m.group(1):
            x = int(m.group(1))
        if m.group(2):
            y = int(m.group(2))
        # La apertura activa no afecta a una region; se cambia a una circular durante la
        # region porque pygerber no sabe medir arcos con una macro activa.
        out.append(circ + "*")
        out += region(x / ESC, y / ESC, geom[ap])
        if CON_FLASH:
            # Flash circular chico en el centro, contenido en el pad (el cobre no cambia):
            # CAMtastic solo une capas por un taladro que cae sobre un flash.
            g = geom[ap]
            assert dmin <= 2 * min(g[1], g[2]), (ap, g)
            out.append(cmin + "*")
            out.append("X%dY%dD03*" % (x, y))
        out.append(ap + "*")
        out.append("X%dY%dD02*" % (x, y))  # deja el punto actual donde estaba el flash
        cambiados += 1
        continue
    m = re.match(r"^(?:G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0[123]\*$", s)
    if m:
        if m.group(1):
            x = int(m.group(1))
        if m.group(2):
            y = int(m.group(2))
    out.append(lin)

open(sys.argv[2], "w", encoding="ascii", newline="\n").write("\n".join(out))
print(sys.argv[1], "->", cambiados, "flashes de macro convertidos en regiones")
