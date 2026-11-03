# Compara el netlist extraido del cobre por Altium CAMtastic (IPC-D-356, redes $NetN)
# contra el IPC-D-356 de KiCad (redes con nombre). Empareja puntos por coordenada y
# verifica que la particion en redes sea la misma (sin abiertos ni cortos).
# Uso: python comparar_ipc_altium.py <kicad.ipc> <camtastic.net> [salida.json]
import json
import sys
from collections import defaultdict


def leer(ruta, npth=None):
    # 317/327 = puntos con cobre. 367 = agujero no metalizado (sin red, sin cobre): se
    # cuentan aparte porque CAMtastic solo exporta puntos sobre cobre.
    pts = {}
    for lin in open(ruta, encoding="ascii", errors="replace"):
        if lin.startswith("367") and npth is not None:
            npth.append((lin[3:17].strip(), lin[20:26].strip()))
            continue
        if not lin.startswith("317") and not lin.startswith("327"):
            continue
        red = lin[3:17].strip()
        i = lin.index("X", 30)
        x = int(lin[i + 1:i + 8])
        y = int(lin[i + 9:i + 16])
        pts[(x, y)] = red
    return pts


npth = []
kic = leer(sys.argv[1], npth)
alt = leer(sys.argv[2])
TOL = 2  # 0,0002 in = 5 um


def buscar(p, dic):
    if p in dic:
        return p
    for dx in range(-TOL, TOL + 1):
        for dy in range(-TOL, TOL + 1):
            q = (p[0] + dx, p[1] + dy)
            if q in dic:
                return q
    return None


sin_par_k = [p for p in kic if buscar(p, alt) is None]
sin_par_a = [p for p in alt if buscar(p, kic) is None]

k2a = defaultdict(set)  # red KiCad -> redes Altium
a2k = defaultdict(set)  # red Altium -> redes KiCad
for p, rk in kic.items():
    q = buscar(p, alt)
    if q is None:
        continue
    ra = alt[q]
    k2a[rk].add(ra)
    a2k[ra].add(rk)

# Una red KiCad repartida en varias redes Altium = abierto; una red Altium con
# varias redes KiCad = corto.
abiertos = {k: sorted(v) for k, v in k2a.items() if len(v) > 1}
cortos = {a: sorted(v) for a, v in a2k.items() if len(v) > 1}

res = {
    "npth_kicad_excluidos": npth,
    "puntos_kicad": len(kic),
    "puntos_altium": len(alt),
    "redes_kicad": len(set(kic.values())),
    "redes_altium": len(set(alt.values())),
    "puntos_sin_par_kicad": len(sin_par_k),
    "puntos_sin_par_altium": len(sin_par_a),
    "abiertos": abiertos,
    "cortos": cortos,
}
res["veredicto"] = "OK" if not (abiertos or cortos or sin_par_k or sin_par_a) else "FALLA"
print(json.dumps(res, indent=1, ensure_ascii=False))
if len(sys.argv) > 3:
    json.dump(res, open(sys.argv[3], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
sys.exit(0 if res["veredicto"] == "OK" else 1)
