# Para cada extremo de pista que no cae dentro de un pad, pista ni relleno (los "colgando"
# de clasificar_antenas.py), mide contra el pad mas cercano:
#   d      = distancia del extremo (eje de la pista) al borde del cobre del pad (>0 fuera)
#   solape = r_pista - d  (cuanto entra la punta redondeada de la pista en el pad)
#   cuerda = ancho del contacto pista-pad = 2*sqrt(r^2 - d^2)   (si d >= 0)
# Tambien dice si el otro extremo de la pista toca algo y que hay en la otra capa.
# Uso: python medir_contactos.py <F_Cu.gbr> <B_Cu.gbr>
import math
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from clasificar_antenas import leer, dist_seg, en_poligono  # noqa: E402


def dist_borde(px, py, f):
    """Distancia con signo del punto al borde del flash (negativa = dentro)."""
    fx, fy, r, t, p = f
    dx, dy = px - fx, py - fy
    if t == "C":
        return math.hypot(dx, dy) - float(p[0]) / 2
    if t == "O":
        a, b = float(p[0]) / 2, float(p[1]) / 2
        rr = min(a, b)
        ex, ey = a - rr, b - rr  # segmento central del ovalo
        qx = max(-ex, min(ex, dx))
        qy = max(-ey, min(ey, dy))
        return math.hypot(dx - qx, dy - qy) - rr
    if t in ("R", "RotRect"):
        a, b = float(p[0]) / 2, float(p[1]) / 2
        rr = 0.0
    elif t == "RoundRect":
        v = [float(q) for q in p]
        rr = v[0]
        a = max(abs(v[1 + 2 * i]) for i in range(4))
        b = max(abs(v[2 + 2 * i]) for i in range(4))
    else:
        return math.hypot(dx, dy) - r
    ox, oy = abs(dx) - a, abs(dy) - b
    fuera = math.hypot(max(ox, 0), max(oy, 0))
    dentro = min(max(ox, oy), 0)
    return fuera + dentro - rr


def main():
    capas = {"F": leer(sys.argv[1]), "B": leer(sys.argv[2])}
    filas = []
    pistas = set()
    for nom, (segs, flashes, regiones) in capas.items():
        for i, s in enumerate(segs):
            rt = s[4]
            for k, (px, py) in enumerate(((s[0], s[1]), (s[2], s[3]))):
                if any(dist_borde(px, py, f) <= 1e-6 for f in flashes
                       if abs(f[0] - px) <= f[2] + 1 and abs(f[1] - py) <= f[2] + 1):
                    continue
                if any(dist_seg(px, py, t) <= t[4] + 1e-6 for j, t in enumerate(segs) if j != i):
                    continue
                if any(r[0] <= px <= r[2] and r[1] <= py <= r[3] and en_poligono(px, py, r[4])
                       for r in regiones):
                    continue
                f = min(flashes, key=lambda q: dist_borde(px, py, q))
                d = dist_borde(px, py, f)
                cuerda = 2 * math.sqrt(max(rt * rt - d * d, 0)) if d < rt else 0.0
                pistas.add((nom, i))
                filas.append((nom, round(px, 3), round(py, 3), round(2 * rt, 3), f[3],
                              round(f[0], 3), round(f[1], 3), round(d, 4), round(rt - d, 4),
                              round(cuerda, 3)))

    filas.sort(key=lambda r: r[9])
    print("capa  extremo(mm)            ancho  pad(tipo, centro)                   d_borde  solape  cuerda")
    for r in filas:
        print("%-4s (%8.3f,%9.3f)  %.3f  %-8s (%8.3f,%9.3f)  %7.4f  %6.4f  %6.3f" % r)
    print("pistas distintas:", len(pistas), "(F %d, B %d)" % (sum(1 for p in pistas if p[0] == "F"), sum(1 for p in pistas if p[0] == "B")))
    print("total:", len(filas), "| sin contacto (cuerda 0):", sum(1 for r in filas if r[9] == 0),
          "| cuerda minima: %.3f mm" % (min(r[9] for r in filas) if filas else float("nan")))



if __name__ == "__main__":
    main()
