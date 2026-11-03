# Clasifica los extremos de cada pista (D01 lineal) de un Gerber de cobre de KiCad:
#   pad/via  : el extremo cae sobre un flash (D03)
#   pista    : el extremo toca otra pista
#   relleno  : solo cae dentro de una region G36 (plano/zona)
#   fuera    : el eje del extremo no cae en nada; puede tocar un pad solo con la punta
#              redondeada de la pista -> medir el contacto con medir_contactos.py
# CAMtastic reporta como "Net Antenna" las pistas con un extremo "fuera" (visto en EP1:
# 91 marcas frente a 90 pistas / 92 extremos de este tipo; muestreadas Ref 4, 5 y 8).
# Uso: python clasificar_antenas.py <cobre.gbr> [<cobre2.gbr> ...]
import math
import re
import sys

ESC = 1e6


def leer(ruta):
    ap, cur, x, y = {}, None, 0, 0
    segs, flashes, regiones = [], [], []
    en_region, poli = False, []
    for lin in open(ruta, encoding="ascii"):
        s = lin.strip()
        m = re.match(r"^%ADD(\d+)([A-Za-z]+),([^*]*)\*%$", s)
        if m:
            p = m.group(3).split("X")
            t = m.group(2)
            if t == "C":
                r = float(p[0]) / 2
            elif t in ("R", "O"):
                r = max(float(p[0]), float(p[1])) / 2  # radio envolvente
            elif t == "RoundRect":
                v = [float(q) for q in p]
                r = max(math.hypot(v[1 + 2 * i], v[2 + 2 * i]) for i in range(4)) + v[0]
            elif t == "RotRect":
                r = math.hypot(float(p[0]), float(p[1])) / 2
            else:
                r = 0.5
            ap["D" + m.group(1)] = (t, r, p)
            continue
        if s == "G36*":
            en_region, poli = True, []
            continue
        if s == "G37*":
            en_region = False
            if len(poli) > 2:
                xs = [q[0] for q in poli]
                ys = [q[1] for q in poli]
                regiones.append((min(xs), min(ys), max(xs), max(ys), poli))
            continue
        m = re.match(r"^(D\d+)\*$", s)
        if m and int(m.group(1)[1:]) >= 10:
            cur = m.group(1)
            continue
        m = re.match(r"^(?:G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?(D0[123])\*$", s)
        if not m:
            continue
        nx = int(m.group(1)) / ESC if m.group(1) else x
        ny = int(m.group(2)) / ESC if m.group(2) else y
        op = m.group(3)
        if en_region:
            poli.append((nx, ny))
        elif op == "D01":
            segs.append((x, y, nx, ny, ap[cur][1]))
        elif op == "D03":
            flashes.append((nx, ny, ap[cur][1], ap[cur][0], ap[cur][2]))
        x, y = nx, ny
    return segs, flashes, regiones


def dist_seg(px, py, s):
    x1, y1, x2, y2 = s[:4]
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def en_flash(px, py, f):
    fx, fy, r, t, p = f
    if t == "C":
        return math.hypot(px - fx, py - fy) <= r + 1e-4
    if t in ("R", "O", "RotRect"):
        a, b = float(p[0]) / 2, float(p[1]) / 2
        return abs(px - fx) <= a + 1e-4 and abs(py - fy) <= b + 1e-4
    if t == "RoundRect":
        v = [float(q) for q in p]
        a = max(abs(v[1 + 2 * i]) for i in range(4)) + v[0]
        b = max(abs(v[2 + 2 * i]) for i in range(4)) + v[0]
        return abs(px - fx) <= a + 1e-4 and abs(py - fy) <= b + 1e-4
    return math.hypot(px - fx, py - fy) <= r


def en_poligono(px, py, poli):
    c, n = False, len(poli)
    for i in range(n):
        x1, y1 = poli[i]
        x2, y2 = poli[(i + 1) % n]
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def main():
    for ruta in sys.argv[1:]:
        segs, flashes, regiones = leer(ruta)
        cuenta = {"pad/via": 0, "pista": 0, "relleno": 0, "fuera": 0}
        pistas_relleno, colgando = set(), []
        for i, s in enumerate(segs):
            for (px, py) in ((s[0], s[1]), (s[2], s[3])):
                if any(en_flash(px, py, f) for f in flashes
                       if abs(f[0] - px) <= f[2] + 1 and abs(f[1] - py) <= f[2] + 1):
                    cuenta["pad/via"] += 1
                    continue
                if any(dist_seg(px, py, t) <= t[4] + 1e-4 for j, t in enumerate(segs) if j != i
                       and min(t[0], t[2]) - 1 <= px <= max(t[0], t[2]) + 1
                       and min(t[1], t[3]) - 1 <= py <= max(t[1], t[3]) + 1):
                    cuenta["pista"] += 1
                    continue
                if any(r[0] <= px <= r[2] and r[1] <= py <= r[3] and en_poligono(px, py, r[4])
                       for r in regiones):
                    cuenta["relleno"] += 1
                    pistas_relleno.add(i)
                    continue
                cuenta["fuera"] += 1
                colgando.append((round(px, 3), round(py, 3)))
        print(ruta)
        print("  pistas:", len(segs), "| flashes:", len(flashes), "| regiones:", len(regiones))
        print("  extremos:", cuenta)
        print("  pistas con un extremo solo en relleno:", len(pistas_relleno))
        print("  extremos fuera (ver medir_contactos.py):", colgando[:20])



if __name__ == "__main__":
    main()
