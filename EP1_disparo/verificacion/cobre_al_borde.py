# Distancia minima del cobre (pistas, flashes y regiones) al contorno de la placa y a las
# ranuras, medida sobre los Gerber (eje de la linea de Edge_Cuts). Muestrea el contorno
# cada 0,02 mm (arcos incluidos) y mide contra la geometria exacta de cada primitiva.
# Uso: python cobre_al_borde.py <Edge_Cuts.gbr> <cobre.gbr> [<cobre2.gbr> ...]
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clasificar_antenas import leer, dist_seg, en_poligono  # noqa: E402
from medir_contactos import dist_borde  # noqa: E402  (no ejecuta nada al importar)

PASO = 0.02
CELDA = 2.0


def contorno(ruta):
    pts, x, y, modo = [], 0.0, 0.0, "G01"
    for lin in open(ruta, encoding="ascii"):
        s = lin.strip()
        if s in ("G01*", "G02*", "G03*"):
            modo = s[:3]
            continue
        m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0[12])\*$", s)
        if not m:
            continue
        nx = int(m.group(1)) / 1e6 if m.group(1) else x
        ny = int(m.group(2)) / 1e6 if m.group(2) else y
        if m.group(5) == "D01":
            if modo == "G01":
                n = max(1, int(math.hypot(nx - x, ny - y) / PASO))
                pts += [(x + (nx - x) * k / n, y + (ny - y) * k / n) for k in range(n + 1)]
            else:
                cx = x + (int(m.group(3) or 0) / 1e6)
                cy = y + (int(m.group(4) or 0) / 1e6)
                r = math.hypot(x - cx, y - cy)
                a0 = math.atan2(y - cy, x - cx)
                a1 = math.atan2(ny - cy, nx - cx)
                if modo == "G02":  # horario
                    while a1 >= a0:
                        a1 -= 2 * math.pi
                else:
                    while a1 <= a0:
                        a1 += 2 * math.pi
                n = max(2, int(abs(a1 - a0) * r / PASO))
                pts += [(cx + r * math.cos(a0 + (a1 - a0) * k / n),
                         cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
        x, y = nx, ny
    return pts


borde = contorno(sys.argv[1])
print("puntos de contorno:", len(borde))
for ruta in sys.argv[2:]:
    segs, flashes, regiones = leer(ruta)
    prims = []  # (tipo, objeto, bbox)
    for s in segs:
        r = s[4]
        prims.append(("s", s, (min(s[0], s[2]) - r, min(s[1], s[3]) - r, max(s[0], s[2]) + r, max(s[1], s[3]) + r)))
    for f in flashes:
        prims.append(("f", f, (f[0] - f[2], f[1] - f[2], f[0] + f[2], f[1] + f[2])))
    for rg in regiones:
        poli = rg[4]
        for i in range(len(poli)):
            a, b = poli[i], poli[(i + 1) % len(poli)]
            prims.append(("e", (a[0], a[1], b[0], b[1], 0.0, rg),
                          (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))))
    grilla = defaultdict(list)
    for k, (_, _, bb) in enumerate(prims):
        for gx in range(int(math.floor(bb[0] / CELDA)) - 1, int(math.floor(bb[2] / CELDA)) + 2):
            for gy in range(int(math.floor(bb[1] / CELDA)) - 1, int(math.floor(bb[3] / CELDA)) + 2):
                grilla[(gx, gy)].append(k)
    mejor = (float("inf"), None, None)
    for (px, py) in borde:
        for k in grilla.get((int(math.floor(px / CELDA)), int(math.floor(py / CELDA))), ()):
            t, o, _ = prims[k]
            if t == "s":
                d = dist_seg(px, py, o) - o[4]
            elif t == "f":
                d = dist_borde(px, py, o)
            else:
                d = dist_seg(px, py, o)  # distancia a una arista de region (sin signo)
            if d < mejor[0]:
                mejor = (d, (round(px, 3), round(py, 3)), (t, [round(v, 3) if isinstance(v, float) else v for v in o[:4]]))
    # Un punto del contorno dentro de una region seria cobre sobre el borde: se revisa una
    # vez por region (prefiltro por caja envolvente).
    dentro = sum(1 for (px, py) in borde for rg in regiones
                 if rg[0] <= px <= rg[2] and rg[1] <= py <= rg[3] and en_poligono(px, py, rg[4]))
    print(ruta, "-> cobre al borde minimo: %.3f mm en %s (%s)" % mejor,
          "| puntos de contorno dentro de un relleno:", dentro)
