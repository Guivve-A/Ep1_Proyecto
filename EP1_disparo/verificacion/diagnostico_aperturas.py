# Diagnostico: para cada punto del netlist, que apertura flashea KiCad en F_Cu/B_Cu en
# esa coordenada, y si los fragmentos de red que ve CAMtastic se explican por la
# macro (RoundRect/RotRect) de los pads.
# Uso: python diagnostico_aperturas.py <dir_gerber> <kicad.ipc> <camtastic.net>
import re
import sys
from collections import defaultdict

d = sys.argv[1]


def flashes(ruta):
    ap, cur, out = {}, None, {}
    x = y = 0
    for lin in open(ruta, encoding="ascii"):
        m = re.match(r"%ADD(\d+)([A-Za-z]+)", lin)
        if m:
            ap["D" + m.group(1)] = m.group(2)
            continue
        m = re.match(r"^(D\d+)\*$", lin.strip())
        if m and int(m.group(1)[1:]) >= 10:
            cur = m.group(1)
            continue
        m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?D03\*", lin.strip())
        if m:
            if m.group(1):
                x = int(m.group(1))
            if m.group(2):
                y = int(m.group(2))
            # 4.6 mm -> 0.0001 in
            k = (round(x / 1e6 / 25.4 * 1e4), round(y / 1e6 / 25.4 * 1e4))
            out[k] = ap.get(cur, "?")
    return out


fl = {}
for capa in ("F_Cu.gtl", "B_Cu.gbl"):
    for k, v in flashes(d + "/disparo-" + capa).items():
        fl.setdefault(k, set()).add(v)


def leer(ruta):
    pts = {}
    for lin in open(ruta, encoding="ascii", errors="replace"):
        if lin[:3] not in ("317",):
            continue
        i = lin.index("X", 30)
        pts[(int(lin[i + 1:i + 8]), int(lin[i + 9:i + 16]))] = (lin[3:17].strip(), lin[17:23].strip())
    return pts


kic = leer(sys.argv[2])
alt = leer(sys.argv[3])


def ap_de(p):
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            q = (p[0] + dx, p[1] + dy)
            if q in fl:
                return "/".join(sorted(fl[q]))
    return "sin flash"


# fragmentos: red KiCad -> {red Altium: [(ref, apertura)]}
frag = defaultdict(lambda: defaultdict(list))
for p, (rk, ref) in kic.items():
    if p in alt:
        frag[rk][alt[p][0]].append((ref, ap_de(p)))

tipos_aislados = defaultdict(int)
tipos_todos = defaultdict(int)
for rk, partes in frag.items():
    for ra, miembros in partes.items():
        for ref, a in miembros:
            tipos_todos[a] += 1
    if len(partes) > 1:
        print("==", rk)
        for ra, miembros in sorted(partes.items(), key=lambda t: len(t[1])):
            print("   ", ra, miembros[:8], "..." if len(miembros) > 8 else "")
            if len(miembros) == 1:
                tipos_aislados[miembros[0][1]] += 1
print("\nPuntos aislados (fragmento de 1 punto) por apertura:", dict(tipos_aislados))
print("Todos los puntos por apertura:", dict(tipos_todos))
